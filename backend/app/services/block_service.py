"""Business service for university Block / Building management."""

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ResourceNotFoundError
from app.models.block import Block
from app.repositories.block_repository import BlockRepository
from app.schemas.block import (
    BlockCreate,
    BlockDeleteResponse,
    BlockResponse,
    BlockStatsResponse,
    BlockUpdate,
)
from app.schemas.common import PaginatedResponse


class BlockService:
    """Handles Block validation, duplicate code protection, and safe deletion."""

    def __init__(self, repository: BlockRepository | None = None) -> None:
        self._repository = repository or BlockRepository()

    def _to_response(self, block: Block, room_count: int, active_room_count: int) -> BlockResponse:
        return BlockResponse(
            id=block.id,
            code=block.code,
            name=block.name,
            description=block.description,
            location=block.location,
            is_active=block.is_active,
            room_count=room_count,
            active_room_count=active_room_count,
            created_at=block.created_at,
            updated_at=block.updated_at,
        )

    def list_blocks(
        self,
        session: Session,
        *,
        search: str | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "code",
        sort_order: str = "asc",
    ) -> PaginatedResponse[BlockResponse]:
        rows, total = self._repository.list_blocks(
            session,
            search=search,
            is_active=is_active,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        items = [
            self._to_response(block, room_count, active_room_count)
            for block, room_count, active_room_count in rows
        ]
        return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)

    def get_stats(self, session: Session) -> BlockStatsResponse:
        return BlockStatsResponse(**self._repository.get_stats(session))

    def get_block(self, session: Session, block_id: uuid.UUID) -> BlockResponse:
        block = self._repository.get_by_id(session, block_id)
        if block is None:
            raise ResourceNotFoundError(
                f"Block '{block_id}' was not found.",
                details={"block_id": str(block_id)},
            )
        room_count, active_room_count = self._repository.get_room_counts(session, block_id)
        return self._to_response(block, room_count, active_room_count)

    def create_block(self, session: Session, payload: BlockCreate) -> BlockResponse:
        existing = self._repository.get_by_code(session, payload.code)
        if existing is not None:
            raise ConflictError(
                f"Block with code '{payload.code}' already exists.",
                details={"code": payload.code},
            )

        block = Block(
            code=payload.code,
            name=payload.name,
            description=payload.description,
            location=payload.location,
            is_active=payload.is_active,
        )
        try:
            created = self._repository.create(session, block)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(
                f"Block with code '{payload.code}' already exists.",
                details={"code": payload.code},
            ) from exc

        return self._to_response(created, 0, 0)

    def update_block(self, session: Session, block_id: uuid.UUID, payload: BlockUpdate) -> BlockResponse:
        block = self._repository.get_by_id(session, block_id)
        if block is None:
            raise ResourceNotFoundError(
                f"Block '{block_id}' was not found.",
                details={"block_id": str(block_id)},
            )

        if payload.code is not None and payload.code != block.code:
            duplicate = self._repository.get_by_code(session, payload.code)
            if duplicate is not None and duplicate.id != block_id:
                raise ConflictError(
                    f"Block with code '{payload.code}' already exists.",
                    details={"code": payload.code},
                )
            block.code = payload.code

        for field in ("name", "description", "location", "is_active"):
            if field in payload.model_fields_set:
                setattr(block, field, getattr(payload, field))

        try:
            updated = self._repository.update(session, block)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Block update violates unique code constraint.") from exc

        room_count, active_room_count = self._repository.get_room_counts(session, block_id)
        return self._to_response(updated, room_count, active_room_count)

    def delete_block(self, session: Session, block_id: uuid.UUID) -> BlockDeleteResponse:
        block = self._repository.get_by_id(session, block_id)
        if block is None:
            raise ResourceNotFoundError(
                f"Block '{block_id}' was not found.",
                details={"block_id": str(block_id)},
            )

        room_count, _ = self._repository.get_room_counts(session, block_id)
        if room_count > 0:
            raise ConflictError(
                f"Cannot delete block '{block.code}' because {room_count} room(s) are associated with it. "
                "Deactivate the block or reassign/remove its rooms first.",
                details={"block_id": str(block_id), "room_count": room_count},
            )

        code = block.code
        try:
            self._repository.delete(session, block)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(
                f"Cannot delete block '{code}' due to existing room references.",
                details={"block_id": str(block_id)},
            ) from exc

        return BlockDeleteResponse(
            deleted_block_id=block_id,
            code=code,
            message=f"Block '{code}' deleted.",
        )
