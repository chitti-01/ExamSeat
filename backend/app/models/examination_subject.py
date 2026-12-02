"""Examination-to-Subject and Session mapping ORM model."""

import uuid

from sqlalchemy import Boolean, ForeignKey, Index, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class ExaminationSubject(Base, TimestampMixin):
    """Maps a reusable Subject onto an Examination and ExaminationSession."""

    __tablename__ = "examination_subjects"
    __table_args__ = (
        UniqueConstraint("examination_id", "subject_id", name="uq_exam_subjects_exam_subject"),
        Index("ix_exam_subjects_exam_session_active", "examination_id", "session_id", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examination_sessions.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    question_paper_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    subject_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)

    examination = relationship("Examination", back_populates="subject_mappings", lazy="raise")
    subject = relationship("Subject", back_populates="examination_mappings", lazy="joined")
    session = relationship("ExaminationSession", back_populates="subject_mappings", lazy="joined")
    elective_groups = relationship("ElectiveGroup", back_populates="examination_subject", lazy="raise")
