import { Archive, ChevronLeft, ChevronRight, FolderOpen, Pencil, Power, RotateCcw, Search } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import type { PaginatedResponse } from "@/types/branch";
import type { Examination, ExaminationQueryParams } from "@/types/examination";

interface ExaminationListPanelProps {
  data: PaginatedResponse<Examination> | undefined;
  isLoading: boolean;
  isError: boolean;
  filters: ExaminationQueryParams;
  onFilterChange: (next: Partial<ExaminationQueryParams>) => void;
  onResetFilters: () => void;
  onManage: (exam: Examination) => void;
  onEdit: (exam: Examination) => void;
  onArchive: (exam: Examination) => void;
  onToggleActive: (exam: Examination) => void;
}

export function ExaminationListPanel({
  data,
  isLoading,
  isError,
  filters,
  onFilterChange,
  onResetFilters,
  onManage,
  onEdit,
  onArchive,
  onToggleActive,
}: ExaminationListPanelProps) {
  const items = data?.items ?? [];
  const page = data?.page ?? 1;
  const totalPages = data?.total_pages ?? 1;
  const total = data?.total ?? 0;

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="space-y-1.5">
            <Label htmlFor="exam-search">Search Examinations</Label>
            <div className="relative">
              <Search className="pointer-events-none absolute top-2.5 left-2.5 h-4 w-4 text-slate-400" />
              <Input
                id="exam-search"
                placeholder="Code or name"
                className="pl-8"
                value={filters.search ?? ""}
                onChange={(e) => onFilterChange({ search: e.target.value || undefined, page: 1 })}
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="exam-filter-type">Exam Type</Label>
            <Select
              id="exam-filter-type"
              value={filters.exam_type ?? ""}
              onChange={(e) => onFilterChange({ exam_type: e.target.value || undefined, page: 1 })}
            >
              <option value="">All Types</option>
              <option value="ia">IA</option>
              <option value="see">SEE</option>
              <option value="supplementary">Supplementary</option>
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="exam-filter-year">Academic Year</Label>
            <Input
              id="exam-filter-year"
              placeholder="e.g. 2026-2027"
              value={filters.academic_year ?? ""}
              onChange={(e) => onFilterChange({ academic_year: e.target.value || undefined, page: 1 })}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="exam-filter-status">Status</Label>
            <Select
              id="exam-filter-status"
              value={filters.status ?? ""}
              onChange={(e) => onFilterChange({ status: e.target.value || undefined, page: 1 })}
            >
              <option value="">All Statuses</option>
              <option value="draft">Draft</option>
              <option value="scheduled">Scheduled</option>
              <option value="active">Active</option>
              <option value="completed">Completed</option>
              <option value="archived">Archived</option>
            </Select>
          </div>

          <div className="flex items-end gap-2">
            <div className="flex-1 space-y-1.5">
              <Label htmlFor="exam-filter-semester">Semester</Label>
              <Input
                id="exam-filter-semester"
                type="number"
                min={1}
                max={16}
                placeholder="Any"
                value={filters.semester !== undefined ? String(filters.semester) : ""}
                onChange={(e) =>
                  onFilterChange({
                    semester: e.target.value ? Number(e.target.value) : undefined,
                    page: 1,
                  })
                }
              />
            </div>
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={onResetFilters}
              aria-label="Reset exam filters"
            >
              <RotateCcw className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </div>

      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-8 text-center text-sm text-slate-500">Loading examinations...</div>
          ) : isError ? (
            <div className="p-8 text-center text-sm text-rose-600">Unable to load examinations.</div>
          ) : items.length === 0 ? (
            <div className="p-10 text-center">
              <p className="text-sm font-medium text-slate-800">No examinations match the current filters</p>
              <p className="mt-1 text-xs text-slate-500">
                Create an examination cycle to schedule sessions, map subjects, and upload student eligibility lists.
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="bg-slate-50/70">
                  <TableHead>Code / Name</TableHead>
                  <TableHead>Type / Term</TableHead>
                  <TableHead>Schedule Window</TableHead>
                  <TableHead>Counts</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.map((exam) => (
                  <TableRow key={exam.id}>
                    <TableCell>
                      <p className="font-mono text-xs font-semibold text-slate-900">{exam.code}</p>
                      <p className="text-sm font-medium text-slate-800">{exam.name}</p>
                    </TableCell>
                    <TableCell className="text-xs">
                      <Badge variant="outline">{exam.exam_type.toUpperCase()}</Badge>
                      <p className="mt-1 text-slate-500">
                        {exam.academic_year}
                        {exam.semester ? ` · Sem ${exam.semester}` : ""}
                      </p>
                    </TableCell>
                    <TableCell className="text-xs text-slate-600">
                      {exam.start_date} to {exam.end_date}
                    </TableCell>
                    <TableCell className="text-xs text-slate-600">
                      {exam.session_count} session(s) · {exam.subject_count} subject(s) ·{" "}
                      <span className="font-semibold text-slate-900">{exam.eligible_student_count}</span> eligible
                    </TableCell>
                    <TableCell>
                      <Badge
                        variant={
                          exam.status === "archived"
                            ? "secondary"
                            : exam.is_active
                              ? "success"
                              : "warning"
                        }
                      >
                        {exam.status}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex items-center gap-1">
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => onManage(exam)}
                          aria-label={`Manage ${exam.code}`}
                          className="h-7 px-2 text-xs"
                        >
                          <FolderOpen className="h-3.5 w-3.5" />
                          <span>Manage</span>
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => onEdit(exam)}
                          aria-label={`Edit ${exam.code}`}
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => onToggleActive(exam)}
                          aria-label={exam.is_active ? `Deactivate ${exam.code}` : `Activate ${exam.code}`}
                          title={exam.is_active ? "Deactivate" : "Activate"}
                        >
                          <Power className={`h-4 w-4 ${exam.is_active ? "text-amber-600" : "text-emerald-600"}`} />
                        </Button>
                        {exam.status !== "archived" ? (
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            onClick={() => onArchive(exam)}
                            aria-label={`Archive ${exam.code}`}
                            title="Archive examination"
                          >
                            <Archive className="h-4 w-4 text-slate-600" />
                          </Button>
                        ) : null}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}

          <div className="flex flex-col items-center justify-between gap-3 border-t border-slate-200 px-4 py-3 sm:flex-row">
            <p className="text-xs text-slate-500">
              Showing {items.length} of {total} examination(s) (Page {page} of {totalPages})
            </p>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => onFilterChange({ page: page - 1 })}
              >
                <ChevronLeft className="h-4 w-4" />
                <span>Previous</span>
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={page >= totalPages}
                onClick={() => onFilterChange({ page: page + 1 })}
              >
                <span>Next</span>
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
