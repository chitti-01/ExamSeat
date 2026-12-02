import { Building2 } from "lucide-react";

import { ModulePlaceholderPage } from "@/components/layout/ModulePlaceholderPage";

export function BlocksRoomsPage() {
  return (
    <ModulePlaceholderPage
      title="Blocks & Rooms"
      description="Examination blocks, halls, and physical bench configuration management."
      icon={Building2}
      targetPhase="Phase 2"
      plannedCapabilities={[
        "Configure academic blocks, floors, and examination rooms reusable across exams.",
        "Define physical counts of three-seater and two-seater benches per room.",
        "Automatically compute total room seating capacity from bench configurations.",
      ]}
    />
  );
}
