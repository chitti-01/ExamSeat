"""User Management (SUPER_ADMIN) and System Audit Log API endpoints."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.user import User
from app.schemas.auth import (
    SystemAuditLogResponse,
    UserCreateRequest,
    UserRole,
    UserStatusActionRequest,
    UserSummaryResponse,
    UserUpdateRequest,
)
from app.schemas.common import PaginatedResponse
from app.services.audit_service import list_system_audit_logs
from app.services.auth_service import AuthService

users_router = APIRouter(prefix="/users", tags=["User Management"])
audit_router = APIRouter(prefix="/audit-logs", tags=["System Audit Logs"])


def get_auth_service() -> AuthService:
    return AuthService()


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@users_router.get(
    "",
    response_model=list[UserSummaryResponse],
    summary="List system user accounts (SUPER_ADMIN / EXAM_CONTROLLER read)",
)
def list_users(
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[AuthService, Depends(get_auth_service)],
    _actor: Annotated[User, Depends(require_roles("SUPER_ADMIN", "EXAM_CONTROLLER"))],
    search: str | None = Query(default=None),
    role: UserRole | None = Query(default=None),
    is_active: bool | None = Query(default=None),
) -> list[UserSummaryResponse]:
    return service.list_users(db, search=search, role=role, is_active=is_active)


@users_router.post(
    "",
    response_model=UserSummaryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a role-scoped user account (SUPER_ADMIN only)",
)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[AuthService, Depends(get_auth_service)],
    actor: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
) -> UserSummaryResponse:
    return service.create_user(db, payload, actor=actor, ip_address=_client_ip(request))


@users_router.get(
    "/{user_id}",
    response_model=UserSummaryResponse,
    summary="Retrieve user account details (SUPER_ADMIN only)",
)
def get_user(
    user_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[AuthService, Depends(get_auth_service)],
    _actor: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
) -> UserSummaryResponse:
    return UserSummaryResponse.model_validate(service.get_user_or_404(db, user_id))


@users_router.patch(
    "/{user_id}",
    response_model=UserSummaryResponse,
    summary="Update user profile, role, room scope, or password (SUPER_ADMIN only)",
)
def update_user(
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[AuthService, Depends(get_auth_service)],
    actor: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
) -> UserSummaryResponse:
    return service.update_user(db, user_id, payload, actor=actor, ip_address=_client_ip(request))


@users_router.post(
    "/{user_id}/deactivate",
    response_model=UserSummaryResponse,
    summary="Deactivate a user account (SUPER_ADMIN only; protects last active SUPER_ADMIN)",
)
def deactivate_user(
    user_id: uuid.UUID,
    payload: UserStatusActionRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[AuthService, Depends(get_auth_service)],
    actor: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
) -> UserSummaryResponse:
    return service.set_user_active(
        db,
        user_id,
        is_active=False,
        actor=actor,
        reason=payload.reason,
        ip_address=_client_ip(request),
    )


@users_router.post(
    "/{user_id}/activate",
    response_model=UserSummaryResponse,
    summary="Re-activate a user account (SUPER_ADMIN only)",
)
def activate_user(
    user_id: uuid.UUID,
    payload: UserStatusActionRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[AuthService, Depends(get_auth_service)],
    actor: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
) -> UserSummaryResponse:
    return service.set_user_active(
        db,
        user_id,
        is_active=True,
        actor=actor,
        reason=payload.reason,
        ip_address=_client_ip(request),
    )


@audit_router.get(
    "",
    response_model=PaginatedResponse[SystemAuditLogResponse],
    summary="List paginated immutable System Audit Logs",
)
def list_audit_logs(
    db: Annotated[Session, Depends(get_db)],
    _actor: Annotated[User, Depends(require_roles("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"))],
    action: str | None = Query(default=None),
    entity_type: str | None = Query(default=None),
    actor_user_id: uuid.UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> PaginatedResponse[SystemAuditLogResponse]:
    items, total = list_system_audit_logs(
        db,
        action=action,
        entity_type=entity_type,
        actor_user_id=actor_user_id,
        page=page,
        page_size=page_size,
    )
    total_pages = max(1, (total + page_size - 1) // page_size)
    return PaginatedResponse[SystemAuditLogResponse](
        items=[SystemAuditLogResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
