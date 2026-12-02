export type RuleClassification = "CONFIRMED" | "INFERRED" | "CONFIGURABLE" | "UNRESOLVED";
export type RuleConfirmationStatus = "confirmed" | "unconfirmed" | "pending_university_review";
export type AllocationType = "regular" | "elective" | "combined";
export type AllocationStatus =
  | "DRAFT"
  | "GENERATING"
  | "GENERATED"
  | "REVIEW_REQUIRED"
  | "APPROVED"
  | "PUBLISHED"
  | "ARCHIVED"
  | "FAILED";
export type AssignmentStatus = "assigned" | "reassigned" | "swapped" | "reserved";
export type ConflictSeverity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFORMATIONAL";
export type ConflictResolutionStatus = "open" | "acknowledged" | "resolved" | "dismissed";

export type SeniorJuniorRuleOption = "neutral_no_role" | "by_semester_desc" | "by_admission_year_asc";
export type SameBranchAdjacencyOption = "avoid_same_branch" | "allow_same_branch";
export type TwoSeaterOrientationOption = "neutral" | "left_junior_right_senior" | "left_senior_right_junior";
export type ElectiveOverflowOption = "report_conflict" | "split_across_rooms";
export type TraversalOrderOption = "row_major" | "column_major" | "serpentine";
export type PartialBenchPolicyOption = "fill_active_seats" | "skip_partial_benches";

export interface ProvisionalPolicyOptions {
  senior_junior_rule: SeniorJuniorRuleOption;
  same_branch_adjacency_policy: SameBranchAdjacencyOption;
  two_seater_orientation: TwoSeaterOrientationOption;
  elective_overflow_policy?: ElectiveOverflowOption | null;
  allow_multiple_electives_per_room: boolean;
  traversal_order: TraversalOrderOption;
  partial_bench_policy: PartialBenchPolicyOption;
  reserved_seat_ids: string[];
}

