import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { useCreateRoom, useUpdateRoom } from "@/hooks/useRooms";
import type { Block } from "@/types/block";
import type { Room } from "@/types/room";

interface RoomFormDialogProps {
  open: boolean;
  room: Room | null;
  blocks: Block[];
  onClose: () => void;
}

const ROOM_TYPES = [
  { value: "classroom", label: "Classroom" },
  { value: "lecture_hall", label: "Lecture Hall" },
  { value: "examination_hall", label: "Examination Hall" },
  { value: "drawing_hall", label: "Drawing Hall" },
  { value: "seminar_hall", label: "Seminar Hall" },
] as const;

export function RoomFormDialog({ open, room, blocks, onClose }: RoomFormDialogProps) {
  const isEditing = room !== null;
  const createMutation = useCreateRoom();
  const updateMutation = useUpdateRoom();

  const [blockId, setBlockId] = useState("");
  const [roomNumber, setRoomNumber] = useState("");
  const [roomName, setRoomName] = useState("");
  const [floorNumber, setFloorNumber] = useState("1");
  const [roomType, setRoomType] = useState("classroom");
  const [notes, setNotes] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setFormError(null);
    if (room) {
      setBlockId(room.block_id);
      setRoomNumber(room.room_number);
      setRoomName(room.room_name ?? "");
      setFloorNumber(String(room.floor_number));
      setRoomType(room.room_type);
      setNotes(room.notes ?? "");
      setIsActive(room.is_active);
    } else {
      setBlockId(blocks[0]?.id ?? "");
      setRoomNumber("");
      setRoomName("");
      setFloorNumber("1");
      setRoomType("classroom");
      setNotes("");
      setIsActive(true);
    }
  }, [open, room, blocks]);

  const isPending = createMutation.isPending || updateMutation.isPending;

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setFormError(null);

    if (!blockId) {
      setFormError("Select or create a Block before saving a room.");
      return;
    }

    const parsedFloor = Number(floorNumber);
    if (!Number.isInteger(parsedFloor) || parsedFloor < -5 || parsedFloor > 100) {
      setFormError("Floor number must be an integer between -5 and 100.");
      return;
    }

    const payload = {
      block_id: blockId,
      room_number: roomNumber.trim(),
      room_name: roomName.trim() || null,
      floor_number: parsedFloor,
      room_type: roomType,
      notes: notes.trim() || null,
      is_active: isActive,
    };

    try {
      if (isEditing && room) {
        await updateMutation.mutateAsync({ roomId: room.id, payload });
      } else {
        await createMutation.mutateAsync(payload);
      }
      onClose();
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Failed to save room.");
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={isEditing ? `Edit Room — ${room?.block.code} ${room?.room_number}` : "Add New Examination Room"}
      description="Room seating capacity is automatically derived from physical bench configurations."
    >
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
        {formError ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {formError}
          </div>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="room-block">Block *</Label>
            <Select id="room-block" required value={blockId} onChange={(e) => setBlockId(e.target.value)}>
              <option value="" disabled>
                Select block
              </option>
              {blocks.map((block) => (
                <option key={block.id} value={block.id}>
                  {block.code} — {block.name}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="room-number">Room Number *</Label>
            <Input
              id="room-number"
              required
              placeholder="e.g. 101 or A-204"
              value={roomNumber}
              onChange={(e) => setRoomNumber(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="room-name">Room Name</Label>
            <Input
              id="room-name"
              placeholder="e.g. Main Examination Hall"
              value={roomName}
              onChange={(e) => setRoomName(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="room-floor">Floor Number *</Label>
            <Input
              id="room-floor"
              type="number"
              min={-5}
              max={100}
              required
              value={floorNumber}
              onChange={(e) => setFloorNumber(e.target.value)}
            />
          </div>

          <div className="space-y-1.5 sm:col-span-2">
            <Label htmlFor="room-type">Room Type *</Label>
            <Select id="room-type" value={roomType} onChange={(e) => setRoomType(e.target.value)}>
              {ROOM_TYPES.map((rt) => (
                <option key={rt.value} value={rt.value}>
                  {rt.label}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5 sm:col-span-2">
            <Label htmlFor="room-notes">Notes</Label>
            <textarea
              id="room-notes"
              rows={2}
              placeholder="Optional accessibility, ventilation, or invigilator desk notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1e3a5f]/25"
            />
          </div>
        </div>

        <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
          <input
            type="checkbox"
            checked={isActive}
            onChange={(e) => setIsActive(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300"
          />
          <span>Room is active for examination seating</span>
        </label>

        <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending}>
            {isPending ? "Saving..." : isEditing ? "Save Changes" : "Create Room"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
