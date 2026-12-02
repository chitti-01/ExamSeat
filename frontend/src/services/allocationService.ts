import { apiRequest } from "@/services/apiClient";
import type {
  AllocationAuditLog,
  AllocationConflict,
  AllocationCreateRequest,
  AllocationPolicyRule,
  AllocationPolicyRuleUpdateInput,
  AllocationPreviewRequest,
  AllocationPreviewResponse,
  AllocationQueryParams,
  AllocationReadinessRequest,
  AllocationReadinessResponse,
  AllocationStats,
  AllocationStatus,
  ConflictResolutionStatus,
  ProvisionalPolicyOptions,
  RoomAllocationView,
  SeatingAllocationDetail,
  SeatingAllocationSummary,
  UnallocatedStudent,
} from "@/types/allocation";
import type { PaginatedResponse } from "@/types/branch";

export async function fetchAllocationPolicies(): Promise<AllocationPolicyRule[]> {
  return apiRequest<AllocationPolicyRule[]>("/api/v1/allocation-policies");
}

export async function updateAllocationPolicy(
  ruleId: string,
  payload: AllocationPolicyRuleUpdateInput,
): Promise<AllocationPolicyRule> {
  return apiRequest<AllocationPolicyRule>(`/api/v1/allocation-policies/${encodeURIComponent(ruleId)}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function fetchAllocationStats(): Promise<AllocationStats> {
  return apiRequest<AllocationStats>("/api/v1/allocations/stats");
}

export async function checkAllocationReadiness(
  payload: AllocationReadinessRequest,
): Promise<AllocationReadinessResponse> {
  return apiRequest<AllocationReadinessResponse>("/api/v1/allocations/readiness", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function generateAllocationPreview(
  payload: AllocationPreviewRequest,
): Promise<AllocationPreviewResponse> {
  return apiRequest<AllocationPreviewResponse>("/api/v1/allocations/preview", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function createAllocation(payload: AllocationCreateRequest): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>("/api/v1/allocations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchAllocations(
  params: AllocationQueryParams = {},
): Promise<PaginatedResponse<SeatingAllocationSummary>> {
  const sp = new URLSearchParams();
  if (params.examination_id) sp.set("examination_id", params.examination_id);
  if (params.examination_session_id) sp.set("examination_session_id", params.examination_session_id);
  if (params.allocation_type) sp.set("allocation_type", params.allocation_type);
  if (params.status) sp.set("status", params.status);
  if (params.page !== undefined) sp.set("page", String(params.page));
  sp.set("page_size", String(params.page_size ?? 20));
  const qs = sp.toString();
  return apiRequest<PaginatedResponse<SeatingAllocationSummary>>(`/api/v1/allocations${qs ? `?${qs}` : ""}`);
}

export async function fetchAllocationDetail(allocationId: string): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}`);
}

export async function fetchAllocationRooms(
  allocationId: string,
  includeEmptyRooms = true,
): Promise<RoomAllocationView[]> {
  return apiRequest<RoomAllocationView[]>(
    `/api/v1/allocations/${allocationId}/rooms?include_empty_rooms=${String(includeEmptyRooms)}`,
  );
}

export async function fetchUnallocatedStudents(allocationId: string): Promise<UnallocatedStudent[]> {
  return apiRequest<UnallocatedStudent[]>(`/api/v1/allocations/${allocationId}/unallocated`);
}

export async function fetchAllocationConflicts(
  allocationId: string,
  filters: { severity?: string; rule_id?: string; resolution_status?: string } = {},
): Promise<AllocationConflict[]> {
  const sp = new URLSearchParams();
  if (filters.severity) sp.set("severity", filters.severity);
  if (filters.rule_id) sp.set("rule_id", filters.rule_id);
  if (filters.resolution_status) sp.set("resolution_status", filters.resolution_status);
  const qs = sp.toString();
  return apiRequest<AllocationConflict[]>(`/api/v1/allocations/${allocationId}/conflicts${qs ? `?${qs}` : ""}`);
}

export async function updateAllocationConflict(
  allocationId: string,
  conflictId: string,
  payload: { resolution_status: ConflictResolutionStatus; resolution_notes?: string | null; performed_by?: string },
): Promise<AllocationConflict> {
  return apiRequest<AllocationConflict>(`/api/v1/allocations/${allocationId}/conflicts/${conflictId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function commitAllocation(
  allocationId: string,
  payload: { performed_by?: string; notes?: string | null } = {},
): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}/commit`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateAllocationStatus(
  allocationId: string,
  payload: { status: AllocationStatus; performed_by?: string; reason?: string | null },
): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}/status`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function approveAllocation(
  allocationId: string,
  payload: { acknowledge_provisional?: boolean; reason?: string | null },
): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}/approve`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function publishAllocation(
  allocationId: string,
  payload: { reason?: string | null },
): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}/publish`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function regenerateAllocation(
  allocationId: string,
  payload: {
    allocation_name?: string | null;
    room_ids?: string[] | null;
    block_ids?: string[] | null;
    policy_options?: ProvisionalPolicyOptions | null;
    performed_by?: string;
    reason?: string | null;
    commit_immediately?: boolean;
  },
): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}/regenerate`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function addManualAssignment(
  allocationId: string,
  payload: {
    student_id: string;
    examination_subject_id: string;
    seat_position_id: string;
    reason: string;
    performed_by?: string;
  },
): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}/assignments`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function moveManualAssignment(
  allocationId: string,
  assignmentId: string,
  payload: { target_seat_position_id: string; reason: string; performed_by?: string },
): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}/assignments/${assignmentId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function removeManualAssignment(
  allocationId: string,
  assignmentId: string,
  payload: { reason: string; performed_by?: string },
): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}/assignments/${assignmentId}`, {
    method: "DELETE",
    body: JSON.stringify(payload),
  });
}

export async function swapAssignments(
  allocationId: string,
  payload: { assignment_a_id: string; assignment_b_id: string; reason: string; performed_by?: string },
): Promise<SeatingAllocationDetail> {
  return apiRequest<SeatingAllocationDetail>(`/api/v1/allocations/${allocationId}/swap`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchAllocationAudit(allocationId: string): Promise<AllocationAuditLog[]> {
  return apiRequest<AllocationAuditLog[]>(`/api/v1/allocations/${allocationId}/audit`);
}
