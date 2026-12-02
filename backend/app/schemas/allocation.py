"""Pydantic schemas for Seating Allocation Engine, Preview, Policies, Conflicts, and Audit."""

from datetime import date, datetime, time
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

RuleClassification = Literal["CONFIRMED", "INFERRED", "CONFIGURABLE", "UNRESOLVED"]
RuleConfirmationStatus = Literal["confirmed", "unconfirmed", "pending_university_review"]
AllocationType = Literal["regular", "elective", "combined"]
AllocationStatus = Literal[
    "DRAFT",
    "GENERATING",
    "GENERATED",
    "REVIEW_REQUIRED",
    "APPROVED",
    "PUBLISHED",
    "ARCHIVED",
    "FAILED",
]
AssignmentStatus = Literal["assigned", "reassigned", "swapped", "reserved"]
ConflictSeverity = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"]
ConflictResolutionStatus = Literal["open", "acknowledged", "resolved", "dismissed"]

SeniorJuniorRuleOption = Literal["neutral_no_role", "by_semester_desc", "by_admission_year_asc"]
SameBranchAdjacencyOption = Literal["avoid_same_branch", "allow_same_branch"]
TwoSeaterOrientationOption = Literal["neutral", "left_junior_right_senior", "left_senior_right_junior"]
ElectiveOverflowOption = Literal["report_conflict", "split_across_rooms"]
TraversalOrderOption = Literal["row_major", "column_major", "serpentine"]
PartialBenchPolicyOption = Literal["fill_active_seats", "skip_partial_benches"]


class ProvisionalPolicyOptions(BaseModel):
    """Explicit provisional simulation options for unresolved university policies V-02..V-09."""

    senior_junior_rule: SeniorJuniorRuleOption = "neutral_no_role"
    same_branch_adjacency_policy: SameBranchAdjacencyOption = "avoid_same_branch"
    two_seater_orientation: TwoSeaterOrientationOption = "neutral"
    elective_overflow_policy: ElectiveOverflowOption | None = None
    allow_multiple_electives_per_room: bool = False
    traversal_order: TraversalOrderOption = "row_major"
    partial_bench_policy: PartialBenchPolicyOption = "fill_active_seats"
    reserved_seat_ids: list[uuid.UUID] = Field(default_factory=list)


