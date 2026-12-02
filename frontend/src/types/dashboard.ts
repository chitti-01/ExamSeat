import type { SystemAuditLogEntry } from "@/types/auth";

export interface DashboardCounts {
  total_students: number;
  active_students: number;
  total_branches: number;
  active_branches: number;
  total_blocks: number;
  active_blocks: number;
  total_rooms: number;
  active_rooms: number;
  total_active_seats: number;
  total_examinations: number;
  upcoming_examinations: number;
  active_sessions: number;
  eligible_students: number;
  allocated_students: number;
  unallocated_students: number;
  allocation_completion_pct: number;
  pending_approvals: number;
  open_conflicts: number;
  generated_reports: number;
}

export interface UpcomingSessionItem {
  session_id: string;
  examination_id: string;
  examination_code: string;
  examination_name: string;
  exam_date: string;
  session_name: string;
  session_type: string;
  start_time: string;
  end_time: string;
  mapped_subjects_count: number;
  eligible_students_count: number;
  latest_allocation_status: string | null;
  is_provisional: boolean;
}

export interface RoomUtilizationItem {
  room_id: string;
  block_code: string;
  room_number: string;
  room_name: string | null;
  active_capacity: number;
  occupied_seats: number;
  utilization_pct: number;
}

export interface SubjectDistributionItem {
  subject_id: string;
  subject_code: string;
  subject_name: string;
  category: string;
  eligible_count: number;
  allocated_count: number;
}

export interface RecentImportItem {
  id: string;
  import_kind: "student" | "eligibility";
  filename: string;
  status: string;
  total_rows: number;
  inserted_count: number;
  failed_count: number;
  created_at: string;
}

export interface ConflictHighlightItem {
  conflict_id: string;
  allocation_id: string;
  allocation_name: string;
  conflict_code: string;
  severity: string;
  rule_id: string | null;
  message: string;
  created_at: string;
}

export interface DashboardSummary {
  counts: DashboardCounts;
  upcoming_sessions: UpcomingSessionItem[];
  room_utilization: RoomUtilizationItem[];
  subject_distribution: SubjectDistributionItem[];
  allocation_status_breakdown: Record<string, number>;
  recent_imports: RecentImportItem[];
  recent_audit_logs: SystemAuditLogEntry[];
  open_conflict_highlights: ConflictHighlightItem[];
}
