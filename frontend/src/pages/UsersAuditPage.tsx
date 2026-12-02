import { useState } from "react";
import { Shield, UserCheck, UserPlus, UserX } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { useRooms } from "@/hooks/useRooms";
import {
  activateUser,
  createUser,
  deactivateUser,
  fetchSystemAuditLogs,
  fetchUsers,
  updateUser,
} from "@/services/authService";
import type { UserCreateInput, UserRole } from "@/types/auth";

const ROLE_OPTIONS: UserRole[] = [
  "SUPER_ADMIN",
  "EXAM_CONTROLLER",
  "ADMIN",
  "INVIGILATOR",
  "VIEWER",
];

interface UsersAuditPageProps {
  mode?: "all" | "users" | "audit";
}

export function UsersAuditPage({ mode = "all" }: UsersAuditPageProps) {
  const showUsers = mode === "all" || mode === "users";
  const showAudit = mode === "all" || mode === "audit";
  const queryClient = useQueryClient();
  const [roleFilter, setRoleFilter] = useState("");
  const [auditActionFilter, setAuditActionFilter] = useState("");

  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("ADMIN");
  const [assignedRoomIds, setAssignedRoomIds] = useState<string[]>([]);
  const [feedback, setFeedback] = useState<{ kind: "success" | "error"; text: string } | null>(null);

  const usersQuery = useQuery({
    queryKey: ["users", roleFilter],
    queryFn: () => fetchUsers({ role: roleFilter || undefined }),
    enabled: showUsers,
  });

  const auditQuery = useQuery({
    queryKey: ["system-audit-logs", auditActionFilter],
    queryFn: () => fetchSystemAuditLogs({ action: auditActionFilter || undefined, page: 1, page_size: 40 }),
    enabled: showAudit,
  });

  const roomsQuery = useRooms({ page: 1, page_size: 100 });

  const createMutation = useMutation({
    mutationFn: (payload: UserCreateInput) => createUser(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["users"] });
      void queryClient.invalidateQueries({ queryKey: ["system-audit-logs"] });
      setUsername("");
      setFullName("");
      setEmail("");
      setPassword("");
      setAssignedRoomIds([]);
      setFeedback({ kind: "success", text: "User account created and logged to system audit trail." });
    },
    onError: (err) => {
      setFeedback({
        kind: "error",
        text: err instanceof Error ? err.message : "Failed to create user.",
      });
    },
  });

  const toggleStatusMutation = useMutation({
    mutationFn: async ({ userId, isActive }: { userId: string; isActive: boolean }) =>
      isActive ? deactivateUser(userId, "Deactivated via Users & Audit panel") : activateUser(userId, "Reactivated via Users & Audit panel"),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["users"] });
      void queryClient.invalidateQueries({ queryKey: ["system-audit-logs"] });
    },
  });

  const updateRoleMutation = useMutation({
    mutationFn: async ({ userId, nextRole }: { userId: string; nextRole: UserRole }) =>
      updateUser(userId, { role: nextRole, reason: `Role changed to ${nextRole}` }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["users"] });
      void queryClient.invalidateQueries({ queryKey: ["system-audit-logs"] });
    },
  });

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    await createMutation.mutateAsync({
      username: username.trim(),
      full_name: fullName.trim(),
      email: email.trim(),
      password,
      role,
      assigned_room_ids: role === "INVIGILATOR" ? assignedRoomIds : [],
    });
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-slate-900">
          {mode === "audit"
            ? "System Operational Audit Logs"
            : mode === "users"
              ? "User Management & RBAC Roles"
              : "Users, RBAC & System Audit Trail"}
        </h2>
        <p className="text-sm text-slate-500">
          {mode === "audit"
            ? "Review immutable operational audit events across logins, allocations, approvals, reports, and policy edits."
            : "Manage examination office staff roles, invigilator room assignments, and account status."}
        </p>
      </div>

      {feedback ? (
        <div
          role="status"
          className={`rounded-lg border px-4 py-2.5 text-sm ${
            feedback.kind === "success"
              ? "border-emerald-200 bg-emerald-50 text-emerald-800"
              : "border-rose-200 bg-rose-50 text-rose-800"
          }`}
        >
          {feedback.text}
        </div>
      ) : null}

      {showUsers ? (
        <>
          <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <UserPlus className="h-4 w-4 text-[#1e3a5f]" />
            <span>Create Staff User Account</span>
          </CardTitle>
          <CardDescription>
            Assign least-privilege RBAC roles. Invigilators are scoped to their assigned room IDs for hall rosters.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleCreateUser} className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            <div className="space-y-1">
              <label htmlFor="new-username" className="text-xs font-medium text-slate-700">
                Username
              </label>
              <input
                id="new-username"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="exam_admin"
                className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>

            <div className="space-y-1">
              <label htmlFor="new-fullname" className="text-xs font-medium text-slate-700">
                Full Name
              </label>
              <input
                id="new-fullname"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Examination Coordinator"
                className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>

            <div className="space-y-1">
              <label htmlFor="new-email" className="text-xs font-medium text-slate-700">
                Email
              </label>
              <input
                id="new-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="coord@university.edu"
                className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>

            <div className="space-y-1">
              <label htmlFor="new-password" className="text-xs font-medium text-slate-700">
                Initial Password
              </label>
              <input
                id="new-password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 chars (letters + numbers)"
                className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              <p className="text-[11px] text-slate-500">Min 8 characters, at least 1 letter and 1 number.</p>
            </div>

            <div className="space-y-1">
              <label htmlFor="new-role" className="text-xs font-medium text-slate-700">
                Role
              </label>
              <Select
                id="new-role"
                value={role}
                onChange={(e) => setRole(e.target.value as UserRole)}
              >
                {ROLE_OPTIONS.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </Select>
            </div>

            {role === "INVIGILATOR" ? (
              <div className="space-y-1">
                <label htmlFor="new-rooms" className="text-xs font-medium text-slate-700">
                  Assigned Room (IDOR Scope)
                </label>
                <Select
                  id="new-rooms"
                  value={assignedRoomIds[0] ?? ""}
                  onChange={(e) => setAssignedRoomIds(e.target.value ? [e.target.value] : [])}
                >
                  <option value="">None assigned yet</option>
                  {(roomsQuery.data?.items ?? []).map((rm) => (
                    <option key={rm.id} value={rm.id}>
                      {rm.block.code}-{rm.room_number} — {rm.room_name ?? rm.room_number}
                    </option>
                  ))}
                </Select>
              </div>
            ) : null}

            <div className="flex items-end">
              <Button type="submit" disabled={createMutation.isPending}>
                <Shield className="mr-1.5 h-4 w-4" />
                {createMutation.isPending ? "Creating..." : "Create User"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="text-base">Registered RBAC Accounts</CardTitle>
            <CardDescription>Active and deactivated university staff accounts.</CardDescription>
          </div>
          <div className="w-48">
            <Select aria-label="Filter users by role" value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)}>
              <option value="">All Roles</option>
              {ROLE_OPTIONS.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          {usersQuery.isLoading ? (
            <p className="py-6 text-center text-sm text-slate-500">Loading users...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="py-2 pr-3 font-medium">Username / Name</th>
                    <th className="py-2 pr-3 font-medium">Email</th>
                    <th className="py-2 pr-3 font-medium">Role</th>
                    <th className="py-2 pr-3 font-medium">Status</th>
                    <th className="py-2 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(usersQuery.data ?? []).map((u) => (
                    <tr key={u.id}>
                      <td className="py-2.5 pr-3">
                        <div className="font-medium text-slate-900">{u.username}</div>
                        <div className="text-[11px] text-slate-500">{u.full_name}</div>
                      </td>
                      <td className="py-2.5 pr-3 text-slate-600">{u.email}</td>
                      <td className="py-2.5 pr-3">
                        <Select
                          aria-label={`Role for ${u.username}`}
                          value={u.role}
                          onChange={(e) =>
                            void updateRoleMutation.mutateAsync({
                              userId: u.id,
                              nextRole: e.target.value as UserRole,
                            })
                          }
                        >
                          {ROLE_OPTIONS.map((r) => (
                            <option key={r} value={r}>
                              {r}
                            </option>
                          ))}
                        </Select>
                      </td>
                      <td className="py-2.5 pr-3">
                        <Badge variant={u.is_active ? "success" : "outline"}>
                          {u.is_active ? "Active" : "Inactive"}
                        </Badge>
                      </td>
                      <td className="py-2.5 text-right">
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => void toggleStatusMutation.mutateAsync({ userId: u.id, isActive: u.is_active })}
                        >
                          {u.is_active ? (
                            <>
                              <UserX className="mr-1 h-3.5 w-3.5" />
                              Deactivate
                            </>
                          ) : (
                            <>
                              <UserCheck className="mr-1 h-3.5 w-3.5" />
                              Activate
                            </>
                          )}
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
        </>
      ) : null}

      {showAudit ? (
        <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="text-base">System Audit Trail</CardTitle>
            <CardDescription>
              Logins, user changes, imports, room configuration changes, allocation approvals, publications, and report downloads.
            </CardDescription>
          </div>
          <div className="w-56">
            <input
              aria-label="Filter audit logs by action"
              value={auditActionFilter}
              onChange={(e) => setAuditActionFilter(e.target.value)}
              placeholder="Filter action (e.g. REPORT)"
              className="w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs"
            />
          </div>
        </CardHeader>
        <CardContent>
          {auditQuery.isLoading ? (
            <p className="py-6 text-center text-sm text-slate-500">Loading audit logs...</p>
          ) : (auditQuery.data?.items.length ?? 0) === 0 ? (
            <p className="py-6 text-center text-sm text-slate-500">No system audit events recorded yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="py-2 pr-3 font-medium">Timestamp</th>
                    <th className="py-2 pr-3 font-medium">Actor</th>
                    <th className="py-2 pr-3 font-medium">Action</th>
                    <th className="py-2 pr-3 font-medium">Entity</th>
                    <th className="py-2 pr-3 font-medium">Reason</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {auditQuery.data?.items.map((log) => (
                    <tr key={log.id}>
                      <td className="py-2 pr-3 text-slate-500">
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                      <td className="py-2 pr-3 font-medium text-slate-800">
                        {log.actor_username} ({log.actor_role ?? "SYSTEM"})
                      </td>
                      <td className="py-2 pr-3">
                        <Badge variant="outline">{log.action}</Badge>
                      </td>
                      <td className="py-2 pr-3 text-slate-600">{log.entity_type}</td>
                      <td className="py-2 pr-3 text-slate-600">{log.reason ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
      ) : null}
    </div>
  );
}
