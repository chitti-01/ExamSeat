import { apiRequest } from "@/services/apiClient";
import type {
  AuthUser,
  BootstrapAdminInput,
  BootstrapStatus,
  LoginInput,
  SystemAuditLogEntry,
  TokenResponse,
  UserCreateInput,
  UserUpdateInput,
} from "@/types/auth";
import type { PaginatedResponse } from "@/types/branch";

export async function fetchBootstrapStatus(): Promise<BootstrapStatus> {
  return apiRequest<BootstrapStatus>("/api/v1/auth/bootstrap-status");
}

export async function bootstrapSuperAdmin(payload: BootstrapAdminInput): Promise<TokenResponse> {
  return apiRequest<TokenResponse>("/api/v1/auth/bootstrap", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function loginUser(payload: LoginInput): Promise<TokenResponse> {
  return apiRequest<TokenResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function logoutUser(): Promise<void> {
  await apiRequest<{ detail: string }>("/api/v1/auth/logout", {
    method: "POST",
  });
}

export async function fetchCurrentUser(): Promise<AuthUser> {
  return apiRequest<AuthUser>("/api/v1/auth/me");
}

export async function fetchUsers(params: { search?: string; role?: string; is_active?: boolean } = {}): Promise<AuthUser[]> {
  const sp = new URLSearchParams();
  if (params.search) sp.set("search", params.search);
  if (params.role) sp.set("role", params.role);
  if (params.is_active !== undefined) sp.set("is_active", String(params.is_active));
  const qs = sp.toString();
  return apiRequest<AuthUser[]>(`/api/v1/users${qs ? `?${qs}` : ""}`);
}

export async function createUser(payload: UserCreateInput): Promise<AuthUser> {
  return apiRequest<AuthUser>("/api/v1/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateUser(userId: string, payload: UserUpdateInput): Promise<AuthUser> {
  return apiRequest<AuthUser>(`/api/v1/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function deactivateUser(userId: string, reason?: string): Promise<AuthUser> {
  return apiRequest<AuthUser>(`/api/v1/users/${userId}/deactivate`, {
    method: "POST",
    body: JSON.stringify({ reason: reason || null }),
  });
}

export async function activateUser(userId: string, reason?: string): Promise<AuthUser> {
  return apiRequest<AuthUser>(`/api/v1/users/${userId}/activate`, {
    method: "POST",
    body: JSON.stringify({ reason: reason || null }),
  });
}

export async function fetchSystemAuditLogs(params: {
  action?: string;
  entity_type?: string;
  page?: number;
  page_size?: number;
} = {}): Promise<PaginatedResponse<SystemAuditLogEntry>> {
  const sp = new URLSearchParams();
  if (params.action) sp.set("action", params.action);
  if (params.entity_type) sp.set("entity_type", params.entity_type);
  if (params.page !== undefined) sp.set("page", String(params.page));
  sp.set("page_size", String(params.page_size ?? 50));
  const qs = sp.toString();
  return apiRequest<PaginatedResponse<SystemAuditLogEntry>>(`/api/v1/audit-logs${qs ? `?${qs}` : ""}`);
}
