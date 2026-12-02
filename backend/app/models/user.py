"""User identity & Role-Based Access Control ORM model."""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, Integer, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin

JSONListType = JSON().with_variant(JSONB(), "postgresql")


class User(Base, TimestampMixin):
    """Authenticated system user with university administrative role and optional room scope."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("length(trim(username)) >= 3", name="username_min_length"),
        CheckConstraint("length(trim(email)) >= 5", name="email_min_length"),
        CheckConstraint("length(trim(full_name)) > 0", name="full_name_not_empty"),
        CheckConstraint(
            "role IN ('SUPER_ADMIN', 'EXAM_CONTROLLER', 'ADMIN', 'INVIGILATOR', 'VIEWER')",
            name="valid_user_role",
        ),
        CheckConstraint("token_version >= 1", name="valid_token_version"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)
    assigned_room_ids: Mapped[list[str]] = mapped_column(JSONListType, default=list, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
