"""Tests for guided Excel student import workflow, policies, rollback, and failed-row reports."""

from io import BytesIO
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook


def _build_xlsx_bytes(sheets: dict[str, list[list[object]]]) -> bytes:
    wb = Workbook()
    first = True
    for name, rows in sheets.items():
        ws = wb.active if first else wb.create_sheet(title=name)
        if first:
            ws.title = name
            first = False
        for row in rows:
            ws.append(row)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _setup_cse_branch(api_client: TestClient) -> str:
    resp = api_client.post(
        "/api/v1/branches",
        json={"code": "208", "name": "Computer Science", "display_name": "CSE", "is_active": True},
    )
    assert resp.status_code == 201
    return str(resp.json()["id"])


def test_excel_upload_validation_rejects_bad_format_and_malformed_file(api_client: TestClient) -> None:
    bad_ext = api_client.post(
        "/api/v1/student-imports/upload",
        files={"file": ("students.csv", b"usn,name\n1,A", "text/csv")},
    )
    assert bad_ext.status_code == 400

    malformed = api_client.post(
        "/api/v1/student-imports/upload",
        files={
            "file": (
                "corrupt.xlsx",
                b"not a valid zip or excel workbook",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert malformed.status_code == 400


def test_guided_import_preview_duplicates_unknown_branch_and_error_report(api_client: TestClient) -> None:
    _setup_cse_branch(api_client)

    workbook_bytes = _build_xlsx_bytes(
        {
            "Instructions": [["Info"], ["Sample"]],
            "Students_2024": [
                ["Seat No", "Student Name", "Dept", "Adm Year", "Sem", "Email"],
                ["2082408047", "Aarav Sharma", "208", 2024, 3, "aarav@uni.edu"],
                ["2082408047", "Aarav Duplicate", "208", 2024, 3, "dup@uni.edu"],
                ["9992408099", "Unknown Branch", "999", 2024, 3, "unk@uni.edu"],
                ["2082408050", "", "208", 2024, 3, "noname@uni.edu"],
            ],
        }
    )

    upload_resp = api_client.post(
        "/api/v1/student-imports/upload",
        files={
            "file": (
                "roster.xlsx",
                workbook_bytes,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert upload_resp.status_code == 201
    import_id = upload_resp.json()["import_id"]
    assert len(upload_resp.json()["worksheets"]) == 2

    ws_resp = api_client.get(
        f"/api/v1/student-imports/{import_id}/worksheets",
        params={"worksheet": "Students_2024"},
    )
    assert ws_resp.status_code == 200
    suggested = ws_resp.json()["suggested_mapping"]
    assert suggested["usn"] == "Seat No"
    assert suggested["full_name"] == "Student Name"
    assert suggested["branch"] == "Dept"

    preview_resp = api_client.post(
        f"/api/v1/student-imports/{import_id}/preview",
        json={
            "worksheet_name": "Students_2024",
            "column_mapping": suggested,
        },
    )
    assert preview_resp.status_code == 200
    preview = preview_resp.json()
    summary = preview["summary"]
    assert summary["total_rows"] == 4
    assert summary["valid_records"] == 1
    assert summary["duplicate_usns"] == 1
    assert summary["unknown_branch_codes"] == 1
    assert summary["missing_mandatory_fields"] == 1

    # Commit with insert_only -> 1 inserted, 3 failed
    commit_resp = api_client.post(
        f"/api/v1/student-imports/{import_id}/commit",
        json={"policy": "insert_only"},
    )
    assert commit_resp.status_code == 200
    report = commit_resp.json()["report"]
    assert report["inserted_records"] == 1
    assert report["failed_records"] == 3

    # Download failed rows JSON & Excel
    err_json = api_client.get(f"/api/v1/student-imports/{import_id}/errors")
    assert err_json.status_code == 200
    assert err_json.json()["total_failed_or_invalid"] == 3

    err_xlsx = api_client.get(f"/api/v1/student-imports/{import_id}/errors", params={"format": "xlsx"})
    assert err_xlsx.status_code == 200
    wb_out = load_workbook(BytesIO(err_xlsx.content))
    ws_out = wb_out.active
    assert ws_out.max_row == 4  # header + 3 failed rows


def test_import_policies_update_existing_and_skip_existing(api_client: TestClient) -> None:
    branch_id = _setup_cse_branch(api_client)
    seed_resp = api_client.post(
        "/api/v1/students",
        json={
            "usn": "2082408047",
            "first_name": "Original",
            "last_name": "Name",
            "branch_id": branch_id,
            "admission_year": 2024,
            "semester": 2,
        },
    )
    assert seed_resp.status_code == 201
    existing_id = seed_resp.json()["id"]

    wb_bytes = _build_xlsx_bytes(
        {
            "Sheet1": [
                ["USN", "First Name", "Last Name", "Branch", "Admission Year", "Semester"],
                ["2082408047", "Updated", "Student", "208", 2024, 4],
                ["2082408048", "Fresh", "Student", "208", 2024, 4],
            ]
        }
    )

    # 1) skip_existing policy
    up1 = api_client.post("/api/v1/student-imports/upload", files={"file": ("skip.xlsx", wb_bytes)})
    id1 = up1.json()["import_id"]
    prev1 = api_client.post(
        f"/api/v1/student-imports/{id1}/preview",
        json={
            "worksheet_name": "Sheet1",
            "column_mapping": {
                "usn": "USN",
                "first_name": "First Name",
                "last_name": "Last Name",
                "branch": "Branch",
                "admission_year": "Admission Year",
                "semester": "Semester",
            },
        },
    )
    assert prev1.json()["summary"]["existing_database_records"] == 1
    com1 = api_client.post(f"/api/v1/student-imports/{id1}/commit", json={"policy": "skip_existing"})
    assert com1.json()["report"]["inserted_records"] == 1
    assert com1.json()["report"]["skipped_records"] == 1
    assert api_client.get(f"/api/v1/students/{existing_id}").json()["first_name"] == "Original"

    # 2) update_existing policy (both 2082408047 and 2082408048 exist now; add a new 2082408049)
    wb_bytes_upd = _build_xlsx_bytes(
        {
            "Sheet1": [
                ["USN", "First Name", "Last Name", "Branch", "Admission Year", "Semester"],
                ["2082408047", "Updated", "Student", "208", 2024, 4],
                ["2082408049", "BrandNew", "Student", "208", 2024, 4],
            ]
        }
    )
    up2 = api_client.post("/api/v1/student-imports/upload", files={"file": ("upd.xlsx", wb_bytes_upd)})
    id2 = up2.json()["import_id"]
    api_client.post(
        f"/api/v1/student-imports/{id2}/preview",
        json={
            "worksheet_name": "Sheet1",
            "column_mapping": {
                "usn": "USN",
                "first_name": "First Name",
                "last_name": "Last Name",
                "branch": "Branch",
                "admission_year": "Admission Year",
                "semester": "Semester",
            },
        },
    )
    com2 = api_client.post(f"/api/v1/student-imports/{id2}/commit", json={"policy": "update_existing"})
    assert com2.json()["report"]["updated_records"] == 1
    assert com2.json()["report"]["inserted_records"] == 1
    assert com2.json()["report"]["skipped_records"] == 0
    updated_student = api_client.get(f"/api/v1/students/{existing_id}").json()
    assert updated_student["first_name"] == "Updated"
    assert updated_student["semester"] == 4


def test_import_commit_rolls_back_on_database_error(api_client: TestClient) -> None:
    _setup_cse_branch(api_client)
    wb_bytes = _build_xlsx_bytes(
        {
            "Sheet1": [
                ["USN", "First Name", "Last Name", "Branch", "Admission Year"],
                ["2082408077", "Rollback", "Tester", "208", 2024],
            ]
        }
    )
    up = api_client.post("/api/v1/student-imports/upload", files={"file": ("rb.xlsx", wb_bytes)})
    import_id = up.json()["import_id"]
    api_client.post(
        f"/api/v1/student-imports/{import_id}/preview",
        json={
            "worksheet_name": "Sheet1",
            "column_mapping": {
                "usn": "USN",
                "first_name": "First Name",
                "last_name": "Last Name",
                "branch": "Branch",
                "admission_year": "Admission Year",
            },
        },
    )

    from sqlalchemy.exc import SQLAlchemyError

    with patch(
        "app.repositories.student_import_repository.StudentImportRepository.replace_rows",
        side_effect=SQLAlchemyError("simulated commit failure"),
    ):
        resp = api_client.post(f"/api/v1/student-imports/{import_id}/commit", json={"policy": "insert_only"})

    assert resp.status_code == 400
    assert api_client.get("/api/v1/students").json()["total"] == 0
