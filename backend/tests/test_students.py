"""Tests for Student master CRUD, duplicate prevention, search, filtering, and pagination."""

from fastapi.testclient import TestClient


def _create_branch(api_client: TestClient, code: str, name: str, display_name: str) -> str:
    resp = api_client.post(
        "/api/v1/branches",
        json={"code": code, "name": name, "display_name": display_name, "is_active": True},
    )
    assert resp.status_code == 201
    return str(resp.json()["id"])


def test_student_create_duplicate_update_and_deactivate(api_client: TestClient) -> None:
    branch_id = _create_branch(api_client, "208", "Computer Science", "CSE")

    create_resp = api_client.post(
        "/api/v1/students",
        json={
            "usn": " 2082408047 ",
            "first_name": "Aarav",
            "middle_name": "K",
            "last_name": "Sharma",
            "branch_id": branch_id,
            "admission_year": 2024,
            "current_academic_year": 2,
            "semester": 3,
            "section": "a",
            "email": "aarav@example.edu",
            "phone": "9876543210",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["usn"] == "2082408047"
    assert created["full_name"] == "Aarav K Sharma"
    assert created["section"] == "A"
    assert created["branch"]["code"] == "208"
    assert created["usn_warnings"] == []

    # Duplicate USN prevention
    dup_resp = api_client.post(
        "/api/v1/students",
        json={
            "usn": "2082408047",
            "first_name": "Duplicate",
            "last_name": "Student",
            "branch_id": branch_id,
            "admission_year": 2024,
        },
    )
    assert dup_resp.status_code == 409

    # Update
    update_resp = api_client.put(
        f"/api/v1/students/{created['id']}",
        json={"semester": 4, "section": "B"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["semester"] == 4
    assert update_resp.json()["section"] == "B"

    # Soft deactivation
    del_resp = api_client.delete(f"/api/v1/students/{created['id']}")
    assert del_resp.status_code == 200
    assert del_resp.json()["is_active"] is False
    assert del_resp.json()["deactivated_at"] is not None

    # Record still retrievable as inactive
    get_resp = api_client.get(f"/api/v1/students/{created['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["is_active"] is False


def test_student_search_filtering_and_pagination(api_client: TestClient) -> None:
    cse_id = _create_branch(api_client, "208", "Computer Science", "CSE")
    ece_id = _create_branch(api_client, "209", "Electronics", "ECE")

    seed_students = [
        {"usn": "2082408001", "first_name": "Ananya", "last_name": "Rao", "branch_id": cse_id, "admission_year": 2024},
        {"usn": "2082308002", "first_name": "Bhuvan", "last_name": "Patel", "branch_id": cse_id, "admission_year": 2023},
        {"usn": "2092408003", "first_name": "Charan", "last_name": "Nair", "branch_id": ece_id, "admission_year": 2024},
    ]
    for payload in seed_students:
        resp = api_client.post("/api/v1/students", json=payload)
        assert resp.status_code == 201

    # Search by name
    search_resp = api_client.get("/api/v1/students", params={"search": "Bhuvan"})
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1
    assert search_resp.json()["items"][0]["usn"] == "2082308002"

    # Branch filter
    branch_resp = api_client.get("/api/v1/students", params={"branch_code": "209"})
    assert branch_resp.status_code == 200
    assert branch_resp.json()["total"] == 1
    assert branch_resp.json()["items"][0]["usn"] == "2092408003"

    # Admission year filter
    year_resp = api_client.get("/api/v1/students", params={"admission_year": 2024})
    assert year_resp.status_code == 200
    assert year_resp.json()["total"] == 2

    # Pagination
    page1 = api_client.get("/api/v1/students", params={"page": 1, "page_size": 2, "sort_by": "usn"})
    page2 = api_client.get("/api/v1/students", params={"page": 2, "page_size": 2, "sort_by": "usn"})
    assert page1.status_code == 200 and page2.status_code == 200
    assert len(page1.json()["items"]) == 2
    assert len(page2.json()["items"]) == 1
    assert page1.json()["total_pages"] == 2

    # Stats endpoint
    stats_resp = api_client.get("/api/v1/students/stats")
    assert stats_resp.status_code == 200
    assert stats_resp.json()["total_students"] == 3
    assert stats_resp.json()["active_branches"] == 2
