"""Tests for aggregated Dashboard Summary API and last active SUPER_ADMIN protection."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.user import User
from tests.test_allocation_api_and_manual import _seed_api_fixture


def test_dashboard_summary_metrics_and_role_scoping(
    anon_api_client: TestClient,
    db_session: Session,
    test_settings,
) -> None:
    sa = User(
        username="dash_sa",
        email="dash_sa@examseat.test",
        full_name="Dashboard Super Admin",
        password_hash=hash_password("StrongPass123"),
        role="SUPER_ADMIN",
        is_active=True,
        token_version=1,
        assigned_room_ids=[],
    )
    viewer = User(
        username="dash_viewer",
        email="dash_viewer@examseat.test",
        full_name="Dashboard Viewer",
        password_hash=hash_password("StrongPass123"),
        role="VIEWER",
        is_active=True,
        token_version=1,
        assigned_room_ids=[],
    )
    db_session.add_all([sa, viewer])
    db_session.commit()
    db_session.refresh(sa)
    db_session.refresh(viewer)

    sa_token, _ = create_access_token(
        user_id=sa.id, username=sa.username, role=sa.role, token_version=sa.token_version, settings=test_settings
    )
    vw_token, _ = create_access_token(
        user_id=viewer.id,
        username=viewer.username,
        role=viewer.role,
        token_version=viewer.token_version,
        settings=test_settings,
    )
    sa_hdr = {"Authorization": f"Bearer {sa_token}"}
    vw_hdr = {"Authorization": f"Bearer {vw_token}"}

    seeded = _seed_api_fixture(db_session)

    # Create and publish an allocation to populate dashboard metrics & audit logs
    alloc = anon_api_client.post(
        "/api/v1/allocations",
        headers=sa_hdr,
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
    assert alloc.status_code == 201, alloc.text

    # Unauthenticated blocked
    assert anon_api_client.get("/api/v1/dashboard/summary").status_code == 401

    # SUPER_ADMIN receives full counts, utilization, subjects, and audit events
    res_sa = anon_api_client.get("/api/v1/dashboard/summary", headers=sa_hdr)
    assert res_sa.status_code == 200, res_sa.text
    data_sa = res_sa.json()
    assert data_sa["counts"]["total_students"] == 2
    assert data_sa["counts"]["total_active_seats"] == 3
    assert data_sa["counts"]["allocated_students"] == 2
    assert data_sa["counts"]["allocation_completion_pct"] == 100.0
    assert data_sa["counts"]["pending_approvals"] == 1
    assert len(data_sa["upcoming_sessions"]) >= 1
    assert len(data_sa["room_utilization"]) == 1
    assert len(data_sa["subject_distribution"]) == 1
    assert len(data_sa["recent_audit_logs"]) >= 1

    # VIEWER receives summary counts but audit logs are redacted (empty list)
    res_vw = anon_api_client.get("/api/v1/dashboard/summary", headers=vw_hdr)
    assert res_vw.status_code == 200
    assert res_vw.json()["recent_audit_logs"] == []


def test_cannot_demote_or_deactivate_last_active_super_admin(
    api_client: TestClient,
    db_session: Session,
) -> None:
    sa = db_session.query(User).filter(User.role == "SUPER_ADMIN").first()
    assert sa is not None

    demote = api_client.patch(
        f"/api/v1/users/{sa.id}",
        json={"role": "ADMIN", "reason": "Try demoting final SA"},
    )
    assert demote.status_code == 409

    deactivate = api_client.post(
        f"/api/v1/users/{sa.id}/deactivate",
        json={"reason": "Try deactivating final SA"},
    )
    assert deactivate.status_code == 409
