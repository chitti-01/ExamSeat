"""Allocation Audit Log ORM model."""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Index, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

JSONDictType = JSON().with_variant(JSONB(), "postgresql")


class AllocationAuditLog(Base):
    """Immutable audit trail entry for seating allocation lifecycle and manual adjustments."""

    __tablename__ = "allocation_audit_logs"
    __table_args__ = (
        CheckConstraint("length(trim(action)) > 0", name="action_not_empty"),
        CheckConstraint("length(trim(entity_type)) > 0", name="entity_type_not_empty"),
        Index("ix_allocation_audit_logs_allocation_created", "allocation_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    allocation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("seating_allocations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    action: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    old_value: Mapped[dict[str, Any] | None] = mapped_column(JSONDictType, nullable=True)
    new_value: Mapped[dict[str, Any] | None] = mapped_column(JSONDictType, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    performed_by: Mapped[str] = mapped_column(
        String(120),
        default="administrator",
        server_default="administrator",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    allocation = relationship("SeatingAllocation", back_populates="audit_logs", lazy="raise")
