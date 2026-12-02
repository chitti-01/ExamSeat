import { Settings } from "lucide-react";

import { ModulePlaceholderPage } from "@/components/layout/ModulePlaceholderPage";

export function SettingsPage() {
  return (
    <ModulePlaceholderPage
      title="Settings"
      description="University-approved USN mappings, allocation policy settings, and system defaults."
      icon={Settings}
      targetPhase="Phase 2+"
      plannedCapabilities={[
        "Manage university-approved USN branch code and admission-year parsing rules.",
        "Configure institutional header metadata for official Excel and PDF exports.",
        "Review API environment and database connectivity diagnostics.",
      ]}
    />
  );
}
