"""System-wide Audit Log ORM model covering authentication, users, rooms, exams, allocations, and reports."""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Index, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

JSONDictType = JSON().with_variant(JSONB(), "postgresql")


class SystemAuditLog(Base):
    """Immutable cross-module audit trail entry attributing operations to authenticated users."""

    __tablename__ = "system_audit_logs"
    __table_args__ = (
        CheckConstraint("length(trim(action)) > 0", name="action_not_empty"),
        CheckConstraint("length(trim(entity_type)) > 0", name="entity_type_not_empty"),
        Index("ix_system_audit_logs_entity_created", "entity_type", "created_at"),
        Index("ix_system_audit_logs_actor_created", "actor_user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    actor_username: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    actor_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    action: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    old_value: Mapped[dict[str, Any] | None] = mapped_column(JSONDictType, nullable=True)
    new_value: Mapped[dict[str, Any] | None] = mapped_column(JSONDictType, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
