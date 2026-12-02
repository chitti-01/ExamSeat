import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AllocationDetailPage } from "@/pages/AllocationDetailPage";
import { ArrangementsPage } from "@/pages/ArrangementsPage";
import { NewAllocationPage } from "@/pages/NewAllocationPage";
import * as allocationService from "@/services/allocationService";
import * as blockService from "@/services/blockService";
import * as examinationService from "@/services/examinationService";
import * as roomService from "@/services/roomService";
import type {
  AllocationPolicyRule,
  AllocationPreviewResponse,
  AllocationReadinessResponse,
  AllocationStats,
  RoomAllocationView,
  SeatingAllocationDetail,
} from "@/types/allocation";

const MOCK_STATS: AllocationStats = {
  total_allocations: 1,
  active_allocations: 1,
  provisional_allocations: 1,
  approved_allocations: 0,
  total_assigned_students: 2,
  open_conflicts: 1,
};

const MOCK_RULE: AllocationPolicyRule = {
  id: "rule-uuid-v05",
  rule_id: "V-05",
  rule_name: "Elective Overflow Handling",
  classification: "UNRESOLVED",
  configured_value: { default_provisional: "report_conflict" },
  description: "Defines elective overflow handling.",
  confirmation_status: "pending_university_review",
  source_or_justification: "Unresolved V-05",
  is_active: true,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
};

const MOCK_ROOM_VIEW: RoomAllocationView = {
  room_id: "room-1",
  block_id: "block-1",
  block_code: "BLK-A",
  block_name: "Main Block",
  room_number: "101",
  room_name: "Hall 101",
  floor_number: 1,
  room_type: "classroom",
  capacity: 2,
  occupied_seats: 2,
  empty_seats: 0,
  reserved_seats: 0,
  inactive_seats: 0,
  subject_distribution: { CS501: 2 },
  elective_group_distribution: {},
  benches: [
    {
      bench_id: "bench-1",
      bench_number: "B1",
      bench_type: "two_seater",
      seat_count: 2,
      row_number: 1,
      column_number: 1,
      bench_is_active: true,
      occupied_count: 2,
      active_seat_count: 2,
      seat_slots: [
        {
          seat_position_id: "seat-1",
          position_index: 1,
          position_label: "LEFT",
          seat_number: "B1-S1",
          seat_is_active: true,
          is_reserved: false,
          is_occupied: true,
          assignment_id: "assign-1",
          assignment_status: "assigned",
          assignment_order: 1,
          seat_role_hint: "neutral",
          is_manual_override: false,
          has_conflict: false,
          student_id: "st-1",
          student_usn: "2082408047",
          student_full_name: "Asha Rao",
          branch_code: "208",
          branch_name: "Computer Science",
          semester: 5,
          admission_year: 2024,
          examination_subject_id: "map-1",
          subject_code: "CS501",
          subject_name: "Algorithms",
          subject_category: "regular",
        },
        {
          seat_position_id: "seat-2",
          position_index: 2,
          position_label: "RIGHT",
          seat_number: "B1-S2",
          seat_is_active: true,
          is_reserved: false,
          is_occupied: true,
          assignment_id: "assign-2",
          assignment_status: "assigned",
          assignment_order: 2,
          seat_role_hint: "neutral",
          is_manual_override: false,
          has_conflict: false,
          student_id: "st-2",
          student_usn: "2082408048",
          student_full_name: "Bharat Nair",
          branch_code: "208",
          branch_name: "Computer Science",
          semester: 5,
          admission_year: 2024,
          examination_subject_id: "map-1",
          subject_code: "CS501",
          subject_name: "Algorithms",
          subject_category: "regular",
        },
      ],
    },
  ],
};

