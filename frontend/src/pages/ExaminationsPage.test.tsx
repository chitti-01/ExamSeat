import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ExaminationsPage } from "@/pages/ExaminationsPage";
import * as branchService from "@/services/branchService";
import * as examinationService from "@/services/examinationService";
import * as studentService from "@/services/studentService";
import type {
  ElectiveGroup,
  Examination,
  ExaminationImportSummary,
  ExaminationSession,
  ExaminationSubjectMapping,
  StudentEligibility,
  Subject,
} from "@/types/examination";

const MOCK_EXAM: Examination = {
  id: "exam-1",
  code: "SEE-2026",
  name: "Semester End Exam Dec 2026",
  exam_type: "see",
  academic_year: "2026-2027",
  semester: 5,
  start_date: "2026-12-10",
  end_date: "2026-12-20",
  description: "Main winter examination",
  status: "scheduled",
  is_active: true,
  archived_at: null,
  session_count: 1,
  subject_count: 1,
  eligible_student_count: 1,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
};

const MOCK_SESSION: ExaminationSession = {
  id: "sess-1",
  examination_id: "exam-1",
  exam_date: "2026-12-11",
  session_name: "Forenoon Session",
  session_type: "FN",
  start_time: "09:30:00",
  end_time: "12:30:00",
  reporting_time: "09:00:00",
  status: "scheduled",
  is_active: true,
  instructions: null,
  subject_count: 1,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
};

const MOCK_SUBJECT: Subject = {
  id: "subj-1",
  code: "OE501",
  name: "Cloud Architecture",
  branch_id: null,
  branch: null,
  semester: 5,
  category: "elective",
  credits: 3,
  is_active: true,
  deactivated_at: null,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
};

const MOCK_MAPPING: ExaminationSubjectMapping = {
  id: "map-1",
  examination_id: "exam-1",
  subject_id: "subj-1",
  session_id: "sess-1",
  subject: MOCK_SUBJECT,
  session: MOCK_SESSION,
  question_paper_code: "QP-501",
  subject_notes: null,
  is_active: true,
  eligible_student_count: 1,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
};

const MOCK_ELIGIBILITY: StudentEligibility = {
  id: "elig-1",
  student_id: "st-1",
  student_usn: "2082408047",
  student_name: "Aarav Sharma",
  student_branch_code: "208",
  student_branch_name: "CSE",
  examination_id: "exam-1",
  examination_code: "SEE-2026",
  subject_id: "subj-1",
  subject_code: "OE501",
  subject_name: "Cloud Architecture",
  subject_category: "elective",
  examination_subject_id: "map-1",
  session_id: "sess-1",
  session_name: "Forenoon Session",
  exam_date: "2026-12-11",
  elective_group_id: "grp-1",
  elective_group_code: "ELEC-CLOUD",
  eligibility_status: "eligible",
  validation_status: "validated",
  import_source: "excel",
  import_id: "imp-1",
  remarks: null,
  is_active: true,
  registered_at: "2026-12-02T00:00:00Z",
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
};

const MOCK_GROUP: ElectiveGroup = {
  id: "grp-1",
  examination_id: "exam-1",
  examination_subject_id: "map-1",
  subject_code: "OE501",
  subject_name: "Cloud Architecture",
  group_code: "ELEC-CLOUD",
  group_name: "Cloud Open Elective",
  grouping_policy: "same_room_preferred",
  overflow_policy: "report_conflict",
  notes: null,
  is_active: true,
  student_count: 2,
  branch_breakdown: [
    { branch_code: "208", branch_name: "CSE", student_count: 1 },
    { branch_code: "209", branch_name: "ECE", student_count: 1 },
  ],
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
};

