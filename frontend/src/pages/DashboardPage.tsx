import {
  Activity,
  AlertTriangle,
  Building2,
  CalendarDays,
  CheckCircle2,
  ClipboardCheck,
  Database,
  FileSpreadsheet,
  History,
  RefreshCw,
  ShieldAlert,
  TableProperties,
  Users,
} from "lucide-react";
import { Link } from "react-router-dom";

import { StatCard } from "@/components/layout/StatCard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useOptionalAuth } from "@/context/AuthContext";
import { useDashboardSummary } from "@/hooks/useDashboard";
import { useApiHealth, useDatabaseHealth } from "@/hooks/useHealth";
import { getApiBaseUrl } from "@/services/healthService";

export function DashboardPage() {
  const auth = useOptionalAuth();
  const apiHealth = useApiHealth();
  const dbHealth = useDatabaseHealth();
  const summaryQuery = useDashboardSummary();

  const handleRefreshAll = () => {
    void apiHealth.refetch();
    void dbHealth.refetch();
    void summaryQuery.refetch();
  };

  const apiConnected = apiHealth.isSuccess && apiHealth.data.status === "ok";
  const dbConnected = dbHealth.isSuccess && dbHealth.data.database === "connected";
  const summary = summaryQuery.data;
  const counts = summary?.counts;
  const isControllerOrSuper =
    !auth?.user || auth.hasRole("SUPER_ADMIN", "EXAM_CONTROLLER");

  const kpiCards = [
    {
      title: "Total Students & Branches",
      value: counts ? counts.total_students.toLocaleString() : "—",
      helperText: counts
        ? `${counts.active_students.toLocaleString()} active across ${counts.active_branches}/${counts.total_branches} branches`
        : "Loading student master counts...",
      icon: Users,
      isPlaceholder: !counts,
    },
    {
      title: "Blocks, Rooms & Active Seats",
      value: counts ? counts.total_active_seats.toLocaleString() : "—",
      helperText: counts
        ? `${counts.active_rooms}/${counts.total_rooms} active rooms across ${counts.active_blocks}/${counts.total_blocks} blocks`
        : "Loading physical capacity...",
      icon: Building2,
      isPlaceholder: !counts,
    },
    {
      title: "Examinations & Sessions",
      value: counts ? counts.upcoming_examinations.toLocaleString() : "—",
      helperText: counts
        ? `${counts.total_examinations} total exams · ${counts.active_sessions} active sessions · ${counts.eligible_students.toLocaleString()} eligible students`
        : "Loading examination schedule...",
      icon: CalendarDays,
      isPlaceholder: !counts,
    },
    {
      title: "Allocation Completion",
      value: counts ? `${counts.allocation_completion_pct.toFixed(1)}%` : "—",
      helperText: counts
        ? `${counts.allocated_students.toLocaleString()} allocated · ${counts.unallocated_students.toLocaleString()} unallocated · ${counts.pending_approvals} pending approval`
        : "Loading seating allocation status...",
      icon: TableProperties,
      isPlaceholder: !counts,
    },
  ] as const;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Examination Administration Dashboard
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Live institutional overview of student rosters, examination halls, seating progress, conflicts, and official exports.
          </p>
        </div>

        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={handleRefreshAll}
          disabled={apiHealth.isFetching || dbHealth.isFetching || summaryQuery.isFetching}
        >
          <RefreshCw
            className={`mr-1.5 h-4 w-4 ${
              apiHealth.isFetching || dbHealth.isFetching || summaryQuery.isFetching ? "animate-spin" : ""
            }`}
          />
          <span>Refresh Dashboard</span>
        </Button>
      </div>

      {summaryQuery.isError ? (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>Failed to load live dashboard metrics from backend. Verify API and PostgreSQL connectivity.</span>
        </div>
      ) : null}

      <section aria-label="Operational KPI Summary" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpiCards.map((stat) => (
          <StatCard
            key={stat.title}
            title={stat.title}
            value={stat.value}
            helperText={stat.helperText}
            icon={stat.icon}
            isPlaceholder={stat.isPlaceholder}
          />
        ))}
      </section>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="flex items-center justify-between p-4">
            <div>
              <p className="text-xs text-slate-500">Pending Approvals</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">
                {counts ? counts.pending_approvals : "—"}
              </p>
            </div>
            <ClipboardCheck className="h-6 w-6 text-[#1e3a5f]" />
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center justify-between p-4">
            <div>
              <p className="text-xs text-slate-500">Open Conflicts</p>
              <p className="mt-1 text-2xl font-bold text-amber-700">
                {counts ? counts.open_conflicts : "—"}
              </p>
            </div>
            <ShieldAlert className="h-6 w-6 text-amber-600" />
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center justify-between p-4">
            <div>
              <p className="text-xs text-slate-500">Generated Official Reports</p>
              <p className="mt-1 text-2xl font-bold text-emerald-700">
                {counts ? counts.generated_reports : "—"}
              </p>
            </div>
            <FileSpreadsheet className="h-6 w-6 text-emerald-600" />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Upcoming Examination Schedule</CardTitle>
            <CardDescription>
              Next active examination sessions with subject mappings and latest seating state.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {summaryQuery.isLoading ? (
              <p className="py-6 text-center text-xs text-slate-500">Loading upcoming sessions...</p>
            ) : (summary?.upcoming_sessions.length ?? 0) === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">No upcoming examination sessions scheduled.</p>
            ) : (
              <div className="space-y-2.5">
                {summary?.upcoming_sessions.map((sess) => (
                  <div
                    key={sess.session_id}
                    className="flex flex-col gap-1.5 rounded-lg border border-slate-200 bg-slate-50 p-3 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div>
                      <p className="text-xs font-semibold text-slate-900">
                        {sess.examination_code} — {sess.examination_name}
                      </p>
                      <p className="text-[11px] text-slate-600">
                        {sess.exam_date} · {sess.session_name} ({sess.session_type}) · {sess.mapped_subjects_count} subject(s) · {sess.eligible_students_count} eligible
                      </p>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Badge variant={sess.latest_allocation_status === "PUBLISHED" ? "success" : "outline"}>
                        {sess.latest_allocation_status ?? "NOT ALLOCATED"}
                      </Badge>
                      {sess.is_provisional ? <Badge variant="warning">Provisional</Badge> : null}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Room Utilization</CardTitle>
            <CardDescription>
              Occupied seats against active calculated room capacity across latest allocations.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {summaryQuery.isLoading ? (
              <p className="py-6 text-center text-xs text-slate-500">Loading room utilization...</p>
            ) : (summary?.room_utilization.length ?? 0) === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">No active rooms configured yet.</p>
            ) : (
              <div className="space-y-3">
                {summary?.room_utilization.map((rm) => (
                  <div key={rm.room_id} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-800">
                        {rm.block_code}-{rm.room_number} {rm.room_name ? `(${rm.room_name})` : ""}
                      </span>
                      <span className="text-slate-600">
                        {rm.occupied_seats}/{rm.active_capacity} seats ({rm.utilization_pct.toFixed(1)}%)
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-[#1e3a5f]"
                        style={{ width: `${Math.min(100, rm.utilization_pct)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Subject-Wise Candidate Distribution</CardTitle>
            <CardDescription>Eligible registrations compared with allocated seat count.</CardDescription>
          </CardHeader>
          <CardContent>
            {(summary?.subject_distribution.length ?? 0) === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">No subject eligibility data available yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th className="py-1.5 pr-3 font-medium">Subject</th>
                      <th className="py-1.5 pr-3 font-medium">Category</th>
                      <th className="py-1.5 pr-3 text-right font-medium">Eligible</th>
                      <th className="py-1.5 text-right font-medium">Allocated</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {summary?.subject_distribution.map((sub) => (
                      <tr key={sub.subject_id}>
                        <td className="py-2 pr-3 font-medium text-slate-900">
                          {sub.subject_code} · {sub.subject_name}
                        </td>
                        <td className="py-2 pr-3">
                          <Badge variant="outline">{sub.category}</Badge>
                        </td>
                        <td className="py-2 pr-3 text-right text-slate-700">{sub.eligible_count}</td>
                        <td className="py-2 text-right font-semibold text-emerald-700">{sub.allocated_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Allocation Status &amp; Conflict Alerts</CardTitle>
            <CardDescription>Lifecycle distribution and open rule/capacity conflicts requiring review.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-2">
              {Object.entries(summary?.allocation_status_breakdown ?? {}).length === 0 ? (
                <p className="text-xs text-slate-500">No allocation runs recorded yet.</p>
              ) : (
                Object.entries(summary?.allocation_status_breakdown ?? {}).map(([st, cnt]) => (
                  <Badge key={st} variant={st === "PUBLISHED" || st === "APPROVED" ? "success" : "outline"}>
                    {st}: {cnt}
                  </Badge>
                ))
              )}
            </div>

            <div className="space-y-2 border-t border-slate-100 pt-3">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Open Conflicts
              </p>
              {(summary?.open_conflict_highlights.length ?? 0) === 0 ? (
                <p className="text-xs text-slate-500">No unresolved allocation conflicts.</p>
              ) : (
                summary?.open_conflict_highlights.map((c) => (
                  <Link
                    key={c.conflict_id}
                    to={`/allocations/${c.allocation_id}/conflicts`}
                    className="block rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs hover:bg-amber-100/70"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-amber-950">{c.conflict_code}</span>
                      <Badge variant="warning">{c.severity}</Badge>
                    </div>
                    <p className="mt-1 text-amber-900">{c.message}</p>
                  </Link>
                ))
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Recent Student &amp; Eligibility Imports</CardTitle>
            <CardDescription>Latest Excel onboarding batches across student master and exam sessions.</CardDescription>
          </CardHeader>
          <CardContent>
            {(summary?.recent_imports.length ?? 0) === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">No Excel import batches recorded yet.</p>
            ) : (
              <div className="space-y-2">
                {summary?.recent_imports.map((imp) => (
                  <div
                    key={`${imp.import_kind}-${imp.id}`}
                    className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 p-2.5 text-xs"
                  >
                    <div>
                      <p className="font-medium text-slate-900">{imp.filename}</p>
                      <p className="text-[11px] text-slate-500">
                        {imp.import_kind.toUpperCase()} · {imp.inserted_count}/{imp.total_rows} inserted · {imp.failed_count} failed
                      </p>
                    </div>
                    <Badge variant={imp.status === "committed" ? "success" : "outline"}>{imp.status}</Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-[#1e3a5f]" />
                <CardTitle className="text-base">System Health &amp; Recent Audit Activity</CardTitle>
              </div>
              <Badge variant={apiConnected && dbConnected ? "success" : apiConnected ? "warning" : "outline"}>
                {apiConnected && dbConnected ? "Operational" : apiConnected ? "DB Issue" : "Offline"}
              </Badge>
            </div>
            <CardDescription>
              API target: <code className="rounded bg-slate-100 px-1 py-0.5 text-[11px]">{getApiBaseUrl()}</code>
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid gap-2 sm:grid-cols-2">
              <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
                <span className="flex items-center gap-1.5 font-medium text-slate-700">
                  <CheckCircle2 className={`h-3.5 w-3.5 ${apiConnected ? "text-emerald-600" : "text-slate-400"}`} />
                  FastAPI
                </span>
                <span>{apiConnected ? "Connected" : "Checking"}</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
                <span className="flex items-center gap-1.5 font-medium text-slate-700">
                  <Database className={`h-3.5 w-3.5 ${dbConnected ? "text-emerald-600" : "text-slate-400"}`} />
                  PostgreSQL
                </span>
                <span>
                  {dbConnected
                    ? `v${dbHealth.data.server_version ?? "16"} (${dbHealth.data.latency_ms ?? 0}ms)`
                    : "Disconnected"}
                </span>
              </div>
            </div>

            {isControllerOrSuper ? (
              <div className="space-y-1.5 border-t border-slate-100 pt-2">
                <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                  <History className="h-3.5 w-3.5 text-[#1e3a5f]" />
                  Recent Operational Audit Trail
                </p>
                {(summary?.recent_audit_logs.length ?? 0) === 0 ? (
                  <p className="text-xs text-slate-500">No system audit logs recorded yet.</p>
                ) : (
                  <div className="space-y-1">
                    {summary?.recent_audit_logs.slice(0, 5).map((log) => (
                      <div key={log.id} className="flex items-center justify-between gap-2 text-[11px] text-slate-600">
                        <span className="truncate">
                          <span className="font-medium text-slate-800">{log.actor_username}</span> · {log.action}
                        </span>
                        <span className="shrink-0 text-slate-400">
                          {new Date(log.created_at).toLocaleTimeString()}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ) : null}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
