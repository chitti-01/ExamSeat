import { CheckCircle2, Filter, ShieldAlert } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import type { AllocationConflict, ConflictResolutionStatus } from "@/types/allocation";

interface AllocationConflictsPanelProps {
  conflicts: AllocationConflict[];
  canResolve?: boolean;
  isUpdating?: boolean;
  onUpdateConflict?: (
    conflictId: string,
    payload: { resolution_status: ConflictResolutionStatus; resolution_notes?: string | null },
  ) => Promise<void>;
}

const SEVERITY_BADGE: Record<string, "destructive" | "warning" | "outline" | "secondary"> = {
  CRITICAL: "destructive",
  HIGH: "destructive",
  MEDIUM: "warning",
  LOW: "outline",
  INFORMATIONAL: "secondary",
};

export function AllocationConflictsPanel({
  conflicts,
  canResolve = false,
  isUpdating = false,
  onUpdateConflict,
}: AllocationConflictsPanelProps) {
  const [severityFilter, setSeverityFilter] = useState("");
  const [ruleFilter, setRuleFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [notesById, setNotesById] = useState<Record<string, string>>({});

  const filtered = conflicts.filter((c) => {
    if (severityFilter && c.severity !== severityFilter) return false;
    if (ruleFilter && (c.rule_id || "NONE") !== ruleFilter) return false;
    if (statusFilter && c.resolution_status !== statusFilter) return false;
    return true;
  });

  const uniqueRules = Array.from(new Set(conflicts.map((c) => c.rule_id || "NONE"))).sort();

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-base">
              <ShieldAlert className="h-5 w-5 text-[#1e3a5f]" />
              <span>Conflicts &amp; Rule Advisories ({filtered.length})</span>
            </CardTitle>
            <CardDescription>
              Capacity shortages, elective overflows, duplicate protections, and unresolved university rule dependencies.
            </CardDescription>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Filter className="h-4 w-4 text-slate-400" />
            <Select
              aria-label="Filter conflict severity"
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="h-8 w-36 text-xs"
            >
              <option value="">All severities</option>
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
              <option value="INFORMATIONAL">INFORMATIONAL</option>
            </Select>
            <Select
              aria-label="Filter conflict rule"
              value={ruleFilter}
              onChange={(e) => setRuleFilter(e.target.value)}
              className="h-8 w-32 text-xs"
            >
              <option value="">All rules</option>
              {uniqueRules.map((r) => (
                <option key={r} value={r}>
                  {r === "NONE" ? "General" : r}
                </option>
              ))}
            </Select>
            <Select
              aria-label="Filter conflict resolution status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="h-8 w-32 text-xs"
            >
              <option value="">All statuses</option>
              <option value="open">Open</option>
              <option value="acknowledged">Acknowledged</option>
              <option value="resolved">Resolved</option>
              <option value="dismissed">Dismissed</option>
            </Select>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        {filtered.length === 0 ? (
          <div className="flex items-center justify-center gap-2 py-8 text-sm text-emerald-700">
            <CheckCircle2 className="h-4 w-4" />
            <span>No conflicts match the active filters.</span>
          </div>
        ) : (
          filtered.map((conflict, idx) => {
            const cid = conflict.id || `${conflict.conflict_code}-${idx}`;
            return (
              <div key={cid} className="rounded-lg border border-slate-200 bg-white p-3.5 text-xs">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={SEVERITY_BADGE[conflict.severity] ?? "outline"}>{conflict.severity}</Badge>
                      <span className="font-mono font-semibold text-slate-900">{conflict.conflict_code}</span>
                      {conflict.rule_id ? <Badge variant="warning">Rule {conflict.rule_id}</Badge> : null}
                      <Badge variant="outline">{conflict.resolution_status}</Badge>
                    </div>
                    <p className="text-sm text-slate-800">{conflict.message}</p>
                    {conflict.recommended_resolution ? (
                      <p className="text-slate-600">
                        <span className="font-medium text-slate-700">Recommended action:</span>{" "}
                        {conflict.recommended_resolution}
                      </p>
                    ) : null}
                    <div className="flex flex-wrap gap-3 text-[11px] text-slate-500">
                      <span>Affected students: {conflict.affected_student_ids.length}</span>
                      <span>Affected rooms: {conflict.affected_room_ids.length}</span>
                      <span>Affected seats: {conflict.affected_seat_ids.length}</span>
                    </div>
                    {conflict.resolution_notes ? (
                      <div className="rounded bg-slate-50 px-2.5 py-1.5 text-[11px] text-slate-700">
                        Resolution note: {conflict.resolution_notes}
                      </div>
                    ) : null}
                  </div>
                </div>

                {canResolve && conflict.id && onUpdateConflict ? (
                  <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-2.5">
                    <Input
                      placeholder="Add resolution notes..."
                      value={notesById[conflict.id] ?? conflict.resolution_notes ?? ""}
                      onChange={(e) => setNotesById((prev) => ({ ...prev, [conflict.id!]: e.target.value }))}
                      className="h-8 max-w-sm text-xs"
                    />
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={isUpdating}
                      onClick={() =>
                        void onUpdateConflict(conflict.id!, {
                          resolution_status: "acknowledged",
                          resolution_notes: notesById[conflict.id!] ?? conflict.resolution_notes ?? null,
                        })
                      }
                    >
                      Acknowledge
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      disabled={isUpdating}
                      onClick={() =>
                        void onUpdateConflict(conflict.id!, {
                          resolution_status: "resolved",
                          resolution_notes: notesById[conflict.id!] ?? conflict.resolution_notes ?? null,
                        })
                      }
                    >
                      Mark Resolved
                    </Button>
                  </div>
                ) : null}
              </div>
            );
          })
        )}
      </CardContent>
    </Card>
  );
}
