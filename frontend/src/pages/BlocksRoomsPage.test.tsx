import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { BlocksRoomsPage } from "@/pages/BlocksRoomsPage";
import * as blockService from "@/services/blockService";
import * as roomService from "@/services/roomService";
import type { Block } from "@/types/block";
import type { Room, RoomLayout } from "@/types/room";

const MOCK_BLOCK: Block = {
  id: "blk-1",
  code: "BLK-A",
  name: "Academic Block A",
  description: "Main Engineering Block",
  location: "North Campus",
  is_active: true,
  room_count: 1,
  active_room_count: 1,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
};

const MOCK_ROOM: Room = {
  id: "room-1",
  block_id: "blk-1",
  block: { id: "blk-1", code: "BLK-A", name: "Academic Block A", is_active: true },
  room_number: "A-101",
  room_name: "Lecture Hall 101",
  floor_number: 1,
  room_type: "lecture_hall",
  is_active: true,
  notes: null,
  deactivated_at: null,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
  capacity: {
    room_id: "room-1",
    total_benches: 2,
    active_benches: 2,
    inactive_benches: 0,
    three_seater_benches: 1,
    active_three_seater_benches: 1,
    two_seater_benches: 1,
    active_two_seater_benches: 1,
    other_benches: 0,
    total_physical_seats: 5,
    available_seats: 5,
    disabled_seats: 0,
    calculated_capacity: 5,
  },
};

