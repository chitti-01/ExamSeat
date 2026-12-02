"""High-level Seating Allocation Orchestrator coordinating preview, commit, versioning, manual overrides, and stats."""

from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ResourceNotFoundError
from app.models.allocation_conflict import AllocationConflict
from app.models.seating_allocation import SeatingAllocation
from app.models.seating_assignment import SeatingAssignment
from app.models.user import User
from app.services.audit_service import record_system_audit
from app.services.allocation.allocation_audit import record_audit_event
from app.services.allocation.allocation_persistence import (
    get_allocation_or_404,
    get_next_version_number,
    list_allocation_assignments,
    list_allocation_conflicts,
    list_allocations,
    list_audit_logs,
    recompute_allocation_counts,
    save_allocation_run,
    swap_assignments_atomic,
    update_conflict_resolution,
)
from app.services.allocation.allocation_preview import (
    build_room_views_from_assignments,
    build_room_views_from_planned,
)
from app.services.allocation.conflict_detector import (
    build_unresolved_rule_conflicts,
    conflict_to_schema,
    deduplicate_conflicts,
)
from app.services.allocation.constraint_validator import (
    validate_manual_assignment,
    validate_session_and_candidates,
)
from app.services.allocation.policy_resolver import (
    list_policy_rules,
    resolve_policy_context,
    update_policy_rule,
)
from app.services.allocation.regular_allocator import allocate_regular_candidates
from app.services.allocation.room_selector import load_candidate_rooms
from app.services.allocation.seat_selector import select_room_seats
from app.services.allocation.types import (
    CandidateStudent,
    DetectedConflict,
    PlannedAssignment,
    RoomSeatSlot,
    UnallocatedCandidate,
)
from app.services.elective.elective_allocator import allocate_elective_candidates
from app.schemas.allocation import (
    AllocationApproveRequest,
    AllocationAuditLogResponse,
    AllocationCommitRequest,
    AllocationConflictResponse,
    AllocationCreateRequest,
    AllocationPolicyRuleResponse,
    AllocationPolicyRuleUpdate,
    AllocationPreviewRequest,
    AllocationPreviewResponse,
    AllocationPublishRequest,
    AllocationReadinessRequest,
    AllocationReadinessResponse,
    AllocationRegenerateRequest,
    AllocationStatsResponse,
    AllocationStatusUpdateRequest,
    ConflictResolutionUpdateRequest,
    ElectiveGroupPlacementSummary,
    ManualAssignmentCreateRequest,
    ManualAssignmentMoveRequest,
    ManualAssignmentRemoveRequest,
    ManualAssignmentSwapRequest,
    ProvisionalPolicyOptions,
    RoomAllocationViewResponse,
    SeatingAllocationDetailResponse,
    SeatingAllocationSummaryResponse,
    UnallocatedStudentResponse,
    UnresolvedRuleDependencyResponse,
)
from app.schemas.common import PaginatedResponse


