import { Grid3X3 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import type { Room } from "@/types/room";

interface RoomDetailDialogProps {
  room: Room | null;
  onClose: () => void;
  onEditRoom: (room: Room) => void;
  onOpenLayoutEditor: (room: Room) => void;
}

export function RoomDetailDialog({
  room,
  onClose,
  onEditRoom,
  onOpenLayoutEditor,
}: RoomDetailDialogProps) {
  if (!room) return null;
  const cap = room.capacity;

  const metrics: Array<[string, string | number]> = [
    ["Block", `${room.block.code} — ${room.block.name}`],
    ["Room Number", room.room_number],
    ["Room Name", room.room_name ?? "—"],
    ["Floor", `Floor ${room.floor_number}`],
    ["Room Type", room.room_type.replace(/_/g, " ")],
    ["Total Benches", cap.total_benches],
    ["Three-Seater Benches", `${cap.three_seater_benches} (${cap.active_three_seater_benches} active)`],
    ["Two-Seater Benches", `${cap.two_seater_benches} (${cap.active_two_seater_benches} active)`],
    ["Total Physical Seats", cap.total_physical_seats],
    ["Active Seats", cap.available_seats],
    ["Disabled Seats", cap.disabled_seats],
    ["Calculated Capacity", cap.calculated_capacity],
  ];

  return (
    <Dialog
      open={room !== null}
      onClose={onClose}
      title={`Room Details — ${room.block.code} / ${room.room_number}`}
      description="Physical room metadata and backend-calculated bench seating capacity."
    >
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <Badge variant={room.is_active ? "success" : "secondary"}>
            {room.is_active ? "Active" : "Inactive"}
          </Badge>
          <span className="text-xs text-slate-500">
            Updated {new Date(room.updated_at).toLocaleString()}
          </span>
        </div>

        <dl className="grid gap-3 rounded-lg border border-slate-200 bg-slate-50 p-4 sm:grid-cols-2">
          {metrics.map(([label, value]) => (
            <div key={label} className="space-y-0.5">
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{label}</dt>
              <dd className="text-sm font-semibold text-slate-800">{value}</dd>
            </div>
          ))}
        </dl>

        {room.notes ? (
          <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs text-slate-600">
            <span className="font-semibold text-slate-800">Notes: </span>
            {room.notes}
          </div>
        ) : null}

        <div className="flex flex-wrap justify-end gap-2 border-t border-slate-200 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>
            Close
          </Button>
          <Button
            type="button"
            variant="outline"
            onClick={() => {
              onClose();
              onEditRoom(room);
            }}
          >
            Edit Room
          </Button>
          <Button
            type="button"
            onClick={() => {
              onClose();
              onOpenLayoutEditor(room);
            }}
          >
            <Grid3X3 className="h-4 w-4" />
            <span>Open Layout Editor</span>
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
