"""Application and database health check service."""

from datetime import datetime, timezone
import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.health_repository import HealthRepository
from app.schemas.health import AppHealthResponse, DatabaseHealthResponse

logger = logging.getLogger("examseat.health")


class HealthService:
    """Provides application readiness and PostgreSQL connectivity checks."""

    def __init__(self, repository: HealthRepository | None = None) -> None:
        self._repository = repository or HealthRepository()

    def get_app_health(self, settings: Settings, api_version: str | None = None) -> AppHealthResponse:
        """Build application liveness/readiness metadata payload."""
        return AppHealthResponse(
            status="ok",
            service=settings.app_name,
            version=settings.app_version,
            environment=settings.app_env,
            api_version=api_version,
            timestamp=datetime.now(timezone.utc),
        )

    def check_database_health(
        self,
        session: Session | None,
        configuration_error: str | None = None,
    ) -> tuple[int, DatabaseHealthResponse]:
        """Run a database health check and return (http_status_code, payload)."""
        now = datetime.now(timezone.utc)
        if configuration_error or session is None:
            return (
                503,
                DatabaseHealthResponse(
                    status="unhealthy",
                    database="disconnected",
                    detail=configuration_error or "Database session could not be established.",
                    timestamp=now,
                ),
            )

        try:
            latency_ms, server_version = self._repository.check_connectivity(session)
            return (
                200,
                DatabaseHealthResponse(
                    status="ok",
                    database="connected",
                    latency_ms=latency_ms,
                    server_version=server_version,
                    detail="PostgreSQL connection verified.",
                    timestamp=now,
                ),
            )
        except SQLAlchemyError as exc:
            logger.warning("PostgreSQL health check failed", extra={"error": str(exc)})
            return (
                503,
                DatabaseHealthResponse(
                    status="unhealthy",
                    database="disconnected",
                    detail="Database connectivity check failed.",
                    timestamp=now,
                ),
            )
