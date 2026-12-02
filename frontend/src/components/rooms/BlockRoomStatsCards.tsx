import { Building2, DoorOpen, Grid3X3, Users } from "lucide-react";

import { StatCard } from "@/components/layout/StatCard";
import type { BlockStats } from "@/types/block";
import type { RoomStats } from "@/types/room";

interface BlockRoomStatsCardsProps {
  blockStats: BlockStats | undefined;
  roomStats: RoomStats | undefined;
  isLoading: boolean;
}

export function BlockRoomStatsCards({ blockStats, roomStats, isLoading }: BlockRoomStatsCardsProps) {
  const fmt = (val: number | undefined) => (isLoading ? "..." : val !== undefined ? val.toLocaleString() : "—");

  return (
    <section aria-label="Infrastructure Statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <StatCard
        title="Campus Blocks"
        value={fmt(blockStats?.total_blocks)}
        helperText={
          blockStats
            ? `${blockStats.active_blocks} active · ${blockStats.inactive_blocks} inactive`
            : "University buildings housing examination halls."
        }
        icon={Building2}
        isPlaceholder={false}
      />
      <StatCard
        title="Examination Rooms"
        value={fmt(roomStats?.total_rooms)}
        helperText={
          roomStats
            ? `${roomStats.active_rooms} active · ${roomStats.inactive_rooms} inactive`
            : "Reusable physical halls across campus blocks."
        }
        icon={DoorOpen}
        isPlaceholder={false}
      />
      <StatCard
        title="Configured Benches"
        value={fmt(roomStats?.total_benches)}
        helperText="Physical three-seater and two-seater benches placed in layouts."
        icon={Grid3X3}
        isPlaceholder={false}
      />
      <StatCard
        title="Calculated Capacity"
        value={fmt(roomStats?.total_calculated_capacity)}
        helperText="Active individual seats across active examination rooms."
        icon={Users}
        isPlaceholder={false}
      />
    </section>
  );
}
