import { Layers } from "lucide-react";

import { ModulePlaceholderPage } from "@/components/layout/ModulePlaceholderPage";

export function ElectiveSeatingPage() {
  return (
    <ModulePlaceholderPage
      title="Elective Seating"
      description="Dedicated workflow for elective examination room grouping and allocation."
      icon={Layers}
      targetPhase="Phase 4"
      plannedCapabilities={[
        "Run elective allocation independently from regular examination seating.",
        "Group all students registered for the same elective into one room when capacity permits.",
        "Handle verified overflow rules when an elective cohort exceeds single-room capacity.",
      ]}
    />
  );
}
