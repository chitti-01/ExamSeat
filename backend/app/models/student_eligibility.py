"""Examination Student Eligibility ORM model."""

from datetime import datetime
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class StudentEligibility(Base, TimestampMixin):
    """Links a Student master record to an Examination, Subject, and Session."""

    __tablename__ = "student_eligibilities"
    __table_args__ = (
        UniqueConstraint("student_id", "examination_id", "subject_id", name="uq_eligibilities_student_exam_subject"),
        Index("ix_student_eligibilities_exam_subject_active", "examination_id", "subject_id", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("students.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    examination_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examinations.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("subjects.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    examination_subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examination_subjects.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examination_sessions.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    elective_group_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("elective_groups.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    eligibility_status: Mapped[str] = mapped_column(
        String(32),
        default="eligible",
        server_default="eligible",
        index=True,
        nullable=False,
    )
    validation_status: Mapped[str] = mapped_column(
        String(32),
        default="validated",
        server_default="validated",
        index=True,
        nullable=False,
    )
    import_source: Mapped[str] = mapped_column(
        String(32),
        default="manual",
        server_default="manual",
        nullable=False,
    )
    import_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examination_imports.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    student = relationship("Student", lazy="joined")
    examination = relationship("Examination", lazy="joined")
    subject = relationship("Subject", lazy="joined")
    session = relationship("ExaminationSession", lazy="joined")
    elective_group = relationship("ElectiveGroup", lazy="joined")
