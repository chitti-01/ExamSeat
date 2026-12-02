"""Repository for physical Bench and SeatPosition persistence."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.bench import Bench


class BenchRepository:
    """Encapsulates SQLAlchemy queries for Bench and SeatPosition records."""

    def get_by_id(self, session: Session, bench_id: uuid.UUID) -> Bench | None:
        return session.execute(
            select(Bench)
            .options(selectinload(Bench.seat_positions))
            .where(Bench.id == bench_id)
        ).unique().scalar_one_or_none()

    def list_by_room_id(self, session: Session, room_id: uuid.UUID) -> list[Bench]:
        return list(
            session.execute(
                select(Bench)
                .options(selectinload(Bench.seat_positions))
                .where(Bench.room_id == room_id)
                .order_by(Bench.row_number.asc(), Bench.column_number.asc(), Bench.bench_number.asc())
            )
            .unique()
            .scalars()
            .all()
        )

    def get_by_room_and_number(
        self,
        session: Session,
        room_id: uuid.UUID,
        bench_number: str,
    ) -> Bench | None:
        normalized = "".join(bench_number.strip().upper().split())
        return session.execute(
            select(Bench)
            .options(selectinload(Bench.seat_positions))
            .where(Bench.room_id == room_id, Bench.bench_number == normalized)
        ).unique().scalar_one_or_none()

    def get_by_room_and_position(
        self,
        session: Session,
        room_id: uuid.UUID,
        row_number: int,
        column_number: int,
    ) -> Bench | None:
        return session.execute(
            select(Bench)
            .options(selectinload(Bench.seat_positions))
            .where(
                Bench.room_id == room_id,
                Bench.row_number == row_number,
                Bench.column_number == column_number,
            )
        ).unique().scalar_one_or_none()

    def create(self, session: Session, bench: Bench) -> Bench:
        session.add(bench)
        session.flush()
        return self.get_by_id(session, bench.id) or bench

    def update(self, session: Session, bench: Bench) -> Bench:
        session.add(bench)
        session.flush()
        return self.get_by_id(session, bench.id) or bench

    def replace_room_benches(
        self,
        session: Session,
        room_id: uuid.UUID,
        new_benches: list[Bench],
    ) -> list[Bench]:
        existing = self.list_by_room_id(session, room_id)
        for bench in existing:
            session.delete(bench)
        session.flush()

        for bench in new_benches:
            session.add(bench)
        session.flush()
        return self.list_by_room_id(session, room_id)

    def delete(self, session: Session, bench: Bench) -> None:
        session.delete(bench)
        session.flush()
