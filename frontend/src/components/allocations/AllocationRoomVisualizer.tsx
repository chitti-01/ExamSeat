import { AlertTriangle, Armchair, ArrowLeftRight, MoveRight, Plus, Trash2, User } from "lucide-react";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import type {
  RoomAllocationView,
  SeatSlotPreview,
  UnallocatedStudent,
} from "@/types/allocation";

interface AllocationRoomVisualizerProps {
  rooms: RoomAllocationView[];
  unallocatedStudents?: UnallocatedStudent[];
  isEditable?: boolean;
  isBusy?: boolean;
  onAssignUnallocated?: (payload: {
    student_id: string;
    examination_subject_id: string;
    seat_position_id: string;
    reason: string;
  }) => Promise<void>;
  onMoveAssignment?: (payload: {
    assignmentId: string;
    target_seat_position_id: string;
    reason: string;
  }) => Promise<void>;
  onRemoveAssignment?: (payload: { assignmentId: string; reason: string }) => Promise<void>;
  onSwapAssignments?: (payload: {
    assignment_a_id: string;
    assignment_b_id: string;
    reason: string;
  }) => Promise<void>;
}

function getSeatAppearance(seat: SeatSlotPreview, selected: boolean): string {
  const ring = selected ? "ring-2 ring-[#1e3a5f] ring-offset-1" : "";
  if (!seat.seat_is_active) {
    return `border-slate-200 bg-slate-100 text-slate-400 ${ring}`;
  }
  if (seat.is_reserved) {
    return `border-indigo-300 bg-indigo-50 text-indigo-800 ${ring}`;
  }
  if (seat.has_conflict) {
    return `border-rose-400 bg-rose-50 text-rose-900 ${ring}`;
  }
  if (seat.is_occupied && seat.is_manual_override) {
    return `border-amber-400 bg-amber-50 text-amber-950 ${ring}`;
  }
  if (seat.is_occupied) {
    return `border-emerald-300 bg-emerald-50/90 text-emerald-950 ${ring}`;
  }
  return `border-slate-300 bg-white text-slate-700 hover:border-slate-400 ${ring}`;
}

