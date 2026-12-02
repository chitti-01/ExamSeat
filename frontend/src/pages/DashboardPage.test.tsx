import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DashboardPage } from "@/pages/DashboardPage";
import * as dashboardService from "@/services/dashboardService";
import * as healthService from "@/services/healthService";
import type { DashboardSummary } from "@/types/dashboard";

const MOCK_SUMMARY: DashboardSummary = {
  counts: {
    total_students: 1200,
    active_students: 1185,
    total_branches: 5,
    active_branches: 5,
    total_blocks: 3,
    active_blocks: 3,
    total_rooms: 24,
    active_rooms: 24,
    total_active_seats: 1440,
    total_examinations: 4,
    upcoming_examinations: 2,
    active_sessions: 3,
    eligible_students: 1150,
    allocated_students: 1120,
    unallocated_students: 30,
    allocation_completion_pct: 97.4,
    pending_approvals: 1,
    open_conflicts: 2,
    generated_reports: 9,
  },
  upcoming_sessions: [
    {
      session_id: "s1",
      examination_id: "e1",
      examination_code: "SEM-2026",
      examination_name: "Semester End Exam",
      exam_date: "2026-12-15",
      session_name: "Morning",
      session_type: "FN",
      start_time: "09:00:00",
      end_time: "12:00:00",
      mapped_subjects_count: 4,
      eligible_students_count: 580,
      latest_allocation_status: "REVIEW_REQUIRED",
      is_provisional: true,
    },
  ],
  room_utilization: [
    {
      room_id: "r1",
      block_code: "BLK-A",
      room_number: "101",
      room_name: "Main Hall",
      active_capacity: 60,
      occupied_seats: 54,
      utilization_pct: 90.0,
    },
  ],
  subject_distribution: [
    {
      subject_id: "sub1",
      subject_code: "CS501",
      subject_name: "Algorithms",
      category: "regular",
      eligible_count: 300,
      allocated_count: 295,
    },
  ],
  allocation_status_breakdown: { REVIEW_REQUIRED: 1, PUBLISHED: 2 },
  recent_imports: [
    {
      id: "imp1",
      import_kind: "student",
      filename: "students_2026.xlsx",
      status: "committed",
      total_rows: 1200,
      inserted_count: 1190,
      failed_count: 10,
      created_at: "2026-12-02T09:00:00Z",
    },
  ],
  recent_audit_logs: [],
  open_conflict_highlights: [
    {
      conflict_id: "c1",
      allocation_id: "a1",
      allocation_name: "SEM-2026 v1",
      conflict_code: "CAPACITY_SHORTFALL",
      severity: "HIGH",
      rule_id: "R-03",
      message: "30 candidates remain unallocated in hall BLK-A-102.",
      created_at: "2026-12-02T10:00:00Z",
    },
  ],
};

function renderDashboard() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("DashboardPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(healthService, "fetchApiHealth").mockResolvedValue({
      status: "ok",
      service: "ExamSeat API",
      version: "0.1.0",
      environment: "test",
      api_version: "v1",
      timestamp: "2026-12-02T10:00:00Z",
    });
    vi.spyOn(healthService, "fetchDatabaseHealth").mockResolvedValue({
      status: "ok",
      database: "connected",
      latency_ms: 4.2,
      server_version: "16.16",
      detail: "Connected",
      timestamp: "2026-12-02T10:00:00Z",
    });
  });

  it("renders live operational dashboard metrics, schedules, room utilization, and conflicts", async () => {
    vi.spyOn(dashboardService, "fetchDashboardSummary").mockResolvedValue(MOCK_SUMMARY);

    renderDashboard();

    await waitFor(() => {
      expect(screen.getByText("1,200")).toBeInTheDocument();
    });
    expect(screen.getByText("1,440")).toBeInTheDocument();
    expect(screen.getByText("97.4%")).toBeInTheDocument();
    expect(screen.getByText(/SEM-2026 — Semester End Exam/i)).toBeInTheDocument();
    expect(screen.getByText(/BLK-A-101/i)).toBeInTheDocument();
    expect(screen.getByText(/CS501 · Algorithms/i)).toBeInTheDocument();
    expect(screen.getByText("students_2026.xlsx")).toBeInTheDocument();
    expect(screen.getByText("CAPACITY_SHORTFALL")).toBeInTheDocument();
  });

  it("renders error alert cleanly if summary endpoint fails", async () => {
    vi.spyOn(dashboardService, "fetchDashboardSummary").mockRejectedValue(new Error("Network failure"));

    renderDashboard();

    await waitFor(() => {
      expect(
        screen.getByText(/Failed to load live dashboard metrics from backend/i),
      ).toBeInTheDocument();
    });
  });
});
