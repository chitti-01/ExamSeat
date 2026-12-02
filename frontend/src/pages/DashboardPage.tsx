import {
  Activity,
  Building2,
  CalendarDays,
  CheckCircle2,
  Database,
  Info,
  RefreshCw,
  TableProperties,
  Users,
} from "lucide-react";

import { StatCard } from "@/components/layout/StatCard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { useAllocationStats } from "@/hooks/useAllocations";
import { useExaminationStats } from "@/hooks/useExaminations";
import { useApiHealth, useDatabaseHealth } from "@/hooks/useHealth";
import { useRoomStats } from "@/hooks/useRooms";
import { useStudentStats } from "@/hooks/useStudents";
import { getApiBaseUrl } from "@/services/healthService";

const PHASE_WORKFLOW_ITEMS = [
  {
    phase: "Phase 1 (Complete)",
    title: "Foundation, Health API & Dashboard Shell",
    status: "Done",
    detail: "FastAPI core, PostgreSQL Docker Compose, Alembic baseline, and React admin layout.",
  },
  {
    phase: "Phase 2 (Complete)",
    title: "Student Master & Guided Excel Import",
    status: "Done",
    detail: "Reusable student registry, configurable branches, USN parser, and Excel import wizard.",
  },
  {
    phase: "Phase 3A (Complete)",
    title: "Blocks, Rooms & Physical Bench Layouts",
    status: "Done",
    detail: "Campus blocks, examination halls, mixed 3-seater/2-seater layout editor, and live capacity.",
  },
  {
    phase: "Phase 3B (Complete)",
    title: "Examinations, Subjects & Student Eligibility",
    status: "Done",
    detail: "Examinations, sessions, reusable subjects, eligibility Excel imports, and elective groups.",
  },
  {
    phase: "Phase 4 (Active)",
    title: "Deterministic Seating Allocation Engine & Preview",
    status: "Done",
    detail: "Regular/elective seating engine, policy governance (V-01..V-10), previews, conflicts, and audit logs.",
  },
  {
    phase: "Phase 5",
    title: "Official Excel & PDF Exports",
    status: "Planned",
    detail: "University-approved Excel (OpenPyXL) and PDF (ReportLab) seating notices after V-10 sign-off.",
  },
] as const;