export function AllocationRoomVisualizer({
  rooms,
  unallocatedStudents = [],
  isEditable = false,
  isBusy = false,
  onAssignUnallocated,
  onMoveAssignment,
  onRemoveAssignment,
  onSwapAssignments,
}: AllocationRoomVisualizerProps) {
  const [selectedRoomId, setSelectedRoomId] = useState<string>("");
  const [selectedSeat, setSelectedSeat] = useState<SeatSlotPreview | null>(null);
  const [manualReason, setManualReason] = useState("");
  const [targetSeatId, setTargetSeatId] = useState("");
  const [swapTargetAssignmentId, setSwapTargetAssignmentId] = useState("");
  const [assignCandidateKey, setAssignCandidateKey] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (rooms.length === 0) {
      setSelectedRoomId("");
      setSelectedSeat(null);
      return;
    }
    if (!rooms.some((r) => r.room_id === selectedRoomId)) {
      setSelectedRoomId(rooms[0].room_id);
      setSelectedSeat(null);
    }
  }, [rooms, selectedRoomId]);

  const activeRoom = rooms.find((r) => r.room_id === selectedRoomId) ?? rooms[0] ?? null;

  // Keep selectedSeat refreshed if rooms reload after manual edit
  useEffect(() => {
    if (!selectedSeat || !activeRoom) return;
    for (const bench of activeRoom.benches) {
      const updated = bench.seat_slots.find((s) => s.seat_position_id === selectedSeat.seat_position_id);
      if (updated) {
        setSelectedSeat(updated);
        return;
      }
    }
  }, [activeRoom, selectedSeat]);

  if (rooms.length === 0) {
    return (
      <Card>
        <CardContent className="py-10 text-center text-sm text-slate-500">
          No rooms are present in this allocation preview or run.
        </CardContent>
      </Card>
    );
  }

  const allEmptySeats = rooms.flatMap((room) =>
    room.benches.flatMap((bench) =>
      bench.seat_slots
        .filter((s) => s.seat_is_active && !s.is_reserved && !s.is_occupied)
        .map((s) => ({
          id: s.seat_position_id,
          label: `${room.block_code}-${room.room_number} · ${s.seat_number} (${s.position_label})`,
        })),
    ),
  );

  const allOccupiedAssignments = rooms.flatMap((room) =>
    room.benches.flatMap((bench) =>
      bench.seat_slots
        .filter((s) => s.is_occupied && s.assignment_id && s.assignment_id !== selectedSeat?.assignment_id)
        .map((s) => ({
          assignmentId: s.assignment_id!,
          label: `${s.student_usn} (${s.student_full_name}) — ${room.block_code}-${room.room_number} ${s.seat_number}`,
        })),
    ),
  );

  const handleAction = async (fn: () => Promise<void>) => {
    setActionError(null);
    if (manualReason.trim().length < 3) {
      setActionError("Please enter an audit reason (at least 3 characters) before modifying seats.");
      return;
    }
    try {
      await fn();
      setManualReason("");
      setTargetSeatId("");
      setSwapTargetAssignmentId("");
      setAssignCandidateKey("");
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to apply seat override.");
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-3">
        <div className="flex flex-wrap items-center gap-2">
          {rooms.map((room) => (
            <Button
              key={room.room_id}
              type="button"
              size="sm"
              variant={room.room_id === activeRoom?.room_id ? "default" : "outline"}
              onClick={() => {
                setSelectedRoomId(room.room_id);
                setSelectedSeat(null);
              }}
            >
              <span>
                {room.block_code}-{room.room_number}
              </span>
              <Badge variant={room.room_id === activeRoom?.room_id ? "outline" : "secondary"} className="ml-1 text-[10px]">
                {room.occupied_seats}/{room.capacity}
              </Badge>
            </Button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-xs border border-emerald-400 bg-emerald-100" /> Occupied
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-xs border border-slate-300 bg-white" /> Empty
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-xs border border-amber-400 bg-amber-100" /> Manual Override
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-xs border border-indigo-400 bg-indigo-100" /> Reserved
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-xs border border-rose-400 bg-rose-100" /> Conflict
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-xs border border-slate-300 bg-slate-200" /> Inactive
          </span>
        </div>
      </div>

      {activeRoom ? (
        <div className="grid gap-4 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <CardHeader className="pb-3">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <CardTitle className="text-base">
                    {activeRoom.block_name} ({activeRoom.block_code}) — Room {activeRoom.room_number}
                    {activeRoom.room_name ? ` · ${activeRoom.room_name}` : ""}
                  </CardTitle>
                  <CardDescription>
                    Floor {activeRoom.floor_number} · Capacity {activeRoom.capacity} · Occupied{" "}
                    {activeRoom.occupied_seats} · Empty {activeRoom.empty_seats}
                    {activeRoom.reserved_seats > 0 ? ` · Reserved ${activeRoom.reserved_seats}` : ""}
                  </CardDescription>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {Object.entries(activeRoom.subject_distribution).map(([code, count]) => (
                    <Badge key={code} variant="secondary">
                      {code}: {count}
                    </Badge>
                  ))}
                  {Object.entries(activeRoom.elective_group_distribution).map(([eg, count]) => (
                    <Badge key={eg} variant="default">
                      Elective {eg}: {count}
                    </Badge>
                  ))}
                </div>
              </div>
            </CardHeader>

            <CardContent className="space-y-3">
              <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-3 py-1.5 text-center text-[11px] font-medium uppercase tracking-wider text-slate-500">
                Front of Hall / Invigilator Desk
              </div>

              {activeRoom.benches.length === 0 ? (
                <p className="py-8 text-center text-sm text-slate-500">No physical benches configured in this room.</p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {activeRoom.benches.map((bench) => (
                    <div
                      key={bench.bench_id}
                      className={`rounded-lg border p-2.5 ${
                        bench.bench_is_active ? "border-slate-200 bg-slate-50/70" : "border-slate-200 bg-slate-100/70 opacity-75"
                      }`}
                    >
                      <div className="mb-2 flex items-center justify-between text-xs">
                        <span className="font-semibold text-slate-800">
                          Bench {bench.bench_number}{" "}
                          <span className="font-normal text-slate-500">
                            (R{bench.row_number}·C{bench.column_number})
                          </span>
                        </span>
                        <span className="text-[11px] text-slate-500">
                          {bench.occupied_count}/{bench.active_seat_count} filled
                        </span>
                      </div>

                      <div
                        className={`grid gap-1.5 ${
                          bench.seat_slots.length >= 3 ? "grid-cols-3" : "grid-cols-2"
                        }`}
                      >
                        {bench.seat_slots.map((slot) => {
                          const isSelected = selectedSeat?.seat_position_id === slot.seat_position_id;
                          return (
                            <button
                              key={slot.seat_position_id}
                              type="button"
                              onClick={() => {
                                setSelectedSeat(slot);
                                setActionError(null);
                              }}
                              className={`flex min-h-[70px] flex-col justify-between rounded-md border p-1.5 text-left transition ${getSeatAppearance(
                                slot,
                                isSelected,
                              )}`}
                            >
                              <div className="flex items-center justify-between gap-1 text-[10px] font-semibold">
                                <span>{slot.seat_number}</span>
                                <span className="opacity-70">{slot.position_label.slice(0, 1)}</span>
                              </div>
                              {slot.is_occupied ? (
                                <div className="space-y-0.5">
                                  <div className="truncate font-mono text-[11px] font-bold">
                                    {slot.student_usn}
                                  </div>
                                  <div className="truncate text-[10px]">
                                    {slot.branch_code} · {slot.subject_code}
                                  </div>
                                </div>
                              ) : !slot.seat_is_active ? (
                                <span className="text-[10px]">Disabled</span>
                              ) : slot.is_reserved ? (
                                <span className="text-[10px] font-medium">Reserved</span>
                              ) : (
                                <span className="text-[10px] text-slate-400">Empty</span>
                              )}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Seat Inspector & Manual Controls */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="flex items-center gap-2 text-sm">
                <Armchair className="h-4 w-4 text-[#1e3a5f]" />
                <span>Seat Inspector</span>
              </CardTitle>
              <CardDescription className="text-xs">
                Click any seat position on the left to inspect student details or apply audited adjustments.
              </CardDescription>
            </CardHeader>

            <CardContent className="space-y-4">
              {!selectedSeat ? (
                <p className="py-6 text-center text-xs text-slate-500">
                  No seat selected yet. Select a physical seat in Room {activeRoom.room_number}.
                </p>
              ) : (
                <div className="space-y-3">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-bold text-slate-900">{selectedSeat.seat_number}</span>
                      <Badge variant={selectedSeat.is_occupied ? "success" : selectedSeat.seat_is_active ? "outline" : "secondary"}>
                        {!selectedSeat.seat_is_active
                          ? "Inactive"
                          : selectedSeat.is_reserved
                            ? "Reserved"
                            : selectedSeat.is_occupied
                              ? "Occupied"
                              : "Available"}
                      </Badge>
                    </div>
                    <p className="mt-1 text-slate-500">
                      Position {selectedSeat.position_index} ({selectedSeat.position_label})
                      {selectedSeat.seat_role_hint ? ` · Role hint: ${selectedSeat.seat_role_hint}` : ""}
                    </p>
                  </div>

                  {selectedSeat.is_occupied ? (
                    <div className="space-y-2 rounded-lg border border-slate-200 p-3 text-xs">
                      <div className="flex items-center gap-2 font-semibold text-slate-900">
                        <User className="h-4 w-4 text-[#1e3a5f]" />
                        <span>{selectedSeat.student_full_name}</span>
                      </div>
                      <dl className="grid grid-cols-2 gap-1.5 text-[11px]">
                        <dt className="text-slate-500">USN</dt>
                        <dd className="font-mono font-semibold text-slate-900">{selectedSeat.student_usn}</dd>
                        <dt className="text-slate-500">Branch</dt>
                        <dd className="text-slate-900">
                          {selectedSeat.branch_name} ({selectedSeat.branch_code})
                        </dd>
                        {selectedSeat.semester !== null && selectedSeat.semester !== undefined ? (
                          <>
                            <dt className="text-slate-500">Semester</dt>
                            <dd className="text-slate-900">Sem {selectedSeat.semester}</dd>
                          </>
                        ) : null}
                        {selectedSeat.admission_year ? (
                          <>
                            <dt className="text-slate-500">Admission Year</dt>
                            <dd className="text-slate-900">{selectedSeat.admission_year}</dd>
                          </>
                        ) : null}
                        <dt className="text-slate-500">Subject</dt>
                        <dd className="text-slate-900">
                          {selectedSeat.subject_code} — {selectedSeat.subject_name}
                        </dd>
                        {selectedSeat.elective_group_code ? (
                          <>
                            <dt className="text-slate-500">Elective Group</dt>
                            <dd className="text-slate-900">
                              {selectedSeat.elective_group_code} ({selectedSeat.elective_group_name})
                            </dd>
                          </>
                        ) : null}
                      </dl>
                      {selectedSeat.is_manual_override ? (
                        <div className="rounded bg-amber-50 p-2 text-[11px] text-amber-900">
                          Manual override: {selectedSeat.override_reason || "Adjusted by admin"}
                        </div>
                      ) : null}
                    </div>
                  ) : null}

                  {actionError ? (
                    <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-2.5 text-xs text-rose-700">
                      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>{actionError}</span>
                    </div>
                  ) : null}

                  {isEditable && selectedSeat.seat_is_active && !selectedSeat.is_reserved ? (
                    <div className="space-y-3 border-t border-slate-200 pt-3">
                      <div className="space-y-1">
                        <Label htmlFor="manual-override-reason" className="text-xs">
                          Mandatory Audit Reason
                        </Label>
                        <Input
                          id="manual-override-reason"
                          placeholder="e.g., Medical accessibility seat change"
                          value={manualReason}
                          onChange={(e) => setManualReason(e.target.value)}
                          className="h-8 text-xs"
                        />
                      </div>

                      {selectedSeat.is_occupied && selectedSeat.assignment_id ? (
                        <>
                          {onMoveAssignment && allEmptySeats.length > 0 ? (
                            <div className="space-y-1.5">
                              <Label className="text-xs">Move to Available Seat</Label>
                              <div className="flex gap-1.5">
                                <Select
                                  value={targetSeatId}
                                  onChange={(e) => setTargetSeatId(e.target.value)}
                                  className="h-8 text-xs"
                                >
                                  <option value="">Select empty seat...</option>
                                  {allEmptySeats.map((s) => (
                                    <option key={s.id} value={s.id}>
                                      {s.label}
                                    </option>
                                  ))}
                                </Select>
                                <Button
                                  type="button"
                                  size="sm"
                                  disabled={isBusy || !targetSeatId}
                                  onClick={() =>
                                    void handleAction(() =>
                                      onMoveAssignment({
                                        assignmentId: selectedSeat.assignment_id!,
                                        target_seat_position_id: targetSeatId,
                                        reason: manualReason.trim(),
                                      }),
                                    )
                                  }
                                >
                                  <MoveRight className="h-3.5 w-3.5" />
                                </Button>
                              </div>
                            </div>
                          ) : null}

                          {onSwapAssignments && allOccupiedAssignments.length > 0 ? (
                            <div className="space-y-1.5">
                              <Label className="text-xs">Swap Seat With Student</Label>
                              <div className="flex gap-1.5">
                                <Select
                                  value={swapTargetAssignmentId}
                                  onChange={(e) => setSwapTargetAssignmentId(e.target.value)}
                                  className="h-8 text-xs"
                                >
                                  <option value="">Select student to swap...</option>
                                  {allOccupiedAssignments.map((opt) => (
                                    <option key={opt.assignmentId} value={opt.assignmentId}>
                                      {opt.label}
                                    </option>
                                  ))}
                                </Select>
                                <Button
                                  type="button"
                                  size="sm"
                                  variant="outline"
                                  disabled={isBusy || !swapTargetAssignmentId}
                                  onClick={() =>
                                    void handleAction(() =>
                                      onSwapAssignments({
                                        assignment_a_id: selectedSeat.assignment_id!,
                                        assignment_b_id: swapTargetAssignmentId,
                                        reason: manualReason.trim(),
                                      }),
                                    )
                                  }
                                >
                                  <ArrowLeftRight className="h-3.5 w-3.5" />
                                </Button>
                              </div>
                            </div>
                          ) : null}

                          {onRemoveAssignment ? (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              className="w-full border-rose-200 text-rose-700 hover:bg-rose-50"
                              disabled={isBusy}
                              onClick={() =>
                                void handleAction(() =>
                                  onRemoveAssignment({
                                    assignmentId: selectedSeat.assignment_id!,
                                    reason: manualReason.trim(),
                                  }),
                                )
                              }
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                              <span>Remove Assignment</span>
                            </Button>
                          ) : null}
                        </>
                      ) : !selectedSeat.is_occupied && onAssignUnallocated && unallocatedStudents.length > 0 ? (
                        <div className="space-y-1.5">
                          <Label className="text-xs">Assign Unallocated Student Here</Label>
                          <div className="flex gap-1.5">
                            <Select
                              value={assignCandidateKey}
                              onChange={(e) => setAssignCandidateKey(e.target.value)}
                              className="h-8 text-xs"
                            >
                              <option value="">Select unallocated student...</option>
                              {unallocatedStudents.map((u) => (
                                <option
                                  key={`${u.student_id}:${u.examination_subject_id}`}
                                  value={`${u.student_id}:${u.examination_subject_id}`}
                                >
                                  {u.usn} — {u.full_name} ({u.subject_code})
                                </option>
                              ))}
                            </Select>
                            <Button
                              type="button"
                              size="sm"
                              disabled={isBusy || !assignCandidateKey}
                              onClick={() => {
                                const [student_id, examination_subject_id] = assignCandidateKey.split(":");
                                return void handleAction(() =>
                                  onAssignUnallocated({
                                    student_id,
                                    examination_subject_id,
                                    seat_position_id: selectedSeat.seat_position_id,
                                    reason: manualReason.trim(),
                                  }),
                                );
                              }}
                            >
                              <Plus className="h-3.5 w-3.5" />
                            </Button>
                          </div>
                        </div>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      ) : null}
    </div>
  );
}
