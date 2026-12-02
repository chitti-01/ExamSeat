"""Tests for Examination CRUD, custom exam types, archival, safe deletion, and Session validation."""

from fastapi.testclient import TestClient


def test_examination_crud_custom_type_archive_and_safe_delete(api_client: TestClient) -> None:
    create_resp = api_client.post(
        "/api/v1/examinations",
        json={
            "code": " see-2026-odd ",
            "name": "Semester End Examination Dec 2026",
            "exam_type": "practical_makeup",
            "academic_year": "2026-2027",
            "semester": 5,
            "start_date": "2026-12-10",
            "end_date": "2026-12-22",
            "status": "scheduled",
        },
    )
    assert create_resp.status_code == 201
    exam = create_resp.json()
    assert exam["code"] == "SEE-2026-ODD"
    assert exam["exam_type"] == "practical_makeup"

    # Duplicate code -> 409
    dup_resp = api_client.post(
        "/api/v1/examinations",
        json={
            "code": "SEE-2026-ODD",
            "name": "Duplicate",
            "exam_type": "IA",
            "academic_year": "2026-2027",
            "start_date": "2026-12-10",
            "end_date": "2026-12-12",
        },
    )
    assert dup_resp.status_code == 409

    # Invalid date range -> 422
    bad_dates = api_client.post(
        "/api/v1/examinations",
        json={
            "code": "BAD-DATE",
            "name": "Bad Dates",
            "exam_type": "IA",
            "academic_year": "2026-2027",
            "start_date": "2026-12-20",
            "end_date": "2026-12-10",
        },
    )
    assert bad_dates.status_code == 422

    # Create session -> blocks hard delete with 409
    sess_resp = api_client.post(
        f"/api/v1/examinations/{exam['id']}/sessions",
        json={
            "exam_date": "2026-12-11",
            "session_name": "Forenoon Session",
            "session_type": "fn",
            "start_time": "09:30:00",
            "end_time": "12:30:00",
            "reporting_time": "09:00:00",
        },
    )
    assert sess_resp.status_code == 201
    assert sess_resp.json()["session_type"] == "FN"

    blocked_del = api_client.delete(f"/api/v1/examinations/{exam['id']}")
    assert blocked_del.status_code == 409

    # Archive examination
    arch_resp = api_client.post(f"/api/v1/examinations/{exam['id']}/archive")
    assert arch_resp.status_code == 200
    assert arch_resp.json()["status"] == "archived"
    assert arch_resp.json()["is_active"] is False

    # Inactive/archived exam cannot accept new active sessions
    rejected_sess = api_client.post(
        f"/api/v1/examinations/{exam['id']}/sessions",
        json={
            "exam_date": "2026-12-12",
            "session_name": "Afternoon",
            "session_type": "AN",
            "start_time": "14:00:00",
            "end_time": "17:00:00",
        },
    )
    assert rejected_sess.status_code == 400

    # Empty exam can be safely deleted
    empty_exam = api_client.post(
        "/api/v1/examinations",
        json={
            "code": "TEMP-IA",
            "name": "Temporary IA",
            "exam_type": "IA",
            "academic_year": "2026-2027",
            "start_date": "2026-12-05",
            "end_date": "2026-12-06",
        },
    ).json()
    ok_del = api_client.delete(f"/api/v1/examinations/{empty_exam['id']}")
    assert ok_del.status_code == 200


def test_session_time_date_overlap_and_deactivation(api_client: TestClient) -> None:
    exam = api_client.post(
        "/api/v1/examinations",
        json={
            "code": "IA-1",
            "name": "Internal Assessment 1",
            "exam_type": "IA",
            "academic_year": "2026-2027",
            "start_date": "2026-12-10",
            "end_date": "2026-12-15",
        },
    ).json()

    # end_time <= start_time -> 422
    bad_time = api_client.post(
        f"/api/v1/examinations/{exam['id']}/sessions",
        json={
            "exam_date": "2026-12-10",
            "session_name": "Bad Window",
            "session_type": "FN",
            "start_time": "12:00:00",
            "end_time": "10:00:00",
        },
    )
    assert bad_time.status_code == 422

    # Date outside exam range -> 400
    bad_date = api_client.post(
        f"/api/v1/examinations/{exam['id']}/sessions",
        json={
            "exam_date": "2026-12-20",
            "session_name": "Out of Range",
            "session_type": "FN",
            "start_time": "09:00:00",
            "end_time": "11:00:00",
        },
    )
    assert bad_date.status_code == 400

    # Valid session with custom configurable label
    s1 = api_client.post(
        f"/api/v1/examinations/{exam['id']}/sessions",
        json={
            "exam_date": "2026-12-10",
            "session_name": "Morning Slot",
            "session_type": "MORNING_SLOT",
            "start_time": "09:00:00",
            "end_time": "12:00:00",
        },
    )
    assert s1.status_code == 201
    s1_id = s1.json()["id"]

    # Overlapping session on same date -> 409
    overlap = api_client.post(
        f"/api/v1/examinations/{exam['id']}/sessions",
        json={
            "exam_date": "2026-12-10",
            "session_name": "Midday Overlap",
            "session_type": "MIDDAY",
            "start_time": "11:00:00",
            "end_time": "13:00:00",
        },
    )
    assert overlap.status_code == 409

    # Deactivate session
    deact = api_client.delete(f"/api/v1/examination-sessions/{s1_id}")
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False