export function DashboardPage() {
  const apiHealth = useApiHealth();
  const dbHealth = useDatabaseHealth();
  const studentStats = useStudentStats();
  const roomStats = useRoomStats();
  const examStats = useExaminationStats();
  const allocationStats = useAllocationStats();

  const handleRefreshHealth = () => {
    void apiHealth.refetch();
    void dbHealth.refetch();
    void studentStats.refetch();
    void roomStats.refetch();
    void examStats.refetch();
    void allocationStats.refetch();
  };

  const apiConnected = apiHealth.isSuccess && apiHealth.data.status === "ok";
  const dbConnected = dbHealth.isSuccess && dbHealth.data.database === "connected";
  const hasLiveStudentCount = studentStats.isSuccess;
  const hasLiveRoomStats = roomStats.isSuccess;
  const hasLiveExamStats = examStats.isSuccess;
  const hasLiveAllocationStats = allocationStats.isSuccess;

  const statCards = [
    {
      title: "Total Students",
      value: hasLiveStudentCount ? studentStats.data.total_students.toLocaleString() : "—",
      helperText: hasLiveStudentCount
        ? `${studentStats.data.active_students} active across ${studentStats.data.active_branches} configured branch(es).`
        : "Connect to the API/database to display live student master counts.",
      icon: Users,
      isPlaceholder: !hasLiveStudentCount,
    },
    {
      title: "Available Rooms",
      value: hasLiveRoomStats ? roomStats.data.active_rooms.toLocaleString() : "—",
      helperText: hasLiveRoomStats
        ? `${roomStats.data.total_calculated_capacity.toLocaleString()} calculated active seats across ${roomStats.data.total_benches} benches.`
        : "Connect to the API/database to display configured examination rooms.",
      icon: Building2,
      isPlaceholder: !hasLiveRoomStats,
    },
    {
      title: "Upcoming Examinations",
      value: hasLiveExamStats ? examStats.data.upcoming_examinations.toLocaleString() : "—",
      helperText: hasLiveExamStats
        ? `${examStats.data.active_sessions} active sessions · ${examStats.data.eligible_student_count} eligible registrations · ${examStats.data.pending_imports} pending / ${examStats.data.failed_imports} error imports.`
        : "Connect to the API/database to display examination statistics.",
      icon: CalendarDays,
      isPlaceholder: !hasLiveExamStats,
    },
    {
      title: "Generated Seating Plans",
      value: hasLiveAllocationStats ? allocationStats.data.active_allocations.toLocaleString() : "—",
      helperText: hasLiveAllocationStats
        ? `${allocationStats.data.total_assigned_students.toLocaleString()} assigned seats · ${allocationStats.data.provisional_allocations} provisional · ${allocationStats.data.open_conflicts} open conflict(s).`
        : "Connect to the API/database to display generated seating allocation runs.",
      icon: TableProperties,
      isPlaceholder: !hasLiveAllocationStats,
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
            Centralized workspace for university examination seating preparation and verification.
          </p>
        </div>

        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={handleRefreshHealth}
          disabled={apiHealth.isFetching || dbHealth.isFetching}
        >
          <RefreshCw className={`h-4 w-4 ${apiHealth.isFetching || dbHealth.isFetching ? "animate-spin" : ""}`} />
          <span>Refresh Health</span>
        </Button>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#1e3a5f]" />
        <div className="text-xs leading-relaxed text-slate-600">
          <span className="font-semibold text-slate-800">Phase 4 Active:</span> Student Management, Blocks &amp;
          Rooms, Examinations &amp; Eligibility, and Deterministic Seating Allocations with Preview &amp; Audit Trail are active. Official PDF/Excel exports arrive in Phase 5 after university template sign-off (V-10).
        </div>
      </div>

      <section aria-label="Dashboard Placeholder Statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {statCards.map((stat) => (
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

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <Activity className="h-5 w-5 text-[#1e3a5f]" />
                <CardTitle>System Connectivity &amp; Health</CardTitle>
              </div>
              <Badge variant={apiConnected && dbConnected ? "success" : apiConnected ? "warning" : "outline"}>
                {apiConnected && dbConnected
                  ? "All Systems Operational"
                  : apiConnected
                    ? "Partial Connectivity"
                    : "Standalone Frontend Mode"}
              </Badge>
            </div>
            <CardDescription>
              Live verification against <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">{getApiBaseUrl()}</code>
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-4">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className={`h-4 w-4 ${apiConnected ? "text-emerald-600" : "text-slate-400"}`} />
                  <span className="text-sm font-medium text-slate-800">FastAPI Service (/api/v1/health)</span>
                </div>
                <Badge variant={apiHealth.isLoading ? "outline" : apiConnected ? "success" : "destructive"}>
                  {apiHealth.isLoading ? "Checking" : apiConnected ? "Connected" : "Unreachable"}
                </Badge>
              </div>
              <p className="mt-1.5 text-xs text-slate-500">
                {apiConnected
                  ? `${apiHealth.data.service} v${apiHealth.data.version} (${apiHealth.data.environment})`
                  : "Start the FastAPI backend to verify API health endpoints. Frontend runs independently."}
              </p>
            </div>

            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Database className={`h-4 w-4 ${dbConnected ? "text-emerald-600" : "text-slate-400"}`} />
                  <span className="text-sm font-medium text-slate-800">PostgreSQL (/api/v1/health/database)</span>
                </div>
                <Badge variant={dbHealth.isLoading ? "outline" : dbConnected ? "success" : "warning"}>
                  {dbHealth.isLoading ? "Checking" : dbConnected ? "Connected" : "Disconnected"}
                </Badge>
              </div>
              <p className="mt-1.5 text-xs text-slate-500">
                {dbConnected
                  ? `PostgreSQL ${dbHealth.data.server_version ?? ""} · Latency ${dbHealth.data.latency_ms ?? 0} ms`
                  : dbHealth.isSuccess
                    ? dbHealth.data.detail ?? "PostgreSQL is currently unreachable."
                    : "Waiting for backend API availability to query PostgreSQL connectivity."}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Platform Delivery Roadmap</CardTitle>
            <CardDescription>
              Structured progression from Phase 1 infrastructure to automated seating exports.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {PHASE_WORKFLOW_ITEMS.map((item, idx) => (
              <div key={item.phase}>
                <div className="flex items-start justify-between gap-3 py-1">
                  <div className="space-y-0.5">
                    <p className="text-xs font-semibold uppercase tracking-wider text-[#1e3a5f]">{item.phase}</p>
                    <p className="text-sm font-medium text-slate-900">{item.title}</p>
                    <p className="text-xs text-slate-500">{item.detail}</p>
                  </div>
                  <Badge variant={idx <= 4 ? "success" : "outline"} className="shrink-0">
                    {item.status}
                  </Badge>
                </div>
                {idx < PHASE_WORKFLOW_ITEMS.length - 1 ? <Separator className="mt-2" /> : null}
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
