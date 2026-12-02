import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  History,
  Layers,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { AllocationAuditPanel } from "@/components/allocations/AllocationAuditPanel";
import { AllocationConflictsPanel } from "@/components/allocations/AllocationConflictsPanel";
import { AllocationRoomVisualizer } from "@/components/allocations/AllocationRoomVisualizer";
import { ProvisionalRulesBanner } from "@/components/allocations/ProvisionalRulesBanner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  useAddManualAssignment,
  useAllocationAudit,
  useAllocationConflicts,
  useAllocationDetail,
  useAllocationRooms,
  useMoveManualAssignment,
  useRegenerateAllocation,
  useRemoveManualAssignment,
  useSwapAssignments,
  useUnallocatedStudents,
  useUpdateAllocationConflict,
  useUpdateAllocationStatus,
} from "@/hooks/useAllocations";

type DetailTab = "overview" | "rooms" | "conflicts" | "audit";

interface AllocationDetailViewProps {
  allocationId: string;
  initialTab?: DetailTab;
}

const STATUS_BADGE: Record<string, "success" | "warning" | "destructive" | "outline" | "default"> = {
  APPROVED: "success",
  PUBLISHED: "success",
  GENERATED: "default",
  REVIEW_REQUIRED: "warning",
  DRAFT: "outline",
  ARCHIVED: "outline",
  FAILED: "destructive",
};

