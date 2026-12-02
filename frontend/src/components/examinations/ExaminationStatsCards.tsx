import { CalendarCheck2, CalendarDays, Clock, Users } from "lucide-react";

import { StatCard } from "@/components/layout/StatCard";
import type { ExaminationStats } from "@/types/examination";

interface ExaminationStatsCardsProps {
  stats: ExaminationStats | undefined;
  isLoading: boolean;
}

export function ExaminationStatsCards({ stats, isLoading }: ExaminationStatsCardsProps) {
  const fmt = (val: number | undefined) => (isLoading ? "..." : val !== undefined ? val.toLocaleString() : "—");

  return (
    <section aria-label="Examination Statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <StatCard
        title="Total Examinations"
        value={fmt(stats?.total_examinations)}
        helperText={
          stats
            ? `${stats.active_examinations} active · ${stats.archived_examinations} archived`
            : "Configured IA, SEE, supplementary, and custom exams."
        }
        icon={CalendarDays}
        isPlaceholder={false}
      />
      <StatCard
        title="Upcoming Examinations"
        value={fmt(stats?.upcoming_examinations)}
        helperText="Active examinations whose end date has not passed."
        icon={CalendarCheck2}
        isPlaceholder={false}
      />
      <StatCard
        title="Active Sessions"
        value={fmt(stats?.active_sessions)}
        helperText={
          stats
            ? `Across ${stats.total_subjects} active reusable subjects`
            : "Scheduled examination date and time slots."
        }
        icon={Clock}
        isPlaceholder={false}
      />
      <StatCard
        title="Eligible Registrations"
        value={fmt(stats?.eligible_student_count)}
        helperText={
          stats
            ? `${stats.pending_imports} pending · ${stats.failed_imports} import(s) with errors`
            : "Validated student-subject eligibility mappings."
        }
        icon={Users}
        isPlaceholder={false}
      />
    </section>
  );
}
