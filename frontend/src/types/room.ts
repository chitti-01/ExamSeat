import type { BlockSummary } from "@/types/block";

export type BenchType = "three_seater" | "two_seater" | string;

export interface SeatPosition {
  id: string;
  bench_id: string;
  position_index: number;
  position_label: string;
  seat_number: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SeatPositionInput {
  position_index: number;
  position_label?: string | null;
  seat_number?: string | null;
  is_active: boolean;
}

export interface Bench {
  id: string;
  room_id: string;
  bench_number: string;
  bench_type: BenchType;
  seat_count: number;
  row_number: number;
  column_number: number;
  is_active: boolean;
  notes: string | null;
  seat_positions: SeatPosition[];
  active_seat_count: number;
  disabled_seat_count: number;
  created_at: string;
  updated_at: string;
}

export interface BenchLayoutItemInput {
  bench_number: string;
  bench_type: BenchType;
  row_number: number;
  column_number: number;
  is_active: boolean;
  notes?: string | null;
  seat_positions?: SeatPositionInput[] | null;
}

export interface RoomCapacity {
  room_id: string;
  total_benches: number;
  active_benches: number;
  inactive_benches: number;
  three_seater_benches: number;
  active_three_seater_benches: number;
  two_seater_benches: number;
  active_two_seater_benches: number;
  other_benches: number;
  total_physical_seats: number;
  available_seats: number;
  disabled_seats: number;
  calculated_capacity: number;
}

export interface Room {
  id: string;
  block_id: string;
  block: BlockSummary;
  room_number: string;
  room_name: string | null;
  floor_number: number;
  room_type: string;
  is_active: boolean;
  notes: string | null;
  deactivated_at: string | null;
  created_at: string;
  updated_at: string;
  capacity: RoomCapacity;
}

export interface RoomStats {
  total_rooms: number;
  active_rooms: number;
  inactive_rooms: number;
  total_benches: number;
  total_calculated_capacity: number;
  floors: number[];
}

export interface RoomQueryParams {
  search?: string;
  block_id?: string;
  block_code?: string;
  floor_number?: number;
  room_type?: string;
  is_active?: boolean;
  page?: number;
  page_size?: number;
  sort_by?: "room_number" | "room_name" | "floor_number" | "room_type" | "created_at" | "updated_at";
  sort_order?: "asc" | "desc";
}

export interface RoomCreateInput {
  block_id: string;
  room_number: string;
  room_name?: string | null;
  floor_number: number;
  room_type?: string;
  is_active?: boolean;
  notes?: string | null;
}

export interface RoomUpdateInput {
  block_id?: string;
  room_number?: string;
  room_name?: string | null;
  floor_number?: number;
  room_type?: string;
  is_active?: boolean;
  notes?: string | null;
}

export interface RoomLayout {
  room: Room;
  benches: Bench[];
  max_row: number;
  max_column: number;
  capacity: RoomCapacity;
}
