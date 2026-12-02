import { ChevronLeft, ChevronRight, Eye, Grid3X3, Pencil, Power, RotateCcw, Search } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import type { PaginatedResponse } from "@/types/branch";
import type { Block } from "@/types/block";
import type { Room, RoomQueryParams } from "@/types/room";

interface RoomManagementPanelProps {
  roomsData: PaginatedResponse<Room> | undefined;
  isLoading: boolean;
  isError: boolean;
  blocks: Block[];
  availableFloors: number[];
  filters: RoomQueryParams;
  onFilterChange: (next: Partial<RoomQueryParams>) => void;
  onResetFilters: () => void;
  onViewRoom: (room: Room) => void;
  onEditRoom: (room: Room) => void;
  onOpenLayoutEditor: (room: Room) => void;
  onToggleActive: (room: Room) => void;
}

export function RoomManagementPanel({
  roomsData,
  isLoading,
  isError,
  blocks,
  availableFloors,
  filters,
  onFilterChange,
  onResetFilters,
  onViewRoom,
  onEditRoom,
  onOpenLayoutEditor,
  onToggleActive,
}: RoomManagementPanelProps) {
  const items = roomsData?.items ?? [];
  const page = roomsData?.page ?? 1;
  const totalPages = roomsData?.total_pages ?? 1;
  const total = roomsData?.total ?? 0;

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="space-y-1.5">
            <Label htmlFor="room-search">Room Search</Label>
            <div className="relative">
              <Search className="pointer-events-none absolute top-2.5 left-2.5 h-4 w-4 text-slate-400" />
              <Input
                id="room-search"
                placeholder="Room number or name"
                className="pl-8"
                value={filters.search ?? ""}
                onChange={(e) => onFilterChange({ search: e.target.value || undefined, page: 1 })}
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="room-filter-block">Block</Label>
            <Select
              id="room-filter-block"
              value={filters.block_id ?? ""}
              onChange={(e) => onFilterChange({ block_id: e.target.value || undefined, page: 1 })}
            >
              <option value="">All Blocks</option>
              {blocks.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.code} — {b.name}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="room-filter-floor">Floor</Label>
            <Select
              id="room-filter-floor"
              value={filters.floor_number !== undefined ? String(filters.floor_number) : ""}
              onChange={(e) =>
                onFilterChange({
                  floor_number: e.target.value !== "" ? Number(e.target.value) : undefined,
                  page: 1,
                })
              }
            >
              <option value="">All Floors</option>
              {availableFloors.map((floor) => (
                <option key={floor} value={String(floor)}>
                  Floor {floor}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="room-filter-status">Status</Label>
            <Select
              id="room-filter-status"
              value={filters.is_active === undefined ? "all" : filters.is_active ? "active" : "inactive"}
              onChange={(e) => {
                const val = e.target.value;
                onFilterChange({
                  is_active: val === "all" ? undefined : val === "active",
                  page: 1,
                });
              }}
            >
              <option value="all">All Statuses</option>
              <option value="active">Active Only</option>
              <option value="inactive">Inactive Only</option>
            </Select>
          </div>

          <div className="flex items-end gap-2">
            <div className="flex-1 space-y-1.5">
              <Label htmlFor="room-sort">Sort By</Label>
              <Select
                id="room-sort"
                value={`${filters.sort_by ?? "room_number"}:${filters.sort_order ?? "asc"}`}
                onChange={(e) => {
                  const [sortBy, sortOrder] = e.target.value.split(":") as [
                    RoomQueryParams["sort_by"],
                    RoomQueryParams["sort_order"],
                  ];
                  onFilterChange({ sort_by: sortBy, sort_order: sortOrder, page: 1 });
                }}
              >
                <option value="room_number:asc">Room No. (A–Z)</option>
                <option value="floor_number:asc">Floor (Low–High)</option>
                <option value="floor_number:desc">Floor (High–Low)</option>
                <option value="created_at:desc">Recently Added</option>
              </Select>
            </div>
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={onResetFilters}
              aria-label="Reset room filters"
              title="Reset room filters"
            >
              <RotateCcw className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </div>

      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-8 text-center text-sm text-slate-500">Loading examination rooms...</div>
          ) : isError ? (
            <div className="p-8 text-center text-sm text-rose-600">Unable to load examination rooms.</div>
          ) : items.length === 0 ? (
            <div className="p-10 text-center">
              <p className="text-sm font-medium text-slate-800">No rooms match the current filters</p>
              <p className="mt-1 text-xs text-slate-500">
                Create a room inside a configured block, then open its Layout Editor to place benches.
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="bg-slate-50/70">
                  <TableHead>Room</TableHead>
                  <TableHead>Block / Floor</TableHead>
                  <TableHead>Benches (3S / 2S)</TableHead>
                  <TableHead>Calculated Capacity</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.map((room) => (
                  <TableRow key={room.id}>
                    <TableCell>
                      <p className="font-mono text-xs font-semibold text-slate-900">{room.room_number}</p>
                      <p className="text-xs text-slate-500">
                        {room.room_name ?? room.room_type.replace(/_/g, " ")}
                      </p>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline">{room.block.code}</Badge>
                      <span className="ml-2 text-xs text-slate-600">Floor {room.floor_number}</span>
                    </TableCell>
                    <TableCell className="text-xs text-slate-700">
                      <span className="font-semibold">{room.capacity.total_benches}</span> total (
                      {room.capacity.three_seater_benches} × 3S, {room.capacity.two_seater_benches} × 2S)
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold text-[#1e3a5f]">
                          {room.capacity.calculated_capacity} seats
                        </span>
                        {room.capacity.disabled_seats > 0 ? (
                          <Badge variant="warning" className="text-[10px]">
                            {room.capacity.disabled_seats} disabled
                          </Badge>
                        ) : null}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant={room.is_active ? "success" : "secondary"}>
                        {room.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex items-center gap-1">
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => onOpenLayoutEditor(room)}
                          aria-label={`Layout ${room.room_number}`}
                          className="h-7 px-2 text-xs"
                        >
                          <Grid3X3 className="h-3.5 w-3.5" />
                          <span>Layout</span>
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => onViewRoom(room)}
                          aria-label={`View room ${room.room_number}`}
                          title="Room details"
                        >
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => onEditRoom(room)}
                          aria-label={`Edit room ${room.room_number}`}
                          title="Edit room"
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => onToggleActive(room)}
                          aria-label={room.is_active ? `Deactivate room ${room.room_number}` : `Activate room ${room.room_number}`}
                          title={room.is_active ? "Deactivate room" : "Reactivate room"}
                        >
                          <Power className={`h-4 w-4 ${room.is_active ? "text-amber-600" : "text-emerald-600"}`} />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}

          <div className="flex flex-col items-center justify-between gap-3 border-t border-slate-200 px-4 py-3 sm:flex-row">
            <p className="text-xs text-slate-500">
              Showing {items.length} of {total} room{total === 1 ? "" : "s"} (Page {page} of {totalPages})
            </p>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => onFilterChange({ page: page - 1 })}
              >
                <ChevronLeft className="h-4 w-4" />
                <span>Previous</span>
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={page >= totalPages}
                onClick={() => onFilterChange({ page: page + 1 })}
              >
                <span>Next</span>
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
