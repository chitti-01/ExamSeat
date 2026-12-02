"""Examination Room, Layout, and Capacity REST endpoints under /api/v1/rooms."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_method_roles
from app.models.user import User
from app.services.audit_service import record_system_audit
from app.schemas.common import PaginatedResponse
from app.schemas.room import (
    BenchCreateInput,
    BenchMutationResponse,
    RoomCapacityResponse,
    RoomCreate,
    RoomLayoutResponse,
    RoomLayoutUpdateRequest,
    RoomResponse,
    RoomStatsResponse,
    RoomUpdate,
)
from app.services.room_service import RoomService

router = APIRouter(
    prefix="/rooms",
    tags=["Rooms"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_room_service() -> RoomService:
    """Dependency returning RoomService."""
    return RoomService()


@router.get("", response_model=PaginatedResponse[RoomResponse], summary="List rooms with search, block/floor filters, and capacity")
def list_rooms(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
    search: str | None = Query(default=None, description="Search by room number, room name, or notes."),
    block_id: uuid.UUID | None = Query(default=None, description="Filter by block UUID."),
    block_code: str | None = Query(default=None, description="Filter by block code."),
    floor_number: int | None = Query(default=None, ge=-5, le=100, description="Filter by floor number."),
    room_type: str | None = Query(default=None, description="Filter by room type."),
    is_active: bool | None = Query(default=None, description="Filter by active status."),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    sort_by: str = Query(default="room_number", pattern="^(room_number|room_name|floor_number|room_type|created_at|updated_at)$"),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
) -> PaginatedResponse[RoomResponse]:
    return service.list_rooms(
        session,
        search=search,
        block_id=block_id,
        block_code=block_code,
        floor_number=floor_number,
        room_type=room_type,
        is_active=is_active,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/stats", response_model=RoomStatsResponse, summary="Get room and calculated capacity statistics")
def get_room_stats(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
) -> RoomStatsResponse:
    return service.get_stats(session)


@router.post("", response_model=RoomResponse, status_code=status.HTTP_201_CREATED, summary="Create an examination room")
def create_room(
    payload: RoomCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
) -> RoomResponse:
    return service.create_room(session, payload)


@router.get("/{room_id}", response_model=RoomResponse, summary="Get room details and calculated capacity")
def get_room(
    room_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
) -> RoomResponse:
    return service.get_room(session, room_id)


@router.put("/{room_id}", response_model=RoomResponse, summary="Update room metadata or active status")
def update_room(
    room_id: uuid.UUID,
    payload: RoomUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
    actor: Annotated[User, Depends(get_current_user)],
) -> RoomResponse:
    res = service.update_room(session, room_id, payload)
    record_system_audit(
        session,
        actor=actor,
        action="ROOM_UPDATED",
        entity_type="room",
        entity_id=str(room_id),
        new_value={"room_number": res.room_number, "is_active": res.is_active},
    )
    session.commit()
    return res


@router.delete("/{room_id}", response_model=RoomResponse, summary="Safely deactivate a room")
def deactivate_room(
    room_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
    actor: Annotated[User, Depends(get_current_user)],
) -> RoomResponse:
    res = service.deactivate_room(session, room_id)
    record_system_audit(
        session,
        actor=actor,
        action="ROOM_DEACTIVATED",
        entity_type="room",
        entity_id=str(room_id),
        new_value={"is_active": res.is_active},
    )
    session.commit()
    return res


@router.get("/{room_id}/layout", response_model=RoomLayoutResponse, summary="Retrieve physical bench and seat layout for a room")
def get_room_layout(
    room_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
) -> RoomLayoutResponse:
    return service.get_room_layout(session, room_id)


@router.put("/{room_id}/layout", response_model=RoomLayoutResponse, summary="Save physical bench and seat layout for a room")
def update_room_layout(
    room_id: uuid.UUID,
    payload: RoomLayoutUpdateRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
    actor: Annotated[User, Depends(get_current_user)],
) -> RoomLayoutResponse:
    res = service.update_room_layout(session, room_id, payload)
    record_system_audit(
        session,
        actor=actor,
        action="ROOM_LAYOUT_UPDATED",
        entity_type="room",
        entity_id=str(room_id),
        new_value={"bench_count": len(res.benches), "capacity": res.capacity.calculated_capacity},
    )
    session.commit()
    return res


@router.get("/{room_id}/capacity", response_model=RoomCapacityResponse, summary="Get backend-calculated capacity breakdown for a room")
def get_room_capacity(
    room_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
) -> RoomCapacityResponse:
    return service.get_room_capacity(session, room_id)


@router.post(
    "/{room_id}/benches",
    response_model=BenchMutationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add an individual bench to a room",
)
def add_bench_to_room(
    room_id: uuid.UUID,
    payload: BenchCreateInput,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[RoomService, Depends(get_room_service)],
) -> BenchMutationResponse:
    return service.add_bench_to_room(session, room_id, payload)