class AllocationOrchestrator:
    """Service coordinator for all Phase 4 deterministic allocation operations."""

    # ------------------------------------------------------------------ #
    # Policy governance
    # ------------------------------------------------------------------ #

    def list_policies(self, db: Session) -> list[AllocationPolicyRuleResponse]:
        rules = list_policy_rules(db)
        db.commit()
        return [AllocationPolicyRuleResponse.model_validate(rule) for rule in rules]

    def update_policy(
        self,
        db: Session,
        rule_id: str,
        payload: AllocationPolicyRuleUpdate,
        *,
        actor: User | None = None,
    ) -> AllocationPolicyRuleResponse:
        has_val = "configured_value" in payload.model_fields_set
        rule = update_policy_rule(
            db,
            rule_id,
            configured_value=payload.configured_value,
            is_active=payload.is_active,
            has_configured_value=has_val,
        )
        record_system_audit(
            db,
            actor=actor,
            actor_username=actor.username if actor else "administrator",
            action="POLICY_RULE_UPDATED",
            entity_type="allocation_policy_rule",
            entity_id=rule.rule_id,
            new_value={"configured_value": rule.configured_value, "is_active": rule.is_active},
            reason="Updated provisional allocation policy configuration.",
        )
        db.commit()
        return AllocationPolicyRuleResponse.model_validate(rule)

    # ------------------------------------------------------------------ #
    # Core execution pipeline (shared by preview, create, regenerate)
    # ------------------------------------------------------------------ #

    def _compute_plan(
        self,
        db: Session,
        *,
        examination_session_id: uuid.UUID,
        allocation_type: str,
        room_ids: list[uuid.UUID] | None,
        block_ids: list[uuid.UUID] | None,
        policy_options: ProvisionalPolicyOptions,
    ) -> dict[str, Any]:
        exam_session, candidates, val_warnings, val_blocking = validate_session_and_candidates(
            db,
            examination_session_id=examination_session_id,
            allocation_type=allocation_type,
        )
        rooms_data, room_conflicts = load_candidate_rooms(
            db,
            room_ids=room_ids,
            block_ids=block_ids,
        )

        reserved_seat_ids = set(policy_options.reserved_seat_ids)
        all_slots: list[RoomSeatSlot] = []
        seat_conflicts: list[DetectedConflict] = []
        total_reserved = 0
        has_three = any(r.has_three_seater for r in rooms_data)
        has_two = any(r.has_two_seater for r in rooms_data)
        has_partial = any(r.has_partial_benches for r in rooms_data)
        total_benches = sum(len(r.active_benches) for r in rooms_data)
        total_active_seats = sum(r.active_seat_count for r in rooms_data)

        for r_data in rooms_data:
            slots, r_seat_conflicts, r_reserved = select_room_seats(
                r_data,
                traversal_order=policy_options.traversal_order,
                reserved_seat_ids=reserved_seat_ids,
                partial_bench_policy=policy_options.partial_bench_policy,
            )
            all_slots.extend(slots)
            seat_conflicts.extend(r_seat_conflicts)
            total_reserved += r_reserved

        if not all_slots:
            val_blocking.append(
                DetectedConflict(
                    conflict_code="NO_AVAILABLE_PHYSICAL_SEATS",
                    severity="CRITICAL",
                    message="Zero usable active physical seats found in the selected rooms.",
                    recommended_resolution="Ensure active rooms have active benches with active seats.",
                    affected_room_ids=tuple(str(r.room.id) for r in rooms_data),
                )
            )

        policy_snapshot, unresolved_deps, is_provisional, provisional_label = resolve_policy_context(
            db,
            allocation_type,  # type: ignore[arg-type]
            policy_options,
            has_three_seater=has_three,
            has_two_seater=has_two,
            has_partial_benches=has_partial,
            total_candidates=len(candidates),
            total_rooms=len(rooms_data),
            total_benches=total_benches,
        )
        # Preserve room/block filter scope inside snapshot for deterministic regeneration
        policy_snapshot["room_ids"] = [str(rid) for rid in room_ids] if room_ids is not None else None
        policy_snapshot["block_ids"] = [str(bid) for bid in block_ids] if block_ids is not None else None

        elective_cands = [c for c in candidates if c.subject_category == "elective"]
        regular_cands = [c for c in candidates if c.subject_category != "elective"]

        planned_assignments: list[PlannedAssignment] = []
        unallocated: list[UnallocatedCandidate] = []
        algo_conflicts: list[DetectedConflict] = []
        elective_summaries: list[ElectiveGroupPlacementSummary] = []
        used_seat_ids: set[uuid.UUID] = set()
        next_order = 1

        if elective_cands and all_slots:
            (
                e_assigns,
                e_unalloc,
                e_conflicts,
                e_summaries,
                e_used_seats,
            ) = allocate_elective_candidates(
                elective_cands,
                all_slots,
                policy_options,
                starting_order=next_order,
            )
            planned_assignments.extend(e_assigns)
            unallocated.extend(e_unalloc)
            algo_conflicts.extend(e_conflicts)
            elective_summaries.extend(e_summaries)
            used_seat_ids.update(e_used_seats)
            next_order += len(e_assigns)
        elif elective_cands and not all_slots:
            for c in elective_cands:
                unallocated.append(UnallocatedCandidate(candidate=c, reason="No usable active physical seats available."))

        if regular_cands and all_slots:
            remaining_slots = [s for s in all_slots if s.seat_position_id not in used_seat_ids]
            # Avoid mixing regular students inside a room already occupied by an exclusive elective group
            elective_room_ids = {pa.seat_slot.room_id for pa in planned_assignments}
            if elective_room_ids and allocation_type == "combined":
                remaining_slots = [s for s in remaining_slots if s.room_id not in elective_room_ids]

            (
                r_assigns,
                r_unalloc,
                r_conflicts,
                r_used_seats,
            ) = allocate_regular_candidates(
                regular_cands,
                remaining_slots,
                policy_options,
                starting_order=next_order,
            )
            planned_assignments.extend(r_assigns)
            unallocated.extend(r_unalloc)
            algo_conflicts.extend(r_conflicts)
            used_seat_ids.update(r_used_seats)
        elif regular_cands and not all_slots:
            for c in regular_cands:
                unallocated.append(UnallocatedCandidate(candidate=c, reason="No usable active physical seats available."))

        unresolved_conflicts = build_unresolved_rule_conflicts(
            unresolved_deps,
            affected_room_ids=tuple(sorted({str(pa.seat_slot.room_id) for pa in planned_assignments})),
        )

        all_conflicts = deduplicate_conflicts(
            val_blocking + val_warnings + room_conflicts + seat_conflicts + algo_conflicts + unresolved_conflicts
        )

        room_views = build_room_views_from_planned(
            rooms_data,
            planned_assignments,
            reserved_seat_ids=reserved_seat_ids,
            conflicts=all_conflicts,
            include_empty_rooms=False,
        )

        used_room_ids = {pa.seat_slot.room_id for pa in planned_assignments}
        policy_snapshot["elective_group_summaries"] = [
            s.model_dump(mode="json") for s in elective_summaries
        ]

        return {
            "exam_session": exam_session,
            "rooms_data": rooms_data,
            "candidates": candidates,
            "regular_cands": regular_cands,
            "elective_cands": elective_cands,
            "planned_assignments": planned_assignments,
            "unallocated": unallocated,
            "conflicts": all_conflicts,
            "val_warnings": deduplicate_conflicts(val_warnings + room_conflicts + seat_conflicts),
            "val_blocking": deduplicate_conflicts(val_blocking),
            "elective_summaries": elective_summaries,
            "room_views": room_views,
            "policy_snapshot": policy_snapshot,
            "unresolved_deps": unresolved_deps,
            "is_provisional": is_provisional,
            "provisional_label": provisional_label,
            "total_available_seats": total_active_seats,
            "reserved_seats": total_reserved,
            "used_room_count": len(used_room_ids),
        }

    # ------------------------------------------------------------------ #
    # Readiness & Non-Persisting Preview
    # ------------------------------------------------------------------ #

    def check_readiness(self, db: Session, payload: AllocationReadinessRequest) -> AllocationReadinessResponse:
        plan = self._compute_plan(
            db,
            examination_session_id=payload.examination_session_id,
            allocation_type=payload.allocation_type,
            room_ids=payload.room_ids,
            block_ids=payload.block_ids,
            policy_options=payload.policy_options,
        )
        exam_session = plan["exam_session"]
        exam = exam_session.examination

        existing_allocs = list(
            db.execute(
                select(SeatingAllocation)
                .where(
                    SeatingAllocation.examination_session_id == payload.examination_session_id,
                    SeatingAllocation.status != "ARCHIVED",
                )
                .order_by(SeatingAllocation.version_number.desc())
            ).scalars().all()
        )
        ungrouped_electives = sum(1 for c in plan["elective_cands"] if c.elective_group_id is None)
        dup_students_count = sum(
            len(c.affected_student_ids)
            for c in plan["val_warnings"]
            if c.conflict_code == "DUPLICATE_SESSION_ELIGIBILITY"
        )

        db.commit()
        return AllocationReadinessResponse(
            examination_session_id=exam_session.id,
            examination_id=exam.id,
            examination_code=exam.code,
            examination_name=exam.name,
            session_name=exam_session.session_name,
            exam_date=exam_session.exam_date,
            start_time=exam_session.start_time,
            end_time=exam_session.end_time,
            allocation_type=payload.allocation_type,
            is_ready=len(plan["val_blocking"]) == 0,
            has_existing_allocations=len(existing_allocs) > 0,
            existing_allocation_count=len(existing_allocs),
            latest_version_number=existing_allocs[0].version_number if existing_allocs else None,
            total_eligible_records=len(plan["candidates"]) + dup_students_count,
            unique_eligible_students=len(plan["candidates"]),
            regular_candidate_count=len(plan["regular_cands"]),
            elective_candidate_count=len(plan["elective_cands"]),
            ungrouped_elective_count=ungrouped_electives,
            duplicate_eligibility_student_count=dup_students_count,
            active_room_count=len(plan["rooms_data"]),
            total_available_seats=plan["total_available_seats"],
            reserved_seat_count=plan["reserved_seats"],
            is_provisional=plan["is_provisional"],
            provisional_label=plan["provisional_label"],
            unresolved_dependencies=plan["unresolved_deps"],
            warnings=[conflict_to_schema(c) for c in plan["val_warnings"]],
            blocking_issues=[conflict_to_schema(c) for c in plan["val_blocking"]],
        )

    def generate_preview(self, db: Session, payload: AllocationPreviewRequest) -> AllocationPreviewResponse:
        plan = self._compute_plan(
            db,
            examination_session_id=payload.examination_session_id,
            allocation_type=payload.allocation_type,
            room_ids=payload.room_ids,
            block_ids=payload.block_ids,
            policy_options=payload.policy_options,
        )
        exam_session = plan["exam_session"]
        exam = exam_session.examination
        allocated_count = len(plan["planned_assignments"])
        total_eligible = len(plan["candidates"])
        unalloc_count = len(plan["unallocated"])
        total_seats = plan["total_available_seats"]
        reserved_seats = plan["reserved_seats"]
        empty_seats = max(0, total_seats - allocated_count - reserved_seats)

        compliance_status = (
            "PROVISIONAL_REQUIRES_UNIVERSITY_REVIEW"
            if plan["is_provisional"]
            else "CONFIRMED_RULES_COMPLIANT"
        )

        # Explicitly do NOT persist assignments or allocation rows during preview
        db.commit()
        return AllocationPreviewResponse(
            examination_session_id=exam_session.id,
            examination_id=exam.id,
            examination_code=exam.code,
            examination_name=exam.name,
            session_name=exam_session.session_name,
            exam_date=exam_session.exam_date,
            start_time=exam_session.start_time,
            end_time=exam_session.end_time,
            allocation_type=payload.allocation_type,
            total_eligible_students=total_eligible,
            allocated_students=allocated_count,
            unallocated_students=unalloc_count,
            total_available_seats=total_seats,
            occupied_seats=allocated_count,
            empty_seats=empty_seats,
            reserved_seats=reserved_seats,
            total_rooms_used=plan["used_room_count"],
            conflict_count=len(plan["conflicts"]),
            is_provisional=plan["is_provisional"],
            provisional_label=plan["provisional_label"],
            rule_compliance_status=compliance_status,
            policy_snapshot=plan["policy_snapshot"],
            unresolved_dependencies=plan["unresolved_deps"],
            elective_groups=plan["elective_summaries"],
            rooms=plan["room_views"],
            unallocated_list=[
                UnallocatedStudentResponse(
                    student_id=u.candidate.student_id,
                    usn=u.candidate.usn,
                    full_name=u.candidate.full_name,
                    branch_code=u.candidate.branch_code,
                    semester=u.candidate.semester,
                    admission_year=u.candidate.admission_year,
                    examination_subject_id=u.candidate.examination_subject_id,
                    subject_code=u.candidate.subject_code,
                    subject_name=u.candidate.subject_name,
                    subject_category=u.candidate.subject_category,
                    elective_group_id=u.candidate.elective_group_id,
                    elective_group_code=u.candidate.elective_group_code,
                    reason=u.reason,
                )
                for u in plan["unallocated"]
            ],
            conflicts=[conflict_to_schema(c) for c in plan["conflicts"]],
        )

    # ------------------------------------------------------------------ #
    # Creation, Commit, Versioning, Status
    # ------------------------------------------------------------------ #

    def create_allocation(
        self,
        db: Session,
        payload: AllocationCreateRequest,
        *,
        audit_action: str = "CREATE_ALLOCATION",
        audit_reason: str | None = None,
        actor: User | None = None,
    ) -> SeatingAllocationDetailResponse:
        plan = self._compute_plan(
            db,
            examination_session_id=payload.examination_session_id,
            allocation_type=payload.allocation_type,
            room_ids=payload.room_ids,
            block_ids=payload.block_ids,
            policy_options=payload.policy_options,
        )
        exam_session = plan["exam_session"]
        exam = exam_session.examination

        next_version, latest_id = get_next_version_number(
            db,
            examination_session_id=payload.examination_session_id,
            allocation_type=payload.allocation_type,
        )
        supersedes_id = payload.supersedes_allocation_id or latest_id

        name = (payload.allocation_name or "").strip()
        if not name:
            name = f"{exam.code} {exam_session.session_type} {payload.allocation_type.title()} v{next_version}"

        if not payload.commit_immediately:
            status = "DRAFT"
        elif plan["is_provisional"] or any(
            c.severity in ("CRITICAL", "HIGH") for c in plan["conflicts"]
        ):
            status = "REVIEW_REQUIRED"
        else:
            status = "GENERATED"

        actor_name = actor.username if actor else payload.created_by
        alloc = save_allocation_run(
            db,
            examination_session_id=payload.examination_session_id,
            allocation_name=name,
            allocation_type=payload.allocation_type,
            version_number=next_version,
            supersedes_allocation_id=supersedes_id,
            status=status,
            policy_snapshot=plan["policy_snapshot"],
            provisional_label=plan["provisional_label"],
            total_students=len(plan["candidates"]),
            allocated_students=len(plan["planned_assignments"]),
            unallocated_students=len(plan["unallocated"]),
            total_available_seats=plan["total_available_seats"],
            total_rooms_used=plan["used_room_count"],
            conflict_count=len(plan["conflicts"]),
            is_provisional=plan["is_provisional"],
            created_by=actor_name,
            notes=payload.notes,
            planned_assignments=plan["planned_assignments"] if payload.commit_immediately else [],
            conflicts=plan["conflicts"],
        )

        record_audit_event(
            db,
            allocation_id=alloc.id,
            action=audit_action,
            entity_type="seating_allocation",
            entity_id=str(alloc.id),
            old_value={"supersedes_allocation_id": str(supersedes_id)} if supersedes_id else None,
            new_value={
                "version_number": alloc.version_number,
                "status": alloc.status,
                "allocated_students": alloc.allocated_students,
                "conflict_count": alloc.conflict_count,
                "is_provisional": alloc.is_provisional,
            },
            reason=audit_reason or payload.notes or "Deterministic allocation generated.",
            performed_by=actor_name,
            actor_user_id=actor.id if actor else None,
            actor_role=actor.role if actor else None,
        )
        db.commit()
        return self.get_allocation(db, alloc.id)

    def commit_allocation(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        payload: AllocationCommitRequest,
        *,
        actor: User | None = None,
    ) -> SeatingAllocationDetailResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        if alloc.status not in ("DRAFT", "REVIEW_REQUIRED", "GENERATED"):
            raise ConflictError(
                f"Allocation in status '{alloc.status}' cannot be re-committed.",
                details={"allocation_id": str(allocation_id), "status": alloc.status},
            )

        existing_assignments = list_allocation_assignments(db, allocation_id)
        old_status = alloc.status

        if not existing_assignments:
            snapshot = alloc.policy_snapshot or {}
            opts = ProvisionalPolicyOptions(**(snapshot.get("provisional_options") or {}))
            raw_room_ids = snapshot.get("room_ids")
            raw_block_ids = snapshot.get("block_ids")
            room_ids = [uuid.UUID(r) for r in raw_room_ids] if raw_room_ids is not None else None
            block_ids = [uuid.UUID(b) for b in raw_block_ids] if raw_block_ids is not None else None

            plan = self._compute_plan(
                db,
                examination_session_id=alloc.examination_session_id,
                allocation_type=alloc.allocation_type,
                room_ids=room_ids,
                block_ids=block_ids,
                policy_options=opts,
            )
            try:
                for pa in plan["planned_assignments"]:
                    db.add(
                        SeatingAssignment(
                            allocation_id=alloc.id,
                            student_id=pa.candidate.student_id,
                            examination_subject_id=pa.candidate.examination_subject_id,
                            elective_group_id=pa.candidate.elective_group_id,
                            room_id=pa.seat_slot.room_id,
                            bench_id=pa.seat_slot.bench_id,
                            seat_position_id=pa.seat_slot.seat_position_id,
                            assignment_order=pa.assignment_order,
                            assignment_status=pa.assignment_status,
                            seat_role_hint=pa.seat_role_hint,
                            is_manual_override=pa.is_manual_override,
                            override_reason=pa.override_reason,
                        )
                    )
                alloc.allocated_students = len(plan["planned_assignments"])
                alloc.unallocated_students = len(plan["unallocated"])
                alloc.total_rooms_used = plan["used_room_count"]
                alloc.total_available_seats = plan["total_available_seats"]
                db.flush()
            except IntegrityError as exc:
                db.rollback()
                raise ConflictError("Duplicate seat or student prevented during commit.") from exc

        alloc.status = "REVIEW_REQUIRED" if alloc.is_provisional else "GENERATED"
        if payload.notes:
            alloc.notes = payload.notes

        actor_name = actor.username if actor else payload.performed_by
        record_audit_event(
            db,
            allocation_id=alloc.id,
            action="COMMIT_ALLOCATION",
            entity_type="seating_allocation",
            entity_id=str(alloc.id),
            old_value={"status": old_status},
            new_value={"status": alloc.status, "allocated_students": alloc.allocated_students},
            reason=payload.notes or "Allocation committed for institutional review.",
            performed_by=actor_name,
            actor_user_id=actor.id if actor else None,
            actor_role=actor.role if actor else None,
        )
        db.commit()
        return self.get_allocation(db, alloc.id)

    def regenerate_allocation(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        payload: AllocationRegenerateRequest,
        *,
        actor: User | None = None,
    ) -> SeatingAllocationDetailResponse:
        prev = get_allocation_or_404(db, allocation_id)
        snapshot = prev.policy_snapshot or {}
        opts = payload.policy_options or ProvisionalPolicyOptions(**(snapshot.get("provisional_options") or {}))
        room_ids = payload.room_ids
        if room_ids is None and snapshot.get("room_ids") is not None:
            room_ids = [uuid.UUID(r) for r in snapshot["room_ids"]]
        block_ids = payload.block_ids
        if block_ids is None and snapshot.get("block_ids") is not None:
            block_ids = [uuid.UUID(b) for b in snapshot["block_ids"]]

        actor_name = actor.username if actor else payload.performed_by
        create_req = AllocationCreateRequest(
            examination_session_id=prev.examination_session_id,
            allocation_type=prev.allocation_type,  # type: ignore[arg-type]
            room_ids=room_ids,
            block_ids=block_ids,
            policy_options=opts,
            allocation_name=payload.allocation_name,
            commit_immediately=payload.commit_immediately,
            created_by=actor_name,
            notes=payload.reason or f"Regenerated from v{prev.version_number} ({prev.id})",
            supersedes_allocation_id=prev.id,
        )
        new_alloc = self.create_allocation(
            db,
            create_req,
            audit_action="REGENERATE_ALLOCATION",
            audit_reason=payload.reason or f"Regenerated from version v{prev.version_number}.",
            actor=actor,
        )
        return new_alloc

    def approve_allocation(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        payload: AllocationApproveRequest,
        *,
        actor: User,
    ) -> SeatingAllocationDetailResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        if alloc.status in ("DRAFT", "ARCHIVED", "FAILED"):
            raise ConflictError(
                f"Allocation in status '{alloc.status}' cannot be approved. Commit first.",
                details={"status": alloc.status},
            )
        if alloc.status in ("APPROVED", "PUBLISHED"):
            raise ConflictError(
                f"Allocation is already '{alloc.status}'.",
                details={"status": alloc.status},
            )

        open_critical = db.execute(
            select(func.count(AllocationConflict.id)).where(
                AllocationConflict.allocation_id == alloc.id,
                AllocationConflict.severity == "CRITICAL",
                AllocationConflict.resolution_status == "open",
            )
        ).scalar_one()
        if int(open_critical) > 0:
            raise ConflictError(
                f"Cannot approve allocation with {open_critical} open CRITICAL conflict(s). Resolve or regenerate first.",
                details={"open_critical_conflicts": int(open_critical)},
            )

        if alloc.is_provisional:
            if not payload.acknowledge_provisional or not (payload.reason or "").strip():
                raise BadRequestError(
                    "Provisional allocations (where V-01..V-10 remain UNRESOLVED) require "
                    "acknowledge_provisional=true and an explicit approval justification reason.",
                    details={"is_provisional": True, "provisional_label": alloc.provisional_label},
                )

        old_status = alloc.status
        alloc.status = "APPROVED"
        alloc.approved_by = actor.username
        alloc.approved_at = datetime.now(timezone.utc)
        # Preserve is_provisional & provisional_label — never falsely mark unresolved runs as confirmed
        record_audit_event(
            db,
            allocation_id=alloc.id,
            action="APPROVE_ALLOCATION",
            entity_type="seating_allocation",
            entity_id=str(alloc.id),
            old_value={"status": old_status, "approved_by": None},
            new_value={
                "status": "APPROVED",
                "approved_by": actor.username,
                "is_provisional": alloc.is_provisional,
            },
            reason=(payload.reason or "Allocation approved for distribution.").strip(),
            performed_by=actor.username,
            actor_user_id=actor.id,
            actor_role=actor.role,
        )
        db.commit()
        return self.get_allocation(db, alloc.id)

    def publish_allocation(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        payload: AllocationPublishRequest,
        *,
        actor: User,
    ) -> SeatingAllocationDetailResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        if alloc.status != "APPROVED":
            raise ConflictError(
                f"Only APPROVED allocations can be published (current status: '{alloc.status}').",
                details={"status": alloc.status},
            )

        open_critical = db.execute(
            select(func.count(AllocationConflict.id)).where(
                AllocationConflict.allocation_id == alloc.id,
                AllocationConflict.severity == "CRITICAL",
                AllocationConflict.resolution_status == "open",
            )
        ).scalar_one()
        if int(open_critical) > 0:
            raise ConflictError(
                f"Cannot publish allocation with {open_critical} open CRITICAL conflict(s).",
                details={"open_critical_conflicts": int(open_critical)},
            )

        old_status = alloc.status
        alloc.status = "PUBLISHED"
        alloc.published_by = actor.username
        alloc.published_at = datetime.now(timezone.utc)

        record_audit_event(
            db,
            allocation_id=alloc.id,
            action="PUBLISH_ALLOCATION",
            entity_type="seating_allocation",
            entity_id=str(alloc.id),
            old_value={"status": old_status},
            new_value={
                "status": "PUBLISHED",
                "published_by": actor.username,
                "is_provisional": alloc.is_provisional,
            },
            reason=(payload.reason or "Allocation published cleanly.").strip(),
            performed_by=actor.username,
            actor_user_id=actor.id,
            actor_role=actor.role,
        )
        db.commit()
        return self.get_allocation(db, alloc.id)

    def update_status(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        payload: AllocationStatusUpdateRequest,
        *,
        actor: User | None = None,
    ) -> SeatingAllocationDetailResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        old_status = alloc.status
        actor_name = actor.username if actor else payload.performed_by

        if payload.status == "PUBLISHED" and old_status != "APPROVED":
            raise ConflictError(
                f"Allocation must be APPROVED before transition to PUBLISHED (current: '{old_status}')."
            )

        if payload.status in ("APPROVED", "PUBLISHED") and alloc.is_provisional:
            if not (payload.reason or "").strip():
                raise BadRequestError(
                    "Provisional allocations (where V-01..V-10 are unresolved) require an explicit justification "
                    "reason before marking APPROVED or PUBLISHED.",
                    details={"is_provisional": True, "provisional_label": alloc.provisional_label},
                )

        alloc.status = payload.status
        if payload.status == "APPROVED":
            alloc.approved_by = actor_name
            alloc.approved_at = datetime.now(timezone.utc)
        elif payload.status == "PUBLISHED":
            alloc.published_by = actor_name
            alloc.published_at = datetime.now(timezone.utc)

        record_audit_event(
            db,
            allocation_id=alloc.id,
            action="STATUS_CHANGED",
            entity_type="seating_allocation",
            entity_id=str(alloc.id),
            old_value={"status": old_status},
            new_value={"status": alloc.status},
            reason=payload.reason or f"Status transitioned from {old_status} to {alloc.status}.",
            performed_by=actor_name,
            actor_user_id=actor.id if actor else None,
            actor_role=actor.role if actor else None,
        )
        db.commit()
        return self.get_allocation(db, alloc.id)

    # ------------------------------------------------------------------ #
    # Read & Query endpoints
    # ------------------------------------------------------------------ #

    def _to_summary(self, db: Session, alloc: SeatingAllocation) -> SeatingAllocationSummaryResponse:
        exam_session = alloc.session
        exam = exam_session.examination
        open_conflicts = db.execute(
            select(func.count(AllocationConflict.id)).where(
                AllocationConflict.allocation_id == alloc.id,
                AllocationConflict.resolution_status == "open",
            )
        ).scalar_one()

        return SeatingAllocationSummaryResponse(
            id=alloc.id,
            examination_session_id=alloc.examination_session_id,
            examination_id=exam.id,
            examination_code=exam.code,
            examination_name=exam.name,
            session_name=exam_session.session_name,
            exam_date=exam_session.exam_date,
            start_time=exam_session.start_time,
            end_time=exam_session.end_time,
            allocation_name=alloc.allocation_name,
            allocation_type=alloc.allocation_type,  # type: ignore[arg-type]
            version_number=alloc.version_number,
            supersedes_allocation_id=alloc.supersedes_allocation_id,
            status=alloc.status,  # type: ignore[arg-type]
            policy_snapshot=alloc.policy_snapshot or {},
            provisional_label=alloc.provisional_label,
            total_students=alloc.total_students,
            allocated_students=alloc.allocated_students,
            unallocated_students=alloc.unallocated_students,
            total_available_seats=alloc.total_available_seats,
            total_rooms_used=alloc.total_rooms_used,
            conflict_count=alloc.conflict_count,
            open_conflict_count=int(open_conflicts),
            is_provisional=alloc.is_provisional,
            created_by=alloc.created_by,
            approved_by=alloc.approved_by,
            approved_at=alloc.approved_at,
            published_by=alloc.published_by,
            published_at=alloc.published_at,
            notes=alloc.notes,
            created_at=alloc.created_at,
            updated_at=alloc.updated_at,
        )

    def list_allocations(
        self,
        db: Session,
        *,
        examination_id: uuid.UUID | None = None,
        examination_session_id: uuid.UUID | None = None,
        allocation_type: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[SeatingAllocationSummaryResponse]:
        rows, total = list_allocations(
            db,
            examination_id=examination_id,
            examination_session_id=examination_session_id,
            allocation_type=allocation_type,
            status=status,
            page=page,
            page_size=page_size,
        )
        items = [self._to_summary(db, row) for row in rows]
        total_pages = max(1, (total + page_size - 1) // page_size)
        return PaginatedResponse[SeatingAllocationSummaryResponse](
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_allocation(self, db: Session, allocation_id: uuid.UUID) -> SeatingAllocationDetailResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        summary = self._to_summary(db, alloc)
        snapshot = alloc.policy_snapshot or {}
        opts = ProvisionalPolicyOptions(**(snapshot.get("provisional_options") or {}))

        _, unresolved_deps, _, _ = resolve_policy_context(
            db,
            alloc.allocation_type,  # type: ignore[arg-type]
            opts,
            total_candidates=alloc.total_students,
            total_rooms=alloc.total_rooms_used,
        )

        conflicts = list_allocation_conflicts(db, allocation_id)
        reserved_count = len(opts.reserved_seat_ids)
        empty_seats = max(0, alloc.total_available_seats - alloc.allocated_students - reserved_count)
        compliance_status = (
            "PROVISIONAL_REQUIRES_UNIVERSITY_REVIEW"
            if alloc.is_provisional
            else "CONFIRMED_RULES_COMPLIANT"
        )
        raw_electives = snapshot.get("elective_group_summaries") or []
        electives = [ElectiveGroupPlacementSummary(**item) for item in raw_electives]

        return SeatingAllocationDetailResponse(
            **summary.model_dump(),
            occupied_seats=alloc.allocated_students,
            empty_seats=empty_seats,
            rule_compliance_status=compliance_status,
            unresolved_dependencies=unresolved_deps,
            elective_groups=electives,
            conflicts=[AllocationConflictResponse.model_validate(c, from_attributes=True) for c in conflicts],
        )

    def get_allocation_rooms(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        *,
        include_empty_rooms: bool = True,
        allowed_room_ids: set[uuid.UUID] | None = None,
    ) -> list[RoomAllocationViewResponse]:
        alloc = get_allocation_or_404(db, allocation_id)
        snapshot = alloc.policy_snapshot or {}
        raw_room_ids = snapshot.get("room_ids")
        raw_block_ids = snapshot.get("block_ids")
        room_ids = [uuid.UUID(r) for r in raw_room_ids] if raw_room_ids is not None else None
        block_ids = [uuid.UUID(b) for b in raw_block_ids] if raw_block_ids is not None else None
        reserved_ids = {
            uuid.UUID(s) for s in (snapshot.get("provisional_options", {}).get("reserved_seat_ids") or [])
        }

        rooms_data, _ = load_candidate_rooms(db, room_ids=room_ids, block_ids=block_ids)
        if allowed_room_ids is not None:
            rooms_data = [r for r in rooms_data if r.room.id in allowed_room_ids]
        assignments = list_allocation_assignments(db, allocation_id)
        if allowed_room_ids is not None:
            assignments = [a for a in assignments if a.room_id in allowed_room_ids]
        conflicts = list_allocation_conflicts(db, allocation_id)
        conflict_seat_ids: set[str] = set()
        for c in conflicts:
            conflict_seat_ids.update(c.affected_seat_ids or [])

        return build_room_views_from_assignments(
            rooms_data,
            assignments,
            reserved_seat_ids=reserved_ids,
            conflict_seat_ids=conflict_seat_ids,
            include_empty_rooms=include_empty_rooms,
        )

    def get_unallocated_students(
        self,
        db: Session,
        allocation_id: uuid.UUID,
    ) -> list[UnallocatedStudentResponse]:
        alloc = get_allocation_or_404(db, allocation_id)
        _, candidates, _, _ = validate_session_and_candidates(
            db,
            examination_session_id=alloc.examination_session_id,
            allocation_type=alloc.allocation_type,
        )
        assignments = list_allocation_assignments(db, allocation_id)
        assigned_student_ids = {a.student_id for a in assignments}
        return [
            UnallocatedStudentResponse(
                student_id=c.student_id,
                usn=c.usn,
                full_name=c.full_name,
                branch_code=c.branch_code,
                semester=c.semester,
                admission_year=c.admission_year,
                examination_subject_id=c.examination_subject_id,
                subject_code=c.subject_code,
                subject_name=c.subject_name,
                subject_category=c.subject_category,
                elective_group_id=c.elective_group_id,
                elective_group_code=c.elective_group_code,
                reason="Not currently assigned to a physical seat in this allocation version.",
            )
            for c in sorted(candidates, key=lambda x: (x.branch_code, x.usn))
            if c.student_id not in assigned_student_ids
        ]

    def list_conflicts(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        *,
        severity: str | None = None,
        rule_id: str | None = None,
        resolution_status: str | None = None,
    ) -> list[AllocationConflictResponse]:
        get_allocation_or_404(db, allocation_id)
        rows = list_allocation_conflicts(
            db,
            allocation_id,
            severity=severity,
            rule_id=rule_id,
            resolution_status=resolution_status,
        )
        return [AllocationConflictResponse.model_validate(r, from_attributes=True) for r in rows]

    def update_conflict(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        conflict_id: uuid.UUID,
        payload: ConflictResolutionUpdateRequest,
        *,
        actor: User | None = None,
    ) -> AllocationConflictResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        if alloc.status in ("PUBLISHED", "ARCHIVED"):
            raise ConflictError(f"Conflicts cannot be modified on {alloc.status} allocations.")
        conflict, old_status = update_conflict_resolution(
            db,
            allocation_id=allocation_id,
            conflict_id=conflict_id,
            resolution_status=payload.resolution_status,
            resolution_notes=payload.resolution_notes,
        )
        recompute_allocation_counts(db, alloc)
        actor_name = actor.username if actor else payload.performed_by
        record_audit_event(
            db,
            allocation_id=alloc.id,
            action="CONFLICT_STATUS_UPDATED",
            entity_type="allocation_conflict",
            entity_id=str(conflict.id),
            old_value={"resolution_status": old_status},
            new_value={"resolution_status": conflict.resolution_status, "resolution_notes": conflict.resolution_notes},
            reason=payload.resolution_notes or f"Conflict {conflict.conflict_code} marked {conflict.resolution_status}.",
            performed_by=actor_name,
            actor_user_id=actor.id if actor else None,
            actor_role=actor.role if actor else None,
        )
        db.commit()
        return AllocationConflictResponse.model_validate(conflict, from_attributes=True)

    # ------------------------------------------------------------------ #
    # Manual Adjustments & Audit Trail
    # ------------------------------------------------------------------ #

    def add_manual_assignment(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        payload: ManualAssignmentCreateRequest,
        *,
        actor: User | None = None,
    ) -> SeatingAllocationDetailResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        if alloc.status in ("PUBLISHED", "ARCHIVED"):
            raise ConflictError(f"{alloc.status} allocations cannot be manually modified. Regenerate a new version instead.")

        student, seat, bench, room, elig = validate_manual_assignment(
            db,
            allocation=alloc,
            student_id=payload.student_id,
            examination_subject_id=payload.examination_subject_id,
            seat_position_id=payload.seat_position_id,
        )
        max_order = db.execute(
            select(func.coalesce(func.max(SeatingAssignment.assignment_order), 0)).where(
                SeatingAssignment.allocation_id == alloc.id
            )
        ).scalar_one()

        assignment = SeatingAssignment(
            allocation_id=alloc.id,
            student_id=student.id,
            examination_subject_id=elig.examination_subject_id,
            elective_group_id=elig.elective_group_id,
            room_id=room.id,
            bench_id=bench.id,
            seat_position_id=seat.id,
            assignment_order=int(max_order) + 1,
            assignment_status="assigned",
            seat_role_hint="manual_override",
            is_manual_override=True,
            override_reason=payload.reason.strip(),
        )
        try:
            db.add(assignment)
            db.flush()
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError("Duplicate seat or student constraint violated.") from exc

        recompute_allocation_counts(db, alloc)
        actor_name = actor.username if actor else payload.performed_by
        record_audit_event(
            db,
            allocation_id=alloc.id,
            action="MANUAL_ASSIGNMENT_ADDED",
            entity_type="seating_assignment",
            entity_id=str(assignment.id),
            old_value=None,
            new_value={
                "student_usn": student.usn,
                "room_number": room.room_number,
                "bench_number": bench.bench_number,
                "seat_number": seat.seat_number,
            },
            reason=payload.reason.strip(),
            performed_by=actor_name,
            actor_user_id=actor.id if actor else None,
            actor_role=actor.role if actor else None,
        )
        db.commit()
        return self.get_allocation(db, alloc.id)

    def move_assignment(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        assignment_id: uuid.UUID,
        payload: ManualAssignmentMoveRequest,
        *,
        actor: User | None = None,
    ) -> SeatingAllocationDetailResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        if alloc.status in ("PUBLISHED", "ARCHIVED"):
            raise ConflictError(f"{alloc.status} allocations cannot be manually modified. Regenerate a new version instead.")

        assignment = (
            db.execute(
                select(SeatingAssignment).where(
                    SeatingAssignment.id == assignment_id,
                    SeatingAssignment.allocation_id == allocation_id,
                )
            )
            .unique()
            .scalar_one_or_none()
        )
        if assignment is None:
            raise ResourceNotFoundError(
                f"Assignment '{assignment_id}' was not found on allocation '{allocation_id}'.",
                details={"assignment_id": str(assignment_id)},
            )

        old_room_num = assignment.room.room_number if assignment.room else str(assignment.room_id)
        old_seat_num = assignment.seat_position.seat_number if assignment.seat_position else str(assignment.seat_position_id)
        old_snapshot = {
            "room_id": str(assignment.room_id),
            "room_number": old_room_num,
            "seat_position_id": str(assignment.seat_position_id),
            "seat_number": old_seat_num,
        }

        student, target_seat, target_bench, target_room, _ = validate_manual_assignment(
            db,
            allocation=alloc,
            student_id=assignment.student_id,
            examination_subject_id=assignment.examination_subject_id,
            seat_position_id=payload.target_seat_position_id,
            ignore_assignment_id=assignment.id,
        )

        assignment.room_id = target_room.id
        assignment.bench_id = target_bench.id
        assignment.seat_position_id = target_seat.id
        assignment.assignment_status = "reassigned"
        assignment.is_manual_override = True
        assignment.override_reason = payload.reason.strip()
        try:
            db.flush()
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError("Target seat is already occupied.") from exc

        recompute_allocation_counts(db, alloc)
        actor_name = actor.username if actor else payload.performed_by
        record_audit_event(
            db,
            allocation_id=alloc.id,
            action="MANUAL_SEAT_MOVE",
            entity_type="seating_assignment",
            entity_id=str(assignment.id),
            old_value=old_snapshot,
            new_value={
                "student_usn": student.usn,
                "room_id": str(target_room.id),
                "room_number": target_room.room_number,
                "seat_position_id": str(target_seat.id),
                "seat_number": target_seat.seat_number,
            },
            reason=payload.reason.strip(),
            performed_by=actor_name,
            actor_user_id=actor.id if actor else None,
            actor_role=actor.role if actor else None,
        )
        db.commit()
        return self.get_allocation(db, alloc.id)

    def remove_assignment(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        assignment_id: uuid.UUID,
        payload: ManualAssignmentRemoveRequest,
        *,
        actor: User | None = None,
    ) -> SeatingAllocationDetailResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        if alloc.status in ("PUBLISHED", "ARCHIVED"):
            raise ConflictError(f"{alloc.status} allocations cannot be manually modified. Regenerate a new version instead.")

        assignment = (
            db.execute(
                select(SeatingAssignment).where(
                    SeatingAssignment.id == assignment_id,
                    SeatingAssignment.allocation_id == allocation_id,
                )
            )
            .unique()
            .scalar_one_or_none()
        )
        if assignment is None:
            raise ResourceNotFoundError(
                f"Assignment '{assignment_id}' was not found on allocation '{allocation_id}'.",
                details={"assignment_id": str(assignment_id)},
            )

        old_snapshot = {
            "student_id": str(assignment.student_id),
            "student_usn": assignment.student.usn if assignment.student else None,
            "room_number": assignment.room.room_number if assignment.room else None,
            "seat_number": assignment.seat_position.seat_number if assignment.seat_position else None,
        }
        db.delete(assignment)
        db.flush()
        recompute_allocation_counts(db, alloc)
        actor_name = actor.username if actor else payload.performed_by

        record_audit_event(
            db,
            allocation_id=alloc.id,
            action="MANUAL_ASSIGNMENT_REMOVED",
            entity_type="seating_assignment",
            entity_id=str(assignment_id),
            old_value=old_snapshot,
            new_value=None,
            reason=payload.reason.strip(),
            performed_by=actor_name,
            actor_user_id=actor.id if actor else None,
            actor_role=actor.role if actor else None,
        )
        db.commit()
        return self.get_allocation(db, alloc.id)

    def swap_assignments(
        self,
        db: Session,
        allocation_id: uuid.UUID,
        payload: ManualAssignmentSwapRequest,
        *,
        actor: User | None = None,
    ) -> SeatingAllocationDetailResponse:
        alloc = get_allocation_or_404(db, allocation_id)
        if alloc.status in ("PUBLISHED", "ARCHIVED"):
            raise ConflictError(f"{alloc.status} allocations cannot be manually modified. Regenerate a new version instead.")

        if payload.assignment_a_id == payload.assignment_b_id:
            raise BadRequestError("Cannot swap an assignment with itself.")

        assign_a = (
            db.execute(
                select(SeatingAssignment).where(
                    SeatingAssignment.id == payload.assignment_a_id,
                    SeatingAssignment.allocation_id == allocation_id,
                )
            )
            .unique()
            .scalar_one_or_none()
        )
        assign_b = (
            db.execute(
                select(SeatingAssignment).where(
                    SeatingAssignment.id == payload.assignment_b_id,
                    SeatingAssignment.allocation_id == allocation_id,
                )
            )
            .unique()
            .scalar_one_or_none()
        )
        if assign_a is None or assign_b is None:
            raise ResourceNotFoundError("One or both assignments for swap were not found in this allocation.")

        old_snapshot = {
            "a": {
                "assignment_id": str(assign_a.id),
                "usn": assign_a.student.usn if assign_a.student else str(assign_a.student_id),
                "seat_number": assign_a.seat_position.seat_number if assign_a.seat_position else str(assign_a.seat_position_id),
                "room_number": assign_a.room.room_number if assign_a.room else str(assign_a.room_id),
            },
            "b": {
                "assignment_id": str(assign_b.id),
                "usn": assign_b.student.usn if assign_b.student else str(assign_b.student_id),
                "seat_number": assign_b.seat_position.seat_number if assign_b.seat_position else str(assign_b.seat_position_id),
                "room_number": assign_b.room.room_number if assign_b.room else str(assign_b.room_id),
            },
        }

        new_a, new_b = swap_assignments_atomic(
            db,
            allocation=alloc,
            assignment_a=assign_a,
            assignment_b=assign_b,
            reason=payload.reason.strip(),
        )
        recompute_allocation_counts(db, alloc)
        actor_name = actor.username if actor else payload.performed_by

        record_audit_event(
            db,
            allocation_id=alloc.id,
            action="MANUAL_SEAT_SWAP",
            entity_type="seating_assignment_pair",
            entity_id=str(new_a.id),
            old_value=old_snapshot,
            new_value={
                "a": {"assignment_id": str(new_a.id), "seat_position_id": str(new_a.seat_position_id), "room_id": str(new_a.room_id)},
                "b": {"assignment_id": str(new_b.id), "seat_position_id": str(new_b.seat_position_id), "room_id": str(new_b.room_id)},
            },
            reason=payload.reason.strip(),
            performed_by=actor_name,
            actor_user_id=actor.id if actor else None,
            actor_role=actor.role if actor else None,
        )
        db.commit()
        return self.get_allocation(db, alloc.id)

    def get_audit_logs(self, db: Session, allocation_id: uuid.UUID) -> list[AllocationAuditLogResponse]:
        get_allocation_or_404(db, allocation_id)
        rows = list_audit_logs(db, allocation_id)
        return [AllocationAuditLogResponse.model_validate(r) for r in rows]

    def get_stats(self, db: Session) -> AllocationStatsResponse:
        total_alloc = db.execute(select(func.count(SeatingAllocation.id))).scalar_one()
        active_alloc = db.execute(
            select(func.count(SeatingAllocation.id)).where(SeatingAllocation.status != "ARCHIVED")
        ).scalar_one()
        prov_alloc = db.execute(
            select(func.count(SeatingAllocation.id)).where(
                SeatingAllocation.status != "ARCHIVED",
                SeatingAllocation.is_provisional.is_(True),
            )
        ).scalar_one()
        approved_alloc = db.execute(
            select(func.count(SeatingAllocation.id)).where(
                SeatingAllocation.status.in_(("APPROVED", "PUBLISHED"))
            )
        ).scalar_one()
        total_assigned = db.execute(
            select(func.coalesce(func.sum(SeatingAllocation.allocated_students), 0)).where(
                SeatingAllocation.status != "ARCHIVED"
            )
        ).scalar_one()
        open_conflicts = db.execute(
            select(func.count(AllocationConflict.id))
            .join(SeatingAllocation)
            .where(
                SeatingAllocation.status != "ARCHIVED",
                AllocationConflict.resolution_status == "open",
            )
        ).scalar_one()

        return AllocationStatsResponse(
            total_allocations=int(total_alloc),
            active_allocations=int(active_alloc),
            provisional_allocations=int(prov_alloc),
            approved_allocations=int(approved_alloc),
            total_assigned_students=int(total_assigned),
            open_conflicts=int(open_conflicts),
        )
