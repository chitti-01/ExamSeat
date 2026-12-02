export type ReportType =
  | "room_seating_pdf"
  | "student_slips_pdf"
  | "invigilator_report_pdf"
  | "master_report_pdf"
  | "unallocated_report_pdf"
  | "master_workbook_xlsx"
  | "room_workbook_xlsx"
  | "student_report_xlsx"
  | "invigilator_workbook_xlsx";

export type ReportFormat = "pdf" | "xlsx";
export type PaperOrientation = "portrait" | "landscape";

export interface ReportGenerateInput {
  allocation_id: string;
  report_type: ReportType;
  orientation?: PaperOrientation;
  room_id?: string | null;
  student_id?: string | null;
}

export interface GeneratedReport {
  id: string;
  allocation_id: string;
  examination_id: string;
  examination_session_id: string;
  report_type: ReportType;
  file_format: ReportFormat;
  file_name: string;
  file_size_bytes: number;
  row_count: number;
  room_id: string | null;
  student_id: string | null;
  orientation: PaperOrientation;
  is_provisional: boolean;
  provisional_label: string | null;
  allocation_version: number;
  allocation_status: string;
  institution_name: string;
  status: string;
  generated_by_user_id: string | null;
  generated_by_username: string;
  created_at: string;
  updated_at: string;
}