const MOCK_LAYOUT: RoomLayout = {
  room: MOCK_ROOM,
  max_row: 1,
  max_column: 2,
  capacity: MOCK_ROOM.capacity,
  benches: [
    {
      id: "bench-1",
      room_id: "room-1",
      bench_number: "B01",
      bench_type: "three_seater",
      seat_count: 3,
      row_number: 1,
      column_number: 1,
      is_active: true,
      notes: null,
      active_seat_count: 3,
      disabled_seat_count: 0,
      created_at: "2026-12-02T00:00:00Z",
      updated_at: "2026-12-02T00:00:00Z",
      seat_positions: [
        {
          id: "sp-1",
          bench_id: "bench-1",
          position_index: 1,
          position_label: "LEFT",
          seat_number: "B01-S1",
          is_active: true,
          created_at: "2026-12-02T00:00:00Z",
          updated_at: "2026-12-02T00:00:00Z",
        },
        {
          id: "sp-2",
          bench_id: "bench-1",
          position_index: 2,
          position_label: "MIDDLE",
          seat_number: "B01-S2",
          is_active: true,
          created_at: "2026-12-02T00:00:00Z",
          updated_at: "2026-12-02T00:00:00Z",
        },
        {
          id: "sp-3",
          bench_id: "bench-1",
          position_index: 3,
          position_label: "RIGHT",
          seat_number: "B01-S3",
          is_active: true,
          created_at: "2026-12-02T00:00:00Z",
          updated_at: "2026-12-02T00:00:00Z",
        },
      ],
    },
    {
      id: "bench-2",
      room_id: "room-1",
      bench_number: "B02",
      bench_type: "two_seater",
      seat_count: 2,
      row_number: 1,
      column_number: 2,
      is_active: true,
      notes: null,
      active_seat_count: 2,
      disabled_seat_count: 0,
      created_at: "2026-12-02T00:00:00Z",
      updated_at: "2026-12-02T00:00:00Z",
      seat_positions: [
        {
          id: "sp-4",
          bench_id: "bench-2",
          position_index: 1,
          position_label: "LEFT",
          seat_number: "B02-S1",
          is_active: true,
          created_at: "2026-12-02T00:00:00Z",
          updated_at: "2026-12-02T00:00:00Z",
        },
        {
          id: "sp-5",
          bench_id: "bench-2",
          position_index: 2,
          position_label: "RIGHT",
          seat_number: "B02-S2",
          is_active: true,
          created_at: "2026-12-02T00:00:00Z",
          updated_at: "2026-12-02T00:00:00Z",
        },
      ],
    },
  ],
};

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <BlocksRoomsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("BlocksRoomsPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(blockService, "fetchBlocks").mockResolvedValue({
      items: [MOCK_BLOCK],
      total: 1,
      page: 1,
      page_size: 50,
      total_pages: 1,
    });
    vi.spyOn(blockService, "fetchBlockStats").mockResolvedValue({
      total_blocks: 1,
      active_blocks: 1,
      inactive_blocks: 0,
      total_rooms: 1,
    });
    vi.spyOn(roomService, "fetchRoomStats").mockResolvedValue({
      total_rooms: 1,
      active_rooms: 1,
      inactive_rooms: 0,
      total_benches: 2,
      total_calculated_capacity: 5,
      floors: [1],
    });
    vi.spyOn(roomService, "fetchRooms").mockResolvedValue({
      items: [MOCK_ROOM],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
  });

  it("renders block listing, room listing, room creation, and room editing", async () => {
    const createRoomSpy = vi.spyOn(roomService, "createRoom").mockResolvedValue(MOCK_ROOM);
    const updateRoomSpy = vi.spyOn(roomService, "updateRoom").mockResolvedValue({
      ...MOCK_ROOM,
      room_name: "Updated Hall 101",
    });

    renderPage();

    expect(await screen.findByText("A-101")).toBeInTheDocument();
    expect(screen.getByText("5 seats")).toBeInTheDocument();

    // Switch to Campus Blocks tab
    fireEvent.click(screen.getByRole("button", { name: /Campus Blocks/i }));
    expect(await screen.findByText("Academic Block A")).toBeInTheDocument();
    expect(screen.getByText("1 Room")).toBeInTheDocument();

    // Switch back to Rooms tab
    fireEvent.click(screen.getByRole("button", { name: /Examination Rooms/i }));
    expect(await screen.findByText("A-101")).toBeInTheDocument();

    // Add Room
    fireEvent.click(screen.getByRole("button", { name: /Add Room/i }));
    fireEvent.change(screen.getByLabelText("Room Number *"), { target: { value: "A-102" } });
    fireEvent.click(screen.getByRole("button", { name: /Create Room/i }));
    await waitFor(() => {
      expect(createRoomSpy).toHaveBeenCalledWith(
        expect.objectContaining({ block_id: "blk-1", room_number: "A-102" }),
      );
    });

    // Edit Room
    fireEvent.click(screen.getByLabelText("Edit room A-101"));
    fireEvent.change(screen.getByLabelText("Room Name"), { target: { value: "Updated Hall 101" } });
    fireEvent.click(screen.getByRole("button", { name: /Save Changes/i }));
    await waitFor(() => {
      expect(updateRoomSpy).toHaveBeenCalledWith(
        "room-1",
        expect.objectContaining({ room_name: "Updated Hall 101" }),
      );
    });
  });

  it("renders layout editor, adds/removes benches, changes bench type, disables seats, and saves layout", async () => {
    vi.spyOn(roomService, "fetchRoomLayout").mockResolvedValue(MOCK_LAYOUT);
    const saveLayoutSpy = vi.spyOn(roomService, "saveRoomLayout").mockResolvedValue({
      ...MOCK_LAYOUT,
      capacity: { ...MOCK_ROOM.capacity, calculated_capacity: 6 },
    });

    renderPage();
    expect(await screen.findByText("A-101")).toBeInTheDocument();

    // Open Layout Editor
    fireEvent.click(screen.getByLabelText("Layout A-101"));
    expect(await screen.findByText("B01")).toBeInTheDocument();
    expect(screen.getByText("B02")).toBeInTheDocument();
    expect(screen.getByTestId("layout-calculated-capacity")).toHaveTextContent("5");

    // Disable seat B01-S2 -> capacity drops from 5 to 4
    fireEvent.click(screen.getByLabelText("Toggle seat B01-S2"));
    expect(screen.getByTestId("layout-calculated-capacity")).toHaveTextContent("4");

    // Add a new three-seater bench -> capacity increases from 4 to 7
    fireEvent.click(screen.getByRole("button", { name: /Add Bench/i }));
    expect(screen.getByTestId("layout-calculated-capacity")).toHaveTextContent("7");

    // Change newly added bench type from three_seater -> two_seater -> capacity becomes 6
    fireEvent.change(screen.getByLabelText("Bench Type"), { target: { value: "two_seater" } });
    expect(screen.getByTestId("layout-calculated-capacity")).toHaveTextContent("6");

    // Remove bench B02 -> capacity becomes 4
    fireEvent.click(screen.getByText("B02"));
    fireEvent.click(screen.getByLabelText("Remove bench B02"));
    expect(screen.getByTestId("layout-calculated-capacity")).toHaveTextContent("4");

    // Save Layout
    fireEvent.click(screen.getByRole("button", { name: /Save Layout/i }));
    await waitFor(() => {
      expect(saveLayoutSpy).toHaveBeenCalledWith(
        "room-1",
        expect.arrayContaining([
          expect.objectContaining({ bench_number: "B01" }),
          expect.objectContaining({ bench_number: "B03", bench_type: "two_seater" }),
        ]),
      );
    });
    expect(await screen.findByText(/Authoritative backend capacity/i)).toBeInTheDocument();
  });
});
