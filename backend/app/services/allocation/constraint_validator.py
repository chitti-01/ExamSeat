"""Centralized constraint validation for automated and manual seating allocations."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BadRequestError, ConflictError, ResourceNotFoundError
from app.models.bench import Bench
from app.models.examination_session import ExaminationSession
from app.models.examination_subject import ExaminationSubject
from app.models.room import Room
from app.models.seat_position import SeatPosition
from app.models.seating_allocation import SeatingAllocation
from app.models.seating_assignment import SeatingAssignment
from app.models.student import Student
from app.models.student_eligibility import StudentEligibility
from app.services.allocation.types import CandidateStudent, DetectedConflict


def validate_session_and_candidates(
    db: Session,
    *,
    examination_session_id: uuid.UUID,
    allocation_type: str,
) -> tuple[ExaminationSession, list[CandidateStudent], list[DetectedConflict], list[DetectedConflict]]:
    """
    Validate session, subject mappings, student master records, eligibilities, and duplicates.

    Returns `(session_obj, valid_candidates, warnings, blocking_issues)`.
    """
    exam_session = db.execute(
        select(ExaminationSession)
        .options(selectinload(ExaminationSession.examination))
        .where(ExaminationSession.id == examination_session_id)
    ).scalar_one_or_none()

    if exam_session is None:
        raise ResourceNotFoundError(
            f"Examination session '{examination_session_id}' was not found.",
            details={"examination_session_id": str(examination_session_id)},
        )

    warnings: list[DetectedConflict] = []
    blocking: list[DetectedConflict] = []

    if not exam_session.is_active or exam_session.status == "cancelled":
        blocking.append(
            DetectedConflict(
                conflict_code="INACTIVE_OR_CANCELLED_SESSION",
                severity="CRITICAL",
                message=f"Examination session '{exam_session.session_name}' is inactive or cancelled.",
                recommended_resolution="Activate or choose an active examination session before allocating seats.",
            )
        )

    if exam_session.examination is None or not exam_session.examination.is_active or exam_session.examination.status == "archived":
        blocking.append(
            DetectedConflict(
                conflict_code="INACTIVE_OR_ARCHIVED_EXAMINATION",
                severity="CRITICAL",
                message="Parent examination cycle is archived or inactive.",
                recommended_resolution="Select an active examination cycle.",
            )
        )

    # Check active subject mappings in session
    mappings = list(
        db.execute(
            select(ExaminationSubject)
            .where(
                ExaminationSubject.session_id == examination_session_id,
                ExaminationSubject.is_active.is_(True),
            )
        ).scalars().all()
    )
    if not mappings:
        blocking.append(
            DetectedConflict(
                conflict_code="NO_SESSION_SUBJECT_MAPPINGS",
                severity="HIGH",
                message="No active subjects are mapped to this examination session.",
                recommended_resolution="Map at least one subject to the session in Examinations Management.",
            )
        )

    # Load all active eligibilities for this session
    eligibilities = list(
        db.execute(
            select(StudentEligibility)
            .options(
                selectinload(StudentEligibility.student).selectinload(Student.branch),
                selectinload(StudentEligibility.subject),
                selectinload(StudentEligibility.elective_group),
            )
            .where(
                StudentEligibility.session_id == examination_session_id,
                StudentEligibility.is_active.is_(True),
            )
            .order_by(StudentEligibility.registered_at.asc(), StudentEligibility.id.asc())
        ).scalars().all()
    )

    inactive_students: list[str] = []
    ineligible_students: list[str] = []
    inactive_subject_students: list[str] = []
    duplicate_students: list[str] = []
    elective_group_mismatch: list[str] = []

    mapping_ids = {m.id for m in mappings}
    seen_students: dict[uuid.UUID, StudentEligibility] = {}
    valid_candidates: list[CandidateStudent] = []

    for elig in eligibilities:
        student = elig.student
        subject = elig.subject
        if student is None:
            blocking.append(
                DetectedConflict(
                    conflict_code="MISSING_STUDENT_MASTER",
                    severity="CRITICAL",
                    message=f"Eligibility '{elig.id}' references a missing Student master record.",
                    recommended_resolution="Verify student master data integrity.",
                )
            )
            continue

        if not student.is_active:
            inactive_students.append(str(student.id))
            continue

        if elig.eligibility_status != "eligible" or elig.validation_status != "validated":
            ineligible_students.append(str(student.id))
            continue

        if elig.examination_subject_id not in mapping_ids or subject is None or not subject.is_active:
            inactive_subject_students.append(str(student.id))
            continue

        category = (subject.category or "regular").strip().lower()
        is_elective = category == "elective" or elig.elective_group_id is not None

        if allocation_type == "regular" and is_elective:
            continue
        if allocation_type == "elective" and not is_elective:
            continue

        # Validate elective group consistency when linked
        if elig.elective_group is not None and elig.elective_group.examination_subject_id != elig.examination_subject_id:
            elective_group_mismatch.append(str(student.id))
            continue

        if student.id in seen_students:
            duplicate_students.append(str(student.id))
            continue

        seen_students[student.id] = elig
        branch = student.branch
        valid_candidates.append(
            CandidateStudent(
                eligibility_id=elig.id,
                student_id=student.id,
                usn=student.usn,
                full_name=student.full_name,
                branch_id=student.branch_id,
                branch_code=branch.code if branch else "UNK",
                branch_name=branch.name if branch else "Unknown",
                semester=student.semester,
                admission_year=student.admission_year,
                examination_subject_id=elig.examination_subject_id,
                subject_id=subject.id,
                subject_code=subject.code,
                subject_name=subject.name,
                subject_category="elective" if is_elective else "regular",
                elective_group_id=elig.elective_group_id,
                elective_group_code=elig.elective_group.group_code if elig.elective_group else None,
                elective_group_name=elig.elective_group.group_name if elig.elective_group else None,
                grouping_policy=elig.elective_group.grouping_policy if elig.elective_group else None,
                overflow_policy=elig.elective_group.overflow_policy if elig.elective_group else None,
            )
        )

    if inactive_students:
        warnings.append(
            DetectedConflict(
                conflict_code="INACTIVE_ELIGIBLE_STUDENTS_EXCLUDED",
                severity="LOW",
                message=f"{len(set(inactive_students))} inactive student master record(s) were excluded from allocation.",
                recommended_resolution="Activate students in Students Master if they should appear in this exam.",
                affected_student_ids=tuple(sorted(set(inactive_students))),
            )
        )

    if ineligible_students:
        warnings.append(
            DetectedConflict(
                conflict_code="NON_ELIGIBLE_STATUS_EXCLUDED",
                severity="LOW",
                message=(
                    f"{len(set(ineligible_students))} student(s) with non-eligible/debarred/pending validation status "
                    "were excluded from allocation."
                ),
                recommended_resolution="Review eligibility_status and validation_status under Examinations.",
                affected_student_ids=tuple(sorted(set(ineligible_students))),
            )
        )

    if inactive_subject_students:
        warnings.append(
            DetectedConflict(
                conflict_code="INACTIVE_SUBJECT_MAPPING_EXCLUDED",
                severity="MEDIUM",
                message=(
                    f"{len(set(inactive_subject_students))} registration(s) reference inactive subject mappings "
                    "for this session and were excluded."
                ),
                recommended_resolution="Verify subject mappings under the selected examination session.",
                affected_student_ids=tuple(sorted(set(inactive_subject_students))),
            )
        )

    if duplicate_students:
        warnings.append(
            DetectedConflict(
                conflict_code="DUPLICATE_SESSION_ELIGIBILITY",
                severity="HIGH",
                message=(
                    f"{len(set(duplicate_students))} student(s) had multiple active eligibilities in the same session; "
                    "duplicate placement was prevented."
                ),
                recommended_resolution="Deactivate duplicate session eligibility entries before publishing.",
                affected_student_ids=tuple(sorted(set(duplicate_students))),
            )
        )

    if elective_group_mismatch:
        blocking.append(
            DetectedConflict(
                conflict_code="ELECTIVE_GROUP_SUBJECT_MISMATCH",
                severity="HIGH",
                message=(
                    f"{len(set(elective_group_mismatch))} student(s) link to an ElectiveGroup for a different "
                    "examination subject."
                ),
                recommended_resolution="Fix elective_group_id under Student Eligibilities.",
                affected_student_ids=tuple(sorted(set(elective_group_mismatch))),
            )
        )

    # Check if there are already active non-archived allocations in this session
    existing_allocs = list(
        db.execute(
            select(SeatingAllocation)
            .where(
                SeatingAllocation.examination_session_id == examination_session_id,
                SeatingAllocation.status != "ARCHIVED",
            )
            .order_by(SeatingAllocation.version_number.desc())
        ).scalars().all()
    )
    if existing_allocs:
        warnings.append(
            DetectedConflict(
                conflict_code="SESSION_EXISTING_ALLOCATIONS_PRESENT",
                severity="INFORMATIONAL",
                message=(
                    f"{len(existing_allocs)} existing non-archived allocation(s) exist for this session. "
                    "Committing a new run will create a higher version preserving prior history."
                ),
                recommended_resolution="Compare versions under Generated Arrangements before publishing.",
            )
        )

    if not valid_candidates:
        blocking.append(
            DetectedConflict(
                conflict_code="NO_ELIGIBLE_CANDIDATES",
                severity="HIGH",
                message=f"No eligible '{allocation_type}' candidates found for this session.",
                recommended_resolution="Import or register eligible students for subjects scheduled in this session.",
            )
        )

    return exam_session, valid_candidates, warnings, blocking


def validate_manual_assignment(
    db: Session,
    *,
    allocation: SeatingAllocation,
    student_id: uuid.UUID,
    examination_subject_id: uuid.UUID,
    seat_position_id: uuid.UUID,
    ignore_assignment_id: uuid.UUID | None = None,
) -> tuple[Student, SeatPosition, Bench, Room, StudentEligibility]:
    """Validate physical seat, student master, eligibility, and uniqueness before manual placement."""
    seat = (
        db.execute(
            select(SeatPosition)
            .options(selectinload(SeatPosition.bench).selectinload(Bench.room).selectinload(Room.block))
            .where(SeatPosition.id == seat_position_id)
        )
        .unique()
        .scalar_one_or_none()
    )
    if seat is None or seat.bench is None or seat.bench.room is None:
        raise ResourceNotFoundError(
            f"Physical seat position '{seat_position_id}' was not found.",
            details={"seat_position_id": str(seat_position_id)},
        )

    bench = seat.bench
    room = bench.room
    if not seat.is_active or not bench.is_active or not room.is_active or (room.block and not room.block.is_active):
        raise ConflictError(
            f"Target seat '{seat.seat_number}' in room '{room.room_number}' is inactive and cannot be assigned.",
            details={"seat_position_id": str(seat_position_id), "room_id": str(room.id)},
        )

    reserved_ids = set((allocation.policy_snapshot or {}).get("provisional_options", {}).get("reserved_seat_ids", []))
    if str(seat_position_id) in reserved_ids:
        raise ConflictError(
            f"Target seat '{seat.seat_number}' is marked as reserved under V-09 policy.",
            details={"seat_position_id": str(seat_position_id), "rule_id": "V-09"},
        )

    seat_in_use = (
        db.execute(
            select(SeatingAssignment).where(
                SeatingAssignment.allocation_id == allocation.id,
                SeatingAssignment.seat_position_id == seat_position_id,
            )
        )
        .unique()
        .scalar_one_or_none()
    )
    if seat_in_use is not None and seat_in_use.id != ignore_assignment_id:
        raise ConflictError(
            f"Seat '{seat.seat_number}' in room '{room.room_number}' is already occupied in this allocation.",
            details={"seat_position_id": str(seat_position_id)},
        )

    student = db.execute(select(Student).where(Student.id == student_id)).scalar_one_or_none()
    if student is None or not student.is_active:
        raise BadRequestError(
            f"Student '{student_id}' does not exist or is inactive.",
            details={"student_id": str(student_id)},
        )

    existing_student_assignment = (
        db.execute(
            select(SeatingAssignment).where(
                SeatingAssignment.allocation_id == allocation.id,
                SeatingAssignment.student_id == student_id,
            )
        )
        .unique()
        .scalar_one_or_none()
    )
    if existing_student_assignment is not None and existing_student_assignment.id != ignore_assignment_id:
        raise ConflictError(
            f"Student '{student.usn}' already has a seat assigned in this allocation.",
            details={"student_id": str(student_id), "existing_assignment_id": str(existing_student_assignment.id)},
        )

    eligibility = db.execute(
        select(StudentEligibility).where(
            StudentEligibility.student_id == student_id,
            StudentEligibility.session_id == allocation.examination_session_id,
            StudentEligibility.examination_subject_id == examination_subject_id,
            StudentEligibility.is_active.is_(True),
            StudentEligibility.eligibility_status == "eligible",
            StudentEligibility.validation_status == "validated",
        )
    ).scalar_one_or_none()
    if eligibility is None:
        raise BadRequestError(
            f"Student '{student.usn}' does not have an active validated eligibility for this session & subject.",
            details={
                "student_id": str(student_id),
                "examination_subject_id": str(examination_subject_id),
            },
        )

    return student, seat, bench, room, eligibility