class AllocationPolicyRuleResponse(BaseModel):
    """Rule governance entry stored in allocation_policy_rules."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    rule_id: str
    rule_name: str
    classification: RuleClassification
    configured_value: dict[str, Any] | list[Any] | str | int | bool | None = None
    description: str
    confirmation_status: RuleConfirmationStatus
    source_or_justification: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AllocationPolicyRuleUpdate(BaseModel):
    """Update configurable provisional rule value without altering confirmation governance."""

    configured_value: dict[str, Any] | list[Any] | str | int | bool | None = None
    is_active: bool | None = None


class AllocationReadinessRequest(BaseModel):
    """Input parameters to evaluate readiness prior to preview or generation."""

    examination_session_id: uuid.UUID
    allocation_type: AllocationType = "combined"
    room_ids: list[uuid.UUID] | None = None
    block_ids: list[uuid.UUID] | None = None
    policy_options: ProvisionalPolicyOptions = Field(default_factory=ProvisionalPolicyOptions)


class AllocationPreviewRequest(BaseModel):
    """Non-persisting preview generation payload."""

    examination_session_id: uuid.UUID
    allocation_type: AllocationType = "combined"
    room_ids: list[uuid.UUID] | None = None
    block_ids: list[uuid.UUID] | None = None
    policy_options: ProvisionalPolicyOptions = Field(default_factory=ProvisionalPolicyOptions)


class AllocationCreateRequest(AllocationPreviewRequest):
    """Create a DRAFT or committed versioned SeatingAllocation run."""

    allocation_name: str | None = Field(default=None, max_length=200)
    commit_immediately: bool = True
    created_by: str = Field(default="administrator", min_length=1, max_length=120)
    notes: str | None = Field(default=None, max_length=2000)
    supersedes_allocation_id: uuid.UUID | None = None

    @field_validator("created_by")
    @classmethod
    def strip_created_by(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("created_by cannot be empty.")
        return cleaned


class AllocationCommitRequest(BaseModel):
    """Commit a DRAFT allocation run into REVIEW_REQUIRED / GENERATED status."""

    performed_by: str = Field(default="administrator", min_length=1, max_length=120)
    notes: str | None = Field(default=None, max_length=2000)


class AllocationRegenerateRequest(BaseModel):
    """Create a new superseding version of an existing allocation."""

    allocation_name: str | None = Field(default=None, max_length=200)
    room_ids: list[uuid.UUID] | None = None
    block_ids: list[uuid.UUID] | None = None
    policy_options: ProvisionalPolicyOptions | None = None
    performed_by: str = Field(default="administrator", min_length=1, max_length=120)
    reason: str | None = Field(default=None, max_length=1000)
    commit_immediately: bool = True


class AllocationStatusUpdateRequest(BaseModel):
    """Transition allocation workflow status with audit trail."""

    status: AllocationStatus
    performed_by: str = Field(default="administrator", min_length=1, max_length=120)
    reason: str | None = Field(default=None, max_length=1000)


class AllocationApproveRequest(BaseModel):
    """Approve an allocation run after reviewing conflicts and unresolved rules."""

    acknowledge_provisional: bool = False
    reason: str | None = Field(default=None, max_length=1000)


class AllocationPublishRequest(BaseModel):
    """Publish an APPROVED allocation run for examination distribution."""

    reason: str | None = Field(default=None, max_length=1000)


class ManualAssignmentCreateRequest(BaseModel):
    """Manually assign an unallocated eligible student into an empty active seat."""

    student_id: uuid.UUID
    examination_subject_id: uuid.UUID
    seat_position_id: uuid.UUID
    reason: str = Field(min_length=3, max_length=1000)
    performed_by: str = Field(default="administrator", min_length=1, max_length=120)


class ManualAssignmentMoveRequest(BaseModel):
    """Manually move an existing assignment to another empty active seat."""

    target_seat_position_id: uuid.UUID
    reason: str = Field(min_length=3, max_length=1000)
    performed_by: str = Field(default="administrator", min_length=1, max_length=120)


class ManualAssignmentRemoveRequest(BaseModel):
    """Remove an assignment with audit justification."""

    reason: str = Field(min_length=3, max_length=1000)
    performed_by: str = Field(default="administrator", min_length=1, max_length=120)


class ManualAssignmentSwapRequest(BaseModel):
    """Atomically swap the physical seats of two assignments in the same allocation."""

    assignment_a_id: uuid.UUID
    assignment_b_id: uuid.UUID
    reason: str = Field(min_length=3, max_length=1000)
    performed_by: str = Field(default="administrator", min_length=1, max_length=120)


class ConflictResolutionUpdateRequest(BaseModel):
    """Update resolution status and notes for an AllocationConflict."""

    resolution_status: ConflictResolutionStatus
    resolution_notes: str | None = Field(default=None, max_length=2000)
    performed_by: str = Field(default="administrator", min_length=1, max_length=120)


class UnresolvedRuleDependencyResponse(BaseModel):
    """Explains an unresolved rule dependency and affected entities."""

    rule_id: str
    rule_name: str
    classification: RuleClassification
    provisional_value: Any = None
    why_it_matters: str
    affected_student_count: int = 0
    affected_room_count: int = 0
    affected_bench_count: int = 0


class ElectiveGroupPlacementSummary(BaseModel):
    """Elective cohort placement and overflow analysis."""

    elective_group_id: uuid.UUID
    group_code: str
    group_name: str
    subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    grouping_policy: str
    overflow_policy: str
    student_count: int
    assigned_count: int
    overflow_count: int
    required_capacity: int
    available_room_capacity: int
    assigned_room_ids: list[uuid.UUID] = Field(default_factory=list)
    assigned_room_labels: list[str] = Field(default_factory=list)
    suggested_room_ids: list[uuid.UUID] = Field(default_factory=list)
    suggested_room_labels: list[str] = Field(default_factory=list)
    conflict_explanation: str | None = None


class SeatSlotPreviewResponse(BaseModel):
    """One physical seat slot inside a bench with optional student assignment."""

    seat_position_id: uuid.UUID
    position_index: int
    position_label: str
    seat_number: str
    seat_is_active: bool
    is_reserved: bool = False
    is_occupied: bool = False
    assignment_id: uuid.UUID | None = None
    assignment_status: AssignmentStatus | None = None
    assignment_order: int | None = None
    seat_role_hint: str | None = None
    is_manual_override: bool = False
    override_reason: str | None = None
    has_conflict: bool = False
    student_id: uuid.UUID | None = None
    student_usn: str | None = None
    student_full_name: str | None = None
    branch_code: str | None = None
    branch_name: str | None = None
    semester: int | None = None
    admission_year: int | None = None
    examination_subject_id: uuid.UUID | None = None
    subject_code: str | None = None
    subject_name: str | None = None
    subject_category: str | None = None
    elective_group_id: uuid.UUID | None = None
    elective_group_code: str | None = None
    elective_group_name: str | None = None


class BenchAllocationViewResponse(BaseModel):
    """Physical bench layout enriched with seat-level assignments."""

    bench_id: uuid.UUID
    bench_number: str
    bench_type: str
    seat_count: int
    row_number: int
    column_number: int
    bench_is_active: bool
    occupied_count: int
    active_seat_count: int
    seat_slots: list[SeatSlotPreviewResponse] = Field(default_factory=list)


class RoomAllocationViewResponse(BaseModel):
    """Room-wise allocation summary with full bench matrix."""

    room_id: uuid.UUID
    block_id: uuid.UUID
    block_code: str
    block_name: str
    room_number: str
    room_name: str | None = None
    floor_number: int
    room_type: str
    capacity: int
    occupied_seats: int
    empty_seats: int
    reserved_seats: int
    inactive_seats: int
    subject_distribution: dict[str, int] = Field(default_factory=dict)
    elective_group_distribution: dict[str, int] = Field(default_factory=dict)
    benches: list[BenchAllocationViewResponse] = Field(default_factory=list)


class UnallocatedStudentResponse(BaseModel):
    """Student eligible for the session who could not be placed."""

    student_id: uuid.UUID
    usn: str
    full_name: str
    branch_code: str
    semester: int | None = None
    admission_year: int
    examination_subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    subject_category: str
    elective_group_id: uuid.UUID | None = None
    elective_group_code: str | None = None
    reason: str


class AllocationConflictResponse(BaseModel):
    """Conflict report entry for preview or persisted allocation."""

    id: uuid.UUID | None = None
    allocation_id: uuid.UUID | None = None
    conflict_code: str
    severity: ConflictSeverity
    rule_id: str | None = None
    message: str
    recommended_resolution: str | None = None
    affected_student_ids: list[str] = Field(default_factory=list)
    affected_room_ids: list[str] = Field(default_factory=list)
    affected_seat_ids: list[str] = Field(default_factory=list)
    resolution_status: ConflictResolutionStatus = "open"
    resolution_notes: str | None = None
    resolved_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class AllocationAuditLogResponse(BaseModel):
    """Audit trail record for allocation generation and manual changes."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    allocation_id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    action: str
    entity_type: str
    entity_id: str | None = None
    old_value: dict[str, Any] | None = None
    new_value: dict[str, Any] | None = None
    reason: str | None = None
    performed_by: str
    created_at: datetime


