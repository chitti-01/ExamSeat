import { CalendarDays } from "lucide-react";

import { ModulePlaceholderPage } from "@/components/layout/ModulePlaceholderPage";

export function ExaminationsPage() {
  return (
    <ModulePlaceholderPage
      title="Examinations"
      description="Examination cycles, date/session schedules, and subject registrations."
      icon={CalendarDays}
      targetPhase="Phase 2"
      plannedCapabilities={[
        "Create examination cycles and morning/afternoon sessions.",
        "Separate regular subject registrations from elective subject registrations.",
        "Select eligible rooms and freeze snapshots prior to running seating allocation.",
      ]}
    />
  );
}
