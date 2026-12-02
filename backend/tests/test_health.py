"""Tests for root and v1 application and database health endpoints."""

from collections.abc import Generator
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api.v1.endpoints.health import get_health_service, get_optional_db
from app.core.config import Settings
from app.main import create_app
from app.repositories.health_repository import HealthRepository
from app.services.health_service import HealthService


def test_root_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "ExamSeat API Test"
    assert data["version"] == "0.1.0"
    assert data["environment"] == "test"
    assert data["api_version"] is None
    assert "timestamp" in data


def test_v1_health_returns_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["api_version"] == "v1"


def test_database_health_returns_503_when_unconfigured(client: TestClient) -> None:
    response = client.get("/api/v1/health/database")
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "unhealthy"
    assert data["database"] == "disconnected"
    assert data["detail"] is not None


def test_database_health_returns_200_when_connected(test_settings: Settings) -> None:
    app = create_app(custom_settings=test_settings)
    mock_session = MagicMock(spec=Session)
    mock_repo = MagicMock(spec=HealthRepository)
    mock_repo.check_connectivity.return_value = (1.42, "16.6")

    def override_db() -> Generator[tuple[Session | None, str | None], None, None]:
        yield mock_session, None

    app.dependency_overrides[get_optional_db] = override_db
    app.dependency_overrides[get_health_service] = lambda: HealthService(repository=mock_repo)

    with TestClient(app) as test_client:
        response = test_client.get("/api/v1/health/database")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert data["latency_ms"] == 1.42
    assert data["server_version"] == "16.6"


def test_database_health_returns_503_on_sqlalchemy_error(test_settings: Settings) -> None:
    app = create_app(custom_settings=test_settings)
    mock_session = MagicMock(spec=Session)
    mock_repo = MagicMock(spec=HealthRepository)
    mock_repo.check_connectivity.side_effect = OperationalError("SELECT 1", {}, Exception("connection refused"))

    def override_db() -> Generator[tuple[Session | None, str | None], None, None]:
        yield mock_session, None

    app.dependency_overrides[get_optional_db] = override_db
    app.dependency_overrides[get_health_service] = lambda: HealthService(repository=mock_repo)

    with TestClient(app) as test_client:
        response = test_client.get("/api/v1/health/database")

    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "unhealthy"
    assert data["database"] == "disconnected"
