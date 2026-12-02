"""FastAPI endpoints for Seating Allocations, Previews, Conflicts, Manual Adjustments, Audit Trail, and Policy Rules."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.allocation import (
    AllocationAuditLogResponse,
    AllocationCommitRequest,
    AllocationConflictResponse,
    AllocationCreateRequest,
    AllocationPolicyRuleResponse,
    AllocationPolicyRuleUpdate,
    AllocationPreviewRequest,
    AllocationPreviewResponse,
    AllocationReadinessRequest,
    AllocationReadinessResponse,
    AllocationRegenerateRequest,
    AllocationStatsResponse,
    AllocationStatus,
    AllocationStatusUpdateRequest,
    AllocationType,
    ConflictResolutionUpdateRequest,
    ManualAssignmentCreateRequest,
    ManualAssignmentMoveRequest,
    ManualAssignmentRemoveRequest,
    ManualAssignmentSwapRequest,
    RoomAllocationViewResponse,
    SeatingAllocationDetailResponse,
    SeatingAllocationSummaryResponse,
    UnallocatedStudentResponse,
)
from app.schemas.common import PaginatedResponse
from app.services.allocation.allocation_orchestrator import AllocationOrchestrator

policy_router = APIRouter(prefix="/allocation-policies", tags=["Allocation Policies"])
router = APIRouter(prefix="/allocations", tags=["Seating Allocations"])


def get_orchestrator() -> AllocationOrchestrator:
    return AllocationOrchestrator()


# ------------------------------------------------------------------ #
# Allocation Policy Rules (V-01..V-10 & Confirmed R-01..R-06)
# ------------------------------------------------------------------ #


@policy_router.get(
    "",
    response_model=list[AllocationPolicyRuleResponse],
    summary="List confirmed, configurable, and unresolved seating policies",
)
def list_allocation_policies(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> list[AllocationPolicyRuleResponse]:
    return service.list_policies(session)


@policy_router.patch(
    "/{rule_id}",
    response_model=AllocationPolicyRuleResponse,
    summary="Update provisional configured value for an allocation policy rule",
)
def update_allocation_policy(
    rule_id: str,
    payload: AllocationPolicyRuleUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> AllocationPolicyRuleResponse:
    return service.update_policy(session, rule_id, payload)


# ------------------------------------------------------------------ #
# Readiness, Statistics & Non-Persisting Preview
# ------------------------------------------------------------------ #


@router.get(
    "/stats",
    response_model=AllocationStatsResponse,
    summary="Get dashboard statistics for generated seating allocations",
)
def get_allocation_stats(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> AllocationStatsResponse:
    return service.get_stats(session)


@router.post(
    "/readiness",
    response_model=AllocationReadinessResponse,
    summary="Validate readiness before running allocation preview or commit",
)
def check_allocation_readiness(
    payload: AllocationReadinessRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> AllocationReadinessResponse:
    return service.check_readiness(session, payload)


@router.post(
    "/preview",
    response_model=AllocationPreviewResponse,
    summary="Generate deterministic allocation preview without persisting assignments",
)
def preview_allocation(
    payload: AllocationPreviewRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> AllocationPreviewResponse:
    return service.generate_preview(session, payload)


# ------------------------------------------------------------------ #
# Persisted Allocations CRUD, Versioning, Rooms, Conflicts & Audit
# ------------------------------------------------------------------ #


@router.post(
    "",
    response_model=SeatingAllocationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create and optionally commit a versioned seating allocation run",
)
def create_allocation(
    payload: AllocationCreateRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> SeatingAllocationDetailResponse:
    return service.create_allocation(session, payload)


@router.get(
    "",
    response_model=PaginatedResponse[SeatingAllocationSummaryResponse],
    summary="List seating allocation runs",
)
def list_allocations(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
    examination_id: uuid.UUID | None = Query(default=None),
    examination_session_id: uuid.UUID | None = Query(default=None),
    allocation_type: AllocationType | None = Query(default=None),
    status_filter: AllocationStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
) -> PaginatedResponse[SeatingAllocationSummaryResponse]:
    return service.list_allocations(
        session,
        examination_id=examination_id,
        examination_session_id=examination_session_id,
        allocation_type=allocation_type,
        status=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{allocation_id}",
    response_model=SeatingAllocationDetailResponse,
    summary="Retrieve full seating allocation run details",
)
def get_allocation(
    allocation_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> SeatingAllocationDetailResponse:
    return service.get_allocation(session, allocation_id)


@router.get(
    "/{allocation_id}/rooms",
    response_model=list[RoomAllocationViewResponse],
    summary="Retrieve room-wise bench and seat layout for a committed allocation",
)
def get_allocation_rooms(
    allocation_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
    include_empty_rooms: bool = Query(default=True),
) -> list[RoomAllocationViewResponse]:
    return service.get_allocation_rooms(
        session,
        allocation_id,
        include_empty_rooms=include_empty_rooms,
    )


@router.get(
    "/{allocation_id}/unallocated",
    response_model=list[UnallocatedStudentResponse],
    summary="List eligible session students not currently assigned a seat",
)
def get_unallocated_students(
    allocation_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> list[UnallocatedStudentResponse]:
    return service.get_unallocated_students(session, allocation_id)


@router.get(
    "/{allocation_id}/conflicts",
    response_model=list[AllocationConflictResponse],
    summary="List conflicts and unresolved rule advisories for an allocation",
)
def list_allocation_conflicts(
    allocation_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
    severity: str | None = Query(default=None),
    rule_id: str | None = Query(default=None),
    resolution_status: str | None = Query(default=None),
) -> list[AllocationConflictResponse]:
    return service.list_conflicts(
        session,
        allocation_id,
        severity=severity,
        rule_id=rule_id,
        resolution_status=resolution_status,
    )


@router.patch(
    "/{allocation_id}/conflicts/{conflict_id}",
    response_model=AllocationConflictResponse,
    summary="Update resolution status and notes for an allocation conflict",
)
def update_allocation_conflict(
    allocation_id: uuid.UUID,
    conflict_id: uuid.UUID,
    payload: ConflictResolutionUpdateRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> AllocationConflictResponse:
    return service.update_conflict(session, allocation_id, conflict_id, payload)


@router.post(
    "/{allocation_id}/commit",
    response_model=SeatingAllocationDetailResponse,
    summary="Commit a DRAFT allocation run into persisted assignments",
)
def commit_allocation(
    allocation_id: uuid.UUID,
    payload: AllocationCommitRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> SeatingAllocationDetailResponse:
    return service.commit_allocation(session, allocation_id, payload)


@router.patch(
    "/{allocation_id}/status",
    response_model=SeatingAllocationDetailResponse,
    summary="Update allocation workflow lifecycle status with audit trail",
)
def update_allocation_status(
    allocation_id: uuid.UUID,
    payload: AllocationStatusUpdateRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> SeatingAllocationDetailResponse:
    return service.update_status(session, allocation_id, payload)


@router.post(
    "/{allocation_id}/regenerate",
    response_model=SeatingAllocationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Regenerate a new superseding version preserving previous allocation history",
)
def regenerate_allocation(
    allocation_id: uuid.UUID,
    payload: AllocationRegenerateRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> SeatingAllocationDetailResponse:
    return service.regenerate_allocation(session, allocation_id, payload)


# ------------------------------------------------------------------ #
# Manual Seat Adjustments & Swap (Audited)
# ------------------------------------------------------------------ #


@router.post(
    "/{allocation_id}/assignments",
    response_model=SeatingAllocationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Manually assign an unallocated eligible student to an empty active seat",
)
def add_manual_assignment(
    allocation_id: uuid.UUID,
    payload: ManualAssignmentCreateRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> SeatingAllocationDetailResponse:
    return service.add_manual_assignment(session, allocation_id, payload)


@router.patch(
    "/{allocation_id}/assignments/{assignment_id}",
    response_model=SeatingAllocationDetailResponse,
    summary="Manually move a student assignment to another available active seat",
)
def move_assignment(
    allocation_id: uuid.UUID,
    assignment_id: uuid.UUID,
    payload: ManualAssignmentMoveRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> SeatingAllocationDetailResponse:
    return service.move_assignment(session, allocation_id, assignment_id, payload)


@router.delete(
    "/{allocation_id}/assignments/{assignment_id}",
    response_model=SeatingAllocationDetailResponse,
    summary="Manually remove an assignment with mandatory audit reason",
)
def remove_assignment(
    allocation_id: uuid.UUID,
    assignment_id: uuid.UUID,
    payload: ManualAssignmentRemoveRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> SeatingAllocationDetailResponse:
    return service.remove_assignment(session, allocation_id, assignment_id, payload)


@router.post(
    "/{allocation_id}/swap",
    response_model=SeatingAllocationDetailResponse,
    summary="Atomically swap the physical seats of two assigned students",
)
def swap_assignments(
    allocation_id: uuid.UUID,
    payload: ManualAssignmentSwapRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> SeatingAllocationDetailResponse:
    return service.swap_assignments(session, allocation_id, payload)


@router.get(
    "/{allocation_id}/audit",
    response_model=list[AllocationAuditLogResponse],
    summary="Retrieve chronological audit trail for a seating allocation",
)
def list_allocation_audit_logs(
    allocation_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[AllocationOrchestrator, Depends(get_orchestrator)],
) -> list[AllocationAuditLogResponse]:
    return service.get_audit_logs(session, allocation_id)
