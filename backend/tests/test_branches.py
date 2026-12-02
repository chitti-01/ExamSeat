"""Tests for configurable Branch master endpoints."""

from fastapi.testclient import TestClient


def test_branch_crud_and_duplicate_prevention(api_client: TestClient) -> None:
    create_resp = api_client.post(
        "/api/v1/branches",
        json={
            "code": "208",
            "name": "Computer Science and Engineering",
            "display_name": "CSE",
            "is_active": True,
        },
    )
    assert create_resp.status_code == 201
    branch = create_resp.json()
    assert branch["code"] == "208"
    assert branch["display_name"] == "CSE"

    dup_resp = api_client.post(
        "/api/v1/branches",
        json={
            "code": " 208 ",
            "name": "Duplicate Branch",
            "display_name": "DUP",
            "is_active": True,
        },
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["error"]["code"] == "CONFLICT"

    list_resp = api_client.get("/api/v1/branches")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    update_resp = api_client.put(
        f"/api/v1/branches/{branch['id']}",
        json={"display_name": "CSE (Core)", "is_active": False},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["display_name"] == "CSE (Core)"
    assert update_resp.json()["is_active"] is False
