import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  createBlock,
  deleteBlock,
  fetchBlockStats,
  fetchBlocks,
  updateBlock,
} from "@/services/blockService";
import type { BlockCreateInput, BlockQueryParams, BlockUpdateInput } from "@/types/block";

export function useBlocks(params: BlockQueryParams = {}) {
  return useQuery({
    queryKey: ["blocks", "list", params],
    queryFn: () => fetchBlocks(params),
  });
}

export function useBlockStats() {
  return useQuery({
    queryKey: ["blocks", "stats"],
    queryFn: fetchBlockStats,
  });
}

export function useCreateBlock() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: BlockCreateInput) => createBlock(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["blocks"] });
    },
  });
}

export function useUpdateBlock() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ blockId, payload }: { blockId: string; payload: BlockUpdateInput }) =>
      updateBlock(blockId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["blocks"] });
      void queryClient.invalidateQueries({ queryKey: ["rooms"] });
    },
  });
}

export function useDeleteBlock() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (blockId: string) => deleteBlock(blockId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["blocks"] });
    },
  });
}
