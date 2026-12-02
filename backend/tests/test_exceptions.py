"""Tests for centralized exception handling and CORS configuration."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import BadRequestError
from app.main import create_app


def test_unknown_route_returns_structured_404(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "HTTP_404"
    assert data["error"]["request_id"]


def test_custom_app_exception_returns_structured_envelope(test_settings: Settings) -> None:
    app = create_app(custom_settings=test_settings)

    @app.get("/_test/bad-request")
    def raise_bad_request() -> None:
        raise BadRequestError("Invalid bench configuration.", details={"field": "benches"})

    with TestClient(app, raise_server_exceptions=False) as test_client:
        response = test_client.get("/_test/bad-request", headers={"X-Request-ID": "req-123"})

    assert response.status_code == 400
    assert response.headers["X-Request-ID"] == "req-123"
    data = response.json()
    assert data["error"]["code"] == "BAD_REQUEST"
    assert data["error"]["message"] == "Invalid bench configuration."
    assert data["error"]["details"] == {"field": "benches"}
    assert data["error"]["request_id"] == "req-123"


def test_unhandled_exception_returns_safe_500(test_settings: Settings) -> None:
    app = create_app(custom_settings=test_settings)

    @app.get("/_test/crash")
    def raise_runtime_error() -> None:
        raise RuntimeError("sensitive internal detail")

    with TestClient(app, raise_server_exceptions=False) as test_client:
        response = test_client.get("/_test/crash")

    assert response.status_code == 500
    data = response.json()
    assert data["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "sensitive internal detail" not in response.text


def test_cors_headers_applied_for_allowed_origin(client: TestClient) -> None:
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
