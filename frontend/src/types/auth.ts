export type UserRole = "SUPER_ADMIN" | "EXAM_CONTROLLER" | "ADMIN" | "INVIGILATOR" | "VIEWER";

export interface AuthUser {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  assigned_room_ids: string[];
  last_login_at: string | null;
  deactivated_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface BootstrapStatus {
  needs_bootstrap: boolean;
  user_count: number;
}

export interface BootstrapAdminInput {
  username: string;
  email: string;
  full_name: string;
  password: string;
}

export interface LoginInput {
  username: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_seconds: number;
  user: AuthUser;
}

export interface UserCreateInput {
  username: string;
  email: string;
  full_name: string;
  password: string;
  role: UserRole;
  assigned_room_ids?: string[];
  is_active?: boolean;
}

export interface UserUpdateInput {
  email?: string;
  full_name?: string;
  role?: UserRole;
  assigned_room_ids?: string[];
  password?: string;
  reason?: string;
}

export interface SystemAuditLogEntry {
  id: string;
  actor_user_id: string | null;
  actor_username: string;
  actor_role: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  old_value: Record<string, unknown> | null;
  new_value: Record<string, unknown> | null;
  reason: string | null;
  ip_address: string | null;
  created_at: string;
}
