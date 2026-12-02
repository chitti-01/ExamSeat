import type { Branch } from "@/types/branch";

export interface Examination {
  id: string;
  code: string;
  name: string;
  exam_type: string;
  academic_year: string;
  semester: number | null;
  start_date: string;
  end_date: string;
  description: string | null;
  status: string;
  is_active: boolean;
  archived_at: string | null;
  session_count: number;
  subject_count: number;
  eligible_student_count: number;
  created_at: string;
  updated_at: string;
}

export interface ExaminationStats {
  total_examinations: number;
  upcoming_examinations: number;
  active_examinations: number;
  archived_examinations: number;
  active_sessions: number;
  total_subjects: number;
  eligible_student_count: number;
  pending_imports: number;
  failed_imports: number;
}

export interface ExaminationQueryParams {
  search?: string;
  exam_type?: string;
  academic_year?: string;
  semester?: number;
  status?: string;
  is_active?: boolean;
  page?: number;
  page_size?: number;
  sort_by?: "code" | "name" | "start_date" | "end_date" | "academic_year" | "created_at";
  sort_order?: "asc" | "desc";
}

export interface ExaminationCreateInput {
  code: string;
  name: string;
  exam_type: string;
  academic_year: string;
  semester?: number | null;
  start_date: string;
  end_date: string;
  description?: string | null;
  status?: string;
  is_active?: boolean;
}

export interface ExaminationUpdateInput extends Partial<ExaminationCreateInput> {}

export interface ExaminationSession {
  id: string;
  examination_id: string;
  exam_date: string;
  session_name: string;
  session_type: string;
  start_time: string;
  end_time: string;
  reporting_time: string | null;
  status: string;
  is_active: boolean;
  instructions: string | null;
  subject_count: number;
  created_at: string;
  updated_at: string;
}

export interface ExaminationSessionCreateInput {
  exam_date: string;
  session_name: string;
  session_type: string;
  start_time: string;
  end_time: string;
  reporting_time?: string | null;
  status?: string;
  is_active?: boolean;
  instructions?: string | null;
}

export interface ExaminationSessionUpdateInput extends Partial<ExaminationSessionCreateInput> {}

