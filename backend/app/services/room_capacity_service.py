"""Extensible bench type specifications and authoritative room capacity calculation."""

from dataclasses import dataclass
import uuid

from app.core.exceptions import BadRequestError
from app.models.bench import Bench
from app.models.seat_position import SeatPosition
from app.schemas.room import (
    BenchResponse,
    RoomCapacityResponse,
    SeatPositionInput,
    SeatPositionResponse,
)


@dataclass(frozen=True)
class BenchTypeSpec:
    """Physical bench specification decoupled from exam-specific allocation roles."""

    bench_type: str
    seat_count: int
    default_labels: tuple[str, ...]


BENCH_TYPE_SPECS: dict[str, BenchTypeSpec] = {
    "three_seater": BenchTypeSpec(
        bench_type="three_seater",
        seat_count=3,
        default_labels=("LEFT", "MIDDLE", "RIGHT"),
    ),
    "two_seater": BenchTypeSpec(
        bench_type="two_seater",
        seat_count=2,
        default_labels=("LEFT", "RIGHT"),
    ),
}


def get_bench_type_spec(bench_type: str) -> BenchTypeSpec:
    """Return physical spec for a bench type or raise BadRequestError."""
    normalized = bench_type.strip().lower()
    spec = BENCH_TYPE_SPECS.get(normalized)
    if spec is None:
        supported = ", ".join(sorted(BENCH_TYPE_SPECS.keys()))
        raise BadRequestError(
            f"Unsupported bench type '{bench_type}'. Supported types: {supported}.",
            details={"bench_type": bench_type, "supported_types": sorted(BENCH_TYPE_SPECS.keys())},
        )
    return spec


def build_seat_positions_for_bench(
    bench_number: str,
    bench_type: str,
    seat_inputs: list[SeatPositionInput] | None = None,
) -> list[SeatPosition]:
    """Build validated SeatPosition ORM entities matching the bench physical type."""
    spec = get_bench_type_spec(bench_type)

    if seat_inputs is None:
        return [
            SeatPosition(
                position_index=idx,
                position_label=spec.default_labels[idx - 1],
                seat_number=f"{bench_number}-S{idx}",
                is_active=True,
            )
            for idx in range(1, spec.seat_count + 1)
        ]

    if len(seat_inputs) != spec.seat_count:
        raise BadRequestError(
            f"Bench '{bench_number}' ({spec.bench_type}) requires exactly {spec.seat_count} seat positions, "
            f"received {len(seat_inputs)}.",
            details={"bench_number": bench_number, "expected_seats": spec.seat_count, "actual_seats": len(seat_inputs)},
        )

    seen_indices: set[int] = set()
    ordered_inputs = sorted(seat_inputs, key=lambda item: item.position_index)
    positions: list[SeatPosition] = []
    for item in ordered_inputs:
        if item.position_index in seen_indices:
            raise BadRequestError(
                f"Duplicate seat position_index '{item.position_index}' on bench '{bench_number}'.",
            )
        seen_indices.add(item.position_index)

    expected_indices = set(range(1, spec.seat_count + 1))
    if seen_indices != expected_indices:
        raise BadRequestError(
            f"Seat position indices on bench '{bench_number}' must be {sorted(expected_indices)}.",
        )

    for item in ordered_inputs:
        default_label = spec.default_labels[item.position_index - 1]
        positions.append(
            SeatPosition(
                position_index=item.position_index,
                position_label=item.position_label or default_label,
                seat_number=item.seat_number or f"{bench_number}-S{item.position_index}",
                is_active=item.is_active,
            )
        )
    return positions


def calculate_room_capacity(room_id: uuid.UUID, benches: list[Bench]) -> RoomCapacityResponse:
    """Calculate authoritative room capacity strictly from physical benches and active seats."""
    total_benches = len(benches)
    active_benches = 0
    three_seater_benches = 0
    active_three_seater_benches = 0
    two_seater_benches = 0
    active_two_seater_benches = 0
    other_benches = 0

    total_physical_seats = 0
    available_seats = 0

    for bench in benches:
        if bench.is_active:
            active_benches += 1

        if bench.bench_type == "three_seater":
            three_seater_benches += 1
            if bench.is_active:
                active_three_seater_benches += 1
        elif bench.bench_type == "two_seater":
            two_seater_benches += 1
            if bench.is_active:
                active_two_seater_benches += 1
        else:
            other_benches += 1

        seats = list(bench.seat_positions)
        total_physical_seats += len(seats)
        if bench.is_active:
            available_seats += sum(1 for seat in seats if seat.is_active)

    disabled_seats = total_physical_seats - available_seats

    return RoomCapacityResponse(
        room_id=room_id,
        total_benches=total_benches,
        active_benches=active_benches,
        inactive_benches=total_benches - active_benches,
        three_seater_benches=three_seater_benches,
        active_three_seater_benches=active_three_seater_benches,
        two_seater_benches=two_seater_benches,
        active_two_seater_benches=active_two_seater_benches,
        other_benches=other_benches,
        total_physical_seats=total_physical_seats,
        available_seats=available_seats,
        disabled_seats=disabled_seats,
        calculated_capacity=available_seats,
    )


def bench_to_response(bench: Bench) -> BenchResponse:
    """Convert a Bench ORM entity into a BenchResponse with active/disabled seat counts."""
    ordered_seats = sorted(bench.seat_positions, key=lambda seat: seat.position_index)
    active_seats = sum(1 for seat in ordered_seats if seat.is_active) if bench.is_active else 0
    disabled_seats = len(ordered_seats) - active_seats
    return BenchResponse(
        id=bench.id,
        room_id=bench.room_id,
        bench_number=bench.bench_number,
        bench_type=bench.bench_type,
        seat_count=bench.seat_count,
        row_number=bench.row_number,
        column_number=bench.column_number,
        is_active=bench.is_active,
        notes=bench.notes,
        seat_positions=[SeatPositionResponse.model_validate(seat) for seat in ordered_seats],
        active_seat_count=active_seats,
        disabled_seat_count=disabled_seats,
        created_at=bench.created_at,
        updated_at=bench.updated_at,
    )
