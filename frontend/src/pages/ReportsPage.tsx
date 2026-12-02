import { useMemo, useState } from "react";
import { AlertTriangle, Download, FileSpreadsheet, FileText, RefreshCw } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { useOptionalAuth } from "@/context/AuthContext";
import { useAllocationRooms, useAllocations } from "@/hooks/useAllocations";
import { downloadAndSaveReport, useGenerateReport, useReports } from "@/hooks/useReports";
import type { PaperOrientation, ReportType } from "@/types/report";

interface ReportOption {
  value: ReportType;
  label: string;
  format: "PDF" | "XLSX";
  description: string;
  supportsRoomFilter?: boolean;
}

const REPORT_OPTIONS: readonly ReportOption[] = [
  {
    value: "room_seating_pdf",
    label: "Room-Wise Seating Chart (PDF)",
    format: "PDF",
    description: "Bench-by-bench seating notice for display outside examination halls.",
    supportsRoomFilter: true,
  },
  {
    value: "student_slips_pdf",
    label: "Student Seating Slips (PDF)",
    format: "PDF",
    description: "Student USN-wise hall, bench, and seat reference cards.",
  },
  {
    value: "invigilator_report_pdf",
    label: "Invigilator Duty & Attendance Sheet (PDF)",
    format: "PDF",
    description: "Room roster with signature column, attendance box, and absentee counters.",
  },
  {
    value: "master_report_pdf",
    label: "Controller Master Allocation Summary (PDF)",
    format: "PDF",
    description: "Room utilization, department distribution, conflict ledger, and rule notices.",
  },
  {
    value: "unallocated_report_pdf",
    label: "Unallocated / Exception Report (PDF)",
    format: "PDF",
    description: "Unallocated eligible students with exclusion reason codes and open conflicts.",
  },
  {
    value: "master_workbook_xlsx",
    label: "Controller Master Workbook (Excel)",
    format: "XLSX",
    description: "Multi-sheet Excel export (Summary, All Allocations, Room Summary, Branch Breakdown, Conflicts).",
  },
  {
    value: "room_workbook_xlsx",
    label: "Room-Wise Seating Sheets (Excel)",
    format: "XLSX",
    description: "Separate spreadsheet tab per examination hall with text-safe USN formatting.",
    supportsRoomFilter: true,
  },
  {
    value: "student_report_xlsx",
    label: "Student Master Search List (Excel)",
    format: "XLSX",
    description: "USN-sorted student directory for notice boards and student help desks.",
  },
  {
    value: "invigilator_workbook_xlsx",
    label: "Invigilator Attendance Workbook (Excel)",
    format: "XLSX",
    description: "Room rosters with Present/Absent tracking and blank signature columns.",
  },
];

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function ReportsPage() {
  const auth = useOptionalAuth();
  const canGenerate = !auth?.user || auth.hasRole("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR");

  const [selectedExamId, setSelectedExamId] = useState<string>("");
  const [selectedSessionId, setSelectedSessionId] = useState<string>("");
  const [selectedAllocationId, setSelectedAllocationId] = useState<string>("");
  const [reportType, setReportType] = useState<ReportType>("room_seating_pdf");
  const [orientation, setOrientation] = useState<PaperOrientation>("landscape");
  const [roomId, setRoomId] = useState<string>("");
  const [formatFilter, setFormatFilter] = useState<"" | "pdf" | "xlsx">("");
  const [feedback, setFeedback] = useState<{ kind: "success" | "error"; message: string } | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  const allocationsQuery = useAllocations({ page: 1, page_size: 50 });
  const rawAllocations = allocationsQuery.data?.items ?? [];

  const examOptions = useMemo(() => {
    const map = new Map<string, { id: string; code: string; name: string }>();
    for (const a of rawAllocations) {
      if (!map.has(a.examination_id)) {
        map.set(a.examination_id, { id: a.examination_id, code: a.examination_code, name: a.examination_name });
      }
    }
    return Array.from(map.values());
  }, [rawAllocations]);

  const sessionOptions = useMemo(() => {
    const map = new Map<string, { id: string; label: string }>();
    for (const a of rawAllocations) {
      if (selectedExamId && a.examination_id !== selectedExamId) continue;
      if (!map.has(a.examination_session_id)) {
        map.set(a.examination_session_id, {
          id: a.examination_session_id,
          label: `${a.exam_date} · ${a.session_name}`,
        });
      }
    }
    return Array.from(map.values());
  }, [rawAllocations, selectedExamId]);

  const allocations = useMemo(
    () =>
      rawAllocations.filter((a) => {
        if (selectedExamId && a.examination_id !== selectedExamId) return false;
        if (selectedSessionId && a.examination_session_id !== selectedSessionId) return false;
        return true;
      }),
    [rawAllocations, selectedExamId, selectedSessionId],
  );

  const activeAllocationId =
    (selectedAllocationId && allocations.some((a) => a.id === selectedAllocationId)
      ? selectedAllocationId
      : allocations[0]?.id) || "";
  const activeAllocation = useMemo(
    () => allocations.find((item) => item.id === activeAllocationId) ?? null,
    [allocations, activeAllocationId],
  );

  const roomsQuery = useAllocationRooms(activeAllocationId || null, true);
  const reportsQuery = useReports({
    allocation_id: activeAllocationId || undefined,
    file_format: formatFilter || undefined,
    page: 1,
    page_size: 30,
  });

  const generateMutation = useGenerateReport();
  const activeOption = REPORT_OPTIONS.find((opt) => opt.value === reportType) ?? REPORT_OPTIONS[0];

  const handleGenerate = async () => {
    if (!activeAllocationId) {
      setFeedback({ kind: "error", message: "Select a seating allocation run before generating a report." });
      return;
    }
    setFeedback(null);
    try {
      const created = await generateMutation.mutateAsync({
        allocation_id: activeAllocationId,
        report_type: reportType,
        orientation: activeOption.format === "PDF" ? orientation : "portrait",
        room_id: activeOption.supportsRoomFilter && roomId ? roomId : null,
      });
      setFeedback({
        kind: "success",
        message: `Generated ${created.file_name} (${created.row_count} rows, ${formatBytes(created.file_size_bytes)}).`,
      });
    } catch (err) {
      setFeedback({
        kind: "error",
        message: err instanceof Error ? err.message : "Failed to generate report.",
      });
    }
  };

  const handleDownload = async (reportId: string) => {
    setFeedback(null);
    setDownloadingId(reportId);
    try {
      const filename = await downloadAndSaveReport(reportId);
      setFeedback({ kind: "success", message: `Downloaded ${filename}.` });
    } catch (err) {
      setFeedback({
        kind: "error",
        message: err instanceof Error ? err.message : "Failed to download report.",
      });
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Official Seating Reports &amp; Exports
          </h2>
          <p className="text-sm text-slate-500">
            Generate examination notice-board PDFs, student seating slips, invigilator sheets, and controller Excel workbooks.
          </p>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={() => void reportsQuery.refetch()}>
          <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
          Refresh History
        </Button>
      </div>

      {activeAllocation?.is_provisional ? (
        <div className="flex items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <div>
            <p className="font-semibold">
              {activeAllocation.provisional_label ?? "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED"}
            </p>
            <p className="mt-0.5 text-amber-800">
              All generated PDF and Excel exports for this run automatically include prominent provisional banner/watermark notices until V-01 through V-10 university rules are officially confirmed.
            </p>
          </div>
        </div>
      ) : null}

      {feedback ? (
        <div
          role="status"
          className={`rounded-lg border px-4 py-2.5 text-sm ${
            feedback.kind === "success"
              ? "border-emerald-200 bg-emerald-50 text-emerald-800"
              : "border-rose-200 bg-rose-50 text-rose-800"
          }`}
        >
          {feedback.message}
        </div>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Generate Official Report</CardTitle>
          <CardDescription>
            Choose a generated, approved, or published seating allocation run and select the required PDF or Excel format.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            <div className="space-y-1.5">
              <label htmlFor="report-exam" className="text-xs font-medium text-slate-700">
                Examination Filter
              </label>
              <Select
                id="report-exam"
                value={selectedExamId}
                onChange={(e) => {
                  setSelectedExamId(e.target.value);
                  setSelectedSessionId("");
                  setSelectedAllocationId("");
                  setRoomId("");
                }}
              >
                <option value="">All Examinations</option>
                {examOptions.map((ex) => (
                  <option key={ex.id} value={ex.id}>
                    {ex.code} — {ex.name}
                  </option>
                ))}
              </Select>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="report-session" className="text-xs font-medium text-slate-700">
                Session Filter
              </label>
              <Select
                id="report-session"
                value={selectedSessionId}
                onChange={(e) => {
                  setSelectedSessionId(e.target.value);
                  setSelectedAllocationId("");
                  setRoomId("");
                }}
              >
                <option value="">All Sessions</option>
                {sessionOptions.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
              </Select>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="report-allocation" className="text-xs font-medium text-slate-700">
                Seating Allocation Run
              </label>
              <Select
                id="report-allocation"
                value={activeAllocationId}
                onChange={(e) => {
                  setSelectedAllocationId(e.target.value);
                  setRoomId("");
                }}
              >
                {allocations.length === 0 ? (
                  <option value="">No allocations available</option>
                ) : (
                  allocations.map((alloc) => (
                    <option key={alloc.id} value={alloc.id}>
                      {alloc.examination_code} · {alloc.allocation_name} (v{alloc.version_number} · {alloc.status})
                    </option>
                  ))
                )}
              </Select>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="report-type" className="text-xs font-medium text-slate-700">
                Report Format &amp; Type
              </label>
              <Select
                id="report-type"
                value={reportType}
                onChange={(e) => setReportType(e.target.value as ReportType)}
              >
                {REPORT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    [{opt.format}] {opt.label}
                  </option>
                ))}
              </Select>
            </div>

            {activeOption.format === "PDF" ? (
              <div className="space-y-1.5">
                <label htmlFor="report-orientation" className="text-xs font-medium text-slate-700">
                  Page Orientation
                </label>
                <Select
                  id="report-orientation"
                  value={orientation}
                  onChange={(e) => setOrientation(e.target.value as PaperOrientation)}
                >
                  <option value="landscape">A4 Landscape</option>
                  <option value="portrait">A4 Portrait</option>
                </Select>
              </div>
            ) : (
              <div className="space-y-1.5">
                <span className="text-xs font-medium text-slate-700">Workbook Protection</span>
                <div className="rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                  Text-safe USN (@) &amp; frozen headers
                </div>
              </div>
            )}

            {activeOption.supportsRoomFilter ? (
              <div className="space-y-1.5">
                <label htmlFor="report-room" className="text-xs font-medium text-slate-700">
                  Room Filter (Optional)
                </label>
                <Select id="report-room" value={roomId} onChange={(e) => setRoomId(e.target.value)}>
                  <option value="">All Assigned Rooms</option>
                  {(roomsQuery.data ?? []).map((room) => (
                    <option key={room.room_id} value={room.room_id}>
                      {room.block_code}-{room.room_number} ({room.room_name ?? room.room_number})
                    </option>
                  ))}
                </Select>
              </div>
            ) : (
              <div className="space-y-1.5">
                <span className="text-xs font-medium text-slate-700">Scope</span>
                <div className="rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                  Full Examination Session
                </div>
              </div>
            )}
          </div>

          <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs text-slate-600">{activeOption.description}</p>
            <Button
              type="button"
              disabled={!canGenerate || !activeAllocationId || generateMutation.isPending}
              onClick={() => void handleGenerate()}
            >
              {activeOption.format === "PDF" ? (
                <FileText className="mr-1.5 h-4 w-4" />
              ) : (
                <FileSpreadsheet className="mr-1.5 h-4 w-4" />
              )}
              {generateMutation.isPending ? "Generating..." : `Generate ${activeOption.format}`}
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="text-base">Generated Report History</CardTitle>
            <CardDescription>
              Audited archive of PDF and Excel seating exports with one-click file download.
            </CardDescription>
          </div>
          <div className="w-44">
            <Select
              aria-label="Filter report format"
              value={formatFilter}
              onChange={(e) => setFormatFilter(e.target.value as "" | "pdf" | "xlsx")}
            >
              <option value="">All Formats</option>
              <option value="pdf">PDF Only</option>
              <option value="xlsx">Excel Only</option>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          {reportsQuery.isLoading ? (
            <p className="py-8 text-center text-sm text-slate-500">Loading generated reports...</p>
          ) : (reportsQuery.data?.items.length ?? 0) === 0 ? (
            <p className="py-8 text-center text-sm text-slate-500">
              No reports generated for the selected filter yet.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="py-2 pr-3 font-medium">File</th>
                    <th className="py-2 pr-3 font-medium">Type</th>
                    <th className="py-2 pr-3 font-medium">Version / Status</th>
                    <th className="py-2 pr-3 font-medium">Rows / Size</th>
                    <th className="py-2 pr-3 font-medium">Generated By</th>
                    <th className="py-2 text-right font-medium">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {reportsQuery.data?.items.map((rep) => (
                    <tr key={rep.id} className="hover:bg-slate-50">
                      <td className="py-2.5 pr-3 font-medium text-slate-900">
                        <div>{rep.file_name}</div>
                        <div className="text-[11px] text-slate-500">
                          {new Date(rep.created_at).toLocaleString()}
                        </div>
                      </td>
                      <td className="py-2.5 pr-3">
                        <Badge variant={rep.file_format === "pdf" ? "default" : "secondary"}>
                          {rep.file_format.toUpperCase()}
                        </Badge>
                        <span className="ml-1.5 text-slate-600">{rep.report_type}</span>
                      </td>
                      <td className="py-2.5 pr-3">
                        <div className="flex flex-wrap items-center gap-1">
                          <Badge variant="outline">v{rep.allocation_version}</Badge>
                          <Badge variant="outline">{rep.allocation_status}</Badge>
                          {rep.is_provisional ? <Badge variant="warning">Provisional</Badge> : null}
                        </div>
                      </td>
                      <td className="py-2.5 pr-3 text-slate-600">
                        {rep.row_count} rows · {formatBytes(rep.file_size_bytes)}
                      </td>
                      <td className="py-2.5 pr-3 text-slate-600">{rep.generated_by_username}</td>
                      <td className="py-2.5 text-right">
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          disabled={downloadingId === rep.id}
                          onClick={() => void handleDownload(rep.id)}
                        >
                          <Download className="mr-1 h-3.5 w-3.5" />
                          {downloadingId === rep.id ? "Downloading..." : "Download"}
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
    </div>
  );
}
