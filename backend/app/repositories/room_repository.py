"""Repository for Examination Room persistence, filtering, and layout loading."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.bench import Bench
from app.models.block import Block
from app.models.room import Room


class RoomRepository:
    """Encapsulates SQLAlchemy queries for Room records and eager-loaded bench layouts."""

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
    ) -> tuple[list[Room], int]:
        stmt = (
            select(Room)
            .options(
                joinedload(Room.block),
                selectinload(Room.benches).selectinload(Bench.seat_positions),
            )
        )
        count_stmt = select(func.count(Room.id))

        filters = []
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Room.room_number.ilike(term),
                    Room.room_name.ilike(term),
                    Room.notes.ilike(term),
                )
            )
        if block_id is not None:
            filters.append(Room.block_id == block_id)
        if block_code:
            normalized_code = "".join(block_code.strip().upper().split())
            stmt = stmt.join(Room.block)
            count_stmt = count_stmt.join(Room.block)
            filters.append(Block.code == normalized_code)
        if floor_number is not None:
            filters.append(Room.floor_number == floor_number)
        if room_type:
            filters.append(Room.room_type == room_type.strip().lower())
        if is_active is not None:
            filters.append(Room.is_active.is_(is_active))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_columns = {
            "room_number": Room.room_number,
            "room_name": Room.room_name,
            "floor_number": Room.floor_number,
            "room_type": Room.room_type,
            "created_at": Room.created_at,
            "updated_at": Room.updated_at,
        }
        sort_col = sort_columns.get(sort_by, Room.room_number)
        order_expr = sort_col.desc() if sort_order.lower() == "desc" else sort_col.asc()

        total = int(session.execute(count_stmt).scalar_one())
        items = list(
            session.execute(
                stmt.order_by(order_expr, Room.room_number.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .unique()
            .scalars()
            .all()
        )
        return items, total

    def list_all_with_benches(self, session: Session) -> list[Room]:
        return list(
            session.execute(
                select(Room).options(selectinload(Room.benches).selectinload(Bench.seat_positions))
            )
            .unique()
            .scalars()
            .all()
        )

    def get_distinct_floors(self, session: Session) -> list[int]:
        return list(
            session.execute(select(Room.floor_number).distinct().order_by(Room.floor_number.asc()))
            .scalars()
            .all()
        )

    def get_by_id(self, session: Session, room_id: uuid.UUID) -> Room | None:
        return session.execute(
            select(Room)
            .options(
                joinedload(Room.block),
                selectinload(Room.benches).selectinload(Bench.seat_positions),
            )
            .where(Room.id == room_id)
        ).unique().scalar_one_or_none()

    def get_by_block_and_number(
        self,
        session: Session,
        block_id: uuid.UUID,
        room_number: str,
    ) -> Room | None:
        normalized = "".join(room_number.strip().upper().split())
        return session.execute(
            select(Room)
            .options(
                joinedload(Room.block),
                selectinload(Room.benches).selectinload(Bench.seat_positions),
            )
            .where(Room.block_id == block_id, Room.room_number == normalized)
        ).unique().scalar_one_or_none()

    def create(self, session: Session, room: Room) -> Room:
        session.add(room)
        session.flush()
        session.expire(room, ["block", "benches"])
        return self.get_by_id(session, room.id) or room

    def update(self, session: Session, room: Room) -> Room:
        session.add(room)
        session.flush()
        session.expire(room, ["block", "benches"])
        return self.get_by_id(session, room.id) or room