class AllocationReadinessResponse(BaseModel):
    """Pre-allocation validation report before generating preview/commit."""

    examination_session_id: uuid.UUID
    examination_id: uuid.UUID
    examination_code: str
    examination_name: str
    session_name: str
    exam_date: date
    start_time: time
    end_time: time
    allocation_type: AllocationType
    is_ready: bool
    has_existing_allocations: bool
    existing_allocation_count: int
    latest_version_number: int | None = None
    total_eligible_records: int
    unique_eligible_students: int
    regular_candidate_count: int
    elective_candidate_count: int
    ungrouped_elective_count: int
    duplicate_eligibility_student_count: int
    active_room_count: int
    total_available_seats: int
    reserved_seat_count: int
    is_provisional: bool
    provisional_label: str | None = None
    unresolved_dependencies: list[UnresolvedRuleDependencyResponse] = Field(default_factory=list)
    warnings: list[AllocationConflictResponse] = Field(default_factory=list)
    blocking_issues: list[AllocationConflictResponse] = Field(default_factory=list)


class AllocationPreviewResponse(BaseModel):
    """Complete deterministic preview output without persisting assignments."""

    examination_session_id: uuid.UUID
    examination_id: uuid.UUID
    examination_code: str
    examination_name: str
    session_name: str
    exam_date: date
    start_time: time
    end_time: time
    allocation_type: AllocationType
    total_eligible_students: int
    allocated_students: int
    unallocated_students: int
    total_available_seats: int
    occupied_seats: int
    empty_seats: int
    reserved_seats: int
    total_rooms_used: int
    conflict_count: int
    is_provisional: bool
    provisional_label: str | None = None
    rule_compliance_status: str
    policy_snapshot: dict[str, Any]
    unresolved_dependencies: list[UnresolvedRuleDependencyResponse] = Field(default_factory=list)
    elective_groups: list[ElectiveGroupPlacementSummary] = Field(default_factory=list)
    rooms: list[RoomAllocationViewResponse] = Field(default_factory=list)
    unallocated_list: list[UnallocatedStudentResponse] = Field(default_factory=list)
    conflicts: list[AllocationConflictResponse] = Field(default_factory=list)


