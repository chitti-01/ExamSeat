import { Armchair, CheckCircle2, Plus, Save, Trash2, Wand2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { useRoomLayout, useSaveRoomLayout } from "@/hooks/useRooms";
import type { Bench, BenchLayoutItemInput, BenchType, SeatPositionInput } from "@/types/room";

interface RoomLayoutEditorDialogProps {
  roomId: string | null;
  onClose: () => void;
}

interface DraftBench {
  localKey: string;
  bench_number: string;
  bench_type: BenchType;
  row_number: number;
  column_number: number;
  is_active: boolean;
  notes: string | null;
  seat_positions: Array<{
    position_index: number;
    position_label: string;
    seat_number: string;
    is_active: boolean;
  }>;
}

function defaultLabelsForType(benchType: BenchType): string[] {
  return benchType === "two_seater" ? ["LEFT", "RIGHT"] : ["LEFT", "MIDDLE", "RIGHT"];
}

function buildSeatsForType(
  benchNumber: string,
  benchType: BenchType,
  existing?: DraftBench["seat_positions"],
): DraftBench["seat_positions"] {
  const labels = defaultLabelsForType(benchType);
  return labels.map((label, idx) => {
    const posIndex = idx + 1;
    const prev = existing?.find((s) => s.position_index === posIndex);
    return {
      position_index: posIndex,
      position_label: label,
      seat_number: prev?.seat_number || `${benchNumber}-S${posIndex}`,
      is_active: prev ? prev.is_active : true,
    };
  });
}

function fromApiBench(bench: Bench): DraftBench {
  return {
    localKey: bench.id,
    bench_number: bench.bench_number,
    bench_type: bench.bench_type,
    row_number: bench.row_number,
    column_number: bench.column_number,
    is_active: bench.is_active,
    notes: bench.notes,
    seat_positions: bench.seat_positions.map((s) => ({
      position_index: s.position_index,
      position_label: s.position_label,
      seat_number: s.seat_number,
      is_active: s.is_active,
    })),
  };
}

export function RoomLayoutEditorDialog({ roomId, onClose }: RoomLayoutEditorDialogProps) {
  const layoutQuery = useRoomLayout(roomId);
  const saveMutation = useSaveRoomLayout();

  const [benches, setBenches] = useState<DraftBench[]>([]);
  const [selectedKey, setSelectedKey] = useState<string | null>(null);
  const [newBenchType, setNewBenchType] = useState<BenchType>("three_seater");
  const [quickThreeCount, setQuickThreeCount] = useState("4");
  const [quickTwoCount, setQuickTwoCount] = useState("2");
  const [quickCols, setQuickCols] = useState("3");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!layoutQuery.data) return;
    const loaded = layoutQuery.data.benches.map(fromApiBench);
    setBenches(loaded);
    setSelectedKey(loaded[0]?.localKey ?? null);
    setStatusMessage(null);
    setErrorMessage(null);
  }, [layoutQuery.data]);

  const capacitySummary = useMemo(() => {
    let threeSeaters = 0;
    let twoSeaters = 0;
    let totalPhysicalSeats = 0;
    let activeSeats = 0;
    let activeBenches = 0;

    for (const bench of benches) {
      if (bench.is_active) activeBenches += 1;
      if (bench.bench_type === "three_seater") threeSeaters += 1;
      else if (bench.bench_type === "two_seater") twoSeaters += 1;

      totalPhysicalSeats += bench.seat_positions.length;
      if (bench.is_active) {
        activeSeats += bench.seat_positions.filter((s) => s.is_active).length;
      }
    }

    return {
      totalBenches: benches.length,
      activeBenches,
      threeSeaters,
      twoSeaters,
      totalPhysicalSeats,
      activeSeats,
      disabledSeats: totalPhysicalSeats - activeSeats,
      calculatedCapacity: activeSeats,
    };
  }, [benches]);

  const gridDimensions = useMemo(() => {
    const maxRow = Math.max(1, ...benches.map((b) => b.row_number));
    const maxCol = Math.max(1, ...benches.map((b) => b.column_number));
    return { maxRow, maxCol };
  }, [benches]);

  const benchByCoord = useMemo(() => {
    const map = new Map<string, DraftBench>();
    for (const bench of benches) {
      map.set(`${bench.row_number}:${bench.column_number}`, bench);
    }
    return map;
  }, [benches]);

  const selectedBench = benches.find((b) => b.localKey === selectedKey) ?? null;

  const findNextFreeCoordinate = (preferredCols: number): { row: number; col: number } => {
    const cols = Math.max(1, preferredCols);
    const occupied = new Set(benches.map((b) => `${b.row_number}:${b.column_number}`));
    for (let r = 1; r <= 100; r += 1) {
      for (let c = 1; c <= cols; c += 1) {
        if (!occupied.has(`${r}:${c}`)) {
          return { row: r, col: c };
        }
      }
    }
    return { row: gridDimensions.maxRow + 1, col: 1 };
  };

  const generateNextBenchNumber = (): string => {
    const existingNumbers = new Set(benches.map((b) => b.bench_number));
    let idx = benches.length + 1;
    while (existingNumbers.has(`B${String(idx).padStart(2, "0")}`)) {
      idx += 1;
    }
    return `B${String(idx).padStart(2, "0")}`;
  };

  const handleAddBench = () => {
    setErrorMessage(null);
    setStatusMessage(null);
    const cols = Math.max(3, gridDimensions.maxCol);
    const { row, col } = findNextFreeCoordinate(cols);
    const benchNumber = generateNextBenchNumber();
    const localKey = `draft-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    const newBench: DraftBench = {
      localKey,
      bench_number: benchNumber,
      bench_type: newBenchType,
      row_number: row,
      column_number: col,
      is_active: true,
      notes: null,
      seat_positions: buildSeatsForType(benchNumber, newBenchType),
    };
    setBenches((prev) => [...prev, newBench]);
    setSelectedKey(localKey);
  };

  const handleQuickGenerate = () => {
    setErrorMessage(null);
    setStatusMessage(null);
    const threeCount = Math.max(0, Number(quickThreeCount) || 0);
    const twoCount = Math.max(0, Number(quickTwoCount) || 0);
    const cols = Math.max(1, Math.min(20, Number(quickCols) || 3));

    const generated: DraftBench[] = [];
    let idx = 1;
    const total = threeCount + twoCount;
    for (let i = 0; i < total; i += 1) {
      const benchType: BenchType = i < threeCount ? "three_seater" : "two_seater";
      const row = Math.floor(i / cols) + 1;
      const col = (i % cols) + 1;
      const benchNumber = `B${String(idx).padStart(2, "0")}`;
      generated.push({
        localKey: `gen-${idx}-${Date.now()}`,
        bench_number: benchNumber,
        bench_type: benchType,
        row_number: row,
        column_number: col,
        is_active: true,
        notes: null,
        seat_positions: buildSeatsForType(benchNumber, benchType),
      });
      idx += 1;
    }
    setBenches(generated);
    setSelectedKey(generated[0]?.localKey ?? null);
  };

  const handleToggleSeat = (localKey: string, positionIndex: number) => {
    setStatusMessage(null);
    setBenches((prev) =>
      prev.map((bench) =>
        bench.localKey !== localKey
          ? bench
          : {
              ...bench,
              seat_positions: bench.seat_positions.map((seat) =>
                seat.position_index === positionIndex
                  ? { ...seat, is_active: !seat.is_active }
                  : seat,
              ),
            },
      ),
    );
  };

  const handleUpdateSelectedBench = (updater: (bench: DraftBench) => DraftBench) => {
    if (!selectedKey) return;
    setStatusMessage(null);
    setErrorMessage(null);
    setBenches((prev) => prev.map((b) => (b.localKey === selectedKey ? updater(b) : b)));
  };

  const handleRemoveBench = (localKey: string) => {
    setStatusMessage(null);
    setErrorMessage(null);
    setBenches((prev) => {
      const remaining = prev.filter((b) => b.localKey !== localKey);
      if (selectedKey === localKey) {
        setSelectedKey(remaining[0]?.localKey ?? null);
      }
      return remaining;
    });
  };

  const handleSaveLayout = async () => {
    if (!roomId) return;
    setErrorMessage(null);
    setStatusMessage(null);

    const payload: BenchLayoutItemInput[] = benches.map((b) => ({
      bench_number: b.bench_number.trim().toUpperCase(),
      bench_type: b.bench_type,
      row_number: b.row_number,
      column_number: b.column_number,
      is_active: b.is_active,
      notes: b.notes,
      seat_positions: b.seat_positions.map(
        (s): SeatPositionInput => ({
          position_index: s.position_index,
          position_label: s.position_label,
          seat_number: s.seat_number,
          is_active: s.is_active,
        }),
      ),
    }));

    try {
      const saved = await saveMutation.mutateAsync({ roomId, benches: payload });
      const refreshed = saved.benches.map(fromApiBench);
      setBenches(refreshed);
      setStatusMessage(
        `Layout saved. Authoritative backend capacity: ${saved.capacity.calculated_capacity} seat(s).`,
      );
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Failed to save room layout.");
    }
  };

  const roomInfo = layoutQuery.data?.room;

  return (
    <Dialog
      open={roomId !== null}
      onClose={onClose}
      title={
        roomInfo
          ? `Room Layout Editor — ${roomInfo.block.code} / ${roomInfo.room_number}`
          : "Room Layout Editor"
      }
      description="Configure physical benches and individual seat positions. Capacity is calculated automatically."
      maxWidthClass="max-w-6xl"
    >
      {layoutQuery.isLoading ? (
        <div className="p-8 text-center text-sm text-slate-500">Loading room layout...</div>
      ) : layoutQuery.isError ? (
        <div className="p-8 text-center text-sm text-rose-600">Unable to load room layout.</div>
      ) : (
        <div className="space-y-5">
          {/* Live Capacity Breakdown */}
          <div className="grid gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-3 lg:grid-cols-6">
            <div>
              <p className="text-[11px] font-medium text-slate-500">Total Benches</p>
              <p className="text-lg font-bold text-slate-900">{capacitySummary.totalBenches}</p>
            </div>
            <div>
              <p className="text-[11px] font-medium text-slate-500">Three-Seater (3S)</p>
              <p className="text-lg font-bold text-[#1e3a5f]">{capacitySummary.threeSeaters}</p>
            </div>
            <div>
              <p className="text-[11px] font-medium text-slate-500">Two-Seater (2S)</p>
              <p className="text-lg font-bold text-teal-700">{capacitySummary.twoSeaters}</p>
            </div>
            <div>
              <p className="text-[11px] font-medium text-slate-500">Physical Seats</p>
              <p className="text-lg font-bold text-slate-900">{capacitySummary.totalPhysicalSeats}</p>
            </div>
            <div>
              <p className="text-[11px] font-medium text-slate-500">Disabled Seats</p>
              <p className="text-lg font-bold text-amber-700">{capacitySummary.disabledSeats}</p>
            </div>
            <div className="rounded-lg bg-[#1e3a5f] px-3 py-1.5 text-white">
              <p className="text-[11px] font-medium text-slate-200">Calculated Capacity</p>
              <p className="text-lg font-bold" data-testid="layout-calculated-capacity">
                {capacitySummary.calculatedCapacity}
              </p>
            </div>
          </div>

          {errorMessage ? (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {errorMessage}
            </div>
          ) : null}

          {statusMessage ? (
            <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
              <span>{statusMessage}</span>
            </div>
          ) : null}

          {/* Toolbar: Add single bench & Quick Grid Generator */}
          <div className="flex flex-wrap items-end justify-between gap-4 rounded-xl border border-slate-200 bg-white p-3.5">
            <div className="flex flex-wrap items-end gap-2">
              <div className="space-y-1">
                <Label htmlFor="new-bench-type">New Bench Type</Label>
                <Select
                  id="new-bench-type"
                  className="w-40"
                  value={newBenchType}
                  onChange={(e) => setNewBenchType(e.target.value)}
                >
                  <option value="three_seater">Three-Seater (3S)</option>
                  <option value="two_seater">Two-Seater (2S)</option>
                </Select>
              </div>
              <Button type="button" variant="outline" size="sm" onClick={handleAddBench}>
                <Plus className="h-4 w-4" />
                <span>Add Bench</span>
              </Button>
            </div>

            <div className="flex flex-wrap items-end gap-2 border-t border-slate-100 pt-2 sm:border-t-0 sm:pt-0">
              <div className="w-20 space-y-1">
                <Label htmlFor="quick-3s">3-Seaters</Label>
                <Input
                  id="quick-3s"
                  type="number"
                  min={0}
                  max={100}
                  value={quickThreeCount}
                  onChange={(e) => setQuickThreeCount(e.target.value)}
                />
              </div>
              <div className="w-20 space-y-1">
                <Label htmlFor="quick-2s">2-Seaters</Label>
                <Input
                  id="quick-2s"
                  type="number"
                  min={0}
                  max={100}
                  value={quickTwoCount}
                  onChange={(e) => setQuickTwoCount(e.target.value)}
                />
              </div>
              <div className="w-20 space-y-1">
                <Label htmlFor="quick-cols">Columns</Label>
                <Input
                  id="quick-cols"
                  type="number"
                  min={1}
                  max={20}
                  value={quickCols}
                  onChange={(e) => setQuickCols(e.target.value)}
                />
              </div>
              <Button type="button" variant="secondary" size="sm" onClick={handleQuickGenerate}>
                <Wand2 className="h-4 w-4" />
                <span>Generate Grid</span>
              </Button>
            </div>
          </div>

          {/* Main Editor Workspace: Visual Grid + Selected Bench Inspector */}
          <div className="grid gap-5 lg:grid-cols-3">
            <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/70 p-4 lg:col-span-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-md bg-slate-200/80 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-slate-700">
                  Front / Invigilator Desk
                </span>
                <div className="flex flex-wrap items-center gap-2 text-[11px]">
                  <Badge className="bg-[#1e3a5f] text-white">3S = Three-Seater</Badge>
                  <Badge className="border-teal-200 bg-teal-50 text-teal-800">2S = Two-Seater</Badge>
                  <Badge variant="warning">Dashed = Disabled Seat</Badge>
                </div>
              </div>

              {benches.length === 0 ? (
                <div className="rounded-lg border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-500">
                  No benches placed yet. Click <span className="font-semibold">Add Bench</span> or use{" "}
                  <span className="font-semibold">Generate Grid</span> to build the room layout.
                </div>
              ) : (
                <div className="overflow-x-auto pb-2">
                  <div
                    className="grid gap-3"
                    style={{
                      gridTemplateColumns: `repeat(${gridDimensions.maxCol}, minmax(175px, 1fr))`,
                    }}
                  >
                    {Array.from({ length: gridDimensions.maxRow }, (_, rIdx) => rIdx + 1).map((rowNum) =>
                      Array.from({ length: gridDimensions.maxCol }, (_, cIdx) => cIdx + 1).map((colNum) => {
                        const bench = benchByCoord.get(`${rowNum}:${colNum}`);
                        if (!bench) {
                          return (
                            <div
                              key={`empty-${rowNum}-${colNum}`}
                              className="flex min-h-24 items-center justify-center rounded-lg border border-dashed border-slate-200 bg-white/50 text-[11px] text-slate-400"
                            >
                              R{rowNum}·C{colNum} (Empty)
                            </div>
                          );
                        }

                        const isSelected = bench.localKey === selectedKey;
                        const isThreeSeater = bench.bench_type === "three_seater";

                        return (
                          <div
                            key={bench.localKey}
                            onClick={() => setSelectedKey(bench.localKey)}
                            role="button"
                            tabIndex={0}
                            onKeyDown={(e) => {
                              if (e.key === "Enter" || e.key === " ") setSelectedKey(bench.localKey);
                            }}
                            className={`cursor-pointer rounded-xl border p-2.5 transition-all ${
                              isSelected ? "ring-2 ring-[#1e3a5f]" : ""
                            } ${
                              !bench.is_active
                                ? "border-slate-300 bg-slate-100 opacity-70"
                                : isThreeSeater
                                  ? "border-[#1e3a5f]/35 bg-white shadow-xs"
                                  : "border-teal-300 bg-teal-50/40 shadow-xs"
                            }`}
                          >
                            <div className="mb-2 flex items-center justify-between gap-1">
                              <span className="font-mono text-xs font-bold text-slate-900">
                                {bench.bench_number}
                              </span>
                              <div className="flex items-center gap-1">
                                <span className="text-[10px] text-slate-400">
                                  R{bench.row_number}C{bench.column_number}
                                </span>
                                <Badge
                                  variant={isThreeSeater ? "default" : "outline"}
                                  className={
                                    isThreeSeater
                                      ? "px-1.5 py-0 text-[10px]"
                                      : "border-teal-300 bg-teal-100/70 px-1.5 py-0 text-[10px] text-teal-800"
                                  }
                                >
                                  {isThreeSeater ? "3S" : "2S"}
                                </Badge>
                              </div>
                            </div>

                            <div
                              className="grid gap-1.5"
                              style={{
                                gridTemplateColumns: `repeat(${bench.seat_positions.length}, minmax(0, 1fr))`,
                              }}
                            >
                              {bench.seat_positions.map((seat) => {
                                const seatActive = bench.is_active && seat.is_active;
                                return (
                                  <button
                                    key={seat.position_index}
                                    type="button"
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      setSelectedKey(bench.localKey);
                                      handleToggleSeat(bench.localKey, seat.position_index);
                                    }}
                                    aria-label={`Toggle seat ${seat.seat_number}`}
                                    title={`${seat.seat_number} (${seat.position_label}) — Click to ${seat.is_active ? "disable" : "enable"}`}
                                    className={`flex flex-col items-center justify-center rounded-md border px-1 py-1.5 text-[10px] font-medium transition-colors ${
                                      seatActive
                                        ? "border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100"
                                        : "border-dashed border-amber-400 bg-amber-50 text-amber-800 line-through"
                                    }`}
                                  >
                                    <Armchair className="mb-0.5 h-3 w-3" />
                                    <span>S{seat.position_index}</span>
                                  </button>
                                );
                              })}
                            </div>
                          </div>
                        );
                      }),
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Bench Inspector */}
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              {selectedBench ? (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <h4 className="text-sm font-semibold text-slate-900">
                        Bench Inspector — {selectedBench.bench_number}
                      </h4>
                      <p className="text-xs text-slate-500">Edit placement, bench type, or seats.</p>
                    </div>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      onClick={() => handleRemoveBench(selectedBench.localKey)}
                      aria-label={`Remove bench ${selectedBench.bench_number}`}
                      title="Remove bench"
                    >
                      <Trash2 className="h-4 w-4 text-rose-600" />
                    </Button>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div className="col-span-2 space-y-1">
                      <Label htmlFor="edit-bench-number">Bench Number</Label>
                      <Input
                        id="edit-bench-number"
                        value={selectedBench.bench_number}
                        onChange={(e) => {
                          const nextNum = e.target.value;
                          handleUpdateSelectedBench((b) => ({
                            ...b,
                            bench_number: nextNum,
                          }));
                        }}
                      />
                    </div>

                    <div className="col-span-2 space-y-1">
                      <Label htmlFor="edit-bench-type">Bench Type</Label>
                      <Select
                        id="edit-bench-type"
                        value={selectedBench.bench_type}
                        onChange={(e) => {
                          const nextType = e.target.value;
                          handleUpdateSelectedBench((b) => ({
                            ...b,
                            bench_type: nextType,
                            seat_positions: buildSeatsForType(b.bench_number, nextType, b.seat_positions),
                          }));
                        }}
                      >
                        <option value="three_seater">Three-Seater (3 seats)</option>
                        <option value="two_seater">Two-Seater (2 seats)</option>
                      </Select>
                    </div>

                    <div className="space-y-1">
                      <Label htmlFor="edit-bench-row">Row</Label>
                      <Input
                        id="edit-bench-row"
                        type="number"
                        min={1}
                        max={100}
                        value={selectedBench.row_number}
                        onChange={(e) => {
                          const val = Math.max(1, Number(e.target.value) || 1);
                          handleUpdateSelectedBench((b) => ({ ...b, row_number: val }));
                        }}
                      />
                    </div>

                    <div className="space-y-1">
                      <Label htmlFor="edit-bench-col">Column</Label>
                      <Input
                        id="edit-bench-col"
                        type="number"
                        min={1}
                        max={100}
                        value={selectedBench.column_number}
                        onChange={(e) => {
                          const val = Math.max(1, Number(e.target.value) || 1);
                          handleUpdateSelectedBench((b) => ({ ...b, column_number: val }));
                        }}
                      />
                    </div>
                  </div>

                  <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
                    <input
                      type="checkbox"
                      checked={selectedBench.is_active}
                      onChange={(e) =>
                        handleUpdateSelectedBench((b) => ({ ...b, is_active: e.target.checked }))
                      }
                      className="h-4 w-4 rounded border-slate-300"
                    />
                    <span>Bench is active</span>
                  </label>

                  <div className="space-y-2 border-t border-slate-200 pt-3">
                    <p className="text-xs font-semibold text-slate-700">Individual Seat Positions</p>
                    {selectedBench.seat_positions.map((seat) => (
                      <div
                        key={seat.position_index}
                        className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-2"
                      >
                        <div className="min-w-0 flex-1">
                          <p className="text-[11px] font-semibold text-slate-700">
                            Seat {seat.position_index} ({seat.position_label})
                          </p>
                          <Input
                            aria-label={`Seat number ${seat.position_index}`}
                            className="mt-1 h-7 text-xs"
                            value={seat.seat_number}
                            onChange={(e) => {
                              const nextSeatNum = e.target.value;
                              handleUpdateSelectedBench((b) => ({
                                ...b,
                                seat_positions: b.seat_positions.map((s) =>
                                  s.position_index === seat.position_index
                                    ? { ...s, seat_number: nextSeatNum }
                                    : s,
                                ),
                              }));
                            }}
                          />
                        </div>
                        <Button
                          type="button"
                          variant={seat.is_active ? "outline" : "secondary"}
                          size="sm"
                          onClick={() => handleToggleSeat(selectedBench.localKey, seat.position_index)}
                          className="h-7 px-2 text-[11px]"
                        >
                          {seat.is_active ? "Enabled" : "Disabled"}
                        </Button>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <p className="text-xs text-slate-500">
                  Select a bench on the layout grid to inspect or modify its type, placement, and seats.
                </p>
              )}
            </div>
          </div>

          <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
            <Button type="button" variant="outline" onClick={onClose}>
              Close
            </Button>
            <Button type="button" onClick={() => void handleSaveLayout()} disabled={saveMutation.isPending}>
              <Save className="h-4 w-4" />
              <span>{saveMutation.isPending ? "Saving Layout..." : "Save Layout"}</span>
            </Button>
          </div>
        </div>
      )}
    </Dialog>
  );
}
