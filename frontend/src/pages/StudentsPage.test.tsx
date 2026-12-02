import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { StudentsPage } from "@/pages/StudentsPage";
import * as branchService from "@/services/branchService";
import * as studentImportService from "@/services/studentImportService";
import * as studentService from "@/services/studentService";
import type { Branch } from "@/types/branch";
import type { Student, StudentStats } from "@/types/student";

const MOCK_BRANCHES: Branch[] = [
  {
    id: "b-208",
    code: "208",
    name: "Computer Science",
    display_name: "CSE",
    is_active: true,
    created_at: "2026-12-02T00:00:00Z",
    updated_at: "2026-12-02T00:00:00Z",
  },
];

const MOCK_STUDENT: Student = {
  id: "s-1",
  usn: "2082408047",
  first_name: "Aarav",
  middle_name: null,
  last_name: "Sharma",
  full_name: "Aarav Sharma",
  branch_id: "b-208",
  branch: MOCK_BRANCHES[0],
  admission_year: 2024,
  current_academic_year: 2,
  semester: 3,
  section: "A",
  email: "aarav@uni.edu",
  phone: "9876543210",
  is_active: true,
  deactivated_at: null,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
  usn_warnings: [],
};

const MOCK_STATS: StudentStats = {
  total_students: 25,
  active_students: 24,
  inactive_students: 1,
  active_branches: 1,
  admission_years: [2024, 2023],
};

