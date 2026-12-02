"""Physical SeatPosition ORM model."""

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class SeatPosition(Base, TimestampMixin):
    """Represents an individual physical seating position on a Bench."""

    __tablename__ = "seat_positions"
    __table_args__ = (
        UniqueConstraint("bench_id", "position_index", name="uq_seat_positions_bench_id_position_index"),
        CheckConstraint("position_index >= 1 AND position_index <= 10", name="valid_position_index"),
        CheckConstraint("length(trim(position_label)) > 0", name="position_label_not_empty"),
        CheckConstraint("length(trim(seat_number)) > 0", name="seat_number_not_empty"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bench_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("benches.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    position_index: Mapped[int] = mapped_column(Integer, nullable=False)
    position_label: Mapped[str] = mapped_column(String(32), nullable=False)
    seat_number: Mapped[str] = mapped_column(String(64), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)

    bench = relationship("Bench", back_populates="seat_positions", lazy="raise")
