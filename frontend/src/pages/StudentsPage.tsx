import { Users } from "lucide-react";

import { ModulePlaceholderPage } from "@/components/layout/ModulePlaceholderPage";

export function StudentsPage() {
  return (
    <ModulePlaceholderPage
      title="Students"
      description="Reusable university student directory and USN branch/admission-year mapping registry."
      icon={Users}
      targetPhase="Phase 2"
      plannedCapabilities={[
        "Import student rosters from university Excel spreadsheets via Pandas and OpenPyXL.",
        "Decode branch and admission-year metadata from USNs using university-approved mapping tables.",
        "Maintain reusable student profiles across multiple examination cycles.",
      ]}
    />
  );
}
