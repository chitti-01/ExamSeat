"""Examination master ORM model."""

from datetime import date, datetime
import uuid

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Examination(Base, TimestampMixin):
    """Represents a university examination cycle (IA, SEE, Supplementary, or custom)."""

    __tablename__ = "examinations"
    __table_args__ = (
        CheckConstraint("length(trim(code)) > 0", name="code_not_empty"),
        CheckConstraint("length(trim(name)) > 0", name="name_not_empty"),
        CheckConstraint("length(trim(exam_type)) > 0", name="exam_type_not_empty"),
        CheckConstraint("length(trim(academic_year)) > 0", name="academic_year_not_empty"),
        CheckConstraint("end_date >= start_date", name="valid_date_range"),
        CheckConstraint("semester IS NULL OR (semester >= 1 AND semester <= 16)", name="valid_semester"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    exam_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    academic_year: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    semester: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    start_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="draft", server_default="draft", index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sessions = relationship(
        "ExaminationSession",
        back_populates="examination",
        order_by="ExaminationSession.exam_date, ExaminationSession.start_time",
        lazy="raise",
    )
    subject_mappings = relationship("ExaminationSubject", back_populates="examination", lazy="raise")
    elective_groups = relationship("ElectiveGroup", back_populates="examination", lazy="raise")
