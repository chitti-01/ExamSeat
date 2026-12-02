"""Reusable Subject master ORM model."""

from datetime import datetime
from decimal import Decimal
import uuid

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Subject(Base, TimestampMixin):
    """Reusable subject master record decoupled from individual examinations."""

    __tablename__ = "subjects"
    __table_args__ = (
        CheckConstraint("length(trim(code)) > 0", name="code_not_empty"),
        CheckConstraint("length(trim(name)) > 0", name="name_not_empty"),
        CheckConstraint("length(trim(category)) > 0", name="category_not_empty"),
        CheckConstraint("semester IS NULL OR (semester >= 1 AND semester <= 16)", name="valid_semester"),
        CheckConstraint("credits IS NULL OR (credits >= 0 AND credits <= 30)", name="valid_credits"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    branch_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("branches.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
    )
    semester: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    category: Mapped[str] = mapped_column(String(32), default="regular", server_default="regular", index=True, nullable=False)
    credits: Mapped[Decimal | None] = mapped_column(Numeric(4, 1), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    branch = relationship("Branch", lazy="joined")
    examination_mappings = relationship("ExaminationSubject", back_populates="subject", lazy="raise")
