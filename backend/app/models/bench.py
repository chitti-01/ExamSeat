"""Physical Bench ORM model."""

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Bench(Base, TimestampMixin):
    """Represents an individual physical bench inside an examination Room."""

    __tablename__ = "benches"
    __table_args__ = (
        UniqueConstraint("room_id", "bench_number", name="uq_benches_room_id_bench_number"),
        UniqueConstraint("room_id", "row_number", "column_number", name="uq_benches_room_id_row_column"),
        CheckConstraint("length(trim(bench_number)) > 0", name="bench_number_not_empty"),
        CheckConstraint("length(trim(bench_type)) > 0", name="bench_type_not_empty"),
        CheckConstraint("seat_count >= 1 AND seat_count <= 10", name="valid_seat_count"),
        CheckConstraint("row_number >= 1", name="valid_row_number"),
        CheckConstraint("column_number >= 1", name="valid_column_number"),
        Index("ix_benches_room_active", "room_id", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    room_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("rooms.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    bench_number: Mapped[str] = mapped_column(String(32), nullable=False)
    bench_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    seat_count: Mapped[int] = mapped_column(Integer, nullable=False)
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    column_number: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    room = relationship("Room", back_populates="benches", lazy="raise")
    seat_positions = relationship(
        "SeatPosition",
        back_populates="bench",
        cascade="all, delete-orphan",
        order_by="SeatPosition.position_index",
        lazy="joined",
    )
