import { AlertTriangle, CheckCircle2, Layers, ShieldAlert, Users } from "lucide-react";

import { StatCard } from "@/components/layout/StatCard";
import type { AllocationStats } from "@/types/allocation";

interface AllocationStatsCardsProps {
  stats?: AllocationStats;
  isLoading?: boolean;
}

export function AllocationStatsCards({ stats, isLoading = false }: AllocationStatsCardsProps) {
  return (
    <section aria-label="Allocation Statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <StatCard
        title="Active Allocations"
        value={isLoading || !stats ? "—" : stats.active_allocations.toLocaleString()}
        helperText={
          stats
            ? `${stats.total_allocations} total versioned run(s) including archived history.`
            : "Loading allocation summary..."
        }
        icon={Layers}
        isPlaceholder={!stats}
      />
      <StatCard
        title="Assigned Students"
        value={isLoading || !stats ? "—" : stats.total_assigned_students.toLocaleString()}
        helperText="Cumulative seat assignments across active non-archived runs."
        icon={Users}
        isPlaceholder={!stats}
      />
      <StatCard
        title="Provisional / Review"
        value={isLoading || !stats ? "—" : stats.provisional_allocations.toLocaleString()}
        helperText="Runs awaiting university rule sign-off (V-01..V-10)."
        icon={ShieldAlert}
        isPlaceholder={!stats}
      />
      <StatCard
        title="Open Conflicts"
        value={isLoading || !stats ? "—" : stats.open_conflicts.toLocaleString()}
        helperText={
          stats
            ? `${stats.approved_allocations} approved/published run(s).`
            : "Checking unresolved rule & capacity conflicts..."
        }
        icon={stats && stats.open_conflicts === 0 ? CheckCircle2 : AlertTriangle}
        isPlaceholder={!stats}
      />
    </section>
  );
}
