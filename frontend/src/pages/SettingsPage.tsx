import { History, Settings } from "lucide-react";
import { useQuery } from "@tanstack/react-query";

import { PolicyRulesPanel } from "@/components/allocations/PolicyRulesPanel";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchSystemAuditLogs } from "@/services/authService";

export function SettingsPage() {
  const policyAuditQuery = useQuery({
    queryKey: ["system-audit-logs", "allocation_policy_rule"],
    queryFn: () => fetchSystemAuditLogs({ entity_type: "allocation_policy_rule", page: 1, page_size: 20 }),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-start gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#1e3a5f]/10 text-[#1e3a5f]">
          <Settings className="h-5 w-5" />
        </div>
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Allocation Policies &amp; System Settings
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Inspect confirmed university constraints and configure provisional simulation defaults for unresolved rules V-01..V-10.
          </p>
        </div>
      </div>

      <PolicyRulesPanel />

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <History className="h-4 w-4 text-[#1e3a5f]" />
            <span>Policy Change Audit History</span>
          </CardTitle>
          <CardDescription>
            Every institutional rule adjustment recorded with authenticated operator identity and timestamp.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {policyAuditQuery.isLoading ? (
            <p className="py-6 text-center text-xs text-slate-500">Loading policy change history...</p>
          ) : policyAuditQuery.isError ? (
            <p className="py-6 text-center text-xs text-rose-600">Failed to load policy audit history.</p>
          ) : (policyAuditQuery.data?.items.length ?? 0) === 0 ? (
            <p className="py-6 text-center text-xs text-slate-500">No policy configuration changes recorded yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="py-2 pr-3 font-medium">Timestamp</th>
                    <th className="py-2 pr-3 font-medium">Updated By</th>
                    <th className="py-2 pr-3 font-medium">Rule ID</th>
                    <th className="py-2 pr-3 font-medium">Updated Configuration</th>
                    <th className="py-2 font-medium">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {policyAuditQuery.data?.items.map((log) => (
                    <tr key={log.id}>
                      <td className="py-2 pr-3 text-slate-500">
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                      <td className="py-2 pr-3 font-medium text-slate-900">
                        {log.actor_username} ({log.actor_role ?? "SYSTEM"})
                      </td>
                      <td className="py-2 pr-3">
                        <Badge variant="outline">{log.entity_id ?? "—"}</Badge>
                      </td>
                      <td className="py-2 pr-3 font-mono text-[11px] text-slate-700">
                        {log.new_value ? JSON.stringify(log.new_value) : "—"}
                      </td>
                      <td className="py-2 text-slate-600">{log.reason ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
