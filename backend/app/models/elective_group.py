"""Elective Group ORM model supporting multi-branch elective cohorts."""

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class ElectiveGroup(Base, TimestampMixin):
    """Represents a configurable elective group spanning one or more branches."""

    __tablename__ = "elective_groups"
    __table_args__ = (
        UniqueConstraint("examination_id", "group_code", name="uq_elective_groups_exam_code"),
        CheckConstraint("length(trim(group_code)) > 0", name="group_code_not_empty"),
        CheckConstraint("length(trim(group_name)) > 0", name="group_name_not_empty"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    examination_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examinations.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    examination_subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("examination_subjects.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    group_code: Mapped[str] = mapped_column(String(64), nullable=False)
    group_name: Mapped[str] = mapped_column(String(200), nullable=False)
    grouping_policy: Mapped[str] = mapped_column(
        String(32),
        default="same_room_preferred",
        server_default="same_room_preferred",
        nullable=False,
    )
    overflow_policy: Mapped[str] = mapped_column(
        String(32),
        default="report_conflict",
        server_default="report_conflict",
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True, nullable=False)

    examination = relationship("Examination", back_populates="elective_groups", lazy="raise")
    examination_subject = relationship("ExaminationSubject", back_populates="elective_groups", lazy="joined")