const MOCK_IMPORT_HIST: ExaminationImportSummary = {
  import_id: "imp-1",
  examination_id: "exam-1",
  examination_code: "SEE-2026",
  subject_id: "subj-1",
  subject_code: "OE501",
  subject_name: "Cloud Architecture",
  session_id: "sess-1",
  session_name: "Forenoon Session",
  elective_group_id: null,
  original_filename: "oe501_roster.xlsx",
  file_size_bytes: 2048,
  selected_worksheet: "Eligible",
  status: "committed",
  policy: "skip_existing",
  total_rows: 2,
  valid_rows: 1,
  invalid_rows: 1,
  unknown_usn_rows: 1,
  duplicate_usn_rows: 0,
  duplicate_eligibility_rows: 0,
  inserted_count: 1,
  updated_count: 0,
  skipped_count: 0,
  failed_count: 1,
  warning_count: 0,
  committed_at: "2026-12-02T01:00:00Z",
  created_at: "2026-12-02T01:00:00Z",
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <ExaminationsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("ExaminationsPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(branchService, "fetchBranches").mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 200,
      total_pages: 1,
    });
    vi.spyOn(studentService, "fetchStudents").mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 100,
      total_pages: 1,
    });
    vi.spyOn(examinationService, "fetchExaminationStats").mockResolvedValue({
      total_examinations: 1,
      upcoming_examinations: 1,
      active_examinations: 1,
      archived_examinations: 0,
      active_sessions: 1,
      total_subjects: 1,
      eligible_student_count: 1,
      pending_imports: 0,
      failed_imports: 1,
    });
    vi.spyOn(examinationService, "fetchExaminations").mockResolvedValue({
      items: [MOCK_EXAM],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
    vi.spyOn(examinationService, "fetchSubjects").mockResolvedValue({
      items: [MOCK_SUBJECT],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
    vi.spyOn(examinationService, "fetchExamSessions").mockResolvedValue([MOCK_SESSION]);
    vi.spyOn(examinationService, "fetchExamSubjectMappings").mockResolvedValue([MOCK_MAPPING]);
    vi.spyOn(examinationService, "fetchEligibilities").mockResolvedValue({
      items: [MOCK_ELIGIBILITY],
      total: 1,
      page: 1,
      page_size: 50,
      total_pages: 1,
    });
    vi.spyOn(examinationService, "fetchElectiveGroups").mockResolvedValue({
      items: [MOCK_GROUP],
      total: 1,
      page: 1,
      page_size: 50,
      total_pages: 1,
    });
    vi.spyOn(examinationService, "fetchExaminationImports").mockResolvedValue({
      items: [MOCK_IMPORT_HIST],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
  });

  it("renders examination listing, creation, and subject master catalog", async () => {
    const createExamSpy = vi.spyOn(examinationService, "createExamination").mockResolvedValue(MOCK_EXAM);
    const createSubjectSpy = vi.spyOn(examinationService, "createSubject").mockResolvedValue(MOCK_SUBJECT);

    renderPage();
    expect(await screen.findByText("SEE-2026")).toBeInTheDocument();

    // Create Examination
    fireEvent.click(screen.getByRole("button", { name: /Create Examination/i }));
    fireEvent.change(screen.getByLabelText("Examination Code *"), { target: { value: "IA-2026" } });
    fireEvent.change(screen.getByLabelText("Examination Name *"), { target: { value: "Internal 1" } });
    fireEvent.change(screen.getByLabelText("Start Date *"), { target: { value: "2026-12-10" } });
    fireEvent.change(screen.getByLabelText("End Date *"), { target: { value: "2026-12-12" } });
    const submitExamButtons = screen.getAllByRole("button", { name: /Create Examination/i });
    fireEvent.click(submitExamButtons[submitExamButtons.length - 1]);
    await waitFor(() => {
      expect(createExamSpy).toHaveBeenCalledWith(expect.objectContaining({ code: "IA-2026" }));
    });

    // Switch to Subject Master Catalog and create subject
    fireEvent.click(screen.getByRole("button", { name: /Subject Master Catalog/i }));
    expect(await screen.findByText("OE501")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Add Subject/i }));
    fireEvent.change(screen.getByLabelText("Subject Code *"), { target: { value: "CS301" } });
    fireEvent.change(screen.getByLabelText("Subject Name *"), { target: { value: "Algorithms" } });
    fireEvent.click(screen.getByRole("button", { name: /Create Subject/i }));
    await waitFor(() => {
      expect(createSubjectSpy).toHaveBeenCalledWith(expect.objectContaining({ code: "CS301" }));
    });
  });

  it("manages sessions, mapped subjects, eligibilities, electives, import history, and Excel import wizard", async () => {
    vi.spyOn(examinationService, "uploadEligibilityWorkbook").mockResolvedValue({
      import_id: "imp-2",
      examination_id: "exam-1",
      subject_id: "subj-1",
      session_id: "sess-1",
      elective_group_id: null,
      original_filename: "roster.xlsx",
      file_size_bytes: 1024,
      status: "uploaded",
      worksheets: [{ name: "Sheet1", row_count: 1, column_count: 1 }],
      created_at: "2026-12-02T00:00:00Z",
    });
    vi.spyOn(examinationService, "fetchEligibilityWorksheets").mockResolvedValue({
      import_id: "imp-2",
      original_filename: "roster.xlsx",
      worksheets: [{ name: "Sheet1", row_count: 1, column_count: 1 }],
      selected_worksheet: "Sheet1",
      columns: ["USN"],
      sample_rows: [],
      suggested_mapping: { usn: "USN" },
    });
    vi.spyOn(examinationService, "previewEligibilityImport").mockResolvedValue({
      import_id: "imp-2",
      selected_worksheet: "Sheet1",
      status: "previewed",
      column_mapping: { usn: "USN" },
      summary: {
        total_rows: 1,
        valid_rows: 0,
        invalid_rows: 1,
        existing_students: 0,
        unknown_usns: 1,
        duplicate_usns: 0,
        duplicate_eligibility_records: 0,
        branch_mismatches: 0,
        subject_mismatches: 0,
        missing_required_fields: 0,
      },
      rows: [
        {
          row_number: 2,
          normalized_usn: "9999999999",
          status: "invalid",
          action_taken: null,
          raw_data: { USN: "9999999999" },
          normalized_data: null,
          validation_errors: ["Unknown USN '9999999999': student does not exist in Student master registry."],
          warnings: [],
        },
      ],
    });
    vi.spyOn(examinationService, "commitEligibilityImport").mockResolvedValue({
      import_id: "imp-2",
      status: "committed",
      policy: "skip_existing",
      committed_at: "2026-12-02T00:05:00Z",
      report: {
        total_rows: 1,
        inserted_records: 0,
        updated_records: 0,
        skipped_records: 0,
        failed_records: 1,
        warnings: 0,
      },
      rows: [],
    });

    renderPage();
    expect(await screen.findByText("SEE-2026")).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText("Manage SEE-2026"));
    expect(await screen.findByText("Forenoon Session")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Mapped Subjects/i }));
    expect(await screen.findByText("OE501")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Student Eligibility/i }));
    expect(await screen.findByText("2082408047")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Elective Groups/i }));
    expect(await screen.findByText("Cloud Open Elective")).toBeInTheDocument();
    expect(screen.getByText(/209 \(ECE\): 1/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Import History/i }));
    expect(await screen.findByText("oe501_roster.xlsx")).toBeInTheDocument();

    // Guided Eligibility Excel Wizard
    fireEvent.click(screen.getByRole("button", { name: /Import Eligibility Excel/i }));
    const fileInput = screen.getByLabelText("Eligibility Excel file");
    const file = new File(["xlsx"], "roster.xlsx", {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    });
    fireEvent.change(fileInput, { target: { files: [file] } });

    fireEvent.click(screen.getByRole("button", { name: /Upload Workbook/i }));
    expect(await screen.findByLabelText("Select Worksheet *")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Inspect Columns/i }));
    expect(await screen.findByLabelText("USN *")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Run Preview/i }));
    expect(await screen.findByText(/Unknown USN '9999999999'/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Continue to Policy/i }));
    fireEvent.click(screen.getByRole("button", { name: /Confirm & Commit Eligibility/i }));
    expect(await screen.findByText(/Eligibility import committed/i)).toBeInTheDocument();
  });
});
