"""Examination Session ORM model."""

from datetime import date, time
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class ExaminationSession(Base, TimestampMixin):
    """Represents a date + time slot session within an Examination."""

    __tablename__ = "examination_sessions"
    __table_args__ = (
        UniqueConstraint("examination_id", "exam_date", "session_type", name="uq_exam_sessions_exam_date_type"),
        CheckConstraint("length(trim(session_name)) > 0", name="session_name_not_empty"),
        CheckConstraint("length(trim(session_type)) > 0", name="session_type_not_empty"),
        CheckConstraint("end_time > start_time", name="valid_time_window"),
        CheckConstraint("reporting_time IS NULL OR reporting_time <= start_time", name="valid_reporting_time"),
        Index("ix_examination_sessions_exam_date_active", "examination_id", "exam_date", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    examination_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examinations.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    exam_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    session_name: Mapped[str] = mapped_column(String(100), nullable=False)
    session_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    reporting_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="scheduled", server_default="scheduled", index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    examination = relationship("Examination", back_populates="sessions", lazy="raise")
    subject_mappings = relationship("ExaminationSubject", back_populates="session", lazy="raise")
