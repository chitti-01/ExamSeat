"""Repository for PostgreSQL health and connectivity verification."""

import time

from sqlalchemy import text
from sqlalchemy.orm import Session


class HealthRepository:
    """Executes lightweight diagnostic queries against PostgreSQL."""

    def check_connectivity(self, session: Session) -> tuple[float, str | None]:
        """Verify database query execution and return (latency_ms, server_version)."""
        start = time.perf_counter()
        session.execute(text("SELECT 1")).scalar_one()
        version_result = session.execute(text("SHOW server_version")).scalar_one_or_none()
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return latency_ms, str(version_result) if version_result is not None else None
