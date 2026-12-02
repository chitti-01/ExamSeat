"""Allocation policy rule governance ORM model."""

from typing import Any
import uuid

from sqlalchemy import JSON, Boolean, CheckConstraint, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin

JSONValueType = JSON().with_variant(JSONB(), "postgresql")


class AllocationPolicyRule(Base, TimestampMixin):
    """Tracks confirmed, inferred, configurable, and unresolved seating policy rules."""

    __tablename__ = "allocation_policy_rules"
    __table_args__ = (
        CheckConstraint("length(trim(rule_id)) > 0", name="rule_id_not_empty"),
        CheckConstraint("length(trim(rule_name)) > 0", name="rule_name_not_empty"),
        CheckConstraint(
            "classification IN ('CONFIRMED', 'INFERRED', 'CONFIGURABLE', 'UNRESOLVED')",
            name="valid_rule_classification",
        ),
        CheckConstraint(
            "confirmation_status IN ('confirmed', 'unconfirmed', 'pending_university_review')",
            name="valid_confirmation_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_id: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    rule_name: Mapped[str] = mapped_column(String(200), nullable=False)
    classification: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    configured_value: Mapped[dict[str, Any] | list[Any] | str | int | bool | None] = mapped_column(JSONValueType, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    confirmation_status: Mapped[str] = mapped_column(
        String(32),
        default="pending_university_review",
        server_default="pending_university_review",
        index=True,
        nullable=False,
    )
    source_or_justification: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        index=True,
        nullable=False,
    )
