"""Reusable Student master ORM model."""

from datetime import datetime
import uuid

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Student(Base, TimestampMixin):
    """Central reusable student master record independent of any single examination."""

    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint("length(trim(usn)) > 0", name="usn_not_empty"),
        CheckConstraint("length(trim(first_name)) > 0", name="first_name_not_empty"),
        CheckConstraint("length(trim(last_name)) > 0", name="last_name_not_empty"),
        CheckConstraint("length(trim(full_name)) > 0", name="full_name_not_empty"),
        CheckConstraint("admission_year >= 1990 AND admission_year <= 2100", name="valid_admission_year"),
        CheckConstraint(
            "current_academic_year IS NULL OR (current_academic_year >= 1 AND current_academic_year <= 10)",
            name="valid_current_academic_year",
        ),
        CheckConstraint(
            "semester IS NULL OR (semester >= 1 AND semester <= 16)",
            name="valid_semester",
        ),
        Index("ix_students_branch_admission_active", "branch_id", "admission_year", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usn: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    middle_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)

    branch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("branches.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    admission_year: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    current_academic_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    semester: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    section: Mapped[str | None] = mapped_column(String(16), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    branch = relationship("Branch", back_populates="students", lazy="joined")
