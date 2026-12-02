"""Tests for reusable Subject master and Examination-Subject mapping."""

from fastapi.testclient import TestClient


def test_subject_crud_and_duplicate_prevention(api_client: TestClient) -> None:
    branch_id = api_client.post(
        "/api/v1/branches",
        json={"code": "208", "name": "Computer Science", "display_name": "CSE"},
    ).json()["id"]

    s1 = api_client.post(
        "/api/v1/subjects",
        json={
            "code": " cs301 ",
            "name": "Data Structures and Algorithms",
            "branch_id": branch_id,
            "semester": 3,
            "category": "regular",
            "credits": 4.0,
        },
    )
    assert s1.status_code == 201
    subject = s1.json()
    assert subject["code"] == "CS301"
    assert subject["branch"]["code"] == "208"

    # Cross-branch open elective subject (branch_id=None)
    s2 = api_client.post(
        "/api/v1/subjects",
        json={
            "code": "OE501",
            "name": "Applied Machine Learning",
            "branch_id": None,
            "semester": 5,
            "category": "elective",
            "credits": 3.0,
        },
    )
    assert s2.status_code == 201
    assert s2.json()["branch"] is None

    # Duplicate code -> 409
    dup = api_client.post(
        "/api/v1/subjects",
        json={"code": "CS301", "name": "Duplicate Subject", "category": "regular"},
    )
    assert dup.status_code == 409

    # Filtering
    filtered = api_client.get("/api/v1/subjects", params={"category": "elective"})
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1

    # Soft deactivate
    deact = api_client.delete(f"/api/v1/subjects/{subject['id']}")
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False


def test_examination_subject_mapping_and_incompatible_session_check(api_client: TestClient) -> None:
    exam1 = api_client.post(
        "/api/v1/examinations",
        json={
            "code": "EX-1",
            "name": "Exam 1",
            "exam_type": "SEE",
            "academic_year": "2026-2027",
            "start_date": "2026-12-10",
            "end_date": "2026-12-15",
        },
    ).json()
    exam2 = api_client.post(
        "/api/v1/examinations",
        json={
            "code": "EX-2",
            "name": "Exam 2",
            "exam_type": "SEE",
            "academic_year": "2026-2027",
            "start_date": "2026-12-10",
            "end_date": "2026-12-15",
        },
    ).json()

    sess1 = api_client.post(
        f"/api/v1/examinations/{exam1['id']}/sessions",
        json={
            "exam_date": "2026-12-10",
            "session_name": "FN",
            "session_type": "FN",
            "start_time": "09:00:00",
            "end_time": "12:00:00",
        },
    ).json()
    sess2 = api_client.post(
        f"/api/v1/examinations/{exam2['id']}/sessions",
        json={
            "exam_date": "2026-12-10",
            "session_name": "FN",
            "session_type": "FN",
            "start_time": "09:00:00",
            "end_time": "12:00:00",
        },
    ).json()

    subj = api_client.post(
        "/api/v1/subjects",
        json={"code": "CS401", "name": "Operating Systems", "category": "regular"},
    ).json()

    # Incompatible session (belongs to exam2) -> 400
    bad_map = api_client.post(
        f"/api/v1/examinations/{exam1['id']}/subjects",
        json={"subject_id": subj["id"], "session_id": sess2["id"]},
    )
    assert bad_map.status_code == 400

    # Valid mapping
    good_map = api_client.post(
        f"/api/v1/examinations/{exam1['id']}/subjects",
        json={"subject_id": subj["id"], "session_id": sess1["id"], "question_paper_code": "QP-401"},
    )
    assert good_map.status_code == 201
    mapping_id = good_map.json()["id"]

    # Reuse same subject in exam2 -> allowed
    reuse_map = api_client.post(
        f"/api/v1/examinations/{exam2['id']}/subjects",
        json={"subject_id": subj["id"], "session_id": sess2["id"]},
    )
    assert reuse_map.status_code == 201

    # Duplicate mapping in same exam -> 409
    dup_map = api_client.post(
        f"/api/v1/examinations/{exam1['id']}/subjects",
        json={"subject_id": subj["id"], "session_id": sess1["id"]},
    )
    assert dup_map.status_code == 409

    # Remove mapping without eligibilities -> 200
    rem = api_client.delete(f"/api/v1/examination-subjects/{mapping_id}")
    assert rem.status_code == 200
