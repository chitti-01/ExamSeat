import { Building2, DoorOpen, Plus } from "lucide-react";
import { useState } from "react";

import { BlockFormDialog } from "@/components/rooms/BlockFormDialog";
import { BlockManagementPanel } from "@/components/rooms/BlockManagementPanel";
import { BlockRoomStatsCards } from "@/components/rooms/BlockRoomStatsCards";
import { RoomDetailDialog } from "@/components/rooms/RoomDetailDialog";
import { RoomFormDialog } from "@/components/rooms/RoomFormDialog";
import { RoomLayoutEditorDialog } from "@/components/rooms/RoomLayoutEditorDialog";
import { RoomManagementPanel } from "@/components/rooms/RoomManagementPanel";
import { Button } from "@/components/ui/button";
import { useBlockStats, useBlocks } from "@/hooks/useBlocks";
import {
  useDeactivateRoom,
  useRoomStats,
  useRooms,
  useUpdateRoom,
} from "@/hooks/useRooms";
import type { Block } from "@/types/block";
import type { Room, RoomQueryParams } from "@/types/room";

type ActiveTab = "rooms" | "blocks";

const INITIAL_ROOM_FILTERS: RoomQueryParams = {
  page: 1,
  page_size: 20,
  sort_by: "room_number",
  sort_order: "asc",
};

export function BlocksRoomsPage() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("rooms");
  const [roomFilters, setRoomFilters] = useState<RoomQueryParams>(INITIAL_ROOM_FILTERS);

  const [blockFormOpen, setBlockFormOpen] = useState(false);
  const [editingBlock, setEditingBlock] = useState<Block | null>(null);

  const [roomFormOpen, setRoomFormOpen] = useState(false);
  const [editingRoom, setEditingRoom] = useState<Room | null>(null);
  const [viewingRoom, setViewingRoom] = useState<Room | null>(null);
  const [layoutRoomId, setLayoutRoomId] = useState<string | null>(null);

  const blockStatsQuery = useBlockStats();
  const roomStatsQuery = useRoomStats();
  const allBlocksQuery = useBlocks({ page_size: 200 });
  const roomsQuery = useRooms(roomFilters);

  const deactivateRoomMutation = useDeactivateRoom();
  const updateRoomMutation = useUpdateRoom();

  const blocks = allBlocksQuery.data?.items ?? [];
  const availableFloors = roomStatsQuery.data?.floors ?? [];

  const handleRoomFilterChange = (next: Partial<RoomQueryParams>) => {
    setRoomFilters((prev) => ({ ...prev, ...next }));
  };

  const handleToggleRoomActive = (room: Room) => {
    if (room.is_active) {
      void deactivateRoomMutation.mutateAsync(room.id);
    } else {
      void updateRoomMutation.mutateAsync({
        roomId: room.id,
        payload: { is_active: true },
      });
    }
  };

  const handleViewBlockRooms = (block: Block) => {
    setRoomFilters({ ...INITIAL_ROOM_FILTERS, block_id: block.id });
    setActiveTab("rooms");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Blocks, Rooms &amp; Physical Seating
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Manage university examination blocks, halls, physical bench layouts, and derived seating capacities.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => {
              setEditingBlock(null);
              setBlockFormOpen(true);
            }}
          >
            <Building2 className="h-4 w-4" />
            <span>Add Block</span>
          </Button>
          <Button
            type="button"
            size="sm"
            onClick={() => {
              setEditingRoom(null);
              setRoomFormOpen(true);
            }}
          >
            <Plus className="h-4 w-4" />
            <span>Add Room</span>
          </Button>
        </div>
      </div>

      <BlockRoomStatsCards
        blockStats={blockStatsQuery.data}
        roomStats={roomStatsQuery.data}
        isLoading={blockStatsQuery.isLoading || roomStatsQuery.isLoading}
      />

      <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
        <Button
          type="button"
          variant={activeTab === "rooms" ? "default" : "ghost"}
          size="sm"
          onClick={() => setActiveTab("rooms")}
        >
          <DoorOpen className="h-4 w-4" />
          <span>Examination Rooms</span>
        </Button>
        <Button
          type="button"
          variant={activeTab === "blocks" ? "default" : "ghost"}
          size="sm"
          onClick={() => setActiveTab("blocks")}
        >
          <Building2 className="h-4 w-4" />
          <span>Campus Blocks</span>
        </Button>
      </div>

      {activeTab === "rooms" ? (
        <RoomManagementPanel
          roomsData={roomsQuery.data}
          isLoading={roomsQuery.isLoading}
          isError={roomsQuery.isError}
          blocks={blocks}
          availableFloors={availableFloors}
          filters={roomFilters}
          onFilterChange={handleRoomFilterChange}
          onResetFilters={() => setRoomFilters(INITIAL_ROOM_FILTERS)}
          onViewRoom={(room) => setViewingRoom(room)}
          onEditRoom={(room) => {
            setEditingRoom(room);
            setRoomFormOpen(true);
          }}
          onOpenLayoutEditor={(room) => setLayoutRoomId(room.id)}
          onToggleActive={handleToggleRoomActive}
        />
      ) : (
        <BlockManagementPanel
          onEditBlock={(block) => {
            setEditingBlock(block);
            setBlockFormOpen(true);
          }}
          onViewBlockRooms={handleViewBlockRooms}
        />
      )}

      <BlockFormDialog
        open={blockFormOpen}
        block={editingBlock}
        onClose={() => {
          setBlockFormOpen(false);
          setEditingBlock(null);
        }}
      />

      <RoomFormDialog
        open={roomFormOpen}
        room={editingRoom}
        blocks={blocks}
        onClose={() => {
          setRoomFormOpen(false);
          setEditingRoom(null);
        }}
      />

      <RoomDetailDialog
        room={viewingRoom}
        onClose={() => setViewingRoom(null)}
        onEditRoom={(room) => {
          setEditingRoom(room);
          setRoomFormOpen(true);
        }}
        onOpenLayoutEditor={(room) => setLayoutRoomId(room.id)}
      />

      <RoomLayoutEditorDialog roomId={layoutRoomId} onClose={() => setLayoutRoomId(null)} />
    </div>
  );
}