export interface AllocationPolicyRule {
  id: string;
  rule_id: string;
  rule_name: string;
  classification: RuleClassification;
  configured_value: unknown;
  description: string;
  confirmation_status: RuleConfirmationStatus;
  source_or_justification: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AllocationPolicyRuleUpdateInput {
  configured_value?: unknown;
  is_active?: boolean;
}

export interface UnresolvedRuleDependency {
  rule_id: string;
  rule_name: string;
  classification: RuleClassification;
  provisional_value: unknown;
  why_it_matters: string;
  affected_student_count: number;
  affected_room_count: number;
  affected_bench_count: number;
}

export interface ElectiveGroupPlacementSummary {
  elective_group_id: string;
  group_code: string;
  group_name: string;
  subject_id: string;
  subject_code: string;
  subject_name: string;
  grouping_policy: string;
  overflow_policy: string;
  student_count: number;
  assigned_count: number;
  overflow_count: number;
  required_capacity: number;
  available_room_capacity: number;
  assigned_room_ids: string[];
  assigned_room_labels: string[];
  suggested_room_ids: string[];
  suggested_room_labels: string[];
  conflict_explanation: string | null;
}

export interface SeatSlotPreview {
  seat_position_id: string;
  position_index: number;
  position_label: string;
  seat_number: string;
  seat_is_active: boolean;
  is_reserved: boolean;
  is_occupied: boolean;
  assignment_id?: string | null;
  assignment_status?: AssignmentStatus | null;
  assignment_order?: number | null;
  seat_role_hint?: string | null;
  is_manual_override: boolean;
  override_reason?: string | null;
  has_conflict: boolean;
  student_id?: string | null;
  student_usn?: string | null;
  student_full_name?: string | null;
  branch_code?: string | null;
  branch_name?: string | null;
  semester?: number | null;
  admission_year?: number | null;
  examination_subject_id?: string | null;
  subject_code?: string | null;
  subject_name?: string | null;
  subject_category?: string | null;
  elective_group_id?: string | null;
  elective_group_code?: string | null;
  elective_group_name?: string | null;
}

export interface BenchAllocationView {
  bench_id: string;
  bench_number: string;
  bench_type: string;
  seat_count: number;
  row_number: number;
  column_number: number;
  bench_is_active: boolean;
  occupied_count: number;
  active_seat_count: number;
  seat_slots: SeatSlotPreview[];
}

export interface RoomAllocationView {
  room_id: string;
  block_id: string;
  block_code: string;
  block_name: string;
  room_number: string;
  room_name: string | null;
  floor_number: number;
  room_type: string;
  capacity: number;
  occupied_seats: number;
  empty_seats: number;
  reserved_seats: number;
  inactive_seats: number;
  subject_distribution: Record<string, number>;
  elective_group_distribution: Record<string, number>;
  benches: BenchAllocationView[];
}

export interface UnallocatedStudent {
  student_id: string;
  usn: string;
  full_name: string;
  branch_code: string;
  semester: number | null;
  admission_year: number;
  examination_subject_id: string;
  subject_code: string;
  subject_name: string;
  subject_category: string;
  elective_group_id: string | null;
  elective_group_code: string | null;
  reason: string;
}

export interface AllocationConflict {
  id?: string | null;
  allocation_id?: string | null;
  conflict_code: string;
  severity: ConflictSeverity;
  rule_id: string | null;
  message: string;
  recommended_resolution: string | null;
  affected_student_ids: string[];
  affected_room_ids: string[];
  affected_seat_ids: string[];
  resolution_status: ConflictResolutionStatus;
  resolution_notes?: string | null;
  resolved_at?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface AllocationAuditLog {
  id: string;
  allocation_id: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  old_value: Record<string, unknown> | null;
  new_value: Record<string, unknown> | null;
  reason: string | null;
  performed_by: string;
  created_at: string;
}

export interface AllocationReadinessRequest {
  examination_session_id: string;
  allocation_type: AllocationType;
  room_ids?: string[] | null;
  block_ids?: string[] | null;
  policy_options?: ProvisionalPolicyOptions;
}

export interface AllocationReadinessResponse {
  examination_session_id: string;
  examination_id: string;
  examination_code: string;
  examination_name: string;
  session_name: string;
  exam_date: string;
  start_time: string;
  end_time: string;
  allocation_type: AllocationType;
  is_ready: boolean;
  has_existing_allocations: boolean;
  existing_allocation_count: number;
  latest_version_number: number | null;
  total_eligible_records: number;
  unique_eligible_students: number;
  regular_candidate_count: number;
  elective_candidate_count: number;
  ungrouped_elective_count: number;
  duplicate_eligibility_student_count: number;
  active_room_count: number;
  total_available_seats: number;
  reserved_seat_count: number;
  is_provisional: boolean;
  provisional_label: string | null;
  unresolved_dependencies: UnresolvedRuleDependency[];
  warnings: AllocationConflict[];
  blocking_issues: AllocationConflict[];
}

export interface AllocationPreviewRequest {
  examination_session_id: string;
  allocation_type: AllocationType;
  room_ids?: string[] | null;
  block_ids?: string[] | null;
  policy_options: ProvisionalPolicyOptions;
}

export interface AllocationCreateRequest extends AllocationPreviewRequest {
  allocation_name?: string | null;
  commit_immediately: boolean;
  created_by?: string;
  notes?: string | null;
  supersedes_allocation_id?: string | null;
}

export interface AllocationPreviewResponse {
  examination_session_id: string;
  examination_id: string;
  examination_code: string;
  examination_name: string;
  session_name: string;
  exam_date: string;
  start_time: string;
  end_time: string;
  allocation_type: AllocationType;
  total_eligible_students: number;
  allocated_students: number;
  unallocated_students: number;
  total_available_seats: number;
  occupied_seats: number;
  empty_seats: number;
  reserved_seats: number;
  total_rooms_used: number;
  conflict_count: number;
  is_provisional: boolean;
  provisional_label: string | null;
  rule_compliance_status: string;
  policy_snapshot: Record<string, unknown>;
  unresolved_dependencies: UnresolvedRuleDependency[];
  elective_groups: ElectiveGroupPlacementSummary[];
  rooms: RoomAllocationView[];
  unallocated_list: UnallocatedStudent[];
  conflicts: AllocationConflict[];
}

export interface SeatingAllocationSummary {
  id: string;
  examination_session_id: string;
  examination_id: string;
  examination_code: string;
  examination_name: string;
  session_name: string;
  exam_date: string;
  start_time: string;
  end_time: string;
  allocation_name: string;
  allocation_type: AllocationType;
  version_number: number;
  supersedes_allocation_id: string | null;
  status: AllocationStatus;
  policy_snapshot: Record<string, unknown>;
  provisional_label: string | null;
  total_students: number;
  allocated_students: number;
  unallocated_students: number;
  total_available_seats: number;
  total_rooms_used: number;
  conflict_count: number;
  open_conflict_count: number;
  is_provisional: boolean;
  created_by: string;
  approved_by: string | null;
  approved_at: string | null;
  published_by?: string | null;
  published_at?: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface SeatingAllocationDetail extends SeatingAllocationSummary {
  occupied_seats: number;
  empty_seats: number;
  rule_compliance_status: string;
  unresolved_dependencies: UnresolvedRuleDependency[];
  elective_groups: ElectiveGroupPlacementSummary[];
  conflicts: AllocationConflict[];
}

export interface AllocationStats {
  total_allocations: number;
  active_allocations: number;
  provisional_allocations: number;
  approved_allocations: number;
  total_assigned_students: number;
  open_conflicts: number;
}

export interface AllocationQueryParams {
  examination_id?: string;
  examination_session_id?: string;
  allocation_type?: AllocationType;
  status?: AllocationStatus;
  page?: number;
  page_size?: number;
}
