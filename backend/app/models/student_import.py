"""Student Excel import batch and row-level audit ORM models."""

from datetime import datetime
import uuid
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

JSONDictType = JSON().with_variant(JSONB(), "postgresql")
JSONListType = JSON().with_variant(JSONB(), "postgresql")


class StudentImport(Base, TimestampMixin):
    """Represents a guided student Excel import session from upload through commit."""

    __tablename__ = "student_imports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    existing_rows: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)

    inserted_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    updated_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    skipped_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    failed_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    warning_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)

    summary_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSONDictType, nullable=True)
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    rows = relationship(
        "StudentImportRow",
        back_populates="student_import",
        cascade="all, delete-orphan",
        order_by="StudentImportRow.row_number",
        lazy="raise",
    )


class StudentImportRow(Base, TimestampMixin):
    """Represents a single parsed worksheet row within a StudentImport batch."""

    __tablename__ = "student_import_rows"
    __table_args__ = (
        Index("ix_student_import_rows_import_status", "import_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    import_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("student_imports.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONDictType, nullable=False)
    normalized_data: Mapped[dict[str, Any] | None] = mapped_column(JSONDictType, nullable=True)
    normalized_usn: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    action_taken: Mapped[str | None] = mapped_column(String(32), nullable=True)
    validation_errors: Mapped[list[str]] = mapped_column(JSONListType, default=list, nullable=False)
    warnings: Mapped[list[str]] = mapped_column(JSONListType, default=list, nullable=False)
    student_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("students.id", ondelete="SET NULL"),
        nullable=True,
    )

    student_import = relationship("StudentImport", back_populates="rows", lazy="raise")