function renderStudentsPage() {
  const client = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <StudentsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("StudentsPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(branchService, "fetchBranches").mockResolvedValue({
      items: MOCK_BRANCHES,
      total: 1,
      page: 1,
      page_size: 200,
      total_pages: 1,
    });
    vi.spyOn(studentService, "fetchStudentStats").mockResolvedValue(MOCK_STATS);
    vi.spyOn(studentService, "fetchStudents").mockResolvedValue({
      items: [MOCK_STUDENT],
      total: 25,
      page: 1,
      page_size: 20,
      total_pages: 2,
    });
  });

  it("renders student list, stats, search, filters, and pagination", async () => {
    renderStudentsPage();

    expect(await screen.findByText("2082408047")).toBeInTheDocument();
    expect(screen.getByText("Aarav Sharma")).toBeInTheDocument();
    expect(screen.getByText("25")).toBeInTheDocument();

    // USN search
    fireEvent.change(screen.getByLabelText("USN Search"), { target: { value: "20824" } });
    await waitFor(() => {
      expect(studentService.fetchStudents).toHaveBeenLastCalledWith(
        expect.objectContaining({ usn: "20824", page: 1 }),
      );
    });

    // Branch filter
    fireEvent.change(screen.getByLabelText("Branch"), { target: { value: "b-208" } });
    await waitFor(() => {
      expect(studentService.fetchStudents).toHaveBeenLastCalledWith(
        expect.objectContaining({ branch_id: "b-208", page: 1 }),
      );
    });

    // Pagination Next button
    fireEvent.click(screen.getByRole("button", { name: /Next/i }));
    await waitFor(() => {
      expect(studentService.fetchStudents).toHaveBeenLastCalledWith(
        expect.objectContaining({ page: 2 }),
      );
    });
  });

  it("supports Add Student and Edit Student dialogs", async () => {
    const createSpy = vi.spyOn(studentService, "createStudent").mockResolvedValue(MOCK_STUDENT);
    const updateSpy = vi.spyOn(studentService, "updateStudent").mockResolvedValue({
      ...MOCK_STUDENT,
      section: "B",
    });

    renderStudentsPage();
    expect(await screen.findByText("2082408047")).toBeInTheDocument();

    // Add Student
    fireEvent.click(screen.getByRole("button", { name: /Add Student/i }));
    fireEvent.change(screen.getByLabelText("USN *"), { target: { value: "2082408099" } });
    fireEvent.change(screen.getByLabelText("First Name *"), { target: { value: "Diya" } });
    fireEvent.change(screen.getByLabelText("Last Name *"), { target: { value: "Verma" } });
    fireEvent.click(screen.getByRole("button", { name: /Create Student/i }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          usn: "2082408099",
          first_name: "Diya",
          last_name: "Verma",
          branch_id: "b-208",
        }),
      );
    });

    // Edit Student
    fireEvent.click(screen.getByLabelText("Edit 2082408047"));
    fireEvent.change(screen.getByLabelText("Section"), { target: { value: "B" } });
    fireEvent.click(screen.getByRole("button", { name: /Save Changes/i }));

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(
        "s-1",
        expect.objectContaining({ section: "B" }),
      );
    });
  });

  it("runs the guided Excel import wizard end-to-end", async () => {
    vi.spyOn(studentImportService, "uploadStudentWorkbook").mockResolvedValue({
      import_id: "imp-1",
      original_filename: "roster.xlsx",
      file_size_bytes: 2048,
      status: "uploaded",
      worksheets: [{ name: "Students", row_count: 1, column_count: 4 }],
      created_at: "2026-12-02T00:00:00Z",
    });
    vi.spyOn(studentImportService, "fetchImportWorksheets").mockResolvedValue({
      import_id: "imp-1",
      original_filename: "roster.xlsx",
      worksheets: [{ name: "Students", row_count: 1, column_count: 4 }],
      selected_worksheet: "Students",
      columns: ["USN", "Full Name", "Branch", "Admission Year"],
      sample_rows: [],
      suggested_mapping: {
        usn: "USN",
        full_name: "Full Name",
        branch: "Branch",
        admission_year: "Admission Year",
      },
    });
    vi.spyOn(studentImportService, "previewStudentImport").mockResolvedValue({
      import_id: "imp-1",
      selected_worksheet: "Students",
      status: "previewed",
      column_mapping: { usn: "USN", full_name: "Full Name", branch: "Branch", admission_year: "Admission Year" },
      summary: {
        total_rows: 1,
        valid_records: 1,
        invalid_records: 0,
        duplicate_usns: 0,
        existing_database_records: 0,
        missing_mandatory_fields: 0,
        unknown_branch_codes: 0,
        usn_parsing_warnings: 0,
      },
      rows: [
        {
          row_number: 2,
          normalized_usn: "2082408048",
          status: "valid_new",
          action_taken: null,
          raw_data: { USN: "2082408048" },
          normalized_data: { full_name: "Rohan Das", branch_code: "208", admission_year: 2024 },
          validation_errors: [],
          warnings: [],
        },
      ],
    });
    vi.spyOn(studentImportService, "commitStudentImport").mockResolvedValue({
      import_id: "imp-1",
      status: "committed",
      policy: "insert_only",
      committed_at: "2026-12-02T00:01:00Z",
      report: {
        total_rows: 1,
        inserted_records: 1,
        updated_records: 0,
        skipped_records: 0,
        failed_records: 0,
        warnings: 0,
      },
      rows: [],
    });

    renderStudentsPage();
    expect(await screen.findByText("2082408047")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Import Excel/i }));
    const fileInput = screen.getByLabelText("Excel workbook file");
    const file = new File(["xlsx"], "roster.xlsx", {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    });
    fireEvent.change(fileInput, { target: { files: [file] } });

    fireEvent.click(screen.getByRole("button", { name: /Upload Workbook/i }));
    expect(await screen.findByLabelText("Select Worksheet *")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Inspect Columns/i }));
    expect(await screen.findByLabelText("USN *")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Run Preview/i }));
    expect(await screen.findByText("2082408048")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Continue to Confirmation/i }));
    fireEvent.click(screen.getByRole("button", { name: /Confirm & Commit Import/i }));

    expect(await screen.findByText(/Import completed under policy/i)).toBeInTheDocument();
  });
});
