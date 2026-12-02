"""Deterministic elective-group seating allocation workflow."""

from collections import defaultdict
import uuid

from app.schemas.allocation import (
    ElectiveGroupPlacementSummary,
    ProvisionalPolicyOptions,
)
from app.services.allocation.types import (
    CandidateStudent,
    DetectedConflict,
    PlannedAssignment,
    RoomSeatSlot,
    UnallocatedCandidate,
)


def allocate_elective_candidates(
    candidates: list[CandidateStudent],
    available_slots: list[RoomSeatSlot],
    policy_options: ProvisionalPolicyOptions,
    *,
    starting_order: int = 1,
) -> tuple[
    list[PlannedAssignment],
    list[UnallocatedCandidate],
    list[DetectedConflict],
    list[ElectiveGroupPlacementSummary],
    set[uuid.UUID],
]:
    """
    Deterministically allocate elective candidates while preserving elective-group identity.

    - Respects `same_room_preferred` and `overflow_policy` (`report_conflict` default).
    - Never silently splits overflowing cohorts unless explicitly configured as `split_across_rooms`.
    - Never silently combines different elective groups in one room unless `allow_multiple_electives_per_room=True`.
    """
    assignments: list[PlannedAssignment] = []
    unallocated: list[UnallocatedCandidate] = []
    conflicts: list[DetectedConflict] = []
    group_summaries: list[ElectiveGroupPlacementSummary] = []
    used_seat_ids: set[uuid.UUID] = set()

    ungrouped: list[CandidateStudent] = []
    grouped: dict[uuid.UUID, list[CandidateStudent]] = defaultdict(list)

    for candidate in sorted(
        candidates,
        key=lambda c: (c.branch_code, c.usn, str(c.student_id)),
    ):
        if candidate.elective_group_id is None:
            ungrouped.append(candidate)
        else:
            grouped[candidate.elective_group_id].append(candidate)

    if ungrouped:
        for c in ungrouped:
            unallocated.append(
                UnallocatedCandidate(
                    candidate=c,
                    reason="Elective student has no assigned ElectiveGroup (required for group-aware allocation).",
                )
            )
        conflicts.append(
            DetectedConflict(
                conflict_code="UNGROUPED_ELECTIVE_STUDENT",
                severity="HIGH",
                rule_id="V-05",
                message=(
                    f"{len(ungrouped)} elective student(s) are not linked to an ElectiveGroup and were not silently mixed."
                ),
                recommended_resolution="Assign each elective registration to an ElectiveGroup in Examinations Management.",
                affected_student_ids=tuple(sorted(str(c.student_id) for c in ungrouped)),
            )
        )

    if not grouped:
        return assignments, unallocated, conflicts, group_summaries, used_seat_ids

    # Partition available slots by room in deterministic room order
    room_slots: dict[uuid.UUID, list[RoomSeatSlot]] = defaultdict(list)
    room_order: list[uuid.UUID] = []
    room_label_map: dict[uuid.UUID, str] = {}

    for slot in available_slots:
        if slot.room_id not in room_slots:
            room_order.append(slot.room_id)
            room_label_map[slot.room_id] = f"{slot.block_code}-{slot.room_number}"
        room_slots[slot.room_id].append(slot)

    room_host_groups: dict[uuid.UUID, list[str]] = defaultdict(list)
    order_counter = starting_order

    ordered_groups = sorted(
        grouped.items(),
        key=lambda kv: (-len(kv[1]), kv[1][0].elective_group_code or "", str(kv[0])),
    )

    for group_id, group_candidates in ordered_groups:
        rep = group_candidates[0]
        group_code = rep.elective_group_code or str(group_id)
        group_name = rep.elective_group_name or group_code
        grouping_policy = rep.grouping_policy or "same_room_preferred"
        effective_overflow = policy_options.elective_overflow_policy or rep.overflow_policy or "report_conflict"

        student_count = len(group_candidates)

        def _eligible_rooms() -> list[uuid.UUID]:
            eligible: list[uuid.UUID] = []
            for rid in room_order:
                free_count = len(room_slots[rid])
                if free_count <= 0:
                    continue
                if not policy_options.allow_multiple_electives_per_room and room_host_groups[rid]:
                    continue
                eligible.append(rid)
            return eligible

        eligible_rids = _eligible_rooms()
        total_eligible_capacity = sum(len(room_slots[rid]) for rid in eligible_rids)

        # Single-room candidates that can hold the whole elective cohort cleanly
        single_fit_rids = [rid for rid in eligible_rids if len(room_slots[rid]) >= student_count]

        assigned_rids: list[uuid.UUID] = []
        assigned_count = 0
        overflow_count = 0
        suggested_rids: list[uuid.UUID] = []
        explanation: str | None = None

        if single_fit_rids:
            # Best-fit: smallest free capacity that fits the whole group, tie-break by room order
            chosen_rid = min(
                single_fit_rids,
                key=lambda rid: (len(room_slots[rid]), room_order.index(rid)),
            )
            suggested_rids = [chosen_rid]
            allocated_slots = room_slots[chosen_rid][:student_count]
            room_slots[chosen_rid] = room_slots[chosen_rid][student_count:]
            room_host_groups[chosen_rid].append(group_code)
            assigned_rids.append(chosen_rid)

            for cand, slot in zip(group_candidates, allocated_slots):
                used_seat_ids.add(slot.seat_position_id)
                assignments.append(
                    PlannedAssignment(
                        candidate=cand,
                        seat_slot=slot,
                        assignment_order=order_counter,
                        assignment_status="assigned",
                        seat_role_hint=f"elective:{group_code}",
                    )
                )
                order_counter += 1
            assigned_count = student_count

            if len(room_host_groups[chosen_rid]) > 1:
                conflicts.append(
                    DetectedConflict(
                        conflict_code="PROVISIONAL_MULTI_ELECTIVE_ROOM",
                        severity="MEDIUM",
                        rule_id="V-06",
                        message=(
                            f"Room {room_label_map[chosen_rid]} hosts multiple elective groups "
                            f"({', '.join(room_host_groups[chosen_rid])}) under provisional V-06 setting."
                        ),
                        recommended_resolution="Confirm V-06 or disable multi-elective room sharing.",
                        affected_room_ids=(str(chosen_rid),),
                    )
                )
        else:
            # Suggest multi-room plan for transparency even if not auto-splitting
            running = 0
            for rid in sorted(eligible_rids, key=lambda r: (-len(room_slots[r]), room_order.index(r))):
                suggested_rids.append(rid)
                running += len(room_slots[rid])
                if running >= student_count:
                    break

            max_single_room_cap = max((len(room_slots[rid]) for rid in eligible_rids), default=0)

            if effective_overflow == "report_conflict":
                overflow_count = max(0, student_count - max_single_room_cap)
                explanation = (
                    f"Elective group '{group_code}' requires {student_count} seats in one room under "
                    f"'{grouping_policy}' + 'report_conflict', but largest available single room has "
                    f"{max_single_room_cap} seat(s) (overflow: {overflow_count})."
                )
                for cand in group_candidates:
                    unallocated.append(
                        UnallocatedCandidate(
                            candidate=cand,
                            reason=explanation,
                        )
                    )
                conflicts.append(
                    DetectedConflict(
                        conflict_code="ELECTIVE_OVERFLOW_CONFLICT",
                        severity="HIGH",
                        rule_id="V-05",
                        message=explanation,
                        recommended_resolution=(
                            "Select a larger active room, reduce group size, or explicitly run provisional "
                            "simulation with elective_overflow_policy='split_across_rooms'."
                        ),
                        affected_student_ids=tuple(str(c.student_id) for c in group_candidates),
                        affected_room_ids=tuple(str(r) for r in suggested_rids),
                    )
                )
            else:
                # Explicit provisional split_across_rooms
                remaining_cands = list(group_candidates)
                used_rooms_for_group: list[uuid.UUID] = []
                for rid in sorted(eligible_rids, key=lambda r: (-len(room_slots[r]), room_order.index(r))):
                    if not remaining_cands:
                        break
                    free_slots = room_slots[rid]
                    if not free_slots:
                        continue
                    take = min(len(remaining_cands), len(free_slots))
                    chunk_cands = remaining_cands[:take]
                    remaining_cands = remaining_cands[take:]
                    chunk_slots = free_slots[:take]
                    room_slots[rid] = free_slots[take:]
                    room_host_groups[rid].append(group_code)
                    used_rooms_for_group.append(rid)

                    for cand, slot in zip(chunk_cands, chunk_slots):
                        used_seat_ids.add(slot.seat_position_id)
                        assignments.append(
                            PlannedAssignment(
                                candidate=cand,
                                seat_slot=slot,
                                assignment_order=order_counter,
                                assignment_status="assigned",
                                seat_role_hint=f"elective:{group_code}",
                            )
                        )
                        order_counter += 1
                    assigned_count += take

                assigned_rids = used_rooms_for_group
                overflow_count = len(remaining_cands)

                if overflow_count > 0:
                    explanation = (
                        f"Even after splitting across available rooms, {overflow_count} student(s) in "
                        f"elective group '{group_code}' could not be seated."
                    )
                    for cand in remaining_cands:
                        unallocated.append(UnallocatedCandidate(candidate=cand, reason=explanation))
                    conflicts.append(
                        DetectedConflict(
                            conflict_code="ELECTIVE_CAPACITY_EXHAUSTED",
                            severity="CRITICAL",
                            rule_id="V-05",
                            message=explanation,
                            recommended_resolution="Add more active rooms to cover the entire elective group.",
                            affected_student_ids=tuple(str(c.student_id) for c in remaining_cands),
                            affected_room_ids=tuple(str(r) for r in used_rooms_for_group),
                        )
                    )
                else:
                    explanation = (
                        f"Elective group '{group_code}' split across {len(used_rooms_for_group)} room(s) "
                        f"under provisional V-05 'split_across_rooms' setting."
                    )
                    conflicts.append(
                        DetectedConflict(
                            conflict_code="PROVISIONAL_ELECTIVE_SPLIT",
                            severity="MEDIUM",
                            rule_id="V-05",
                            message=explanation,
                            recommended_resolution="Obtain university confirmation for multi-room elective splitting (V-05).",
                            affected_student_ids=tuple(str(c.student_id) for c in group_candidates),
                            affected_room_ids=tuple(str(r) for r in used_rooms_for_group),
                        )
                    )

                for rid in used_rooms_for_group:
                    if len(room_host_groups[rid]) > 1:
                        conflicts.append(
                            DetectedConflict(
                                conflict_code="PROVISIONAL_MULTI_ELECTIVE_ROOM",
                                severity="MEDIUM",
                                rule_id="V-06",
                                message=(
                                    f"Room {room_label_map[rid]} hosts multiple elective groups "
                                    f"({', '.join(room_host_groups[rid])}) under provisional V-06 setting."
                                ),
                                recommended_resolution="Confirm V-06 or disable multi-elective room sharing.",
                                affected_room_ids=(str(rid),),
                            )
                        )

        group_summaries.append(
            ElectiveGroupPlacementSummary(
                elective_group_id=group_id,
                group_code=group_code,
                group_name=group_name,
                subject_id=rep.subject_id,
                subject_code=rep.subject_code,
                subject_name=rep.subject_name,
                grouping_policy=grouping_policy,
                overflow_policy=effective_overflow,
                student_count=student_count,
                assigned_count=assigned_count,
                overflow_count=overflow_count,
                required_capacity=student_count,
                available_room_capacity=total_eligible_capacity,
                assigned_room_ids=assigned_rids,
                assigned_room_labels=[room_label_map[r] for r in assigned_rids if r in room_label_map],
                suggested_room_ids=suggested_rids,
                suggested_room_labels=[room_label_map[r] for r in suggested_rids if r in room_label_map],
                conflict_explanation=explanation,
            )
        )

    return assignments, unallocated, conflicts, group_summaries, used_seat_ids
