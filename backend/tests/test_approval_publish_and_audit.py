"""Tests for allocation approval, provisional acknowledgement, publish edit lock, and system audit logs."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.test_allocation_api_and_manual import _seed_api_fixture


def test_approve_publish_edit_lock_and_audit_trail(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seeded = _seed_api_fixture(db_session)

    create_res = api_client.post(
        "/api/v1/allocations",
        json={
            "examination_session_id": seeded["session_id"],
            "allocation_type": "regular",
            "commit_immediately": True,
            "policy_options": {
                "senior_junior_rule": "neutral_no_role",
                "same_branch_adjacency_policy": "allow_same_branch",
                "two_seater_orientation": "neutral",
                "allow_multiple_electives_per_room": False,
                "traversal_order": "row_major",
                "partial_bench_policy": "fill_active_seats",
                "reserved_seat_ids": [],
            },
        },
    )
    assert create_res.status_code == 201, create_res.text
    alloc_id = create_res.json()["id"]
    assert create_res.json()["is_provisional"] is True

    # Cannot publish before approval
    pub_early = api_client.post(
        f"/api/v1/allocations/{alloc_id}/publish",
        json={"reason": "Too early"},
    )
    assert pub_early.status_code in (409, 422)

    # Cannot approve provisional allocation without explicit acknowledgement
    app_no_ack = api_client.post(
        f"/api/v1/allocations/{alloc_id}/approve",
        json={"acknowledge_provisional": False, "reason": "No ack"},
    )
    assert app_no_ack.status_code in (400, 422)

    # Approve with provisional acknowledgement succeeds
    app_ok = api_client.post(
        f"/api/v1/allocations/{alloc_id}/approve",
        json={"acknowledge_provisional": True, "reason": "Controller signed off provisional rules"},
    )
    assert app_ok.status_code == 200, app_ok.text
    assert app_ok.json()["status"] == "APPROVED"
    assert app_ok.json()["approved_by"] == "test_super_admin"

    # Publish succeeds
    pub_ok = api_client.post(
        f"/api/v1/allocations/{alloc_id}/publish",
        json={"reason": "Released for notice boards"},
    )
    assert pub_ok.status_code == 200, pub_ok.text
    pub_data = pub_ok.json()
    assert pub_data["status"] == "PUBLISHED"
    assert pub_data["published_by"] == "test_super_admin"
    assert pub_data["published_at"] is not None

    # Manual edits on PUBLISHED allocation are rejected (edit lock)
    rooms = api_client.get(f"/api/v1/allocations/{alloc_id}/rooms").json()
    first_occupied = next(
        s for b in rooms[0]["benches"] for s in b["seat_slots"] if s["is_occupied"]
    )
    empty_seat = next(
        s for b in rooms[0]["benches"] for s in b["seat_slots"] if not s["is_occupied"]
    )
    move_locked = api_client.patch(
        f"/api/v1/allocations/{alloc_id}/assignments/{first_occupied['assignment_id']}",
        json={"target_seat_position_id": empty_seat["seat_position_id"], "reason": "Should be locked"},
    )
    assert move_locked.status_code in (409, 422)

    # Regenerating creates v2 while preserving PUBLISHED v1
    regen = api_client.post(
        f"/api/v1/allocations/{alloc_id}/regenerate",
        json={"reason": "Prepare updated v2", "commit_immediately": True},
    )
    assert regen.status_code == 201, regen.text
    assert regen.json()["version_number"] == 2
    assert regen.json()["status"] in ("GENERATED", "REVIEW_REQUIRED")
    v1_after = api_client.get(f"/api/v1/allocations/{alloc_id}")
    assert v1_after.json()["status"] == "PUBLISHED"

    # Verify System Audit Log entries recorded across operations
    audits = api_client.get("/api/v1/audit-logs?page=1&page_size=50")
    assert audits.status_code == 200
    actions = {item["action"] for item in audits.json()["items"]}
    assert "CREATE_ALLOCATION" in actions
    assert "APPROVE_ALLOCATION" in actions
    assert "PUBLISH_ALLOCATION" in actions
    assert "REGENERATE_ALLOCATION" in actions
