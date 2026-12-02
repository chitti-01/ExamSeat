import { FileSpreadsheet } from "lucide-react";

import { ModulePlaceholderPage } from "@/components/layout/ModulePlaceholderPage";

export function ReportsPage() {
  return (
    <ModulePlaceholderPage
      title="Reports"
      description="Official examination room notices, invigilator sheets, and Excel exports."
      icon={FileSpreadsheet}
      targetPhase="Phase 5"
      plannedCapabilities={[
        "Export structured seating workbooks using OpenPyXL.",
        "Render printable examination hall charts and notice-board PDFs using ReportLab.",
        "Track export history and revision timestamps per examination session.",
      ]}
    />
  );
}
