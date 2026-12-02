import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Building2,
  CheckCircle2,
  Eye,
  Layers,
  Play,
  ShieldAlert,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { AllocationConflictsPanel } from "@/components/allocations/AllocationConflictsPanel";
import { AllocationRoomVisualizer } from "@/components/allocations/AllocationRoomVisualizer";
import { ProvisionalRulesBanner } from "@/components/allocations/ProvisionalRulesBanner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import {
  useAllocationPolicies,
  useCheckReadiness,
  useCreateAllocation,
  useGeneratePreview,
} from "@/hooks/useAllocations";
import { useBlocks } from "@/hooks/useBlocks";
import { useExamSessions, useExaminations } from "@/hooks/useExaminations";
import { useRooms } from "@/hooks/useRooms";
import type {
  AllocationPreviewResponse,
  AllocationReadinessResponse,
  AllocationType,
  ElectiveOverflowOption,
  PartialBenchPolicyOption,
  ProvisionalPolicyOptions,
  SameBranchAdjacencyOption,
  SeniorJuniorRuleOption,
  TraversalOrderOption,
  TwoSeaterOrientationOption,
} from "@/types/allocation";

interface AllocationWizardProps {
  defaultAllocationType?: AllocationType;
  title?: string;
  description?: string;
}

const STEPS = [
  { id: 1, title: "Examination & Session" },
  { id: 2, title: "Type & Readiness" },
  { id: 3, title: "Blocks & Rooms" },
  { id: 4, title: "Policies & Unresolved Rules" },
  { id: 5, title: "Preview & Commit" },
] as const;

