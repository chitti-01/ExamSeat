import { Building2, FileSpreadsheet, Plus } from "lucide-react";
import { useState } from "react";

import { BranchManagerDialog } from "@/components/students/BranchManagerDialog";
import { StudentDetailDialog } from "@/components/students/StudentDetailDialog";
import { StudentFiltersBar } from "@/components/students/StudentFiltersBar";
import { StudentFormDialog } from "@/components/students/StudentFormDialog";
import { StudentImportWizard } from "@/components/students/StudentImportWizard";
import { StudentStatsCards } from "@/components/students/StudentStatsCards";
import { StudentTable } from "@/components/students/StudentTable";
import { Button } from "@/components/ui/button";
import { useBranches } from "@/hooks/useBranches";
import {
  useDeactivateStudent,
  useStudentStats,
  useStudents,
  useUpdateStudent,
} from "@/hooks/useStudents";
import type { Student, StudentQueryParams } from "@/types/student";

const INITIAL_FILTERS: StudentQueryParams = {
  page: 1,
  page_size: 20,
  sort_by: "usn",
  sort_order: "asc",
};

export function StudentsPage() {
  const [filters, setFilters] = useState<StudentQueryParams>(INITIAL_FILTERS);
  const [formOpen, setFormOpen] = useState(false);
  const [editingStudent, setEditingStudent] = useState<Student | null>(null);
  const [viewingStudent, setViewingStudent] = useState<Student | null>(null);
  const [branchesOpen, setBranchesOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);

  const studentsQuery = useStudents(filters);
  const statsQuery = useStudentStats();
  const branchesQuery = useBranches();
  const deactivateMutation = useDeactivateStudent();
  const updateMutation = useUpdateStudent();

  const branches = branchesQuery.data?.items ?? [];
  const admissionYears = statsQuery.data?.admission_years ?? [];

  const handleFilterChange = (next: Partial<StudentQueryParams>) => {
    setFilters((prev) => ({ ...prev, ...next }));
  };

  const handleResetFilters = () => {
    setFilters(INITIAL_FILTERS);
  };

  const handleOpenAdd = () => {
    setEditingStudent(null);
    setFormOpen(true);
  };

  const handleOpenEdit = (student: Student) => {
    setEditingStudent(student);
    setFormOpen(true);
  };

  const handleToggleActive = (student: Student) => {
    if (student.is_active) {
      void deactivateMutation.mutateAsync(student.id);
    } else {
      void updateMutation.mutateAsync({
        studentId: student.id,
        payload: { is_active: true },
      });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">Student Management</h2>
          <p className="mt-1 text-sm text-slate-500">
            Central reusable student master registry, configurable branches, and guided Excel onboarding.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => setBranchesOpen(true)}>
            <Building2 className="h-4 w-4" />
            <span>Manage Branches</span>
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={() => setImportOpen(true)}>
            <FileSpreadsheet className="h-4 w-4" />
            <span>Import Excel</span>
          </Button>
          <Button type="button" size="sm" onClick={handleOpenAdd}>
            <Plus className="h-4 w-4" />
            <span>Add Student</span>
          </Button>
        </div>
      </div>

      <StudentStatsCards stats={statsQuery.data} isLoading={statsQuery.isLoading} />

      <StudentFiltersBar
        filters={filters}
        branches={branches}
        admissionYears={admissionYears}
        onChange={handleFilterChange}
        onReset={handleResetFilters}
      />

      <StudentTable
        data={studentsQuery.data}
        isLoading={studentsQuery.isLoading}
        isError={studentsQuery.isError}
        onPageChange={(page) => handleFilterChange({ page })}
        onView={(student) => setViewingStudent(student)}
        onEdit={handleOpenEdit}
        onToggleActive={handleToggleActive}
      />

      <StudentFormDialog
        open={formOpen}
        student={editingStudent}
        branches={branches}
        onClose={() => {
          setFormOpen(false);
          setEditingStudent(null);
        }}
      />

      <StudentDetailDialog
        student={viewingStudent}
        onClose={() => setViewingStudent(null)}
        onEdit={handleOpenEdit}
      />

      <BranchManagerDialog
        open={branchesOpen}
        branches={branches}
        onClose={() => setBranchesOpen(false)}
      />

      <StudentImportWizard
        open={importOpen}
        branches={branches}
        onClose={() => setImportOpen(false)}
      />
    </div>
  );
}
