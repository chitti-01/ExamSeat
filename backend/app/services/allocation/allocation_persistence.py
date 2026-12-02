"""Transaction-safe persistence layer for SeatingAllocations, Assignments, Conflicts, and Audits."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, ResourceNotFoundError
from app.models.allocation_audit_log import AllocationAuditLog
from app.models.allocation_conflict import AllocationConflict
from app.models.examination_session import ExaminationSession
from app.models.seating_allocation import SeatingAllocation
from app.models.seating_assignment import SeatingAssignment
from app.models.student import Student
from app.services.allocation.types import DetectedConflict, PlannedAssignment


def get_next_version_number(
    db: Session,
    *,
    examination_session_id: uuid.UUID,
    allocation_type: str,
) -> tuple[int, uuid.UUID | None]:
    """Return `(next_version_number, latest_allocation_id)` for versioned regeneration."""
    latest = db.execute(
        select(SeatingAllocation)
        .where(
            SeatingAllocation.examination_session_id == examination_session_id,
            SeatingAllocation.allocation_type == allocation_type,
        )
        .order_by(SeatingAllocation.version_number.desc())
        .limit(1)
    ).scalar_one_or_none()
    if latest is None:
        return 1, None
    return latest.version_number + 1, latest.id


def save_allocation_run(
    db: Session,
    *,
    examination_session_id: uuid.UUID,
    allocation_name: str,
    allocation_type: str,
    version_number: int,
    supersedes_allocation_id: uuid.UUID | None,
    status: str,
    policy_snapshot: dict,
    provisional_label: str | None,
    total_students: int,
    allocated_students: int,
    unallocated_students: int,
    total_available_seats: int,
    total_rooms_used: int,
    conflict_count: int,
    is_provisional: bool,
    created_by: str,
    notes: str | None,
    planned_assignments: list[PlannedAssignment],
    conflicts: list[DetectedConflict],
) -> SeatingAllocation:
    """Persist SeatingAllocation, SeatingAssignments, and AllocationConflicts atomically."""
    try:
        allocation = SeatingAllocation(
            examination_session_id=examination_session_id,
            allocation_name=allocation_name,
            allocation_type=allocation_type,
            version_number=version_number,
            supersedes_allocation_id=supersedes_allocation_id,
            status=status,
            policy_snapshot=policy_snapshot,
            provisional_label=provisional_label,
            total_students=total_students,
            allocated_students=allocated_students,
            unallocated_students=unallocated_students,
            total_available_seats=total_available_seats,
            total_rooms_used=total_rooms_used,
            conflict_count=conflict_count,
            is_provisional=is_provisional,
            created_by=created_by,
            notes=notes,
        )
        db.add(allocation)
        db.flush()

        for pa in planned_assignments:
            db.add(
                SeatingAssignment(
                    allocation_id=allocation.id,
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

        for conflict in conflicts:
            db.add(
                AllocationConflict(
                    allocation_id=allocation.id,
                    conflict_code=conflict.conflict_code,
                    severity=conflict.severity,
                    rule_id=conflict.rule_id,
                    message=conflict.message,
                    recommended_resolution=conflict.recommended_resolution,
                    affected_student_ids=list(conflict.affected_student_ids),
                    affected_room_ids=list(conflict.affected_room_ids),
                    affected_seat_ids=list(conflict.affected_seat_ids),
                    resolution_status=conflict.resolution_status,
                )
            )

        db.flush()
        return allocation
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            "Database integrity constraint prevented duplicate seat or duplicate student assignment.",
            details={"reason": "integrity_constraint_violation"},
        ) from exc


def get_allocation_or_404(db: Session, allocation_id: uuid.UUID) -> SeatingAllocation:
    """Fetch SeatingAllocation with session + examination eager loaded or raise 404."""
    alloc = db.execute(
        select(SeatingAllocation)
        .options(selectinload(SeatingAllocation.session).selectinload(ExaminationSession.examination))
        .where(SeatingAllocation.id == allocation_id)
    ).scalar_one_or_none()
    if alloc is None:
        raise ResourceNotFoundError(
            f"Seating allocation '{allocation_id}' was not found.",
            details={"allocation_id": str(allocation_id)},
        )
    return alloc


def list_allocations(
    db: Session,
    *,
    examination_id: uuid.UUID | None = None,
    examination_session_id: uuid.UUID | None = None,
    allocation_type: str | None = None,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[SeatingAllocation], int]:
    """Return paginated SeatingAllocations ordered newest first."""
    stmt = select(SeatingAllocation).options(
        selectinload(SeatingAllocation.session).selectinload(ExaminationSession.examination)
    )
    count_stmt = select(func.count(SeatingAllocation.id))

    if examination_session_id is not None:
        stmt = stmt.where(SeatingAllocation.examination_session_id == examination_session_id)
        count_stmt = count_stmt.where(SeatingAllocation.examination_session_id == examination_session_id)
    if examination_id is not None:
        stmt = stmt.join(ExaminationSession).where(ExaminationSession.examination_id == examination_id)
        count_stmt = count_stmt.join(ExaminationSession).where(ExaminationSession.examination_id == examination_id)
    if allocation_type is not None:
        stmt = stmt.where(SeatingAllocation.allocation_type == allocation_type)
        count_stmt = count_stmt.where(SeatingAllocation.allocation_type == allocation_type)
    if status is not None:
        stmt = stmt.where(SeatingAllocation.status == status)
        count_stmt = count_stmt.where(SeatingAllocation.status == status)

    total = db.execute(count_stmt).scalar_one()
    items = list(
        db.execute(
            stmt.order_by(SeatingAllocation.created_at.desc(), SeatingAllocation.version_number.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
    )
    return items, total


def list_allocation_assignments(db: Session, allocation_id: uuid.UUID) -> list[SeatingAssignment]:
    """Load all assignments for an allocation with student/subject/room/bench/seat relations."""
    return list(
        db.execute(
            select(SeatingAssignment)
            .options(
                selectinload(SeatingAssignment.student).selectinload(Student.branch),
                selectinload(SeatingAssignment.examination_subject),
                selectinload(SeatingAssignment.elective_group),
                selectinload(SeatingAssignment.room),
                selectinload(SeatingAssignment.bench),
                selectinload(SeatingAssignment.seat_position),
            )
            .where(SeatingAssignment.allocation_id == allocation_id)
            .order_by(SeatingAssignment.assignment_order.asc())
        )
        .unique()
        .scalars()
        .all()
    )


def list_allocation_conflicts(
    db: Session,
    allocation_id: uuid.UUID,
    *,
    severity: str | None = None,
    rule_id: str | None = None,
    resolution_status: str | None = None,
) -> list[AllocationConflict]:
    """Return filtered AllocationConflict rows for an allocation."""
    stmt = select(AllocationConflict).where(AllocationConflict.allocation_id == allocation_id)
    if severity:
        stmt = stmt.where(AllocationConflict.severity == severity)
    if rule_id:
        stmt = stmt.where(AllocationConflict.rule_id == rule_id)
    if resolution_status:
        stmt = stmt.where(AllocationConflict.resolution_status == resolution_status)
    return list(db.execute(stmt.order_by(AllocationConflict.created_at.asc())).scalars().all())


def update_conflict_resolution(
    db: Session,
    *,
    allocation_id: uuid.UUID,
    conflict_id: uuid.UUID,
    resolution_status: str,
    resolution_notes: str | None,
) -> tuple[AllocationConflict, str]:
    """Update resolution status on an AllocationConflict row."""
    conflict = db.execute(
        select(AllocationConflict).where(
            AllocationConflict.id == conflict_id,
            AllocationConflict.allocation_id == allocation_id,
        )
    ).scalar_one_or_none()
    if conflict is None:
        raise ResourceNotFoundError(
            f"Conflict '{conflict_id}' was not found on allocation '{allocation_id}'.",
            details={"conflict_id": str(conflict_id)},
        )
    old_status = conflict.resolution_status
    conflict.resolution_status = resolution_status
    conflict.resolution_notes = resolution_notes
    conflict.resolved_at = datetime.now(timezone.utc) if resolution_status in ("resolved", "dismissed") else None
    db.flush()
    return conflict, old_status


def swap_assignments_atomic(
    db: Session,
    *,
    allocation: SeatingAllocation,
    assignment_a: SeatingAssignment,
    assignment_b: SeatingAssignment,
    reason: str,
) -> tuple[SeatingAssignment, SeatingAssignment]:
    """Atomically swap physical seat placements of two assignments without violating unique seat index."""
    data_a = {
        "id": assignment_a.id,
        "allocation_id": assignment_a.allocation_id,
        "student_id": assignment_a.student_id,
        "examination_subject_id": assignment_a.examination_subject_id,
        "elective_group_id": assignment_a.elective_group_id,
        "room_id": assignment_b.room_id,
        "bench_id": assignment_b.bench_id,
        "seat_position_id": assignment_b.seat_position_id,
        "assignment_order": assignment_a.assignment_order,
        "seat_role_hint": assignment_a.seat_role_hint,
    }
    data_b = {
        "id": assignment_b.id,
        "allocation_id": assignment_b.allocation_id,
        "student_id": assignment_b.student_id,
        "examination_subject_id": assignment_b.examination_subject_id,
        "elective_group_id": assignment_b.elective_group_id,
        "room_id": assignment_a.room_id,
        "bench_id": assignment_a.bench_id,
        "seat_position_id": assignment_a.seat_position_id,
        "assignment_order": assignment_b.assignment_order,
        "seat_role_hint": assignment_b.seat_role_hint,
    }

    try:
        db.delete(assignment_a)
        db.delete(assignment_b)
        db.flush()

        new_a = SeatingAssignment(
            **data_a,
            assignment_status="swapped",
            is_manual_override=True,
            override_reason=reason,
        )
        new_b = SeatingAssignment(
            **data_b,
            assignment_status="swapped",
            is_manual_override=True,
            override_reason=reason,
        )
        db.add(new_a)
        db.add(new_b)
        db.flush()
        return new_a, new_b
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            "Unable to swap assignments due to seat or student uniqueness constraint.",
            details={"allocation_id": str(allocation.id)},
        ) from exc


def recompute_allocation_counts(db: Session, allocation: SeatingAllocation) -> None:
    """Recompute live allocated_students, unallocated_students, total_rooms_used, and conflict_count."""
    assigned_count = db.execute(
        select(func.count(SeatingAssignment.id)).where(SeatingAssignment.allocation_id == allocation.id)
    ).scalar_one()
    rooms_used = db.execute(
        select(func.count(func.distinct(SeatingAssignment.room_id))).where(
            SeatingAssignment.allocation_id == allocation.id
        )
    ).scalar_one()
    open_or_all_conflicts = db.execute(
        select(func.count(AllocationConflict.id)).where(
            AllocationConflict.allocation_id == allocation.id,
            AllocationConflict.resolution_status == "open",
        )
    ).scalar_one()

    allocation.allocated_students = int(assigned_count)
    allocation.unallocated_students = max(0, allocation.total_students - int(assigned_count))
    allocation.total_rooms_used = int(rooms_used)
    allocation.conflict_count = int(open_or_all_conflicts)
    db.flush()


def list_audit_logs(db: Session, allocation_id: uuid.UUID) -> list[AllocationAuditLog]:
    """Return chronological audit trail entries for an allocation."""
    return list(
        db.execute(
            select(AllocationAuditLog)
            .where(AllocationAuditLog.allocation_id == allocation_id)
            .order_by(AllocationAuditLog.created_at.desc(), AllocationAuditLog.id.desc())
        ).scalars().all()
    )
