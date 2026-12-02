import { BookOpen, CalendarDays, Plus } from "lucide-react";
import { useState } from "react";

import { ExaminationDetailWorkspace } from "@/components/examinations/ExaminationDetailWorkspace";
import { ExaminationFormDialog } from "@/components/examinations/ExaminationFormDialog";
import { ExaminationListPanel } from "@/components/examinations/ExaminationListPanel";
import { ExaminationStatsCards } from "@/components/examinations/ExaminationStatsCards";
import { SubjectMasterPanel } from "@/components/examinations/SubjectMasterPanel";
import { Button } from "@/components/ui/button";
import { useBranches } from "@/hooks/useBranches";
import {
  useArchiveExamination,
  useExaminationStats,
  useExaminations,
  useUpdateExamination,
} from "@/hooks/useExaminations";
import type { Examination, ExaminationQueryParams } from "@/types/examination";

type TopView = "examinations" | "subjects";

const INITIAL_FILTERS: ExaminationQueryParams = {
  page: 1,
  page_size: 20,
  sort_by: "start_date",
  sort_order: "desc",
};

export function ExaminationsPage() {
  const [topView, setTopView] = useState<TopView>("examinations");
  const [filters, setFilters] = useState<ExaminationQueryParams>(INITIAL_FILTERS);
  const [selectedExam, setSelectedExam] = useState<Examination | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editingExam, setEditingExam] = useState<Examination | null>(null);

  const statsQuery = useExaminationStats();
  const examsQuery = useExaminations(filters);
  const branchesQuery = useBranches();
  const archiveMutation = useArchiveExamination();
  const updateMutation = useUpdateExamination();

  const branches = branchesQuery.data?.items ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Examinations, Subjects &amp; Eligibility
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Schedule examination cycles, manage reusable subjects, validate student eligibility, and configure electives.
          </p>
        </div>

        <Button
          type="button"
          size="sm"
          onClick={() => {
            setEditingExam(null);
            setFormOpen(true);
          }}
        >
          <Plus className="h-4 w-4" />
          <span>Create Examination</span>
        </Button>
      </div>

      <ExaminationStatsCards stats={statsQuery.data} isLoading={statsQuery.isLoading} />

      <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
        <Button
          type="button"
          variant={topView === "examinations" ? "default" : "ghost"}
          size="sm"
          onClick={() => setTopView("examinations")}
        >
          <CalendarDays className="h-4 w-4" />
          <span>Examinations</span>
        </Button>
        <Button
          type="button"
          variant={topView === "subjects" ? "default" : "ghost"}
          size="sm"
          onClick={() => {
            setSelectedExam(null);
            setTopView("subjects");
          }}
        >
          <BookOpen className="h-4 w-4" />
          <span>Subject Master Catalog</span>
        </Button>
      </div>

      {topView === "subjects" ? (
        <SubjectMasterPanel branches={branches} />
      ) : selectedExam ? (
        <ExaminationDetailWorkspace examination={selectedExam} onBack={() => setSelectedExam(null)} />
      ) : (
        <ExaminationListPanel
          data={examsQuery.data}
          isLoading={examsQuery.isLoading}
          isError={examsQuery.isError}
          filters={filters}
          onFilterChange={(next) => setFilters((prev) => ({ ...prev, ...next }))}
          onResetFilters={() => setFilters(INITIAL_FILTERS)}
          onManage={(exam) => setSelectedExam(exam)}
          onEdit={(exam) => {
            setEditingExam(exam);
            setFormOpen(true);
          }}
          onArchive={(exam) => void archiveMutation.mutateAsync(exam.id)}
          onToggleActive={(exam) =>
            void updateMutation.mutateAsync({
              examId: exam.id,
              payload: { is_active: !exam.is_active },
            })
          }
        />
      )}

      <ExaminationFormDialog
        open={formOpen}
        examination={editingExam}
        onClose={() => {
          setFormOpen(false);
          setEditingExam(null);
        }}
      />
    </div>
  );
}
