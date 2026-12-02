"""Tests for Student Eligibility and Multi-Branch Elective Group management."""

from fastapi.testclient import TestClient


def test_eligibility_multiple_subjects_duplicate_prevention_and_elective_groups(api_client: TestClient) -> None:
    b_cse = api_client.post(
        "/api/v1/branches",
        json={"code": "208", "name": "Computer Science", "display_name": "CSE"},
    ).json()
    b_ece = api_client.post(
        "/api/v1/branches",
        json={"code": "209", "name": "Electronics", "display_name": "ECE"},
    ).json()

    st_cse = api_client.post(
        "/api/v1/students",
        json={
            "usn": "2082408001",
            "first_name": "Aarav",
            "last_name": "Sharma",
            "branch_id": b_cse["id"],
            "admission_year": 2024,
        },
    ).json()
    st_ece = api_client.post(
        "/api/v1/students",
        json={
            "usn": "2092408002",
            "first_name": "Meera",
            "last_name": "Nair",
            "branch_id": b_ece["id"],
            "admission_year": 2024,
        },
    ).json()

    exam = api_client.post(
        "/api/v1/examinations",
        json={
            "code": "SEE-2026",
            "name": "SEE Dec 2026",
            "exam_type": "SEE",
            "academic_year": "2026-2027",
            "start_date": "2026-12-10",
            "end_date": "2026-12-20",
        },
    ).json()
    sess1 = api_client.post(
        f"/api/v1/examinations/{exam['id']}/sessions",
        json={
            "exam_date": "2026-12-10",
            "session_name": "Day 1 FN",
            "session_type": "FN",
            "start_time": "09:30:00",
            "end_time": "12:30:00",
        },
    ).json()
    sess2 = api_client.post(
        f"/api/v1/examinations/{exam['id']}/sessions",
        json={
            "exam_date": "2026-12-12",
            "session_name": "Day 2 FN",
            "session_type": "FN",
            "start_time": "09:30:00",
            "end_time": "12:30:00",
        },
    ).json()

    reg_subj = api_client.post(
        "/api/v1/subjects",
        json={"code": "CS501", "name": "DBMS", "branch_id": b_cse["id"], "category": "regular"},
    ).json()
    elec_subj = api_client.post(
        "/api/v1/subjects",
        json={"code": "OE502", "name": "Cloud Computing", "branch_id": None, "category": "elective"},
    ).json()

    api_client.post(
        f"/api/v1/examinations/{exam['id']}/subjects",
        json={"subject_id": reg_subj["id"], "session_id": sess1["id"]},
    )
    elec_map = api_client.post(
        f"/api/v1/examinations/{exam['id']}/subjects",
        json={"subject_id": elec_subj["id"], "session_id": sess2["id"]},
    ).json()

    # Elective group spanning multiple branches
    grp_resp = api_client.post(
        "/api/v1/elective-groups",
        json={
            "examination_id": exam["id"],
            "examination_subject_id": elec_map["id"],
            "group_code": "ELEC-CLOUD-01",
            "group_name": "Open Elective Cloud Group",
            "grouping_policy": "same_room_preferred",
            "overflow_policy": "report_conflict",
        },
    )
    assert grp_resp.status_code == 201
    group = grp_resp.json()

    # Same student eligible for BOTH regular subject and elective subject
    el1 = api_client.post(
        "/api/v1/eligibilities",
        json={
            "student_id": st_cse["id"],
            "examination_id": exam["id"],
            "subject_id": reg_subj["id"],
        },
    )
    assert el1.status_code == 201

    el2 = api_client.post(
        "/api/v1/eligibilities",
        json={
            "student_id": st_cse["id"],
            "examination_id": exam["id"],
            "subject_id": elec_subj["id"],
            "elective_group_id": group["id"],
        },
    )
    assert el2.status_code == 201

    # Duplicate eligibility for same student + exam + subject -> 409
    dup_el = api_client.post(
        "/api/v1/eligibilities",
        json={
            "student_id": st_cse["id"],
            "examination_id": exam["id"],
            "subject_id": elec_subj["id"],
        },
    )
    assert dup_el.status_code == 409

    # Add second student from a different branch (ECE) to the same elective group
    el3 = api_client.post(
        "/api/v1/eligibilities",
        json={
            "student_id": st_ece["id"],
            "examination_id": exam["id"],
            "subject_id": elec_subj["id"],
            "elective_group_id": group["id"],
        },
    )
    assert el3.status_code == 201

    grp_detail = api_client.get(f"/api/v1/elective-groups/{group['id']}")
    assert grp_detail.status_code == 200
    assert grp_detail.json()["student_count"] == 2
    branch_codes = {b["branch_code"] for b in grp_detail.json()["branch_breakdown"]}
    assert branch_codes == {"208", "209"}

    # Safe removal of eligibility preserves Student master record
    rem = api_client.delete(f"/api/v1/eligibilities/{el1.json()['id']}")
    assert rem.status_code == 200
    assert rem.json()["is_active"] is False
    master_check = api_client.get(f"/api/v1/students/{st_cse['id']}")
    assert master_check.status_code == 200
    assert master_check.json()["is_active"] is True
