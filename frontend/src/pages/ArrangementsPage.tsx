import { TableProperties } from "lucide-react";

import { ModulePlaceholderPage } from "@/components/layout/ModulePlaceholderPage";

export function ArrangementsPage() {
  return (
    <ModulePlaceholderPage
      title="Generated Arrangements"
      description="Inspect, filter, and audit generated room-by-room seating charts."
      icon={TableProperties}
      targetPhase="Phase 3–4"
      plannedCapabilities={[
        "View bench-level seat matrices for each allocated room and block.",
        "Audit capacity utilization, unallocated students, and conflict checks.",
        "Approve finalized arrangements before generating official notice PDFs.",
      ]}
    />
  );
}
