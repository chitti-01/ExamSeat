"""Pytest fixtures for ExamSeat backend unit and integration tests."""

from collections.abc import Generator

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def test_settings() -> Settings:
    """Isolated test settings without external DB credentials."""
    return Settings(
        _env_file=None,
        app_name="ExamSeat API Test",
        app_version="0.1.0",
        app_env="test",
        debug=False,
        log_level="WARNING",
        cors_origins="http://localhost:5173",
        database_url=None,
        postgres_host=None,
        postgres_db=None,
        postgres_user=None,
        postgres_password=None,
    )


@pytest.fixture
def client(test_settings: Settings) -> Generator[TestClient, None, None]:
    """Return a FastAPI TestClient configured with isolated test settings."""
    app = create_app(custom_settings=test_settings)
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
