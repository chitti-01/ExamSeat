import { Grid3X3 } from "lucide-react";

import { ModulePlaceholderPage } from "@/components/layout/ModulePlaceholderPage";

export function RegularSeatingPage() {
  return (
    <ModulePlaceholderPage
      title="Regular Seating"
      description="Dedicated workflow for regular examination seating arrangement generation."
      icon={Grid3X3}
      targetPhase="Phase 3"
      plannedCapabilities={[
        "Apply Senior – Junior – Senior placement across three-seater benches.",
        "Apply Junior – Senior placement across two-seater benches.",
        "Enforce university-verified branch separation and seat ordering constraints.",
      ]}
    />
  );
}
