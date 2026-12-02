import { AlertTriangle, Eye, Plus, ShieldAlert } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { AllocationStatsCards } from "@/components/allocations/AllocationStatsCards";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useAllocations, useAllocationStats } from "@/hooks/useAllocations";
import type { AllocationStatus, AllocationType } from "@/types/allocation";

const STATUS_VARIANT: Record<string, "success" | "warning" | "destructive" | "outline" | "default"> = {
  APPROVED: "success",
  PUBLISHED: "success",
  GENERATED: "default",
  REVIEW_REQUIRED: "warning",
  DRAFT: "outline",
  ARCHIVED: "outline",
  FAILED: "destructive",
};

export function AllocationDashboardView() {
  const navigate = useNavigate();
  const [typeFilter, setTypeFilter] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState<string>("");

  const statsQuery = useAllocationStats();
  const allocationsQuery = useAllocations({
    allocation_type: (typeFilter || undefined) as AllocationType | undefined,
    status: (statusFilter || undefined) as AllocationStatus | undefined,
    page: 1,
    page_size: 50,
  });

  const allocations = allocationsQuery.data?.items ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Generated Seating Arrangements
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Inspect versioned allocation runs, provisional university rule banners, physical room layouts, conflicts,
            and audit history.
          </p>
        </div>

        <Button type="button" onClick={() => navigate("/allocations/new")}>
          <Plus className="h-4 w-4" />
          <span>New Allocation Run</span>
        </Button>
      </div>

      <AllocationStatsCards stats={statsQuery.data} isLoading={statsQuery.isLoading} />

      <Card>
        <CardHeader>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle className="text-base">Recent Allocation Runs</CardTitle>
              <CardDescription>
                Every allocation version is preserved for audit traceability; provisional runs display explicit rule status.
              </CardDescription>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Select
                aria-label="Filter allocation type"
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                className="h-8 w-36 text-xs"
              >
                <option value="">All types</option>
                <option value="regular">Regular</option>
                <option value="elective">Elective</option>
                <option value="combined">Combined</option>
              </Select>
              <Select
                aria-label="Filter allocation status"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="h-8 w-44 text-xs"
              >
                <option value="">All statuses</option>
                <option value="REVIEW_REQUIRED">REVIEW_REQUIRED</option>
                <option value="GENERATED">GENERATED</option>
                <option value="APPROVED">APPROVED</option>
                <option value="DRAFT">DRAFT</option>
                <option value="ARCHIVED">ARCHIVED</option>
              </Select>
            </div>
          </div>
        </CardHeader>

        <CardContent>
          {allocationsQuery.isLoading ? (
            <p className="py-10 text-center text-sm text-slate-500">Loading seating allocations...</p>
          ) : allocationsQuery.isError ? (
            <div className="flex items-center justify-center gap-2 py-8 text-sm text-rose-600">
              <AlertTriangle className="h-4 w-4" />
              <span>Failed to fetch allocations. Verify API connectivity.</span>
            </div>
          ) : allocations.length === 0 ? (
            <div className="space-y-3 py-10 text-center">
              <p className="text-sm text-slate-500">
                No seating allocation runs exist yet. Launch the wizard to generate a non-persisting preview and commit.
              </p>
              <Button type="button" size="sm" onClick={() => navigate("/allocations/new")}>
                <Plus className="h-4 w-4" />
                <span>Start Allocation Wizard</span>
              </Button>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Allocation / Version</TableHead>
                  <TableHead>Examination &amp; Session</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Students</TableHead>
                  <TableHead>Rooms</TableHead>
                  <TableHead>Conflicts</TableHead>
                  <TableHead>Governance</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {allocations.map((row) => (
                  <TableRow key={row.id}>
                    <TableCell>
                      <div className="font-semibold text-slate-900">{row.allocation_name}</div>
                      <div className="text-xs text-slate-500">
                        v{row.version_number} · {new Date(row.created_at).toLocaleDateString()}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="text-sm font-medium text-slate-800">{row.examination_code}</div>
                      <div className="text-xs text-slate-500">
                        {row.exam_date} · {row.session_name}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline">{row.allocation_type}</Badge>
                    </TableCell>
                    <TableCell className="text-xs">
                      <span className="font-semibold text-emerald-700">{row.allocated_students}</span> /{" "}
                      {row.total_students}
                      {row.unallocated_students > 0 ? (
                        <div className="text-rose-600">{row.unallocated_students} unallocated</div>
                      ) : null}
                    </TableCell>
                    <TableCell className="text-xs">{row.total_rooms_used}</TableCell>
                    <TableCell>
                      <Badge variant={row.open_conflict_count > 0 ? "destructive" : "success"}>
                        {row.open_conflict_count} open ({row.conflict_count} total)
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-col gap-1">
                        <Badge variant={STATUS_VARIANT[row.status] ?? "outline"}>{row.status}</Badge>
                        {row.is_provisional ? (
                          <Badge variant="warning" className="text-[10px]">
                            <ShieldAlert className="h-3 w-3" /> Provisional
                          </Badge>
                        ) : (
                          <Badge variant="success" className="text-[10px]">
                            Confirmed
                          </Badge>
                        )}
                      </div>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1.5">
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => navigate(`/allocations/${row.id}/rooms`)}
                        >
                          Rooms
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          onClick={() => navigate(`/allocations/${row.id}`)}
                        >
                          <Eye className="h-3.5 w-3.5" />
                          <span>Inspect</span>
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