export function AllocationDetailView({ allocationId, initialTab = "overview" }: AllocationDetailViewProps) {
  const navigate = useNavigate();
  const [tab, setTab] = useState<DetailTab>(initialTab);
  const [statusReason, setStatusReason] = useState("");
  const [regenReason, setRegenReason] = useState("");
  const [bannerError, setBannerError] = useState<string | null>(null);

  const detailQuery = useAllocationDetail(allocationId);
  const roomsQuery = useAllocationRooms(allocationId, true);
  const unallocatedQuery = useUnallocatedStudents(allocationId);
  const conflictsQuery = useAllocationConflicts(allocationId);
  const auditQuery = useAllocationAudit(allocationId);

  const regenerateMutation = useRegenerateAllocation(allocationId);
  const statusMutation = useUpdateAllocationStatus(allocationId);
  const updateConflictMutation = useUpdateAllocationConflict(allocationId);
  const addAssignmentMutation = useAddManualAssignment(allocationId);
  const moveAssignmentMutation = useMoveManualAssignment(allocationId);
  const removeAssignmentMutation = useRemoveManualAssignment(allocationId);
  const swapAssignmentsMutation = useSwapAssignments(allocationId);

  if (detailQuery.isLoading) {
    return <p className="py-10 text-center text-sm text-slate-500">Loading seating allocation details...</p>;
  }

  if (detailQuery.isError || !detailQuery.data) {
    return (
      <Card>
        <CardContent className="py-10 text-center text-sm text-rose-600">
          Failed to load seating allocation run. Verify backend connectivity or allocation ID.
        </CardContent>
      </Card>
    );
  }

  const alloc = detailQuery.data;
  const isManualBusy =
    addAssignmentMutation.isPending ||
    moveAssignmentMutation.isPending ||
    removeAssignmentMutation.isPending ||
    swapAssignmentsMutation.isPending;

  const handleStatusChange = async (nextStatus: "APPROVED" | "ARCHIVED") => {
    setBannerError(null);
    try {
      await statusMutation.mutateAsync({
        status: nextStatus,
        reason: statusReason.trim() || null,
      });
      setStatusReason("");
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : "Failed to update allocation status.");
    }
  };

  const handleRegenerate = async () => {
    setBannerError(null);
    try {
      const nextVersion = await regenerateMutation.mutateAsync({
        reason: regenReason.trim() || `Regenerated version from v${alloc.version_number}`,
        commit_immediately: true,
      });
      setRegenReason("");
      navigate(`/allocations/${nextVersion.id}`);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : "Failed to regenerate allocation.");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-xl font-semibold tracking-tight text-slate-900">{alloc.allocation_name}</h2>
            <Badge variant="default">v{alloc.version_number}</Badge>
            <Badge variant={STATUS_BADGE[alloc.status] ?? "outline"}>{alloc.status}</Badge>
            <Badge variant="outline">{alloc.allocation_type.toUpperCase()}</Badge>
          </div>
          <p className="mt-1 text-sm text-slate-500">
            {alloc.examination_code} ({alloc.examination_name}) · {alloc.exam_date} · {alloc.session_name}
            {alloc.supersedes_allocation_id ? " · Supersedes earlier version" : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => navigate("/arrangements")}>
            <ArrowLeft className="h-4 w-4" />
            <span>Back to Arrangements</span>
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={regenerateMutation.isPending}
            onClick={() => void handleRegenerate()}
          >
            <RefreshCw className={`h-4 w-4 ${regenerateMutation.isPending ? "animate-spin" : ""}`} />
            <span>Regenerate New Version</span>
          </Button>
        </div>
      </div>

      {bannerError ? (
        <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{bannerError}</span>
        </div>
      ) : null}

      <ProvisionalRulesBanner
        isProvisional={alloc.is_provisional}
        provisionalLabel={alloc.provisional_label}
        unresolvedDependencies={alloc.unresolved_dependencies}
      />

      {/* Tabs */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 pb-2">
        {(
          [
            { id: "overview" as const, label: "Overview & Policies", icon: Layers },
            { id: "rooms" as const, label: `Rooms & Seats (${roomsQuery.data?.length ?? alloc.total_rooms_used})`, icon: CheckCircle2 },
            { id: "conflicts" as const, label: `Conflicts (${conflictsQuery.data?.length ?? alloc.conflict_count})`, icon: ShieldAlert },
            { id: "audit" as const, label: `Audit Trail (${auditQuery.data?.length ?? 0})`, icon: History },
          ] as const
        ).map((item) => {
          const Icon = item.icon;
          return (
            <Button
              key={item.id}
              type="button"
              size="sm"
              variant={tab === item.id ? "default" : "ghost"}
              onClick={() => setTab(item.id)}
            >
              <Icon className="h-4 w-4" />
              <span>{item.label}</span>
            </Button>
          );
        })}
      </div>

      {tab === "overview" ? (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Total Eligible</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{alloc.total_students}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Allocated</p>
                <p className="mt-1 text-2xl font-bold text-emerald-700">{alloc.allocated_students}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Unallocated</p>
                <p className="mt-1 text-2xl font-bold text-rose-700">{alloc.unallocated_students}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Rooms / Capacity</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">
                  {alloc.total_rooms_used} / {alloc.total_available_seats}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Open Conflicts</p>
                <p className="mt-1 text-2xl font-bold text-amber-700">{alloc.open_conflict_count}</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Version Governance &amp; Lifecycle Controls</CardTitle>
              <CardDescription>
                Approve provisional runs with explicit sign-off notes, archive obsolete versions, or regenerate v
                {alloc.version_number + 1} without overwriting history.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex flex-wrap items-center gap-2">
                <Input
                  placeholder="Optional justification for approval/archival..."
                  value={statusReason}
                  onChange={(e) => setStatusReason(e.target.value)}
                  className="max-w-md text-xs"
                />
                {alloc.status !== "APPROVED" && alloc.status !== "ARCHIVED" ? (
                  <Button
                    type="button"
                    size="sm"
                    disabled={statusMutation.isPending}
                    onClick={() => void handleStatusChange("APPROVED")}
                  >
                    Approve Run
                  </Button>
                ) : null}
                {alloc.status !== "ARCHIVED" ? (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={statusMutation.isPending}
                    onClick={() => void handleStatusChange("ARCHIVED")}
                  >
                    Archive Version
                  </Button>
                ) : null}
              </div>

              <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
                <Input
                  placeholder="Optional reason for regenerating a new version..."
                  value={regenReason}
                  onChange={(e) => setRegenReason(e.target.value)}
                  className="max-w-md text-xs"
                />
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={regenerateMutation.isPending}
                  onClick={() => void handleRegenerate()}
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  <span>Create Version v{alloc.version_number + 1}</span>
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Recorded Policy Snapshot</CardTitle>
            </CardHeader>
            <CardContent>
              <pre className="max-h-72 overflow-auto rounded-lg bg-slate-900 p-3 text-xs text-slate-100">
                {JSON.stringify(alloc.policy_snapshot, null, 2)}
              </pre>
            </CardContent>
          </Card>
        </div>
      ) : null}

      {tab === "rooms" ? (
        roomsQuery.isLoading ? (
          <p className="py-8 text-center text-sm text-slate-500">Loading room-wise bench layout...</p>
        ) : (
          <AllocationRoomVisualizer
            rooms={roomsQuery.data ?? []}
            unallocatedStudents={unallocatedQuery.data ?? []}
            isEditable={alloc.status !== "ARCHIVED"}
            isBusy={isManualBusy}
            onAssignUnallocated={async (p) => {
              await addAssignmentMutation.mutateAsync(p);
            }}
            onMoveAssignment={async ({ assignmentId, target_seat_position_id, reason }) => {
              await moveAssignmentMutation.mutateAsync({
                assignmentId,
                payload: { target_seat_position_id, reason },
              });
            }}
            onRemoveAssignment={async ({ assignmentId, reason }) => {
              await removeAssignmentMutation.mutateAsync({
                assignmentId,
                payload: { reason },
              });
            }}
            onSwapAssignments={async (p) => {
              await swapAssignmentsMutation.mutateAsync(p);
            }}
          />
        )
      ) : null}

      {tab === "conflicts" ? (
        <AllocationConflictsPanel
          conflicts={conflictsQuery.data ?? alloc.conflicts}
          canResolve={alloc.status !== "ARCHIVED"}
          isUpdating={updateConflictMutation.isPending}
          onUpdateConflict={async (conflictId, payload) => {
            await updateConflictMutation.mutateAsync({ conflictId, payload });
          }}
        />
      ) : null}

      {tab === "audit" ? (
        <AllocationAuditPanel logs={auditQuery.data ?? []} isLoading={auditQuery.isLoading} />
      ) : null}
    </div>
  );
}
