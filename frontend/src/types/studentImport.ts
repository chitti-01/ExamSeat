export type ImportPolicy = "insert_only" | "update_existing" | "skip_existing";

export interface ColumnMapping {
  usn?: string | null;
  first_name?: string | null;
  middle_name?: string | null;
  last_name?: string | null;
  full_name?: string | null;
  branch?: string | null;
  admission_year?: string | null;
  current_academic_year?: string | null;
  semester?: string | null;
  section?: string | null;
  email?: string | null;
  phone?: string | null;
}

export interface RowOverride {
  row_number: number;
  usn?: string | null;
  first_name?: string | null;
  middle_name?: string | null;
  last_name?: string | null;
  full_name?: string | null;
  branch_code?: string | null;
  admission_year?: number | null;
  current_academic_year?: number | null;
  semester?: number | null;
  section?: string | null;
  email?: string | null;
  phone?: string | null;
}

export interface WorksheetInfo {
  name: string;
  row_count: number;
  column_count: number;
}

export interface ImportUploadResponse {
  import_id: string;
  original_filename: string;
  file_size_bytes: number;
  status: string;
  worksheets: WorksheetInfo[];
  created_at: string;
}

export interface WorksheetsResponse {
  import_id: string;
  original_filename: string;
  worksheets: WorksheetInfo[];
  selected_worksheet: string | null;
  columns: string[];
  sample_rows: Record<string, unknown>[];
  suggested_mapping: ColumnMapping | null;
}

export interface ImportRowResult {
  row_number: number;
  normalized_usn: string | null;
  status: string;
  action_taken: string | null;
  raw_data: Record<string, unknown>;
  normalized_data: Record<string, unknown> | null;
  validation_errors: string[];
  warnings: string[];
}

export interface ImportPreviewSummary {
  total_rows: number;
  valid_records: number;
  invalid_records: number;
  duplicate_usns: number;
  existing_database_records: number;
  missing_mandatory_fields: number;
  unknown_branch_codes: number;
  usn_parsing_warnings: number;
}

export interface ImportPreviewResponse {
  import_id: string;
  selected_worksheet: string;
  status: string;
  column_mapping: ColumnMapping;
  summary: ImportPreviewSummary;
  rows: ImportRowResult[];
}

export interface ImportReportSummary {
  total_rows: number;
  inserted_records: number;
  updated_records: number;
  skipped_records: number;
  failed_records: number;
  warnings: number;
}

export interface ImportCommitResponse {
  import_id: string;
  status: string;
  policy: ImportPolicy;
  committed_at: string;
  report: ImportReportSummary;
  rows: ImportRowResult[];
}
