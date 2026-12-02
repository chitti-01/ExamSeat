"""Pydantic schemas for the aggregated operational Dashboard Summary API."""

from datetime import date, datetime, time
from typing import Literal
import uuid

from pydantic import BaseModel

from app.schemas.auth import SystemAuditLogResponse


class DashboardCounts(BaseModel):
    total_students: int
    active_students: int
    total_branches: int
    active_branches: int
    total_blocks: int
    active_blocks: int
    total_rooms: int
    active_rooms: int
    total_active_seats: int
    total_examinations: int
    upcoming_examinations: int
    active_sessions: int
    eligible_students: int
    allocated_students: int
    unallocated_students: int
    allocation_completion_pct: float
    pending_approvals: int
    open_conflicts: int
    generated_reports: int


class UpcomingSessionItem(BaseModel):
    session_id: uuid.UUID
    examination_id: uuid.UUID
    examination_code: str
    examination_name: str
    exam_date: date
    session_name: str
    session_type: str
    start_time: time
    end_time: time
    mapped_subjects_count: int
    eligible_students_count: int
    latest_allocation_status: str | None = None
    is_provisional: bool = False


class RoomUtilizationItem(BaseModel):
    room_id: uuid.UUID
    block_code: str
    room_number: str
    room_name: str | None = None
    active_capacity: int
    occupied_seats: int
    utilization_pct: float


class SubjectDistributionItem(BaseModel):
    subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    category: str
    eligible_count: int
    allocated_count: int


class RecentImportItem(BaseModel):
    id: uuid.UUID
    import_kind: Literal["student", "eligibility"]
    filename: str
    status: str
    total_rows: int
    inserted_count: int
    failed_count: int
    created_at: datetime


class ConflictHighlightItem(BaseModel):
    conflict_id: uuid.UUID
    allocation_id: uuid.UUID
    allocation_name: str
    conflict_code: str
    severity: str
    rule_id: str | None = None
    message: str
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    counts: DashboardCounts
    upcoming_sessions: list[UpcomingSessionItem]
    room_utilization: list[RoomUtilizationItem]
    subject_distribution: list[SubjectDistributionItem]
    allocation_status_breakdown: dict[str, int]
    recent_imports: list[RecentImportItem]
    recent_audit_logs: list[SystemAuditLogResponse]
    open_conflict_highlights: list[ConflictHighlightItem]
