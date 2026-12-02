"""Tests for Block / Building CRUD, duplicate protection, search, and safe deletion."""

from fastapi.testclient import TestClient


def test_block_crud_search_and_safe_deletion(api_client: TestClient) -> None:
    create_resp = api_client.post(
        "/api/v1/blocks",
        json={
            "code": " blk-a ",
            "name": "Academic Block A",
            "description": "Main engineering wing",
            "location": "North Campus",
            "is_active": True,
        },
    )
    assert create_resp.status_code == 201
    block = create_resp.json()
    assert block["code"] == "BLK-A"
    assert block["room_count"] == 0

    # Duplicate block code -> 409 Conflict
    dup_resp = api_client.post(
        "/api/v1/blocks",
        json={"code": "BLK-A", "name": "Another Block"},
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["error"]["code"] == "CONFLICT"

    # Search & Get
    search_resp = api_client.get("/api/v1/blocks", params={"search": "North Campus"})
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1

    get_resp = api_client.get(f"/api/v1/blocks/{block['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Academic Block A"

    # Add a room to block -> safe delete must be blocked with 409
    room_resp = api_client.post(
        "/api/v1/rooms",
        json={
            "block_id": block["id"],
            "room_number": "A-101",
            "floor_number": 1,
            "room_type": "classroom",
        },
    )
    assert room_resp.status_code == 201

    blocked_del = api_client.delete(f"/api/v1/blocks/{block['id']}")
    assert blocked_del.status_code == 409
    assert blocked_del.json()["error"]["code"] == "CONFLICT"

    # Edit / deactivate block
    upd_resp = api_client.put(
        f"/api/v1/blocks/{block['id']}",
        json={"name": "Academic Block A (Updated)", "is_active": False},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["is_active"] is False
    assert upd_resp.json()["room_count"] == 1

    # Empty block can be safely deleted
    empty_block = api_client.post(
        "/api/v1/blocks",
        json={"code": "BLK-EMPTY", "name": "Temporary Block"},
    ).json()
    ok_del = api_client.delete(f"/api/v1/blocks/{empty_block['id']}")
    assert ok_del.status_code == 200
    assert ok_del.json()["code"] == "BLK-EMPTY"
