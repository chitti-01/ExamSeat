"""Internal immutable dataclasses used across the deterministic allocation engine."""

from dataclasses import dataclass, field
import uuid


@dataclass(frozen=True)
class RoomSeatSlot:
    """Flattened physical active seat slot ordered deterministically."""

    room_id: uuid.UUID
    block_id: uuid.UUID
    block_code: str
    block_name: str
    room_number: str
    room_name: str | None
    floor_number: int
    room_type: str
    bench_id: uuid.UUID
    bench_number: str
    bench_type: str
    row_number: int
    column_number: int
    seat_position_id: uuid.UUID
    position_index: int
    position_label: str
    seat_number: str
    bench_active_seat_count: int


@dataclass(frozen=True)
class CandidateStudent:
    """Validated eligible student candidate ready for allocation."""

    eligibility_id: uuid.UUID
    student_id: uuid.UUID
    usn: str
    full_name: str
    branch_id: uuid.UUID
    branch_code: str
    branch_name: str
    semester: int | None
    admission_year: int
    examination_subject_id: uuid.UUID
    subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    subject_category: str
    elective_group_id: uuid.UUID | None
    elective_group_code: str | None
    elective_group_name: str | None
    grouping_policy: str | None
    overflow_policy: str | None


@dataclass(frozen=True)
class PlannedAssignment:
    """In-memory assignment produced before persistence or during preview."""

    candidate: CandidateStudent
    seat_slot: RoomSeatSlot
    assignment_order: int
    assignment_status: str = "assigned"
    seat_role_hint: str | None = None
    is_manual_override: bool = False
    override_reason: str | None = None


@dataclass(frozen=True)
class DetectedConflict:
    """Conflict or unresolved-rule finding emitted during validation/generation."""

    conflict_code: str
    severity: str
    message: str
    rule_id: str | None = None
    recommended_resolution: str | None = None
    affected_student_ids: tuple[str, ...] = field(default_factory=tuple)
    affected_room_ids: tuple[str, ...] = field(default_factory=tuple)
    affected_seat_ids: tuple[str, ...] = field(default_factory=tuple)
    resolution_status: str = "open"


@dataclass(frozen=True)
class UnallocatedCandidate:
    """Candidate that could not be seated along with explicit explanation."""

    candidate: CandidateStudent
    reason: str
