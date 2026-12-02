"""Seating Assignment ORM model linking students to physical seats."""

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class SeatingAssignment(Base, TimestampMixin):
    """Represents a single student assigned to one physical SeatPosition in an allocation."""

    __tablename__ = "seating_assignments"
    __table_args__ = (
        UniqueConstraint(
            "allocation_id",
            "seat_position_id",
            name="uq_seating_assignments_allocation_seat",
        ),
        UniqueConstraint(
            "allocation_id",
            "student_id",
            name="uq_seating_assignments_allocation_student",
        ),
        CheckConstraint("assignment_order >= 1", name="valid_assignment_order"),
        CheckConstraint(
            "assignment_status IN ('assigned', 'reassigned', 'swapped', 'reserved')",
            name="valid_assignment_status",
        ),
        Index("ix_seating_assignments_allocation_room", "allocation_id", "room_id"),
        Index("ix_seating_assignments_allocation_bench", "allocation_id", "bench_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    allocation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("seating_allocations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("students.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    examination_subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examination_subjects.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    elective_group_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("elective_groups.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    room_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("rooms.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    bench_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("benches.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    seat_position_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("seat_positions.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    assignment_order: Mapped[int] = mapped_column(Integer, nullable=False)
    assignment_status: Mapped[str] = mapped_column(
        String(32),
        default="assigned",
        server_default="assigned",
        nullable=False,
    )
    seat_role_hint: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_manual_override: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False,
    )
    override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    allocation = relationship("SeatingAllocation", back_populates="assignments", lazy="raise")
    student = relationship("Student", lazy="joined")
    examination_subject = relationship("ExaminationSubject", lazy="joined")
    elective_group = relationship("ElectiveGroup", lazy="joined")
    room = relationship("Room", lazy="joined")
    bench = relationship("Bench", lazy="joined")
    seat_position = relationship("SeatPosition", lazy="joined")