export function AllocationWizard({
  defaultAllocationType = "combined",
  title = "New Seating Allocation Wizard",
  description = "Configure session, physical rooms, provisional simulation policies, preview results, and commit.",
}: AllocationWizardProps) {
  const navigate = useNavigate();
  const [step, setStep] = useState<number>(1);
  const [selectedExamId, setSelectedExamId] = useState("");
  const [selectedSessionId, setSelectedSessionId] = useState("");
  const [allocationType, setAllocationType] = useState<AllocationType>(defaultAllocationType);
  const [allocationName, setAllocationName] = useState("");
  const [notes, setNotes] = useState("");

  const [useAllRooms, setUseAllRooms] = useState(true);
  const [selectedBlockIds, setSelectedBlockIds] = useState<string[]>([]);
  const [selectedRoomIds, setSelectedRoomIds] = useState<string[]>([]);

  const [policyOptions, setPolicyOptions] = useState<ProvisionalPolicyOptions>({
    senior_junior_rule: "neutral_no_role",
    same_branch_adjacency_policy: "avoid_same_branch",
    two_seater_orientation: "neutral",
    elective_overflow_policy: "report_conflict",
    allow_multiple_electives_per_room: false,
    traversal_order: "row_major",
    partial_bench_policy: "fill_active_seats",
    reserved_seat_ids: [],
  });

  const [readiness, setReadiness] = useState<AllocationReadinessResponse | null>(null);
  const [preview, setPreview] = useState<AllocationPreviewResponse | null>(null);
  const [wizardError, setWizardError] = useState<string | null>(null);

  const examsQuery = useExaminations({ is_active: true, page_size: 100 });
  const sessionsQuery = useExamSessions(selectedExamId || null);
  const blocksQuery = useBlocks({ is_active: true, page_size: 100 });
  const roomsQuery = useRooms({ is_active: true, page_size: 200 });
  const policiesQuery = useAllocationPolicies();

  const readinessMutation = useCheckReadiness();
  const previewMutation = useGeneratePreview();
  const createMutation = useCreateAllocation();

  useEffect(() => {
    setAllocationType(defaultAllocationType);
  }, [defaultAllocationType]);

  const exams = examsQuery.data?.items ?? [];
  const sessions = (sessionsQuery.data ?? []).filter((s) => s.is_active);
  const blocks = blocksQuery.data?.items ?? [];
  const allRooms = roomsQuery.data?.items ?? [];
  const policyRules = policiesQuery.data ?? [];
  const unresolvedCatalog = policyRules.filter((r) => r.classification === "UNRESOLVED");

  const filteredRooms =
    selectedBlockIds.length > 0
      ? allRooms.filter((r) => selectedBlockIds.includes(r.block_id))
      : allRooms;

  const selectedCapacity = useAllRooms
    ? allRooms.reduce((sum, r) => sum + r.capacity.calculated_capacity, 0)
    : allRooms
        .filter((r) => selectedRoomIds.includes(r.id))
        .reduce((sum, r) => sum + r.capacity.calculated_capacity, 0);

  const toggleBlock = (blockId: string) => {
    setSelectedBlockIds((prev) =>
      prev.includes(blockId) ? prev.filter((id) => id !== blockId) : [...prev, blockId],
    );
  };

  const toggleRoom = (roomId: string) => {
    setSelectedRoomIds((prev) =>
      prev.includes(roomId) ? prev.filter((id) => id !== roomId) : [...prev, roomId],
    );
  };

  const buildRoomScope = () => ({
    room_ids: useAllRooms ? null : selectedRoomIds,
    block_ids: useAllRooms && selectedBlockIds.length > 0 ? selectedBlockIds : null,
  });

  const handleRunReadiness = async () => {
    if (!selectedSessionId) {
      setWizardError("Select an active examination session first.");
      return;
    }
    setWizardError(null);
    try {
      const scope = buildRoomScope();
      const res = await readinessMutation.mutateAsync({
        examination_session_id: selectedSessionId,
        allocation_type: allocationType,
        ...scope,
        policy_options: policyOptions,
      });
      setReadiness(res);
    } catch (err) {
      setWizardError(err instanceof Error ? err.message : "Failed to run allocation readiness check.");
    }
  };

  const handleRunPreview = async () => {
    if (!selectedSessionId) {
      setWizardError("Select an examination session first.");
      return;
    }
    if (!useAllRooms && selectedRoomIds.length === 0) {
      setWizardError("Select at least one room or choose 'Use all active rooms'.");
      return;
    }
    setWizardError(null);
    try {
      const scope = buildRoomScope();
      const res = await previewMutation.mutateAsync({
        examination_session_id: selectedSessionId,
        allocation_type: allocationType,
        ...scope,
        policy_options: policyOptions,
      });
      setPreview(res);
      setStep(5);
    } catch (err) {
      setWizardError(err instanceof Error ? err.message : "Failed to generate allocation preview.");
    }
  };

  const handleCommit = async () => {
    if (!selectedSessionId) return;
    setWizardError(null);
    try {
      const scope = buildRoomScope();
      const created = await createMutation.mutateAsync({
        examination_session_id: selectedSessionId,
        allocation_type: allocationType,
        ...scope,
        policy_options: policyOptions,
        allocation_name: allocationName.trim() || null,
        notes: notes.trim() || null,
        commit_immediately: true,
      });
      navigate(`/allocations/${created.id}`);
    } catch (err) {
      setWizardError(err instanceof Error ? err.message : "Failed to commit seating allocation.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">{title}</h2>
          <p className="mt-1 text-sm text-slate-500">{description}</p>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={() => navigate("/arrangements")}>
          <ArrowLeft className="h-4 w-4" />
          <span>View All Arrangements</span>
        </Button>
      </div>

      {/* Stepper */}
      <nav aria-label="Allocation Wizard Steps" className="grid gap-2 sm:grid-cols-5">
        {STEPS.map((s) => {
          const active = step === s.id;
          const completed = step > s.id;
          return (
            <button
              key={s.id}
              type="button"
              onClick={() => {
                if (s.id <= step || (s.id === 5 && preview)) {
                  setStep(s.id);
                }
              }}
              className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-left text-xs font-medium transition ${
                active
                  ? "border-[#1e3a5f] bg-[#1e3a5f] text-white"
                  : completed
                    ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                    : "border-slate-200 bg-white text-slate-500"
              }`}
            >
              <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-current text-[11px] font-bold">
                {s.id}
              </span>
              <span className="truncate">{s.title}</span>
            </button>
          );
        })}
      </nav>

      {wizardError ? (
        <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-700">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{wizardError}</span>
        </div>
      ) : null}

      {/* Step 1: Examination & Session */}
      {step === 1 ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Step 1: Select Examination &amp; Session</CardTitle>
            <CardDescription>
              Choose the active examination cycle and session date/slot for which seats will be allocated.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="wizard-exam-select">Examination</Label>
                <Select
                  id="wizard-exam-select"
                  value={selectedExamId}
                  onChange={(e) => {
                    setSelectedExamId(e.target.value);
                    setSelectedSessionId("");
                    setReadiness(null);
                    setPreview(null);
                  }}
                >
                  <option value="">Select examination...</option>
                  {exams.map((exam) => (
                    <option key={exam.id} value={exam.id}>
                      {exam.code} — {exam.name} ({exam.academic_year})
                    </option>
                  ))}
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="wizard-session-select">Examination Session</Label>
                <Select
                  id="wizard-session-select"
                  value={selectedSessionId}
                  disabled={!selectedExamId}
                  onChange={(e) => {
                    setSelectedSessionId(e.target.value);
                    setReadiness(null);
                    setPreview(null);
                  }}
                >
                  <option value="">
                    {selectedExamId ? "Select examination session..." : "Choose examination first"}
                  </option>
                  {sessions.map((sess) => (
                    <option key={sess.id} value={sess.id}>
                      {sess.exam_date} · {sess.session_name} ({sess.session_type} {sess.start_time.slice(0, 5)}–
                      {sess.end_time.slice(0, 5)})
                    </option>
                  ))}
                </Select>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="wizard-allocation-name">Run Title (Optional)</Label>
                <Input
                  id="wizard-allocation-name"
                  placeholder="Auto-generated version title if left blank"
                  value={allocationName}
                  onChange={(e) => setAllocationName(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="wizard-allocation-notes">Administrator Notes (Optional)</Label>
                <Input
                  id="wizard-allocation-notes"
                  placeholder="e.g., Simulation with provisionally configured rooms"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                />
              </div>
            </div>

            <div className="flex justify-end">
              <Button
                type="button"
                disabled={!selectedSessionId}
                onClick={async () => {
                  await handleRunReadiness();
                  setStep(2);
                }}
              >
                <span>Continue to Type &amp; Readiness</span>
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : null}

      {/* Step 2: Allocation Type & Readiness */}
      {step === 2 ? (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle className="text-base">Step 2: Allocation Mode &amp; Eligible Student Readiness</CardTitle>
                <CardDescription>
                  Select regular, elective, or combined allocation and inspect eligible students &amp; existing runs.
                </CardDescription>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => void handleRunReadiness()}
                disabled={readinessMutation.isPending}
              >
                <Play className="h-3.5 w-3.5" />
                <span>Refresh Readiness</span>
              </Button>
            </div>
          </CardHeader>

          <CardContent className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-3">
              {(
                [
                  {
                    type: "regular" as const,
                    label: "Regular Subjects Only",
                    desc: "Senior – Junior – Senior / Junior – Senior bench patterns.",
                  },
                  {
                    type: "elective" as const,
                    label: "Elective Groups Only",
                    desc: "Group-aware room isolation & overflow reporting (V-05/V-06).",
                  },
                  {
                    type: "combined" as const,
                    label: "Combined Session Run",
                    desc: "Allocates elective cohorts first, then regular candidates in remaining rooms.",
                  },
                ] as const
              ).map((mode) => (
                <button
                  key={mode.type}
                  type="button"
                  onClick={() => {
                    setAllocationType(mode.type);
                    setPreview(null);
                  }}
                  className={`rounded-lg border p-3 text-left transition ${
                    allocationType === mode.type
                      ? "border-[#1e3a5f] bg-[#1e3a5f]/5 ring-1 ring-[#1e3a5f]"
                      : "border-slate-200 hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-slate-900">{mode.label}</span>
                    {allocationType === mode.type ? <CheckCircle2 className="h-4 w-4 text-[#1e3a5f]" /> : null}
                  </div>
                  <p className="mt-1 text-xs text-slate-500">{mode.desc}</p>
                </button>
              ))}
            </div>

            {readinessMutation.isPending ? (
              <p className="py-4 text-center text-sm text-slate-500">Validating eligible candidates and session mappings...</p>
            ) : readiness ? (
              <div className="space-y-3">
                <div className="grid gap-3 sm:grid-cols-4">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] uppercase text-slate-500">Eligible Candidates</p>
                    <p className="mt-1 text-xl font-bold text-slate-900">{readiness.unique_eligible_students}</p>
                    <p className="text-[11px] text-slate-500">
                      {readiness.regular_candidate_count} regular · {readiness.elective_candidate_count} elective
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] uppercase text-slate-500">Active Rooms</p>
                    <p className="mt-1 text-xl font-bold text-slate-900">{readiness.active_room_count}</p>
                    <p className="text-[11px] text-slate-500">{readiness.total_available_seats} active seats total</p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] uppercase text-slate-500">Existing Session Versions</p>
                    <p className="mt-1 text-xl font-bold text-slate-900">{readiness.existing_allocation_count}</p>
                    <p className="text-[11px] text-slate-500">
                      {readiness.latest_version_number ? `Latest: v${readiness.latest_version_number}` : "First run"}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] uppercase text-slate-500">Readiness Status</p>
                    <div className="mt-1">
                      <Badge variant={readiness.is_ready ? "success" : "destructive"}>
                        {readiness.is_ready ? "Ready to Preview" : "Blocking Issues Found"}
                      </Badge>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500">
                      {readiness.blocking_issues.length} blocking · {readiness.warnings.length} warnings
                    </p>
                  </div>
                </div>

                {readiness.has_existing_allocations ? (
                  <div className="rounded-lg border border-sky-200 bg-sky-50 px-3.5 py-2.5 text-xs text-sky-900">
                    This session already has {readiness.existing_allocation_count} allocation version(s). Committing a
                    new run will safely create a higher version while keeping previous allocations intact.
                  </div>
                ) : null}

                {readiness.blocking_issues.length > 0 ? (
                  <AllocationConflictsPanel conflicts={readiness.blocking_issues} />
                ) : null}
              </div>
            ) : null}

            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(1)}>
                <ArrowLeft className="h-4 w-4" />
                <span>Back</span>
              </Button>
              <Button type="button" onClick={() => setStep(3)}>
                <span>Continue to Blocks &amp; Rooms</span>
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : null}

      {/* Step 3: Block & Room Selection */}
      {step === 3 ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Building2 className="h-5 w-5 text-[#1e3a5f]" />
              <span>Step 3: Select Available Blocks &amp; Rooms</span>
            </CardTitle>
            <CardDescription>
              Use all active rooms across campus or restrict seating generation to specific blocks or rooms.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3">
              <label className="flex items-center gap-2 text-sm font-medium text-slate-800">
                <input
                  type="checkbox"
                  checked={useAllRooms}
                  onChange={(e) => setUseAllRooms(e.target.checked)}
                />
                <span>Include all active examination rooms automatically</span>
              </label>
              <Badge variant="default">
                Selected usable capacity: {selectedCapacity.toLocaleString()} physical seats
              </Badge>
            </div>

            {blocks.length > 0 ? (
              <div className="space-y-2">
                <Label className="text-xs">Filter by Blocks (Optional)</Label>
                <div className="flex flex-wrap gap-2">
                  {blocks.map((block) => (
                    <Button
                      key={block.id}
                      type="button"
                      size="sm"
                      variant={selectedBlockIds.includes(block.id) ? "default" : "outline"}
                      onClick={() => toggleBlock(block.id)}
                    >
                      {block.code} — {block.name} ({block.active_room_count} rooms)
                    </Button>
                  ))}
                </div>
              </div>
            ) : null}

            {!useAllRooms ? (
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {filteredRooms.map((room) => {
                  const chosen = selectedRoomIds.includes(room.id);
                  return (
                    <button
                      key={room.id}
                      type="button"
                      onClick={() => toggleRoom(room.id)}
                      className={`flex items-center justify-between rounded-lg border p-3 text-left text-xs transition ${
                        chosen ? "border-[#1e3a5f] bg-[#1e3a5f]/5 ring-1 ring-[#1e3a5f]" : "border-slate-200 hover:border-slate-300"
                      }`}
                    >
                      <div>
                        <p className="font-semibold text-slate-900">
                          {room.block.code}-{room.room_number}
                        </p>
                        <p className="text-slate-500">
                          Floor {room.floor_number} · {room.room_type}
                        </p>
                      </div>
                      <Badge variant={chosen ? "default" : "secondary"}>
                        {room.capacity.calculated_capacity} seats
                      </Badge>
                    </button>
                  );
                })}
              </div>
            ) : null}

            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(2)}>
                <ArrowLeft className="h-4 w-4" />
                <span>Back</span>
              </Button>
              <Button type="button" onClick={() => setStep(4)}>
                <span>Continue to Policies &amp; Unresolved Rules</span>
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : null}

      {/* Step 4: Policy Review & Provisional Simulation Settings */}
      {step === 4 ? (
        <div className="space-y-4">
          <ProvisionalRulesBanner
            isProvisional={unresolvedCatalog.length > 0}
            provisionalLabel="PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED"
            unresolvedDependencies={unresolvedCatalog.map((r) => ({
              rule_id: r.rule_id,
              rule_name: r.rule_name,
              classification: r.classification,
              provisional_value: r.configured_value,
              why_it_matters: r.description,
              affected_student_count: readiness?.unique_eligible_students ?? 0,
              affected_room_count: useAllRooms ? allRooms.length : selectedRoomIds.length,
              affected_bench_count: 0,
            }))}
          />

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <ShieldAlert className="h-5 w-5 text-[#1e3a5f]" />
                <span>Step 4: Allocation Policy Options (Provisional Controls for V-02..V-08)</span>
              </CardTitle>
              <CardDescription>
                Every selection made below is recorded inside the run&apos;s policy_snapshot. Unresolved university
                rules remain explicitly flagged on generated outputs.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <div className="space-y-1.5">
                  <Label htmlFor="opt-v02">V-02: Senior vs. Junior Role Assignment</Label>
                  <Select
                    id="opt-v02"
                    value={policyOptions.senior_junior_rule}
                    onChange={(e) =>
                      setPolicyOptions((p) => ({ ...p, senior_junior_rule: e.target.value as SeniorJuniorRuleOption }))
                    }
                  >
                    <option value="neutral_no_role">Neutral (No Senior/Junior Assumption)</option>
                    <option value="by_semester_desc">Provisional: Higher Semester = Senior</option>
                    <option value="by_admission_year_asc">Provisional: Earlier Admission Year = Senior</option>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="opt-v03">V-03: Same-Branch Adjacency</Label>
                  <Select
                    id="opt-v03"
                    value={policyOptions.same_branch_adjacency_policy}
                    onChange={(e) =>
                      setPolicyOptions((p) => ({
                        ...p,
                        same_branch_adjacency_policy: e.target.value as SameBranchAdjacencyOption,
                      }))
                    }
                  >
                    <option value="avoid_same_branch">Avoid Same-Branch / Same-Subject on Bench</option>
                    <option value="allow_same_branch">Allow Same-Branch Fallback</option>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="opt-v04">V-04: Two-Seater Orientation</Label>
                  <Select
                    id="opt-v04"
                    value={policyOptions.two_seater_orientation}
                    onChange={(e) =>
                      setPolicyOptions((p) => ({
                        ...p,
                        two_seater_orientation: e.target.value as TwoSeaterOrientationOption,
                      }))
                    }
                  >
                    <option value="neutral">Neutral / Invigilator Default (Junior - Senior)</option>
                    <option value="left_junior_right_senior">Left Junior / Right Senior</option>
                    <option value="left_senior_right_junior">Left Senior / Right Junior</option>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="opt-v05">V-05: Elective Overflow Policy</Label>
                  <Select
                    id="opt-v05"
                    value={policyOptions.elective_overflow_policy || "report_conflict"}
                    onChange={(e) =>
                      setPolicyOptions((p) => ({
                        ...p,
                        elective_overflow_policy: e.target.value as ElectiveOverflowOption,
                      }))
                    }
                  >
                    <option value="report_conflict">Safe Default: Report Overflow Conflict (No Silent Split)</option>
                    <option value="split_across_rooms">Provisional: Split Overflow Across Rooms</option>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="opt-v07">V-07: Bench Traversal Order</Label>
                  <Select
                    id="opt-v07"
                    value={policyOptions.traversal_order}
                    onChange={(e) =>
                      setPolicyOptions((p) => ({ ...p, traversal_order: e.target.value as TraversalOrderOption }))
                    }
                  >
                    <option value="row_major">Provisional: Row-Major</option>
                    <option value="column_major">Provisional: Column-Major</option>
                    <option value="serpentine">Provisional: Serpentine Rows</option>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="opt-v08">V-08: Partial / Disabled Benches</Label>
                  <Select
                    id="opt-v08"
                    value={policyOptions.partial_bench_policy}
                    onChange={(e) =>
                      setPolicyOptions((p) => ({
                        ...p,
                        partial_bench_policy: e.target.value as PartialBenchPolicyOption,
                      }))
                    }
                  >
                    <option value="fill_active_seats">Fill Active Seats on Partially Disabled Benches</option>
                    <option value="skip_partial_benches">Skip Partially Disabled Benches</option>
                  </Select>
                </div>
              </div>

              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={policyOptions.allow_multiple_electives_per_room}
                  onChange={(e) =>
                    setPolicyOptions((p) => ({ ...p, allow_multiple_electives_per_room: e.target.checked }))
                  }
                />
                <span>Provisional V-06: Allow sharing one room across multiple non-conflicting elective groups</span>
              </label>

              <div className="flex justify-between pt-2">
                <Button type="button" variant="outline" onClick={() => setStep(3)}>
                  <ArrowLeft className="h-4 w-4" />
                  <span>Back</span>
                </Button>
                <Button type="button" onClick={() => void handleRunPreview()} disabled={previewMutation.isPending}>
                  <Eye className="h-4 w-4" />
                  <span>{previewMutation.isPending ? "Generating Preview..." : "Generate Non-Persisting Preview"}</span>
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      ) : null}

      {/* Step 5: Preview & Commit */}
      {step === 5 && preview ? (
        <div className="space-y-4">
          <ProvisionalRulesBanner
            isProvisional={preview.is_provisional}
            provisionalLabel={preview.provisional_label}
            unresolvedDependencies={preview.unresolved_dependencies}
          />

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Eligible Students</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{preview.total_eligible_students}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Assigned in Preview</p>
                <p className="mt-1 text-2xl font-bold text-emerald-700">{preview.allocated_students}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Unallocated</p>
                <p className="mt-1 text-2xl font-bold text-rose-700">{preview.unallocated_students}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Seats Used / Available</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">
                  {preview.occupied_seats}/{preview.total_available_seats}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Rooms Used / Conflicts</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">
                  {preview.total_rooms_used} rooms · {preview.conflict_count} alerts
                </p>
              </CardContent>
            </Card>
          </div>

          {preview.elective_groups.length > 0 ? (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-base">
                  <Layers className="h-5 w-5 text-[#1e3a5f]" />
                  <span>Elective Group Placement Breakdown</span>
                </CardTitle>
              </CardHeader>
              <CardContent className="grid gap-3 md:grid-cols-2">
                {preview.elective_groups.map((eg) => (
                  <div key={eg.elective_group_id} className="rounded-lg border border-slate-200 p-3 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-slate-900">
                        {eg.group_code} — {eg.group_name} ({eg.subject_code})
                      </span>
                      <Badge variant={eg.overflow_count > 0 ? "destructive" : "success"}>
                        {eg.assigned_count}/{eg.student_count} seated
                      </Badge>
                    </div>
                    <p className="mt-1 text-slate-600">
                      Policy: {eg.grouping_policy} · Overflow: {eg.overflow_policy} · Suggested/Assigned rooms:{" "}
                      {eg.assigned_room_labels.length > 0
                        ? eg.assigned_room_labels.join(", ")
                        : eg.suggested_room_labels.join(", ") || "None"}
                    </p>
                    {eg.conflict_explanation ? (
                      <p className="mt-1 font-medium text-rose-700">{eg.conflict_explanation}</p>
                    ) : null}
                  </div>
                ))}
              </CardContent>
            </Card>
          ) : null}

          <AllocationRoomVisualizer rooms={preview.rooms} isEditable={false} />

          <AllocationConflictsPanel conflicts={preview.conflicts} canResolve={false} />

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4">
            <Button type="button" variant="outline" onClick={() => setStep(4)}>
              <ArrowLeft className="h-4 w-4" />
              <span>Adjust Policies &amp; Re-Preview</span>
            </Button>
            <Button type="button" onClick={() => void handleCommit()} disabled={createMutation.isPending}>
              <CheckCircle2 className="h-4 w-4" />
              <span>
                {createMutation.isPending ? "Committing Allocation..." : "Commit Versioned Allocation to Database"}
              </span>
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
