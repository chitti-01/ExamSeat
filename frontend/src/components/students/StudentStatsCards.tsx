import { Building2, UserCheck, Users, UserX } from "lucide-react";

import { StatCard } from "@/components/layout/StatCard";
import type { StudentStats } from "@/types/student";

interface StudentStatsCardsProps {
  stats: StudentStats | undefined;
  isLoading: boolean;
}

export function StudentStatsCards({ stats, isLoading }: StudentStatsCardsProps) {
  const fmt = (val: number | undefined) => (isLoading ? "..." : val !== undefined ? val.toLocaleString() : "—");

  return (
    <section aria-label="Student Master Statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <StatCard
        title="Total Students"
        value={fmt(stats?.total_students)}
        helperText="Reusable master records across all examination cycles."
        icon={Users}
        isPlaceholder={false}
      />
      <StatCard
        title="Active Students"
        value={fmt(stats?.active_students)}
        helperText="Eligible for upcoming examination registrations."
        icon={UserCheck}
        isPlaceholder={false}
      />
      <StatCard
        title="Inactive / Deactivated"
        value={fmt(stats?.inactive_students)}
        helperText="Soft-deactivated records preserved for audit history."
        icon={UserX}
        isPlaceholder={false}
      />
      <StatCard
        title="Active Branches"
        value={fmt(stats?.active_branches)}
        helperText="Configured university academic branches."
        icon={Building2}
        isPlaceholder={false}
      />
    </section>
  );
}
