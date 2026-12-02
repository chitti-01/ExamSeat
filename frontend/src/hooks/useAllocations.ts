import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  addManualAssignment,
  approveAllocation,
  checkAllocationReadiness,
  commitAllocation,
  createAllocation,
  fetchAllocationAudit,
  fetchAllocationConflicts,
  fetchAllocationDetail,
  fetchAllocationPolicies,
  fetchAllocationRooms,
  fetchAllocations,
  fetchAllocationStats,
  fetchUnallocatedStudents,
  generateAllocationPreview,
  moveManualAssignment,
  publishAllocation,
  regenerateAllocation,
  removeManualAssignment,
  swapAssignments,
  updateAllocationConflict,
  updateAllocationPolicy,
  updateAllocationStatus,
} from "@/services/allocationService";
import type {
  AllocationCreateRequest,
  AllocationPolicyRuleUpdateInput,
  AllocationPreviewRequest,
  AllocationQueryParams,
  AllocationReadinessRequest,
  AllocationStatus,
  ConflictResolutionStatus,
  ProvisionalPolicyOptions,
} from "@/types/allocation";

function invalidateAllocationQueries(queryClient: ReturnType<typeof useQueryClient>, allocationId?: string) {
  void queryClient.invalidateQueries({ queryKey: ["allocations"] });
  void queryClient.invalidateQueries({ queryKey: ["allocation-stats"] });
  if (allocationId) {
    void queryClient.invalidateQueries({ queryKey: ["allocation-detail", allocationId] });
    void queryClient.invalidateQueries({ queryKey: ["allocation-rooms", allocationId] });
    void queryClient.invalidateQueries({ queryKey: ["allocation-unallocated", allocationId] });
    void queryClient.invalidateQueries({ queryKey: ["allocation-conflicts", allocationId] });
    void queryClient.invalidateQueries({ queryKey: ["allocation-audit", allocationId] });
  }
}

export function useAllocationPolicies() {
  return useQuery({
    queryKey: ["allocation-policies"],
    queryFn: fetchAllocationPolicies,
  });
}

export function useUpdateAllocationPolicy() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ ruleId, payload }: { ruleId: string; payload: AllocationPolicyRuleUpdateInput }) =>
      updateAllocationPolicy(ruleId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["allocation-policies"] });
    },
  });
}

export function useAllocationStats() {
  return useQuery({
    queryKey: ["allocation-stats"],
    queryFn: fetchAllocationStats,
  });
}

export function useAllocations(params: AllocationQueryParams = {}) {
  return useQuery({
    queryKey: ["allocations", params],
    queryFn: () => fetchAllocations(params),
  });
}

export function useAllocationDetail(allocationId: string | undefined | null) {
  return useQuery({
    queryKey: ["allocation-detail", allocationId],
    queryFn: () => fetchAllocationDetail(allocationId!),
    enabled: Boolean(allocationId),
  });
}

export function useAllocationRooms(allocationId: string | undefined | null, includeEmptyRooms = true) {
  return useQuery({
    queryKey: ["allocation-rooms", allocationId, includeEmptyRooms],
    queryFn: () => fetchAllocationRooms(allocationId!, includeEmptyRooms),
    enabled: Boolean(allocationId),
  });
}

export function useUnallocatedStudents(allocationId: string | undefined | null) {
  return useQuery({
    queryKey: ["allocation-unallocated", allocationId],
    queryFn: () => fetchUnallocatedStudents(allocationId!),
    enabled: Boolean(allocationId),
  });
}

export function useAllocationConflicts(
  allocationId: string | undefined | null,
  filters: { severity?: string; rule_id?: string; resolution_status?: string } = {},
) {
  return useQuery({
    queryKey: ["allocation-conflicts", allocationId, filters],
    queryFn: () => fetchAllocationConflicts(allocationId!, filters),
    enabled: Boolean(allocationId),
  });
}

export function useAllocationAudit(allocationId: string | undefined | null) {
  return useQuery({
    queryKey: ["allocation-audit", allocationId],
    queryFn: () => fetchAllocationAudit(allocationId!),
    enabled: Boolean(allocationId),
  });
}

export function useCheckReadiness() {
  return useMutation({
    mutationFn: (payload: AllocationReadinessRequest) => checkAllocationReadiness(payload),
  });
}

export function useGeneratePreview() {
  return useMutation({
    mutationFn: (payload: AllocationPreviewRequest) => generateAllocationPreview(payload),
  });
}

export function useCreateAllocation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: AllocationCreateRequest) => createAllocation(payload),
    onSuccess: (created) => invalidateAllocationQueries(queryClient, created.id),
  });
}

export function useCommitAllocation(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { performed_by?: string; notes?: string | null }) =>
      commitAllocation(allocationId, payload),
    onSuccess: () => invalidateAllocationQueries(queryClient, allocationId),
  });
}

export function useUpdateAllocationStatus(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { status: AllocationStatus; performed_by?: string; reason?: string | null }) =>
      updateAllocationStatus(allocationId, payload),
    onSuccess: () => invalidateAllocationQueries(queryClient, allocationId),
  });
}

export function useRegenerateAllocation(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      allocation_name?: string | null;
      room_ids?: string[] | null;
      block_ids?: string[] | null;
      policy_options?: ProvisionalPolicyOptions | null;
      performed_by?: string;
      reason?: string | null;
      commit_immediately?: boolean;
    }) => regenerateAllocation(allocationId, payload),
    onSuccess: (created) => {
      invalidateAllocationQueries(queryClient, allocationId);
      invalidateAllocationQueries(queryClient, created.id);
    },
  });
}

export function useUpdateAllocationConflict(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      conflictId,
      payload,
    }: {
      conflictId: string;
      payload: { resolution_status: ConflictResolutionStatus; resolution_notes?: string | null; performed_by?: string };
    }) => updateAllocationConflict(allocationId, conflictId, payload),
    onSuccess: () => invalidateAllocationQueries(queryClient, allocationId),
  });
}

export function useAddManualAssignment(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      student_id: string;
      examination_subject_id: string;
      seat_position_id: string;
      reason: string;
      performed_by?: string;
    }) => addManualAssignment(allocationId, payload),
    onSuccess: () => invalidateAllocationQueries(queryClient, allocationId),
  });
}

export function useMoveManualAssignment(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      assignmentId,
      payload,
    }: {
      assignmentId: string;
      payload: { target_seat_position_id: string; reason: string; performed_by?: string };
    }) => moveManualAssignment(allocationId, assignmentId, payload),
    onSuccess: () => invalidateAllocationQueries(queryClient, allocationId),
  });
}

export function useRemoveManualAssignment(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      assignmentId,
      payload,
    }: {
      assignmentId: string;
      payload: { reason: string; performed_by?: string };
    }) => removeManualAssignment(allocationId, assignmentId, payload),
    onSuccess: () => invalidateAllocationQueries(queryClient, allocationId),
  });
}

export function useSwapAssignments(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { assignment_a_id: string; assignment_b_id: string; reason: string; performed_by?: string }) =>
      swapAssignments(allocationId, payload),
    onSuccess: () => invalidateAllocationQueries(queryClient, allocationId),
  });
}

export function useApproveAllocation(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { acknowledge_provisional?: boolean; reason?: string | null }) =>
      approveAllocation(allocationId, payload),
    onSuccess: () => invalidateAllocationQueries(queryClient, allocationId),
  });
}

export function usePublishAllocation(allocationId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { reason?: string | null }) => publishAllocation(allocationId, payload),
    onSuccess: () => invalidateAllocationQueries(queryClient, allocationId),
  });
}
