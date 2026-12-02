import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { createBranch, fetchBranches, updateBranch } from "@/services/branchService";
import type { BranchCreateInput, BranchUpdateInput } from "@/types/branch";

export function useBranches(params?: { search?: string; is_active?: boolean }) {
  return useQuery({
    queryKey: ["branches", params ?? {}],
    queryFn: () => fetchBranches(params),
  });
}

export function useCreateBranch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: BranchCreateInput) => createBranch(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["branches"] });
      void queryClient.invalidateQueries({ queryKey: ["students", "stats"] });
    },
  });
}

export function useUpdateBranch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ branchId, payload }: { branchId: string; payload: BranchUpdateInput }) =>
      updateBranch(branchId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["branches"] });
      void queryClient.invalidateQueries({ queryKey: ["students"] });
    },
  });
}