export interface Subject {
  id: string;
  code: string;
  name: string;
  branch_id: string | null;
  branch: Pick<Branch, "id" | "code" | "name" | "display_name" | "is_active"> | null;
  semester: number | null;
  category: string;
  credits: number | null;
  is_active: boolean;
  deactivated_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface SubjectQueryParams {
  search?: string;
  branch_id?: string;
  semester?: number;
  category?: string;
  is_active?: boolean;
  page?: number;
  page_size?: number;
}

export interface SubjectCreateInput {
  code: string;
  name: string;
  branch_id?: string | null;
  semester?: number | null;
  category: string;
  credits?: number | null;
  is_active?: boolean;
}

export interface SubjectUpdateInput extends Partial<SubjectCreateInput> {}

export interface ExaminationSubjectMapping {
  id: string;
  examination_id: string;
  subject_id: string;
  session_id: string;
  subject: Subject;
  session: ExaminationSession;
  question_paper_code: string | null;
  subject_notes: string | null;
  is_active: boolean;
  eligible_student_count: number;
  created_at: string;
  updated_at: string;
}

export interface ExaminationSubjectCreateInput {
  subject_id: string;
  session_id: string;
  question_paper_code?: string | null;
  subject_notes?: string | null;
  is_active?: boolean;
}

export interface BranchCountItem {
  branch_code: string;
  branch_name: string;
  student_count: number;
}

export interface ElectiveGroup {
  id: string;
  examination_id: string;
  examination_subject_id: string;
  subject_code: string;
  subject_name: string;
  group_code: string;
  group_name: string;
  grouping_policy: string;
  overflow_policy: string;
  notes: string | null;
  is_active: boolean;
  student_count: number;
  branch_breakdown: BranchCountItem[];
  created_at: string;
  updated_at: string;
}

export interface ElectiveGroupCreateInput {
  examination_id: string;
  examination_subject_id: string;
  group_code: string;
  group_name: string;
  grouping_policy?: string;
  overflow_policy?: string;
  notes?: string | null;
  is_active?: boolean;
}

export interface StudentEligibility {
  id: string;
  student_id: string;
  student_usn: string;
  student_name: string;
  student_branch_code: string;
  student_branch_name: string;
  examination_id: string;
  examination_code: string;
  subject_id: string;
  subject_code: string;
  subject_name: string;
  subject_category: string;
  examination_subject_id: string;
  session_id: string;
  session_name: string;
  exam_date: string;
  elective_group_id: string | null;
  elective_group_code: string | null;
  eligibility_status: string;
  validation_status: string;
  import_source: string;
  import_id: string | null;
  remarks: string | null;
  is_active: boolean;
  registered_at: string;
  created_at: string;
  updated_at: string;
}

export interface EligibilityQueryParams {
  examination_id?: string;
  subject_id?: string;
  session_id?: string;
  elective_group_id?: string;
  branch_id?: string;
  eligibility_status?: string;
  is_active?: boolean;
  search?: string;
  page?: number;
  page_size?: number;
}

export interface StudentEligibilityCreateInput {
  student_id: string;
  examination_id: string;
  subject_id: string;
  session_id?: string | null;
  elective_group_id?: string | null;
  eligibility_status?: string;
  remarks?: string | null;
  is_active?: boolean;
}

export type EligibilityImportPolicy = "insert_only" | "skip_existing" | "update_existing";

export interface EligibilityColumnMapping {
  usn?: string | null;
  student_name?: string | null;
  branch?: string | null;
  subject_code?: string | null;
  eligibility_status?: string | null;
  remarks?: string | null;
}

export interface EligibilityWorksheetInfo {
  name: string;
  row_count: number;
  column_count: number;
}

export interface EligibilityUploadResponse {
  import_id: string;
  examination_id: string;
  subject_id: string;
  session_id: string;
  elective_group_id: string | null;
  original_filename: string;
  file_size_bytes: number;
  status: string;
  worksheets: EligibilityWorksheetInfo[];
  created_at: string;
}

export interface EligibilityWorksheetsResponse {
  import_id: string;
  original_filename: string;
  worksheets: EligibilityWorksheetInfo[];
  selected_worksheet: string | null;
  columns: string[];
  sample_rows: Record<string, unknown>[];
  suggested_mapping: EligibilityColumnMapping | null;
}

export interface EligibilityImportRowResult {
  row_number: number;
  normalized_usn: string | null;
  status: string;
  action_taken: string | null;
  raw_data: Record<string, unknown>;
  normalized_data: Record<string, unknown> | null;
  validation_errors: string[];
  warnings: string[];
}

export interface EligibilityPreviewSummary {
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  existing_students: number;
  unknown_usns: number;
  duplicate_usns: number;
  duplicate_eligibility_records: number;
  branch_mismatches: number;
  subject_mismatches: number;
  missing_required_fields: number;
}

export interface EligibilityPreviewResponse {
  import_id: string;
  selected_worksheet: string;
  status: string;
  column_mapping: EligibilityColumnMapping;
  summary: EligibilityPreviewSummary;
  rows: EligibilityImportRowResult[];
}

export interface EligibilityCommitResponse {
  import_id: string;
  status: string;
  policy: EligibilityImportPolicy;
  committed_at: string;
  report: {
    total_rows: number;
    inserted_records: number;
    updated_records: number;
    skipped_records: number;
    failed_records: number;
    warnings: number;
  };
  rows: EligibilityImportRowResult[];
}

export interface ExaminationImportSummary {
  import_id: string;
  examination_id: string;
  examination_code: string;
  subject_id: string;
  subject_code: string;
  subject_name: string;
  session_id: string;
  session_name: string;
  elective_group_id: string | null;
  original_filename: string;
  file_size_bytes: number;
  selected_worksheet: string | null;
  status: string;
  policy: string | null;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  unknown_usn_rows: number;
  duplicate_usn_rows: number;
  duplicate_eligibility_rows: number;
  inserted_count: number;
  updated_count: number;
  skipped_count: number;
  failed_count: number;
  warning_count: number;
  committed_at: string | null;
  created_at: string;
}
