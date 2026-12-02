"""Allocation Conflict ORM model."""

from datetime import datetime
import uuid

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

JSONListType = JSON().with_variant(JSONB(), "postgresql")


class AllocationConflict(Base, TimestampMixin):
    """Stores constraint violations, overflows, and unresolved rule warnings per allocation."""

    __tablename__ = "allocation_conflicts"
    __table_args__ = (
        CheckConstraint("length(trim(conflict_code)) > 0", name="conflict_code_not_empty"),
        CheckConstraint(
            "severity IN ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFORMATIONAL')",
            name="valid_conflict_severity",
        ),
        CheckConstraint(
            "resolution_status IN ('open', 'acknowledged', 'resolved', 'dismissed')",
            name="valid_resolution_status",
        ),
        Index("ix_allocation_conflicts_alloc_severity", "allocation_id", "severity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    allocation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("seating_allocations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    conflict_code: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    rule_id: Mapped[str | None] = mapped_column(String(32), index=True, nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    affected_student_ids: Mapped[list[str]] = mapped_column(JSONListType, default=list, nullable=False)
    affected_room_ids: Mapped[list[str]] = mapped_column(JSONListType, default=list, nullable=False)
    affected_seat_ids: Mapped[list[str]] = mapped_column(JSONListType, default=list, nullable=False)
    resolution_status: Mapped[str] = mapped_column(
        String(32),
        default="open",
        server_default="open",
        index=True,
        nullable=False,
    )
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    allocation = relationship("SeatingAllocation", back_populates="conflicts", lazy="raise")
