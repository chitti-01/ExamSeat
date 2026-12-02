import { apiRequest } from "@/services/apiClient";
import type { Branch, BranchCreateInput, BranchUpdateInput, PaginatedResponse } from "@/types/branch";

export async function fetchBranches(params?: { search?: string; is_active?: boolean; page_size?: number }): Promise<PaginatedResponse<Branch>> {
  const sp = new URLSearchParams();
  if (params?.search) sp.set("search", params.search);
  if (params?.is_active !== undefined) sp.set("is_active", String(params.is_active));
  sp.set("page_size", String(params?.page_size ?? 200));
  const qs = sp.toString();
  return apiRequest<PaginatedResponse<Branch>>(`/api/v1/branches${qs ? `?${qs}` : ""}`);
}

export async function createBranch(payload: BranchCreateInput): Promise<Branch> {
  return apiRequest<Branch>("/api/v1/branches", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateBranch(branchId: string, payload: BranchUpdateInput): Promise<Branch> {
  return apiRequest<Branch>(`/api/v1/branches/${branchId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}
