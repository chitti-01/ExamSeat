import { apiRequest } from "@/services/apiClient";
import type {
  Block,
  BlockCreateInput,
  BlockDeleteResponse,
  BlockQueryParams,
  BlockStats,
  BlockUpdateInput,
} from "@/types/block";
import type { PaginatedResponse } from "@/types/branch";

export async function fetchBlocks(params: BlockQueryParams = {}): Promise<PaginatedResponse<Block>> {
  const sp = new URLSearchParams();
  if (params.search) sp.set("search", params.search);
  if (params.is_active !== undefined) sp.set("is_active", String(params.is_active));
  if (params.page !== undefined) sp.set("page", String(params.page));
  sp.set("page_size", String(params.page_size ?? 50));
  if (params.sort_by) sp.set("sort_by", params.sort_by);
  if (params.sort_order) sp.set("sort_order", params.sort_order);

  const qs = sp.toString();
  return apiRequest<PaginatedResponse<Block>>(`/api/v1/blocks${qs ? `?${qs}` : ""}`);
}

export async function fetchBlockStats(): Promise<BlockStats> {
  return apiRequest<BlockStats>("/api/v1/blocks/stats");
}

export async function createBlock(payload: BlockCreateInput): Promise<Block> {
  return apiRequest<Block>("/api/v1/blocks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateBlock(blockId: string, payload: BlockUpdateInput): Promise<Block> {
  return apiRequest<Block>(`/api/v1/blocks/${blockId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function deleteBlock(blockId: string): Promise<BlockDeleteResponse> {
  return apiRequest<BlockDeleteResponse>(`/api/v1/blocks/${blockId}`, {
    method: "DELETE",
  });
}
