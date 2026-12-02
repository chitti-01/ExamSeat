"""Examination Room ORM model."""

from datetime import datetime
import uuid

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Room(Base, TimestampMixin):
    """Represents a physical examination room belonging to a Block."""

    __tablename__ = "rooms"
    __table_args__ = (
        UniqueConstraint("block_id", "room_number", name="uq_rooms_block_id_room_number"),
        CheckConstraint("length(trim(room_number)) > 0", name="room_number_not_empty"),
        CheckConstraint("floor_number >= -5 AND floor_number <= 100", name="valid_floor_number"),
        Index("ix_rooms_block_floor_active", "block_id", "floor_number", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    block_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("blocks.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    room_number: Mapped[str] = mapped_column(String(32), nullable=False)
    room_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    floor_number: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    room_type: Mapped[str] = mapped_column(String(50), default="classroom", server_default="classroom", index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    block = relationship("Block", back_populates="rooms", lazy="joined")
    benches = relationship(
        "Bench",
        back_populates="room",
        cascade="all, delete-orphan",
        order_by="Bench.row_number, Bench.column_number",
        lazy="raise",
    )
