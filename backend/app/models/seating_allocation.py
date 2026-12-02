"""Seating Allocation run ORM model."""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

JSONDictType = JSON().with_variant(JSONB(), "postgresql")


class SeatingAllocation(Base, TimestampMixin):
    """Represents one versioned seating allocation run for an ExaminationSession."""

    __tablename__ = "seating_allocations"
    __table_args__ = (
        UniqueConstraint(
            "examination_session_id",
            "allocation_type",
            "version_number",
            name="uq_seating_allocations_session_type_version",
        ),
        CheckConstraint("length(trim(allocation_name)) > 0", name="allocation_name_not_empty"),
        CheckConstraint(
            "allocation_type IN ('regular', 'elective', 'combined')",
            name="valid_allocation_type",
        ),
        CheckConstraint("version_number >= 1", name="valid_version_number"),
        CheckConstraint(
            "status IN ('DRAFT', 'GENERATING', 'GENERATED', 'REVIEW_REQUIRED', 'APPROVED', 'PUBLISHED', 'ARCHIVED', 'FAILED')",
            name="valid_allocation_status",
        ),
        CheckConstraint("total_students >= 0", name="non_negative_total_students"),
        CheckConstraint("allocated_students >= 0", name="non_negative_allocated_students"),
        CheckConstraint("unallocated_students >= 0", name="non_negative_unallocated_students"),
        CheckConstraint("total_available_seats >= 0", name="non_negative_available_seats"),
        CheckConstraint("total_rooms_used >= 0", name="non_negative_rooms_used"),
        CheckConstraint("conflict_count >= 0", name="non_negative_conflict_count"),
        Index("ix_seating_allocations_session_status", "examination_session_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    examination_session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examination_sessions.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    allocation_name: Mapped[str] = mapped_column(String(200), nullable=False)
    allocation_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)
    supersedes_allocation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("seating_allocations.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default="DRAFT",
        server_default="DRAFT",
        index=True,
        nullable=False,
    )
    policy_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONDictType, nullable=False)
    provisional_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    total_students: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    allocated_students: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    unallocated_students: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    total_available_seats: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    total_rooms_used: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    conflict_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    is_provisional: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)
    created_by: Mapped[str] = mapped_column(String(120), default="administrator", server_default="administrator", nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    session = relationship("ExaminationSession", lazy="joined")
    supersedes_allocation = relationship(
        "SeatingAllocation",
        remote_side="SeatingAllocation.id",
        lazy="raise",
    )
    assignments = relationship(
        "SeatingAssignment",
        back_populates="allocation",
        cascade="all, delete-orphan",
        lazy="raise",
    )
    conflicts = relationship(
        "AllocationConflict",
        back_populates="allocation",
        cascade="all, delete-orphan",
        lazy="raise",
    )
    audit_logs = relationship(
        "AllocationAuditLog",
        back_populates="allocation",
        cascade="all, delete-orphan",
        lazy="raise",
    )