const MOCK_DETAIL: SeatingAllocationDetail = {
  id: "alloc-1",
  examination_session_id: "sess-1",
  examination_id: "exam-1",
  examination_code: "SEE-2026",
  examination_name: "Semester End Exam Dec 2026",
  session_name: "Forenoon",
  exam_date: "2026-12-11",
  start_time: "09:30:00",
  end_time: "12:30:00",
  allocation_name: "SEE-2026 FN Regular v1",
  allocation_type: "regular",
  version_number: 1,
  supersedes_allocation_id: null,
  status: "REVIEW_REQUIRED",
  policy_snapshot: { traversal_order: "row_major" },
  provisional_label: "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED",
  total_students: 2,
  allocated_students: 2,
  unallocated_students: 0,
  total_available_seats: 2,
  total_rooms_used: 1,
  conflict_count: 1,
  open_conflict_count: 1,
  is_provisional: true,
  created_by: "administrator",
  approved_by: null,
  approved_at: null,
  notes: null,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
  occupied_seats: 2,
  empty_seats: 0,
  rule_compliance_status: "PROVISIONAL_REQUIRES_UNIVERSITY_REVIEW",
  unresolved_dependencies: [
    {
      rule_id: "V-07",
      rule_name: "Bench Traversal",
      classification: "UNRESOLVED",
      provisional_value: "row_major",
      why_it_matters: "Defines seat ordering.",
      affected_student_count: 2,
      affected_room_count: 1,
      affected_bench_count: 1,
    },
  ],
  elective_groups: [],
  conflicts: [
    {
      id: "conf-1",
      allocation_id: "alloc-1",
      conflict_code: "UNRESOLVED_RULE_V_07",
      severity: "INFORMATIONAL",
      rule_id: "V-07",
      message: "Provisional run uses row_major traversal.",
      recommended_resolution: "Confirm V-07.",
      affected_student_ids: [],
      affected_room_ids: ["room-1"],
      affected_seat_ids: [],
      resolution_status: "open",
    },
  ],
};

