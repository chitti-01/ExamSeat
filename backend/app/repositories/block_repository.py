"""Repository for university Block / Building master persistence."""

import uuid

from sqlalchemy import Integer, case, func, or_, select
from sqlalchemy.orm import Session

from app.models.block import Block
from app.models.room import Room


class BlockRepository:
    """Encapsulates SQLAlchemy queries for Block records and room counts."""

    def list_blocks(
        self,
        session: Session,
        *,
        search: str | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "code",
        sort_order: str = "asc",
    ) -> tuple[list[tuple[Block, int, int]], int]:
        room_counts_sq = (
            select(
                Room.block_id.label("block_id"),
                func.count(Room.id).label("room_count"),
                func.coalesce(
                    func.sum(case((Room.is_active.is_(True), 1), else_=0)),
                    0,
                ).label("active_room_count"),
            )
            .group_by(Room.block_id)
            .subquery()
        )

        room_count_col = func.coalesce(room_counts_sq.c.room_count, 0)
        active_room_count_col = func.coalesce(room_counts_sq.c.active_room_count, 0)

        stmt = (
            select(Block, room_count_col, active_room_count_col)
            .outerjoin(room_counts_sq, Block.id == room_counts_sq.c.block_id)
        )
        count_stmt = select(func.count(Block.id))

        filters = []
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Block.code.ilike(term),
                    Block.name.ilike(term),
                    Block.location.ilike(term),
                )
            )
        if is_active is not None:
            filters.append(Block.is_active.is_(is_active))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_columns = {
            "code": Block.code,
            "name": Block.name,
            "location": Block.location,
            "room_count": room_count_col.cast(Integer),
            "created_at": Block.created_at,
        }
        sort_col = sort_columns.get(sort_by, Block.code)
        order_expr = sort_col.desc() if sort_order.lower() == "desc" else sort_col.asc()

        total = int(session.execute(count_stmt).scalar_one())
        rows = session.execute(
            stmt.order_by(order_expr, Block.code.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return [(row[0], int(row[1]), int(row[2])) for row in rows], total

    def get_stats(self, session: Session) -> dict[str, int]:
        total_blocks = int(session.execute(select(func.count(Block.id))).scalar_one())
        active_blocks = int(
            session.execute(select(func.count(Block.id)).where(Block.is_active.is_(True))).scalar_one()
        )
        total_rooms = int(session.execute(select(func.count(Room.id))).scalar_one())
        return {
            "total_blocks": total_blocks,
            "active_blocks": active_blocks,
            "inactive_blocks": total_blocks - active_blocks,
            "total_rooms": total_rooms,
        }

    def get_by_id(self, session: Session, block_id: uuid.UUID) -> Block | None:
        return session.get(Block, block_id)

    def get_room_counts(self, session: Session, block_id: uuid.UUID) -> tuple[int, int]:
        row = session.execute(
            select(
                func.count(Room.id),
                func.coalesce(func.sum(case((Room.is_active.is_(True), 1), else_=0)), 0),
            ).where(Room.block_id == block_id)
        ).one()
        return int(row[0]), int(row[1])

    def get_by_code(self, session: Session, code: str) -> Block | None:
        normalized = "".join(code.strip().upper().split())
        return session.execute(select(Block).where(Block.code == normalized)).scalar_one_or_none()

    def create(self, session: Session, block: Block) -> Block:
        session.add(block)
        session.flush()
        session.refresh(block)
        return block

    def update(self, session: Session, block: Block) -> Block:
        session.add(block)
        session.flush()
        session.refresh(block)
        return block

    def delete(self, session: Session, block: Block) -> None:
        session.delete(block)
        session.flush()
