"""Examination Eligibility Excel import batch and row-level audit ORM models."""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

JSONDictType = JSON().with_variant(JSONB(), "postgresql")
JSONListType = JSON().with_variant(JSONB(), "postgresql")


class ExaminationImport(Base, TimestampMixin):
    """Represents a guided Excel eligibility import batch for an examination subject/session."""

    __tablename__ = "examination_imports"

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

    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    selected_worksheet: Mapped[str | None] = mapped_column(String(255), nullable=True)
    column_mapping: Mapped[dict[str, Any] | None] = mapped_column(JSONDictType, nullable=True)
    import_policy: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="uploaded", server_default="uploaded", index=True, nullable=False)

    total_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    invalid_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    existing_student_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    unknown_usn_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    duplicate_usn_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    duplicate_eligibility_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    branch_mismatch_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    subject_mismatch_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)

    inserted_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    updated_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    skipped_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    failed_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    warning_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)

    summary_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSONDictType, nullable=True)
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    examination = relationship("Examination", lazy="joined")
    subject = relationship("Subject", lazy="joined")
    session = relationship("ExaminationSession", lazy="joined")
    rows = relationship(
        "ExaminationImportRow",
        back_populates="examination_import",
        cascade="all, delete-orphan",
        order_by="ExaminationImportRow.row_number",
        lazy="raise",
    )


class ExaminationImportRow(Base, TimestampMixin):
    """Represents a single parsed worksheet row within an ExaminationImport batch."""

    __tablename__ = "examination_import_rows"
    __table_args__ = (
        Index("ix_examination_import_rows_import_status", "import_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    import_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examination_imports.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONDictType, nullable=False)
    normalized_data: Mapped[dict[str, Any] | None] = mapped_column(JSONDictType, nullable=True)
    normalized_usn: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    student_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("students.id", ondelete="SET NULL"),
        nullable=True,
    )
    eligibility_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("student_eligibilities.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    action_taken: Mapped[str | None] = mapped_column(String(32), nullable=True)
    validation_errors: Mapped[list[str]] = mapped_column(JSONListType, default=list, nullable=False)
    warnings: Mapped[list[str]] = mapped_column(JSONListType, default=list, nullable=False)

    examination_import = relationship("ExaminationImport", back_populates="rows", lazy="raise")
