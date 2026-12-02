"""Authentication, JWT revocation, login rate-limiting, RBAC, and IDOR tests."""

from datetime import date, time
import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.bench import Bench
from app.models.block import Block
from app.models.branch import Branch
from app.models.examination import Examination
from app.models.examination_session import ExaminationSession
from app.models.examination_subject import ExaminationSubject
from app.models.room import Room
from app.models.seat_position import SeatPosition
from app.models.student import Student
from app.models.student_eligibility import StudentEligibility
from app.models.subject import Subject
from app.models.user import User


def _make_auth_header(test_settings, user: User) -> dict[str, str]:
    token, _ = create_access_token(
        user_id=user.id,
        username=user.username,
        role=user.role,
        token_version=user.token_version,
        settings=test_settings,
    )
    return {"Authorization": f"Bearer {token}"}


def _seed_user(
    db_session: Session,
    *,
    username: str,
    role: str,
    password: str = "StrongPass123",
    is_active: bool = True,
    assigned_room_ids: list[str] | None = None,
) -> User:
    user = User(
        username=username,
        email=f"{username}@examseat.test",
        full_name=f"{username} User",
        password_hash=hash_password(password),
        role=role,
        is_active=is_active,
        token_version=1,
        assigned_room_ids=assigned_room_ids or [],
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def _seed_two_room_allocation(anon_api_client: TestClient, db_session: Session, admin_headers: dict[str, str]) -> dict[str, str]:
    branch = Branch(code="208", name="CSE", display_name="CSE")
    db_session.add(branch)
    db_session.flush()

    block = Block(code="B-RBAC", name="RBAC Block", is_active=True)
    db_session.add(block)
    db_session.flush()

    r1 = Room(block_id=block.id, room_number="101", floor_number=1, room_type="classroom", is_active=True)
    r2 = Room(block_id=block.id, room_number="102", floor_number=1, room_type="classroom", is_active=True)
    db_session.add_all([r1, r2])
    db_session.flush()

    for r in (r1, r2):
        b = Bench(room_id=r.id, bench_number="B1", bench_type="two_seater", seat_count=2, row_number=1, column_number=1, is_active=True)
        db_session.add(b)
        db_session.flush()
        db_session.add_all([
            SeatPosition(bench_id=b.id, position_index=1, position_label="LEFT", seat_number="B1-S1", is_active=True),
            SeatPosition(bench_id=b.id, position_index=2, position_label="RIGHT", seat_number="B1-S2", is_active=True),
        ])

    exam = Examination(
        code="RBAC-EX-26",
        name="RBAC Exam",
        exam_type="semester",
        academic_year="2026-2027",
        start_date=date(2026, 12, 10),
        end_date=date(2026, 12, 12),
        status="scheduled",
        is_active=True,
    )
    db_session.add(exam)
    db_session.flush()

    sess = ExaminationSession(
        examination_id=exam.id,
        exam_date=date(2026, 12, 10),
        session_name="Morning",
        session_type="FN",
        start_time=time(9, 0),
        end_time=time(12, 0),
        status="scheduled",
        is_active=True,
    )
    db_session.add(sess)
    db_session.flush()

    subj = Subject(code="CS500", name="Algorithms", branch_id=branch.id, semester=5, category="regular", is_active=True)
    db_session.add(subj)
    db_session.flush()

    mapping = ExaminationSubject(examination_id=exam.id, subject_id=subj.id, session_id=sess.id, is_active=True)
    db_session.add(mapping)
    db_session.flush()

    for idx in range(1, 4):
        st = Student(
            usn=f"208240000{idx}",
            first_name="Stud",
            last_name=str(idx),
            full_name=f"Stud {idx}",
            branch_id=branch.id,
            admission_year=2024,
            semester=5,
            is_active=True,
        )
        db_session.add(st)
        db_session.flush()
        db_session.add(
            StudentEligibility(
                student_id=st.id,
                examination_id=exam.id,
                subject_id=subj.id,
                examination_subject_id=mapping.id,
                session_id=sess.id,
                eligibility_status="eligible",
                validation_status="validated",
                is_active=True,
            )
        )
    db_session.commit()

    resp = anon_api_client.post(
        "/api/v1/allocations",
        headers=admin_headers,
        json={
            "examination_session_id": str(sess.id),
            "allocation_type": "regular",
            "room_ids": [str(r1.id), str(r2.id)],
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
    assert resp.status_code == 201, resp.text
    return {
        "allocation_id": resp.json()["id"],
        "room1_id": str(r1.id),
        "room2_id": str(r2.id),
    }


def test_bootstrap_login_logout_and_rate_limit(anon_api_client: TestClient) -> None:
    st_res = anon_api_client.get("/api/v1/auth/bootstrap-status")
    assert st_res.status_code == 200
    assert st_res.json()["needs_bootstrap"] is True

    boot = anon_api_client.post(
        "/api/v1/auth/bootstrap",
        json={
            "username": "root_coe",
            "email": "root@examseat.test",
            "full_name": "Root COE",
            "password": "SuperSecurePassword1!",
        },
    )
    assert boot.status_code == 201, boot.text
    token = boot.json()["access_token"]
    assert boot.json()["user"]["role"] == "SUPER_ADMIN"

    # Second bootstrap attempt blocked
    boot2 = anon_api_client.post(
        "/api/v1/auth/bootstrap",
        json={
            "username": "attacker",
            "email": "a@examseat.test",
            "full_name": "Attacker",
            "password": "SuperSecurePassword1!",
        },
    )
    assert boot2.status_code in (403, 409)

    me = anon_api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "root_coe"

    # Logout increments token_version and revokes prior JWT
    lo = anon_api_client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert lo.status_code == 200

    me_after = anon_api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_after.status_code == 401

    # Login succeeds again and generates fresh token
    login_ok = anon_api_client.post(
        "/api/v1/auth/login",
        json={"username": "root_coe", "password": "SuperSecurePassword1!"},
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["access_token"] != token

    # Repeated failed logins trigger rate limiting (429)
    statuses = []
    for _ in range(12):
        res = anon_api_client.post(
            "/api/v1/auth/login",
            json={"username": "rate_victim", "password": "WrongPassword!"},
        )
        statuses.append(res.status_code)
    assert 429 in statuses


def test_rbac_matrix_and_invigilator_idor_scoping(
    anon_api_client: TestClient,
    db_session: Session,
    test_settings,
) -> None:
    # Unauthenticated access blocked across protected endpoints
    assert anon_api_client.get("/api/v1/students").status_code == 401
    assert anon_api_client.get("/api/v1/allocations").status_code == 401
    assert anon_api_client.get("/api/v1/reports").status_code == 401

    super_admin = _seed_user(db_session, username="sa1", role="SUPER_ADMIN")
    controller = _seed_user(db_session, username="coe1", role="EXAM_CONTROLLER")
    admin = _seed_user(db_session, username="adm1", role="ADMIN")
    viewer = _seed_user(db_session, username="view1", role="VIEWER")

    sa_hdr = _make_auth_header(test_settings, super_admin)
    coe_hdr = _make_auth_header(test_settings, controller)
    adm_hdr = _make_auth_header(test_settings, admin)
    vw_hdr = _make_auth_header(test_settings, viewer)

    seeded = _seed_two_room_allocation(anon_api_client, db_session, sa_hdr)
    invigilator = _seed_user(
        db_session,
        username="invig1",
        role="INVIGILATOR",
        assigned_room_ids=[seeded["room1_id"]],
    )
    inv_hdr = _make_auth_header(test_settings, invigilator)

    # VIEWER read-only enforcement
    assert anon_api_client.get("/api/v1/allocations", headers=vw_hdr).status_code == 200
    assert anon_api_client.post("/api/v1/blocks", headers=vw_hdr, json={"code": "B9", "name": "Test"}).status_code == 403
    assert (
        anon_api_client.post(
            "/api/v1/reports/generate",
            headers=vw_hdr,
            json={"allocation_id": seeded["allocation_id"], "report_type": "master_report_pdf"},
        ).status_code
        == 403
    )

    # ADMIN can generate reports, cannot approve/publish or manage users
    assert (
        anon_api_client.post(
            "/api/v1/reports/generate",
            headers=adm_hdr,
            json={"allocation_id": seeded["allocation_id"], "report_type": "master_report_pdf"},
        ).status_code
        == 201
    )
    assert (
        anon_api_client.post(
            f"/api/v1/allocations/{seeded['allocation_id']}/approve",
            headers=adm_hdr,
            json={"acknowledge_provisional": True, "reason": "Unauthorized try"},
        ).status_code
        == 403
    )
    assert anon_api_client.get("/api/v1/users", headers=adm_hdr).status_code == 403

    # EXAM_CONTROLLER can read users and audit logs, cannot create user
    assert anon_api_client.get("/api/v1/users", headers=coe_hdr).status_code == 200
    assert anon_api_client.get("/api/v1/audit-logs", headers=coe_hdr).status_code == 200
    assert (
        anon_api_client.post(
            "/api/v1/users",
            headers=coe_hdr,
            json={
                "username": "nope",
                "email": "n@e.com",
                "full_name": "Nope",
                "password": "Password123",
                "role": "VIEWER",
            },
        ).status_code
        == 403
    )

    # INVIGILATOR room IDOR scoping: sees ONLY room1, blocked on unassigned room2 report generation
    rooms_res = anon_api_client.get(f"/api/v1/allocations/{seeded['allocation_id']}/rooms", headers=inv_hdr)
    assert rooms_res.status_code == 200
    returned_room_ids = [r["room_id"] for r in rooms_res.json()]
    assert returned_room_ids == [seeded["room1_id"]]

    r2_report = anon_api_client.post(
        "/api/v1/reports/generate",
        headers=inv_hdr,
        json={
            "allocation_id": seeded["allocation_id"],
            "report_type": "room_seating_pdf",
            "room_id": seeded["room2_id"],
        },
    )
    assert r2_report.status_code == 403

    r1_report = anon_api_client.post(
        "/api/v1/reports/generate",
        headers=inv_hdr,
        json={
            "allocation_id": seeded["allocation_id"],
            "report_type": "room_seating_pdf",
            "room_id": seeded["room1_id"],
        },
    )
    assert r1_report.status_code == 201


def test_bootstrap_validation_rollback_persistence_and_login_workflow(
    anon_api_client: TestClient,
    db_session: Session,
    test_settings,
    caplog,
) -> None:
    from unittest.mock import patch
    from app.schemas.auth import BootstrapAdminRequest
    from app.services.auth_service import AuthService

    # 1. Invalid email rejected with field-specific 422
    bad_email = anon_api_client.post(
        "/api/v1/auth/bootstrap",
        json={
            "username": "coe_root",
            "email": "not-an-email",
            "full_name": "Controller Admin",
            "password": "StrongPassword123",
        },
    )
    assert bad_email.status_code == 422
    assert "email" in bad_email.json()["error"]["details"]["field_errors"]

    # 2. Missing username rejected with 422
    missing_user = anon_api_client.post(
        "/api/v1/auth/bootstrap",
        json={
            "email": "coe@examseat.test",
            "full_name": "Controller Admin",
            "password": "StrongPassword123",
        },
    )
    assert missing_user.status_code == 422
    assert "username" in missing_user.json()["error"]["details"]["field_errors"]

    # 3. Missing / whitespace-only full_name rejected with 422
    blank_name = anon_api_client.post(
        "/api/v1/auth/bootstrap",
        json={
            "username": "coe_root",
            "email": "coe@examseat.test",
            "full_name": "   ",
            "password": "StrongPassword123",
        },
    )
    assert blank_name.status_code == 422
    assert "full_name" in blank_name.json()["error"]["details"]["field_errors"]

    # 4. Invalid password (letters-only or digits-only) rejected with 422 & password redacted
    secret_attempt = "OnlyLettersSecretPassword"
    caplog.clear()
    bad_pw = anon_api_client.post(
        "/api/v1/auth/bootstrap",
        json={
            "username": "coe_root",
            "email": "coe@examseat.test",
            "full_name": "Controller Admin",
            "password": secret_attempt,
        },
    )
    assert bad_pw.status_code == 422
    pw_payload = bad_pw.json()
    assert "password" in pw_payload["error"]["details"]["field_errors"]
    assert "letter" in pw_payload["error"]["message"].lower()
    assert secret_attempt not in bad_pw.text
    assert secret_attempt not in caplog.text

    # 5. Database transaction rollback check on failure during bootstrap_super_admin
    with patch("app.services.auth_service.record_system_audit", side_effect=RuntimeError("audit write failed")):
        try:
            AuthService().bootstrap_super_admin(
                db_session,
                BootstrapAdminRequest(
                    username="rollback_admin",
                    email="rb@examseat.test",
                    full_name="Rollback Test",
                    password="StrongPassword123",
                ),
                settings=test_settings,
            )
            raise AssertionError("Expected RuntimeError during simulated audit failure")
        except RuntimeError:
            pass
    assert db_session.query(User).count() == 0

    # 6. Valid initial Super Admin creation persists to DB & assigns SUPER_ADMIN role
    created = anon_api_client.post(
        "/api/v1/auth/bootstrap",
        json={
            "username": "COE_Root",
            "email": "COE@ExamSeat.Test",
            "full_name": "  Controller of Examinations  ",
            "password": "StrongPassword123",
        },
    )
    assert created.status_code == 201, created.text
    created_data = created.json()
    assert created_data["user"]["username"] == "coe_root"
    assert created_data["user"]["email"] == "coe@examseat.test"
    assert created_data["user"]["full_name"] == "Controller of Examinations"
    assert created_data["user"]["role"] == "SUPER_ADMIN"

    # Confirm persisted row in database
    db_user = db_session.query(User).filter(User.username == "coe_root").first()
    assert db_user is not None
    assert db_user.role == "SUPER_ADMIN"
    assert db_user.is_active is True

    # 7. Duplicate / subsequent bootstrap attempts blocked with 409 and bootstrap-status false
    status_res = anon_api_client.get("/api/v1/auth/bootstrap-status")
    assert status_res.status_code == 200
    assert status_res.json() == {"needs_bootstrap": False, "user_count": 1}

    dup = anon_api_client.post(
        "/api/v1/auth/bootstrap",
        json={
            "username": "second_admin",
            "email": "second@examseat.test",
            "full_name": "Second Admin",
            "password": "StrongPassword123",
        },
    )
    assert dup.status_code == 409

    # 8. Login using newly created administrator & verify /me and SUPER_ADMIN /users access
    login_res = anon_api_client.post(
        "/api/v1/auth/login",
        json={"username": "coe_root", "password": "StrongPassword123"},
    )
    assert login_res.status_code == 200, login_res.text
    token = login_res.json()["access_token"]
    assert anon_api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    assert anon_api_client.get("/api/v1/users", headers={"Authorization": f"Bearer {token}"}).status_code == 200
