import { Settings } from "lucide-react";

import { PolicyRulesPanel } from "@/components/allocations/PolicyRulesPanel";

export function SettingsPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-start gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#1e3a5f]/10 text-[#1e3a5f]">
          <Settings className="h-5 w-5" />
        </div>
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Allocation Policies &amp; System Settings
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Inspect confirmed university constraints and configure provisional simulation defaults for unresolved rules V-01..V-10.
          </p>
        </div>
      </div>

      <PolicyRulesPanel />
    </div>
  );
}
