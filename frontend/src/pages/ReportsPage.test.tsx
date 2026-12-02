import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ReportsPage } from "@/pages/ReportsPage";
import * as allocationService from "@/services/allocationService";
import * as reportService from "@/services/reportService";
import type { SeatingAllocationSummary } from "@/types/allocation";
import type { GeneratedReport } from "@/types/report";

const MOCK_ALLOCATION: SeatingAllocationSummary = {
  id: "alloc-1",
  examination_session_id: "sess-1",
  examination_id: "exam-1",
  examination_code: "END-2026",
  examination_name: "Semester End Exam",
  session_name: "Morning",
  exam_date: "2026-12-10",
  start_time: "09:00:00",
  end_time: "12:00:00",
  allocation_name: "Main Run v1",
  allocation_type: "regular",
  version_number: 1,
  supersedes_allocation_id: null,
  status: "PUBLISHED",
  policy_snapshot: {},
  provisional_label: "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED",
  total_students: 60,
  allocated_students: 60,
  unallocated_students: 0,
  total_available_seats: 72,
  total_rooms_used: 2,
  conflict_count: 0,
  open_conflict_count: 0,
  is_provisional: true,
  created_by: "coe",
  approved_by: "coe",
  approved_at: "2026-12-02T09:00:00Z",
  published_by: "coe",
  published_at: "2026-12-02T10:00:00Z",
  notes: null,
  created_at: "2026-12-02T08:00:00Z",
  updated_at: "2026-12-02T10:00:00Z",
};

const MOCK_REPORT: GeneratedReport = {
  id: "rep-1",
  allocation_id: "alloc-1",
  examination_id: "exam-1",
  examination_session_id: "sess-1",
  report_type: "room_seating_pdf",
  file_format: "pdf",
  file_name: "room_seating_v1.pdf",
  file_size_bytes: 12450,
  row_count: 60,
  room_id: null,
  student_id: null,
  orientation: "landscape",
  is_provisional: true,
  provisional_label: "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED",
  allocation_version: 1,
  allocation_status: "PUBLISHED",
  institution_name: "ExamSeat University",
  status: "ready",
  generated_by_user_id: "u1",
  generated_by_username: "coe",
  created_at: "2026-12-02T10:05:00Z",
  updated_at: "2026-12-02T10:05:00Z",
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <ReportsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("ReportsPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(allocationService, "fetchAllocations").mockResolvedValue({
      items: [MOCK_ALLOCATION],
      total: 1,
      page: 1,
      page_size: 50,
      total_pages: 1,
    });
    vi.spyOn(allocationService, "fetchAllocationRooms").mockResolvedValue([]);
    vi.spyOn(reportService, "fetchReports").mockResolvedValue({
      items: [MOCK_REPORT],
      total: 1,
      page: 1,
      page_size: 30,
      total_pages: 1,
    });
  });

  it("displays provisional banner, generates a report, and downloads existing report", async () => {
    const genSpy = vi.spyOn(reportService, "generateReport").mockResolvedValue({
      ...MOCK_REPORT,
      id: "rep-2",
      report_type: "master_workbook_xlsx",
      file_format: "xlsx",
      file_name: "master_v1.xlsx",
    });
    const dlSpy = vi.spyOn(reportService, "downloadReportFile").mockResolvedValue({
      blob: new Blob(["%PDF-1.4"]),
      filename: "room_seating_v1.pdf",
    });
    const originalCreateObjectURL = URL.createObjectURL;
    const originalRevokeObjectURL = URL.revokeObjectURL;
    URL.createObjectURL = vi.fn(() => "blob:mock-url");
    URL.revokeObjectURL = vi.fn();

    renderPage();

    await waitFor(() => {
      expect(screen.getByText(/PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED/i)).toBeInTheDocument();
    });
    expect(screen.getByText("room_seating_v1.pdf")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Report Format & Type"), {
      target: { value: "master_workbook_xlsx" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Generate XLSX/i }));

    await waitFor(() => {
      expect(genSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          allocation_id: "alloc-1",
          report_type: "master_workbook_xlsx",
        }),
      );
    });

    fireEvent.click(screen.getByRole("button", { name: /Download/i }));
    await waitFor(() => {
      expect(dlSpy).toHaveBeenCalledWith("rep-1");
    });

    URL.createObjectURL = originalCreateObjectURL;
    URL.revokeObjectURL = originalRevokeObjectURL;
  });
});
