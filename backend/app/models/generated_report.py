"""Generated Report history and artifact metadata ORM model."""

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class GeneratedReport(Base, TimestampMixin):
    """Stores metadata and storage location for official ReportLab PDF and OpenPyXL Excel exports."""

    __tablename__ = "generated_reports"
    __table_args__ = (
        CheckConstraint(
            "report_type IN ("
            "'room_seating_pdf', 'student_slips_pdf', 'invigilator_report_pdf', "
            "'master_report_pdf', 'unallocated_report_pdf', "
            "'master_workbook_xlsx', 'room_workbook_xlsx', 'student_report_xlsx', 'invigilator_workbook_xlsx'"
            ")",
            name="valid_report_type",
        ),
        CheckConstraint("file_format IN ('pdf', 'xlsx')", name="valid_file_format"),
        CheckConstraint("orientation IN ('portrait', 'landscape')", name="valid_orientation"),
        CheckConstraint("status IN ('pending', 'completed', 'failed')", name="valid_report_status"),
        CheckConstraint("file_size_bytes >= 0", name="non_negative_file_size"),
        CheckConstraint("row_count >= 0", name="non_negative_row_count"),
        Index("ix_generated_reports_alloc_created", "allocation_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    allocation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("seating_allocations.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    examination_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examinations.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    examination_session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examination_sessions.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    report_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    room_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("rooms.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    student_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("students.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    orientation: Mapped[str] = mapped_column(
        String(16),
        default="portrait",
        server_default="portrait",
        nullable=False,
    )
    is_provisional: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        index=True,
        nullable=False,
    )
    provisional_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    allocation_version: Mapped[int] = mapped_column(Integer, nullable=False)
    allocation_status: Mapped[str] = mapped_column(String(32), nullable=False)
    institution_name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        default="completed",
        server_default="completed",
        index=True,
        nullable=False,
    )
    generated_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    generated_by_username: Mapped[str] = mapped_column(String(120), nullable=False)

    allocation = relationship("SeatingAllocation", lazy="joined")
    examination = relationship("Examination", lazy="joined")
    session = relationship("ExaminationSession", lazy="joined")
