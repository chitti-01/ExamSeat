"""University Block / Building REST endpoints under /api/v1/blocks."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_method_roles
from app.schemas.block import (
    BlockCreate,
    BlockDeleteResponse,
    BlockResponse,
    BlockStatsResponse,
    BlockUpdate,
)
from app.schemas.common import PaginatedResponse
from app.services.block_service import BlockService

router = APIRouter(
    prefix="/blocks",
    tags=["Blocks"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_block_service() -> BlockService:
    """Dependency returning BlockService."""
    return BlockService()


@router.get("", response_model=PaginatedResponse[BlockResponse], summary="List blocks with search, filters, and room counts")
def list_blocks(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BlockService, Depends(get_block_service)],
    search: str | None = Query(default=None, description="Search by block code, name, or location."),
    is_active: bool | None = Query(default=None, description="Filter by active status."),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    sort_by: str = Query(default="code", pattern="^(code|name|location|room_count|created_at)$"),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
) -> PaginatedResponse[BlockResponse]:
    return service.list_blocks(
        session,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/stats", response_model=BlockStatsResponse, summary="Get block summary statistics")
def get_block_stats(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BlockService, Depends(get_block_service)],
) -> BlockStatsResponse:
    return service.get_stats(session)


@router.post("", response_model=BlockResponse, status_code=status.HTTP_201_CREATED, summary="Create a block")
def create_block(
    payload: BlockCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BlockService, Depends(get_block_service)],
) -> BlockResponse:
    return service.create_block(session, payload)


@router.get("/{block_id}", response_model=BlockResponse, summary="Get block details")
def get_block(
    block_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BlockService, Depends(get_block_service)],
) -> BlockResponse:
    return service.get_block(session, block_id)


@router.put("/{block_id}", response_model=BlockResponse, summary="Update a block")
def update_block(
    block_id: uuid.UUID,
    payload: BlockUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BlockService, Depends(get_block_service)],
) -> BlockResponse:
    return service.update_block(session, block_id, payload)


@router.delete("/{block_id}", response_model=BlockDeleteResponse, summary="Safely delete a block with zero associated rooms")
def delete_block(
    block_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BlockService, Depends(get_block_service)],
) -> BlockDeleteResponse:
    return service.delete_block(session, block_id)
