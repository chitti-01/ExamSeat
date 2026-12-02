"""Health check endpoints for API v1."""

from collections.abc import Generator
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_session_factory
from app.core.exceptions import ConfigurationError
from app.schemas.health import AppHealthResponse, DatabaseHealthResponse
from app.services.health_service import HealthService

router = APIRouter(prefix="/health", tags=["Health"])


def get_health_service() -> HealthService:
    """Dependency returning the HealthService instance."""
    return HealthService()


def get_optional_db(
    settings: Annotated[Settings, Depends(get_settings)],
) -> Generator[tuple[Session | None, str | None], None, None]:
    """Yield a database session when configured, or return configuration error details."""
    if not settings.resolved_database_url:
        yield (
            None,
            "Database connection is not configured. Set DATABASE_URL or POSTGRES_* environment variables.",
        )
        return

    try:
        session = get_session_factory()()
    except ConfigurationError as exc:
        yield None, exc.message
        return

    try:
        yield session, None
    finally:
        session.close()


@router.get(
    "",
    response_model=AppHealthResponse,
    summary="API v1 health check",
)
def read_v1_health(
    settings: Annotated[Settings, Depends(get_settings)],
    health_service: Annotated[HealthService, Depends(get_health_service)],
) -> AppHealthResponse:
    """Return service status for API v1."""
    return health_service.get_app_health(settings=settings, api_version="v1")


@router.get(
    "/database",
    response_model=DatabaseHealthResponse,
    responses={503: {"model": DatabaseHealthResponse}},
    summary="PostgreSQL connectivity health check",
)
def read_database_health(
    response: Response,
    db_state: Annotated[tuple[Session | None, str | None], Depends(get_optional_db)],
    health_service: Annotated[HealthService, Depends(get_health_service)],
) -> DatabaseHealthResponse:
    """Verify PostgreSQL connectivity and return HTTP 200 or 503."""
    session, config_error = db_state
    status_code, payload = health_service.check_database_health(
        session=session,
        configuration_error=config_error,
    )
    response.status_code = status_code
    return payload
