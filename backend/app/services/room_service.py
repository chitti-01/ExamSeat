"""Business service for Examination Room CRUD, physical layout, and capacity."""

from datetime import datetime, timezone
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ResourceNotFoundError
from app.models.bench import Bench
from app.models.room import Room
from app.repositories.bench_repository import BenchRepository
from app.repositories.block_repository import BlockRepository
from app.repositories.room_repository import RoomRepository
from app.schemas.block import BlockSummary
from app.schemas.common import PaginatedResponse
from app.schemas.room import (
    BenchCreateInput,
    BenchMutationResponse,
    RoomCapacityResponse,
    RoomCreate,
    RoomLayoutResponse,
    RoomLayoutUpdateRequest,
    RoomResponse,
    RoomStatsResponse,
    RoomUpdate,
)
from app.services.room_capacity_service import (
    bench_to_response,
    build_seat_positions_for_bench,
    calculate_room_capacity,
    get_bench_type_spec,
)


class RoomService:
    """Manages Room records, physical bench layouts, and backend capacity computation."""

    def __init__(
        self,
        room_repo: RoomRepository | None = None,
        block_repo: BlockRepository | None = None,
        bench_repo: BenchRepository | None = None,
    ) -> None:
        self._room_repo = room_repo or RoomRepository()
        self._block_repo = block_repo or BlockRepository()
        self._bench_repo = bench_repo or BenchRepository()

    def _to_response(self, room: Room) -> RoomResponse:
        benches = list(room.benches)
        capacity = calculate_room_capacity(room.id, benches)
        return RoomResponse(
            id=room.id,
            block_id=room.block_id,
            block=BlockSummary.model_validate(room.block),
            room_number=room.room_number,
            room_name=room.room_name,
            floor_number=room.floor_number,
            room_type=room.room_type,
            is_active=room.is_active,
            notes=room.notes,
            deactivated_at=room.deactivated_at,
            created_at=room.created_at,
            updated_at=room.updated_at,
            capacity=capacity,
        )

    def _get_room_or_404(self, session: Session, room_id: uuid.UUID) -> Room:
        room = self._room_repo.get_by_id(session, room_id)
        if room is None:
            raise ResourceNotFoundError(
                f"Room '{room_id}' was not found.",
                details={"room_id": str(room_id)},
            )
        return room

    def list_rooms(
        self,
        session: Session,
        *,
        search: str | None = None,
        block_id: uuid.UUID | None = None,
        block_code: str | None = None,
        floor_number: int | None = None,
        room_type: str | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "room_number",
        sort_order: str = "asc",
    ) -> PaginatedResponse[RoomResponse]:
        rooms, total = self._room_repo.list_rooms(
            session,
            search=search,
            block_id=block_id,
            block_code=block_code,
            floor_number=floor_number,
            room_type=room_type,
            is_active=is_active,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        items = [self._to_response(room) for room in rooms]
        return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)

    def get_stats(self, session: Session) -> RoomStatsResponse:
        all_rooms = self._room_repo.list_all_with_benches(session)
        total_rooms = len(all_rooms)
        active_rooms = sum(1 for room in all_rooms if room.is_active)
        total_benches = 0
        total_calculated_capacity = 0
        for room in all_rooms:
            cap = calculate_room_capacity(room.id, list(room.benches))
            total_benches += cap.total_benches
            if room.is_active:
                total_calculated_capacity += cap.calculated_capacity
        floors = self._room_repo.get_distinct_floors(session)
        return RoomStatsResponse(
            total_rooms=total_rooms,
            active_rooms=active_rooms,
            inactive_rooms=total_rooms - active_rooms,
            total_benches=total_benches,
            total_calculated_capacity=total_calculated_capacity,
            floors=floors,
        )

    def get_room(self, session: Session, room_id: uuid.UUID) -> RoomResponse:
        room = self._get_room_or_404(session, room_id)
        return self._to_response(room)

    def create_room(self, session: Session, payload: RoomCreate) -> RoomResponse:
        block = self._block_repo.get_by_id(session, payload.block_id)
        if block is None:
            raise BadRequestError(
                f"Block '{payload.block_id}' does not exist.",
                details={"block_id": str(payload.block_id)},
            )

        existing = self._room_repo.get_by_block_and_number(session, payload.block_id, payload.room_number)
        if existing is not None:
            raise ConflictError(
                f"Room '{payload.room_number}' already exists in block '{block.code}'.",
                details={"block_id": str(payload.block_id), "room_number": payload.room_number},
            )

        room = Room(
            block_id=payload.block_id,
            room_number=payload.room_number,
            room_name=payload.room_name,
            floor_number=payload.floor_number,
            room_type=payload.room_type,
            is_active=payload.is_active,
            notes=payload.notes,
            deactivated_at=None if payload.is_active else datetime.now(timezone.utc),
        )
        try:
            created = self._room_repo.create(session, room)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(
                f"Room '{payload.room_number}' already exists in this block.",
                details={"block_id": str(payload.block_id), "room_number": payload.room_number},
            ) from exc

        return self._to_response(created)

    def update_room(self, session: Session, room_id: uuid.UUID, payload: RoomUpdate) -> RoomResponse:
        room = self._get_room_or_404(session, room_id)

        target_block_id = payload.block_id if payload.block_id is not None else room.block_id
        target_room_number = payload.room_number if payload.room_number is not None else room.room_number

        if payload.block_id is not None and payload.block_id != room.block_id:
            block = self._block_repo.get_by_id(session, payload.block_id)
            if block is None:
                raise BadRequestError(
                    f"Block '{payload.block_id}' does not exist.",
                    details={"block_id": str(payload.block_id)},
                )

        if target_block_id != room.block_id or target_room_number != room.room_number:
            duplicate = self._room_repo.get_by_block_and_number(session, target_block_id, target_room_number)
            if duplicate is not None and duplicate.id != room_id:
                raise ConflictError(
                    f"Room '{target_room_number}' already exists in the selected block.",
                    details={"block_id": str(target_block_id), "room_number": target_room_number},
                )

        room.block_id = target_block_id
        room.room_number = target_room_number

        for field in ("room_name", "floor_number", "room_type", "notes"):
            if field in payload.model_fields_set:
                setattr(room, field, getattr(payload, field))

        if payload.is_active is not None:
            room.is_active = payload.is_active
            room.deactivated_at = None if payload.is_active else (room.deactivated_at or datetime.now(timezone.utc))

        try:
            updated = self._room_repo.update(session, room)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Room update violates unique room number constraint.") from exc

        return self._to_response(updated)

    def deactivate_room(self, session: Session, room_id: uuid.UUID) -> RoomResponse:
        """Safe soft-deactivation preserving room and bench layout history."""
        room = self._get_room_or_404(session, room_id)
        if room.is_active:
            room.is_active = False
            room.deactivated_at = datetime.now(timezone.utc)
            room = self._room_repo.update(session, room)
            session.commit()
        return self._to_response(room)

    def get_room_capacity(self, session: Session, room_id: uuid.UUID) -> RoomCapacityResponse:
        room = self._get_room_or_404(session, room_id)
        benches = self._bench_repo.list_by_room_id(session, room.id)
        return calculate_room_capacity(room.id, benches)

    def get_room_layout(self, session: Session, room_id: uuid.UUID) -> RoomLayoutResponse:
        room = self._get_room_or_404(session, room_id)
        benches = self._bench_repo.list_by_room_id(session, room.id)
        capacity = calculate_room_capacity(room.id, benches)
        max_row = max((b.row_number for b in benches), default=0)
        max_column = max((b.column_number for b in benches), default=0)
        return RoomLayoutResponse(
            room=self._to_response(room),
            benches=[bench_to_response(bench) for bench in benches],
            max_row=max_row,
            max_column=max_column,
            capacity=capacity,
        )

    def update_room_layout(
        self,
        session: Session,
        room_id: uuid.UUID,
        payload: RoomLayoutUpdateRequest,
    ) -> RoomLayoutResponse:
        room = self._get_room_or_404(session, room_id)

        seen_bench_numbers: set[str] = set()
        seen_coordinates: set[tuple[int, int]] = set()
        new_benches: list[Bench] = []

        for item in payload.benches:
            if item.bench_number in seen_bench_numbers:
                raise BadRequestError(
                    f"Duplicate bench number '{item.bench_number}' in room layout.",
                    details={"bench_number": item.bench_number},
                )
            seen_bench_numbers.add(item.bench_number)

            coord = (item.row_number, item.column_number)
            if coord in seen_coordinates:
                raise BadRequestError(
                    f"Multiple benches assigned to Row {item.row_number}, Column {item.column_number}.",
                    details={"row_number": item.row_number, "column_number": item.column_number},
                )
            seen_coordinates.add(coord)

            spec = get_bench_type_spec(item.bench_type)
            positions = build_seat_positions_for_bench(
                item.bench_number,
                spec.bench_type,
                item.seat_positions,
            )
            new_benches.append(
                Bench(
                    room_id=room.id,
                    bench_number=item.bench_number,
                    bench_type=spec.bench_type,
                    seat_count=spec.seat_count,
                    row_number=item.row_number,
                    column_number=item.column_number,
                    is_active=item.is_active,
                    notes=item.notes,
                    seat_positions=positions,
                )
            )

        try:
            saved_benches = self._bench_repo.replace_room_benches(session, room.id, new_benches)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise BadRequestError(
                "Invalid layout configuration: bench numbering or grid coordinates conflict.",
                details={"reason": str(exc)},
            ) from exc

        refreshed_room = self._get_room_or_404(session, room.id)
        capacity = calculate_room_capacity(room.id, saved_benches)
        max_row = max((b.row_number for b in saved_benches), default=0)
        max_column = max((b.column_number for b in saved_benches), default=0)
        return RoomLayoutResponse(
            room=self._to_response(refreshed_room),
            benches=[bench_to_response(bench) for bench in saved_benches],
            max_row=max_row,
            max_column=max_column,
            capacity=capacity,
        )

    def add_bench_to_room(
        self,
        session: Session,
        room_id: uuid.UUID,
        payload: BenchCreateInput,
    ) -> BenchMutationResponse:
        room = self._get_room_or_404(session, room_id)

        if self._bench_repo.get_by_room_and_number(session, room.id, payload.bench_number) is not None:
            raise ConflictError(
                f"Bench '{payload.bench_number}' already exists in room '{room.room_number}'.",
                details={"bench_number": payload.bench_number},
            )
        if (
            self._bench_repo.get_by_room_and_position(
                session, room.id, payload.row_number, payload.column_number
            )
            is not None
        ):
            raise ConflictError(
                f"Grid position Row {payload.row_number}, Column {payload.column_number} is already occupied.",
                details={"row_number": payload.row_number, "column_number": payload.column_number},
            )

        spec = get_bench_type_spec(payload.bench_type)
        positions = build_seat_positions_for_bench(
            payload.bench_number,
            spec.bench_type,
            payload.seat_positions,
        )
        bench = Bench(
            room_id=room.id,
            bench_number=payload.bench_number,
            bench_type=spec.bench_type,
            seat_count=spec.seat_count,
            row_number=payload.row_number,
            column_number=payload.column_number,
            is_active=payload.is_active,
            notes=payload.notes,
            seat_positions=positions,
        )

        try:
            created = self._bench_repo.create(session, bench)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Bench creation violates room uniqueness constraints.") from exc

        benches = self._bench_repo.list_by_room_id(session, room.id)
        capacity = calculate_room_capacity(room.id, benches)
        return BenchMutationResponse(bench=bench_to_response(created), capacity=capacity)
