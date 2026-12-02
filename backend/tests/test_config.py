"""Tests for environment configuration resolution and Phase 1 dependency availability."""

import importlib

from app.core.config import Settings


def test_resolved_database_url_normalizes_postgresql_scheme() -> None:
    settings = Settings(_env_file=None, database_url="postgresql://user:pass@localhost:5432/examseat")
    assert settings.resolved_database_url == "postgresql+psycopg://user:pass@localhost:5432/examseat"


def test_resolved_database_url_builds_from_postgres_parts() -> None:
    settings = Settings(
        _env_file=None,
        database_url=None,
        postgres_host="db.local",
        postgres_port=5433,
        postgres_db="examseat_dev",
        postgres_user="dev_user",
        postgres_password="dev_password",
    )
    assert (
        settings.resolved_database_url
        == "postgresql+psycopg://dev_user:dev_password@db.local:5433/examseat_dev"
    )


def test_resolved_database_url_returns_none_without_env_credentials() -> None:
    settings = Settings(
        _env_file=None,
        database_url=None,
        postgres_host=None,
        postgres_db=None,
        postgres_user=None,
        postgres_password=None,
    )
    assert settings.resolved_database_url is None


def test_phase_1_required_libraries_importable() -> None:
    for module_name in ("fastapi", "sqlalchemy", "pydantic", "alembic", "pandas", "openpyxl", "reportlab"):
        assert importlib.import_module(module_name) is not None