function renderWithClient(ui: React.ReactElement, initialEntries = ["/"]) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("Phase 4 Seating Allocation UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(allocationService, "fetchAllocationStats").mockResolvedValue(MOCK_STATS);
    vi.spyOn(allocationService, "fetchAllocations").mockResolvedValue({
      items: [MOCK_DETAIL],
      total: 1,
      page: 1,
      page_size: 50,
      total_pages: 1,
    });
    vi.spyOn(allocationService, "fetchAllocationPolicies").mockResolvedValue([MOCK_RULE]);
    vi.spyOn(allocationService, "fetchAllocationDetail").mockResolvedValue(MOCK_DETAIL);
    vi.spyOn(allocationService, "fetchAllocationRooms").mockResolvedValue([MOCK_ROOM_VIEW]);
    vi.spyOn(allocationService, "fetchUnallocatedStudents").mockResolvedValue([]);
    vi.spyOn(allocationService, "fetchAllocationConflicts").mockResolvedValue(MOCK_DETAIL.conflicts);
    vi.spyOn(allocationService, "fetchAllocationAudit").mockResolvedValue([]);
  });

  it("renders arrangements dashboard with provisional badge", async () => {
    renderWithClient(<ArrangementsPage />);

    expect(await screen.findByText("SEE-2026 FN Regular v1")).toBeInTheDocument();
    expect(screen.getByText("Provisional")).toBeInTheDocument();
    expect(screen.getAllByText("REVIEW_REQUIRED").length).toBeGreaterThanOrEqual(2);
  });

  it("renders allocation detail room visualizer and seat inspector", async () => {
    renderWithClient(
      <Routes>
        <Route path="/allocations/:id/rooms" element={<AllocationDetailPage initialTab="rooms" />} />
      </Routes>,
      ["/allocations/alloc-1/rooms"],
    );

    expect(await screen.findByText(/PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED/)).toBeInTheDocument();
    expect(await screen.findByText("2082408047")).toBeInTheDocument();

    fireEvent.click(screen.getByText("2082408047"));
    expect(await screen.findByText("Asha Rao")).toBeInTheDocument();
    expect(screen.getByLabelText("Mandatory Audit Reason")).toBeInTheDocument();
  });

  it("runs allocation wizard through readiness and preview", async () => {
    vi.spyOn(examinationService, "fetchExaminations").mockResolvedValue({
      items: [
        {
          id: "exam-1",
          code: "SEE-2026",
          name: "Semester End Exam Dec 2026",
          exam_type: "see",
          academic_year: "2026-2027",
          semester: 5,
          start_date: "2026-12-10",
          end_date: "2026-12-20",
          description: null,
          status: "scheduled",
          is_active: true,
          archived_at: null,
          session_count: 1,
          subject_count: 1,
          eligible_student_count: 2,
          created_at: "2026-12-02T00:00:00Z",
          updated_at: "2026-12-02T00:00:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 100,
      total_pages: 1,
    });
    vi.spyOn(examinationService, "fetchExamSessions").mockResolvedValue([
      {
        id: "sess-1",
        examination_id: "exam-1",
        exam_date: "2026-12-11",
        session_name: "Forenoon",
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
      },
    ]);
    vi.spyOn(blockService, "fetchBlocks").mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 100,
      total_pages: 1,
    });
    vi.spyOn(roomService, "fetchRooms").mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 200,
      total_pages: 1,
    });

    const readinessMock: AllocationReadinessResponse = {
      examination_session_id: "sess-1",
      examination_id: "exam-1",
      examination_code: "SEE-2026",
      examination_name: "Semester End Exam Dec 2026",
      session_name: "Forenoon",
      exam_date: "2026-12-11",
      start_time: "09:30:00",
      end_time: "12:30:00",
      allocation_type: "combined",
      is_ready: true,
      has_existing_allocations: false,
      existing_allocation_count: 0,
      latest_version_number: null,
      total_eligible_records: 2,
      unique_eligible_students: 2,
      regular_candidate_count: 2,
      elective_candidate_count: 0,
      ungrouped_elective_count: 0,
      duplicate_eligibility_student_count: 0,
      active_room_count: 1,
      total_available_seats: 2,
      reserved_seat_count: 0,
      is_provisional: true,
      provisional_label: "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED",
      unresolved_dependencies: MOCK_DETAIL.unresolved_dependencies,
      warnings: [],
      blocking_issues: [],
    };
    const previewMock: AllocationPreviewResponse = {
      examination_session_id: "sess-1",
      examination_id: "exam-1",
      examination_code: "SEE-2026",
      examination_name: "Semester End Exam Dec 2026",
      session_name: "Forenoon",
      exam_date: "2026-12-11",
      start_time: "09:30:00",
      end_time: "12:30:00",
      allocation_type: "combined",
      total_eligible_students: 2,
      allocated_students: 2,
      unallocated_students: 0,
      total_available_seats: 2,
      occupied_seats: 2,
      empty_seats: 0,
      reserved_seats: 0,
      total_rooms_used: 1,
      conflict_count: 1,
      is_provisional: true,
      provisional_label: "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED",
      rule_compliance_status: "PROVISIONAL_REQUIRES_UNIVERSITY_REVIEW",
      policy_snapshot: {},
      unresolved_dependencies: MOCK_DETAIL.unresolved_dependencies,
      elective_groups: [],
      rooms: [MOCK_ROOM_VIEW],
      unallocated_list: [],
      conflicts: MOCK_DETAIL.conflicts,
    };

    vi.spyOn(allocationService, "checkAllocationReadiness").mockResolvedValue(readinessMock);
    const previewSpy = vi.spyOn(allocationService, "generateAllocationPreview").mockResolvedValue(previewMock);

    renderWithClient(<NewAllocationPage />);

    const examSelect = await screen.findByLabelText("Examination");
    await waitFor(() => expect(examSelect.querySelectorAll("option").length).toBeGreaterThan(1));
    fireEvent.change(examSelect, { target: { value: "exam-1" } });

    const sessionSelect = await screen.findByLabelText("Examination Session");
    await waitFor(() => expect(sessionSelect.querySelectorAll("option").length).toBeGreaterThan(1));
    fireEvent.change(sessionSelect, { target: { value: "sess-1" } });

    fireEvent.click(screen.getByText("Continue to Type & Readiness"));
    await screen.findByText("Ready to Preview");

    fireEvent.click(screen.getByText("Continue to Blocks & Rooms"));
    fireEvent.click(screen.getByText("Continue to Policies & Unresolved Rules"));
    fireEvent.click(screen.getByText("Generate Non-Persisting Preview"));

    await waitFor(() => expect(previewSpy).toHaveBeenCalledTimes(1));
    expect(await screen.findByText("Commit Versioned Allocation to Database")).toBeInTheDocument();
  });
});
