"""Pytest fixtures for ExamSeat backend unit and integration tests."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.core.security import create_access_token, hash_password
from app.main import create_app
import app.models  # noqa: F401
from app.models.user import User


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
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
        import_temp_dir=str(tmp_path / "imports"),
        import_max_file_size_mb=5,
        auth_secret_key="test_secret_key_for_examseat_unit_suite_0123456789",
        reports_storage_dir=str(tmp_path / "reports"),
    )


@pytest.fixture
def client(test_settings: Settings) -> Generator[TestClient, None, None]:
    """Return a FastAPI TestClient configured with isolated test settings."""
    app = create_app(custom_settings=test_settings)
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def db_engine() -> Generator[Engine, None, None]:
    """Create an isolated in-memory SQLite engine with foreign keys enabled."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_conn: object, _record: object) -> None:
        cursor = dbapi_conn.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def db_session(db_engine: Engine) -> Generator[Session, None, None]:
    """Yield a clean SQLAlchemy Session per test."""
    factory = sessionmaker(bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def anon_api_client(test_settings: Settings, db_engine: Engine) -> Generator[TestClient, None, None]:
    """Unauthenticated FastAPI TestClient wired to an isolated test database session."""
    factory = sessionmaker(bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    app = create_app(custom_settings=test_settings)

    def _override_get_db() -> Generator[Session, None, None]:
        session = factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def api_client(test_settings: Settings, db_engine: Engine) -> Generator[TestClient, None, None]:
    """Authenticated SUPER_ADMIN FastAPI TestClient wired to an isolated test database session."""
    factory = sessionmaker(bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with factory() as seed_session:
        admin = User(
            username="test_super_admin",
            email="superadmin@examseat.test",
            full_name="Test Super Admin",
            password_hash=hash_password("AdminPass123"),
            role="SUPER_ADMIN",
            is_active=True,
            token_version=1,
            assigned_room_ids=[],
        )
        seed_session.add(admin)
        seed_session.commit()
        token, _ = create_access_token(
            user_id=admin.id,
            username=admin.username,
            role=admin.role,
            token_version=admin.token_version,
            settings=test_settings,
        )

    app = create_app(custom_settings=test_settings)

    def _override_get_db() -> Generator[Session, None, None]:
        session = factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    with TestClient(
        app,
        headers={"Authorization": f"Bearer {token}"},
        raise_server_exceptions=False,
    ) as test_client:
        yield test_client