class SeatingAllocationSummaryResponse(BaseModel):
    """Summary representation of a persisted SeatingAllocation run."""

    id: uuid.UUID
    examination_session_id: uuid.UUID
    examination_id: uuid.UUID
    examination_code: str
    examination_name: str
    session_name: str
    exam_date: date
    start_time: time
    end_time: time
    allocation_name: str
    allocation_type: AllocationType
    version_number: int
    supersedes_allocation_id: uuid.UUID | None = None
    status: AllocationStatus
    policy_snapshot: dict[str, Any]
    provisional_label: str | None = None
    total_students: int
    allocated_students: int
    unallocated_students: int
    total_available_seats: int
    total_rooms_used: int
    conflict_count: int
    open_conflict_count: int
    is_provisional: bool
    created_by: str
    approved_by: str | None = None
    approved_at: datetime | None = None
    published_by: str | None = None
    published_at: datetime | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class SeatingAllocationDetailResponse(SeatingAllocationSummaryResponse):
    """Detailed view of a persisted allocation including dependencies & conflict/elective summaries."""

    occupied_seats: int
    empty_seats: int
    rule_compliance_status: str
    unresolved_dependencies: list[UnresolvedRuleDependencyResponse] = Field(default_factory=list)
    elective_groups: list[ElectiveGroupPlacementSummary] = Field(default_factory=list)
    conflicts: list[AllocationConflictResponse] = Field(default_factory=list)


class AllocationStatsResponse(BaseModel):
    """Dashboard KPI metrics for generated seating allocations."""

    total_allocations: int
    active_allocations: int
    provisional_allocations: int
    approved_allocations: int
    total_assigned_students: int
    open_conflicts: int
