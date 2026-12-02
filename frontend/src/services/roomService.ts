import { apiRequest } from "@/services/apiClient";
import type { PaginatedResponse } from "@/types/branch";
import type {
  BenchLayoutItemInput,
  Room,
  RoomCapacity,
  RoomCreateInput,
  RoomLayout,
  RoomQueryParams,
  RoomStats,
  RoomUpdateInput,
} from "@/types/room";

export async function fetchRooms(params: RoomQueryParams = {}): Promise<PaginatedResponse<Room>> {
  const sp = new URLSearchParams();
  if (params.search) sp.set("search", params.search);
  if (params.block_id) sp.set("block_id", params.block_id);
  if (params.block_code) sp.set("block_code", params.block_code);
  if (params.floor_number !== undefined) sp.set("floor_number", String(params.floor_number));
  if (params.room_type) sp.set("room_type", params.room_type);
  if (params.is_active !== undefined) sp.set("is_active", String(params.is_active));
  if (params.page !== undefined) sp.set("page", String(params.page));
  if (params.page_size !== undefined) sp.set("page_size", String(params.page_size));
  if (params.sort_by) sp.set("sort_by", params.sort_by);
  if (params.sort_order) sp.set("sort_order", params.sort_order);

  const qs = sp.toString();
  return apiRequest<PaginatedResponse<Room>>(`/api/v1/rooms${qs ? `?${qs}` : ""}`);
}

export async function fetchRoomStats(): Promise<RoomStats> {
  return apiRequest<RoomStats>("/api/v1/rooms/stats");
}

export async function createRoom(payload: RoomCreateInput): Promise<Room> {
  return apiRequest<Room>("/api/v1/rooms", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateRoom(roomId: string, payload: RoomUpdateInput): Promise<Room> {
  return apiRequest<Room>(`/api/v1/rooms/${roomId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function deactivateRoom(roomId: string): Promise<Room> {
  return apiRequest<Room>(`/api/v1/rooms/${roomId}`, {
    method: "DELETE",
  });
}

export async function fetchRoomLayout(roomId: string): Promise<RoomLayout> {
  return apiRequest<RoomLayout>(`/api/v1/rooms/${roomId}/layout`);
}

export async function saveRoomLayout(roomId: string, benches: BenchLayoutItemInput[]): Promise<RoomLayout> {
  return apiRequest<RoomLayout>(`/api/v1/rooms/${roomId}/layout`, {
    method: "PUT",
    body: JSON.stringify({ benches }),
  });
}

export async function fetchRoomCapacity(roomId: string): Promise<RoomCapacity> {
  return apiRequest<RoomCapacity>(`/api/v1/rooms/${roomId}/capacity`);
}
