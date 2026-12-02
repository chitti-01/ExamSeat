import { AlertTriangle, ChevronLeft, ChevronRight, Eye, Pencil, UserCheck, UserX } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import type { Student, StudentListResponse } from "@/types/student";

interface StudentTableProps {
  data: StudentListResponse | undefined;
  isLoading: boolean;
  isError: boolean;
  onPageChange: (page: number) => void;
  onView: (student: Student) => void;
  onEdit: (student: Student) => void;
  onToggleActive: (student: Student) => void;
}

export function StudentTable({
  data,
  isLoading,
  isError,
  onPageChange,
  onView,
  onEdit,
  onToggleActive,
}: StudentTableProps) {
  const items = data?.items ?? [];
  const page = data?.page ?? 1;
  const totalPages = data?.total_pages ?? 1;
  const total = data?.total ?? 0;

  return (
    <Card>
      <CardContent className="p-0">
        {isLoading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading student records...</div>
        ) : isError ? (
          <div className="p-8 text-center text-sm text-rose-600">
            Unable to load students. Verify the backend API and PostgreSQL connection are running.
          </div>
        ) : items.length === 0 ? (
          <div className="p-10 text-center">
            <p className="text-sm font-medium text-slate-800">No students match the current filters</p>
            <p className="mt-1 text-xs text-slate-500">
              Add a student manually, configure branches, or import an Excel roster to populate the master registry.
            </p>
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow className="bg-slate-50/70">
                <TableHead>USN</TableHead>
                <TableHead>Full Name</TableHead>
                <TableHead>Branch</TableHead>
                <TableHead>Adm. Year</TableHead>
                <TableHead>Sem / Sec</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((student) => (
                <TableRow key={student.id}>
                  <TableCell className="font-mono text-xs font-semibold text-slate-900">
                    <div className="flex items-center gap-1.5">
                      <span>{student.usn}</span>
                      {student.usn_warnings.length > 0 ? (
                        <span title={student.usn_warnings.join(" ")}>
                          <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
                        </span>
                      ) : null}
                    </div>
                  </TableCell>
                  <TableCell>
                    <div>
                      <p className="font-medium text-slate-900">{student.full_name}</p>
                      {student.email ? <p className="text-xs text-slate-500">{student.email}</p> : null}
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline">
                      {student.branch.code} · {student.branch.display_name}
                    </Badge>
                  </TableCell>
                  <TableCell>{student.admission_year}</TableCell>
                  <TableCell>
                    {student.semester ? `Sem ${student.semester}` : "—"}
                    {student.section ? ` / ${student.section}` : ""}
                  </TableCell>
                  <TableCell>
                    <Badge variant={student.is_active ? "success" : "secondary"}>
                      {student.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="inline-flex items-center gap-1">
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        onClick={() => onView(student)}
                        title="View student details"
                        aria-label={`View ${student.usn}`}
                      >
                        <Eye className="h-4 w-4" />
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        onClick={() => onEdit(student)}
                        title="Edit student"
                        aria-label={`Edit ${student.usn}`}
                      >
                        <Pencil className="h-4 w-4" />
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        onClick={() => onToggleActive(student)}
                        title={student.is_active ? "Deactivate student" : "Reactivate student"}
                        aria-label={student.is_active ? `Deactivate ${student.usn}` : `Reactivate ${student.usn}`}
                      >
                        {student.is_active ? (
                          <UserX className="h-4 w-4 text-rose-600" />
                        ) : (
                          <UserCheck className="h-4 w-4 text-emerald-600" />
                        )}
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}

        <div className="flex flex-col items-center justify-between gap-3 border-t border-slate-200 px-4 py-3 sm:flex-row">
          <p className="text-xs text-slate-500">
            Showing {items.length} of {total} student{total === 1 ? "" : "s"} (Page {page} of {totalPages})
          </p>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => onPageChange(page - 1)}
            >
              <ChevronLeft className="h-4 w-4" />
              <span>Previous</span>
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={page >= totalPages}
              onClick={() => onPageChange(page + 1)}
            >
              <span>Next</span>
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
