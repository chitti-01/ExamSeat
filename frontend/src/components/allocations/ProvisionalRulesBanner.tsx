import { AlertTriangle, ChevronDown, ChevronUp, ShieldAlert } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { UnresolvedRuleDependency } from "@/types/allocation";

interface ProvisionalRulesBannerProps {
  isProvisional: boolean;
  provisionalLabel?: string | null;
  unresolvedDependencies: UnresolvedRuleDependency[];
}

export function ProvisionalRulesBanner({
  isProvisional,
  provisionalLabel,
  unresolvedDependencies,
}: ProvisionalRulesBannerProps) {
  const [expanded, setExpanded] = useState(false);

  if (!isProvisional) {
    return null;
  }

  return (
    <div
      className="rounded-xl border border-amber-300 bg-amber-50/90 p-4 shadow-xs"
      role="region"
      aria-label="Provisional University Rules Notice"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="warning" className="font-semibold">
                {provisionalLabel || "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED"}
              </Badge>
              <span className="text-xs font-medium text-amber-900">
                {unresolvedDependencies.length} unresolved university policy dependency(ies)
              </span>
            </div>
            <p className="text-xs leading-relaxed text-amber-900/90">
              This allocation uses configurable provisional simulation settings for rules awaiting university sign-off.
              Review all affected cohorts and rules below before institutional approval or official export.
            </p>
          </div>
        </div>

        {unresolvedDependencies.length > 0 ? (
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="shrink-0 border-amber-300 bg-white text-amber-900 hover:bg-amber-100"
            onClick={() => setExpanded((prev) => !prev)}
          >
            {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
            <span>{expanded ? "Hide Unresolved Rules" : "Inspect Unresolved Rules"}</span>
          </Button>
        ) : null}
      </div>

      {expanded && unresolvedDependencies.length > 0 ? (
        <div className="mt-3 grid gap-2 border-t border-amber-200 pt-3 md:grid-cols-2">
          {unresolvedDependencies.map((dep) => (
            <div key={dep.rule_id} className="rounded-lg border border-amber-200 bg-white p-3 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-900">
                  {dep.rule_id}: {dep.rule_name}
                </span>
                <Badge variant="warning">{dep.classification}</Badge>
              </div>
              <p className="mt-1 text-slate-600">{dep.why_it_matters}</p>
              <div className="mt-2 flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
                <span>
                  Provisional setting: <code className="rounded bg-slate-100 px-1 py-0.5">{JSON.stringify(dep.provisional_value)}</code>
                </span>
                <span>Students: {dep.affected_student_count}</span>
                <span>Rooms: {dep.affected_room_count}</span>
                <span className="inline-flex items-center gap-1 text-amber-700">
                  <AlertTriangle className="h-3 w-3" /> Pending confirmation
                </span>
              </div>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}
