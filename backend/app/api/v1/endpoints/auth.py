"""Authentication and Session Management API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.auth import (
    BootstrapAdminRequest,
    BootstrapStatusResponse,
    LoginRequest,
    TokenResponse,
    UserSummaryResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_auth_service() -> AuthService:
    return AuthService()


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get(
    "/bootstrap-status",
    response_model=BootstrapStatusResponse,
    summary="Check whether initial SUPER_ADMIN bootstrap is required",
)
def get_bootstrap_status(
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> BootstrapStatusResponse:
    return service.get_bootstrap_status(db)


@router.post(
    "/bootstrap",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Provision the initial SUPER_ADMIN account when no users exist",
)
def bootstrap_super_admin(
    payload: BootstrapAdminRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    return service.bootstrap_super_admin(db, payload, settings=settings, ip_address=_client_ip(request))


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user credentials and issue a signed Bearer JWT",
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    return service.authenticate(db, payload, settings=settings, ip_address=_client_ip(request))


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Revoke active JWT tokens for the authenticated user",
)
def logout(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> dict[str, str]:
    service.logout(db, current_user, ip_address=_client_ip(request))
    return {"detail": "Logged out successfully."}


@router.get(
    "/me",
    response_model=UserSummaryResponse,
    summary="Retrieve the currently authenticated user profile",
)
def read_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserSummaryResponse:
    return UserSummaryResponse.model_validate(current_user)
