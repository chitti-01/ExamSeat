"""Tests for Examination Room CRUD, uniqueness within block, search, filters, and soft deactivation."""

from fastapi.testclient import TestClient


def _create_block(api_client: TestClient, code: str, name: str) -> str:
    resp = api_client.post("/api/v1/blocks", json={"code": code, "name": name})
    assert resp.status_code == 201
    return str(resp.json()["id"])


def test_room_crud_uniqueness_filtering_and_deactivation(api_client: TestClient) -> None:
    block_a = _create_block(api_client, "BLK-A", "Block A")
    block_b = _create_block(api_client, "BLK-B", "Block B")

    r1 = api_client.post(
        "/api/v1/rooms",
        json={
            "block_id": block_a,
            "room_number": "101",
            "room_name": "Lecture Hall 101",
            "floor_number": 1,
            "room_type": "lecture_hall",
            "notes": "Near north staircase",
        },
    )
    assert r1.status_code == 201
    room_101 = r1.json()
    assert room_101["room_number"] == "101"
    assert room_101["capacity"]["calculated_capacity"] == 0

    # Duplicate room number in same block -> 409
    dup_same_block = api_client.post(
        "/api/v1/rooms",
        json={"block_id": block_a, "room_number": " 101 ", "floor_number": 1},
    )
    assert dup_same_block.status_code == 409

    # Same room number in different block -> 201 allowed
    diff_block = api_client.post(
        "/api/v1/rooms",
        json={"block_id": block_b, "room_number": "101", "floor_number": 2},
    )
    assert diff_block.status_code == 201

    # Add second floor room in Block A
    r2 = api_client.post(
        "/api/v1/rooms",
        json={"block_id": block_a, "room_number": "202", "floor_number": 2},
    )
    assert r2.status_code == 201

    # Search
    search_resp = api_client.get("/api/v1/rooms", params={"search": "Lecture Hall"})
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1

    # Block filtering
    block_filter = api_client.get("/api/v1/rooms", params={"block_id": block_a})
    assert block_filter.status_code == 200
    assert block_filter.json()["total"] == 2

    # Floor filtering
    floor_filter = api_client.get("/api/v1/rooms", params={"floor_number": 2})
    assert floor_filter.status_code == 200
    assert floor_filter.json()["total"] == 2

    # Update room
    upd_resp = api_client.put(
        f"/api/v1/rooms/{room_101['id']}",
        json={"room_name": "Main Exam Hall 101", "floor_number": 1},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["room_name"] == "Main Exam Hall 101"

    # Soft deactivation
    del_resp = api_client.delete(f"/api/v1/rooms/{room_101['id']}")
    assert del_resp.status_code == 200
    assert del_resp.json()["is_active"] is False
    assert del_resp.json()["deactivated_at"] is not None

    active_filter = api_client.get("/api/v1/rooms", params={"is_active": True})
    assert active_filter.status_code == 200
    assert active_filter.json()["total"] == 2
