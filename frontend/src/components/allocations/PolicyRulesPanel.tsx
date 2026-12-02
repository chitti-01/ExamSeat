import { CheckCircle2, Info, Save, ShieldAlert } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useAllocationPolicies, useUpdateAllocationPolicy } from "@/hooks/useAllocations";
import type { AllocationPolicyRule } from "@/types/allocation";

const CLASSIFICATION_VARIANT: Record<string, "success" | "warning" | "outline" | "default"> = {
  CONFIRMED: "success",
  CONFIGURABLE: "default",
  INFERRED: "warning",
  UNRESOLVED: "warning",
};

export function PolicyRulesPanel() {
  const policiesQuery = useAllocationPolicies();
  const updateMutation = useUpdateAllocationPolicy();
  const [editingRuleId, setEditingRuleId] = useState<string | null>(null);
  const [draftJson, setDraftJson] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const startEdit = (rule: AllocationPolicyRule) => {
    setEditingRuleId(rule.rule_id);
    setDraftJson(JSON.stringify(rule.configured_value ?? null));
    setFeedback(null);
    setErrorMsg(null);
  };

  const handleSave = async (ruleId: string) => {
    setErrorMsg(null);
    setFeedback(null);
    try {
      const parsed = draftJson.trim() ? JSON.parse(draftJson) : null;
      await updateMutation.mutateAsync({
        ruleId,
        payload: { configured_value: parsed },
      });
      setEditingRuleId(null);
      setFeedback(`Updated provisional default for ${ruleId}. Confirmation status remains pending university review.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Invalid JSON or update error.");
    }
  };

  const rules = policiesQuery.data ?? [];
  const unresolvedCount = rules.filter((r) => r.classification === "UNRESOLVED").length;
  const confirmedCount = rules.filter((r) => r.classification === "CONFIRMED").length;

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-base">
              <ShieldAlert className="h-5 w-5 text-[#1e3a5f]" />
              <span>University Seating Rule Governance (R-01..R-06 &amp; V-01..V-10)</span>
            </CardTitle>
            <CardDescription className="mt-1">
              Confirmed rules enforce infrastructure behavior; unresolved decisions (V-01..V-10) remain explicitly
              marked until ratified by the university Controller of Examinations.
            </CardDescription>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="success">
              <CheckCircle2 className="h-3.5 w-3.5" /> {confirmedCount} Confirmed
            </Badge>
            <Badge variant="warning">
              <Info className="h-3.5 w-3.5" /> {unresolvedCount} Unresolved
            </Badge>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        {feedback ? (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
            {feedback}
          </div>
        ) : null}
        {errorMsg ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {errorMsg}
          </div>
        ) : null}

        {policiesQuery.isLoading ? (
          <p className="py-6 text-center text-sm text-slate-500">Loading university allocation rules...</p>
        ) : policiesQuery.isError ? (
          <p className="py-6 text-center text-sm text-rose-600">Failed to load allocation policy catalog.</p>
        ) : (
          <div className="space-y-2.5">
            {rules.map((rule) => {
              const isEditing = editingRuleId === rule.rule_id;
              return (
                <div
                  key={rule.rule_id}
                  className="rounded-lg border border-slate-200 bg-white p-3.5 transition-colors hover:border-slate-300"
                >
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-bold text-[#1e3a5f]">{rule.rule_id}</span>
                        <span className="text-sm font-semibold text-slate-900">{rule.rule_name}</span>
                        <Badge variant={CLASSIFICATION_VARIANT[rule.classification] ?? "outline"}>
                          {rule.classification}
                        </Badge>
                        <Badge variant="outline" className="text-[11px]">
                          {rule.confirmation_status}
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-600">{rule.description}</p>
                      <p className="text-[11px] text-slate-500">
                        Source: {rule.source_or_justification} · Updated:{" "}
                        {new Date(rule.updated_at).toLocaleString()}
                      </p>
                    </div>

                    {rule.classification !== "CONFIRMED" ? (
                      <div className="shrink-0">
                        {isEditing ? (
                          <div className="flex items-center gap-1.5">
                            <Button
                              type="button"
                              size="sm"
                              onClick={() => void handleSave(rule.rule_id)}
                              disabled={updateMutation.isPending}
                            >
                              <Save className="h-3.5 w-3.5" />
                              <span>Save</span>
                            </Button>
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              onClick={() => setEditingRuleId(null)}
                            >
                              Cancel
                            </Button>
                          </div>
                        ) : (
                          <Button type="button" size="sm" variant="outline" onClick={() => startEdit(rule)}>
                            Configure Default
                          </Button>
                        )}
                      </div>
                    ) : null}
                  </div>

                  {isEditing ? (
                    <div className="mt-2 space-y-1">
                      <label className="block text-[11px] font-medium text-slate-600">
                        Provisional Default JSON Value
                      </label>
                      <Input
                        value={draftJson}
                        onChange={(e) => setDraftJson(e.target.value)}
                        className="font-mono text-xs"
                      />
                    </div>
                  ) : rule.configured_value !== null && rule.configured_value !== undefined ? (
                    <div className="mt-2 rounded bg-slate-50 px-2.5 py-1.5 font-mono text-[11px] text-slate-700">
                      Configured default: {JSON.stringify(rule.configured_value)}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
