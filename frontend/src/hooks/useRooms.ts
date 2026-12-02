import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  createRoom,
  deactivateRoom,
  fetchRoomLayout,
  fetchRoomStats,
  fetchRooms,
  saveRoomLayout,
  updateRoom,
} from "@/services/roomService";
import type {
  BenchLayoutItemInput,
  RoomCreateInput,
  RoomQueryParams,
  RoomUpdateInput,
} from "@/types/room";

export function useRooms(params: RoomQueryParams = {}) {
  return useQuery({
    queryKey: ["rooms", "list", params],
    queryFn: () => fetchRooms(params),
  });
}

export function useRoomStats() {
  return useQuery({
    queryKey: ["rooms", "stats"],
    queryFn: fetchRoomStats,
  });
}

export function useRoomLayout(roomId: string | null) {
  return useQuery({
    queryKey: ["rooms", "layout", roomId],
    queryFn: () => fetchRoomLayout(roomId!),
    enabled: roomId !== null,
  });
}

export function useCreateRoom() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RoomCreateInput) => createRoom(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["rooms"] });
      void queryClient.invalidateQueries({ queryKey: ["blocks"] });
    },
  });
}

export function useUpdateRoom() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ roomId, payload }: { roomId: string; payload: RoomUpdateInput }) =>
      updateRoom(roomId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["rooms"] });
      void queryClient.invalidateQueries({ queryKey: ["blocks"] });
    },
  });
}

export function useDeactivateRoom() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (roomId: string) => deactivateRoom(roomId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["rooms"] });
      void queryClient.invalidateQueries({ queryKey: ["blocks"] });
    },
  });
}

export function useSaveRoomLayout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ roomId, benches }: { roomId: string; benches: BenchLayoutItemInput[] }) =>
      saveRoomLayout(roomId, benches),
    onSuccess: (_data, variables) => {
      void queryClient.invalidateQueries({ queryKey: ["rooms"] });
      void queryClient.invalidateQueries({ queryKey: ["rooms", "layout", variables.roomId] });
    },
  });
}
