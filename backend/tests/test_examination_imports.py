"""Tests for guided Excel Examination Student Eligibility imports, policies, rollback, and reports."""

from io import BytesIO
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook
from sqlalchemy.exc import SQLAlchemyError


def _build_xlsx(sheets: dict[str, list[list[object]]]) -> bytes:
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


def _seed_exam_context(api_client: TestClient) -> dict[str, str]:
    cse = api_client.post(
        "/api/v1/branches",
        json={"code": "208", "name": "Computer Science", "display_name": "CSE"},
    ).json()
    ece = api_client.post(
        "/api/v1/branches",
        json={"code": "209", "name": "Electronics", "display_name": "ECE"},
    ).json()

    st1 = api_client.post(
        "/api/v1/students",
        json={
            "usn": "2082408047",
            "first_name": "Aarav",
            "last_name": "Sharma",
            "branch_id": cse["id"],
            "admission_year": 2024,
        },
    ).json()
    st2 = api_client.post(
        "/api/v1/students",
        json={
            "usn": "2082408048",
            "first_name": "Diya",
            "last_name": "Verma",
            "branch_id": cse["id"],
            "admission_year": 2024,
        },
    ).json()
    api_client.post(
        "/api/v1/students",
        json={
            "usn": "2092408010",
            "first_name": "Karan",
            "last_name": "Rao",
            "branch_id": ece["id"],
            "admission_year": 2024,
        },
    )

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
    sess = api_client.post(
        f"/api/v1/examinations/{exam['id']}/sessions",
        json={
            "exam_date": "2026-12-11",
            "session_name": "Forenoon",
            "session_type": "FN",
            "start_time": "09:30:00",
            "end_time": "12:30:00",
        },
    ).json()
    subj = api_client.post(
        "/api/v1/subjects",
        json={"code": "CS301", "name": "Algorithms", "branch_id": cse["id"], "category": "regular"},
    ).json()
    api_client.post(
        f"/api/v1/examinations/{exam['id']}/subjects",
        json={"subject_id": subj["id"], "session_id": sess["id"]},
    )
    # Seed st1 as already eligible so duplicate eligibility detection is tested
    api_client.post(
        "/api/v1/eligibilities",
        json={
            "student_id": st1["id"],
            "examination_id": exam["id"],
            "subject_id": subj["id"],
        },
    )
    return {
        "exam_id": exam["id"],
        "session_id": sess["id"],
        "subject_id": subj["id"],
        "st2_id": st2["id"],
    }


def test_eligibility_excel_validation_unknown_usn_no_student_creation_and_error_report(api_client: TestClient) -> None:
    ctx = _seed_exam_context(api_client)
    master_before = api_client.get("/api/v1/students").json()["total"]

    wb_bytes = _build_xlsx(
        {
            "Notes": [["Ignore"]],
            "Eligible": [
                ["USN", "Student Name", "Branch", "Subject Code", "Remarks"],
                ["2082408048", "Diya Verma", "208", "CS301", "Regular"],
                ["2082408048", "Diya Duplicate", "208", "CS301", "Dup in file"],
                ["2082408047", "Aarav Sharma", "208", "CS301", "Already eligible"],
                ["2082499999", "Ghost Student", "208", "CS301", "Unknown USN"],
                ["2092408010", "Karan Rao", "208", "WRONG999", "Wrong subject"],
            ],
        }
    )

    up = api_client.post(
        "/api/v1/examination-imports/upload",
        data={
            "examination_id": ctx["exam_id"],
            "subject_id": ctx["subject_id"],
            "session_id": ctx["session_id"],
        },
        files={
            "file": (
                "cs301_list.xlsx",
                wb_bytes,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert up.status_code == 201
    import_id = up.json()["import_id"]
    assert len(up.json()["worksheets"]) == 2

    ws_meta = api_client.get(
        f"/api/v1/examination-imports/{import_id}/worksheets",
        params={"worksheet": "Eligible"},
    )
    assert ws_meta.status_code == 200
    suggested = ws_meta.json()["suggested_mapping"]
    assert suggested["usn"] == "USN"
    assert suggested["subject_code"] == "Subject Code"

    prev = api_client.post(
        f"/api/v1/examination-imports/{import_id}/preview",
        json={"worksheet_name": "Eligible", "column_mapping": suggested},
    )
    assert prev.status_code == 200
    summary = prev.json()["summary"]
    assert summary["total_rows"] == 5
    assert summary["unknown_usns"] == 1
    assert summary["duplicate_usns"] == 1
    assert summary["duplicate_eligibility_records"] == 1
    assert summary["subject_mismatches"] == 1

    # Commit with skip_existing -> 1 inserted (Diya), 1 skipped (Aarav), 3 failed
    com = api_client.post(
        f"/api/v1/examination-imports/{import_id}/commit",
        json={"policy": "skip_existing"},
    )
    assert com.status_code == 200
    report = com.json()["report"]
    assert report["inserted_records"] == 1
    assert report["skipped_records"] == 1
    assert report["failed_records"] == 3

    # CRITICAL: Unknown USN must NOT create a Student master record
    master_after = api_client.get("/api/v1/students").json()["total"]
    assert master_after == master_before

    # Verify history & error Excel download
    history = api_client.get("/api/v1/examination-imports", params={"examination_id": ctx["exam_id"]})
    assert history.status_code == 200
    assert history.json()["total"] == 1

    err_xlsx = api_client.get(f"/api/v1/examination-imports/{import_id}/errors", params={"format": "xlsx"})
    assert err_xlsx.status_code == 200
    wb_out = load_workbook(BytesIO(err_xlsx.content))
    assert wb_out.active.max_row == 4  # header + 3 failed rows


def test_eligibility_import_commit_rolls_back_on_db_error(api_client: TestClient) -> None:
    ctx = _seed_exam_context(api_client)
    before_count = api_client.get("/api/v1/eligibilities", params={"examination_id": ctx["exam_id"]}).json()["total"]

    wb_bytes = _build_xlsx(
        {
            "Sheet1": [
                ["USN"],
                ["2082408048"],
            ]
        }
    )
    up = api_client.post(
        "/api/v1/examination-imports/upload",
        data={"examination_id": ctx["exam_id"], "subject_id": ctx["subject_id"]},
        files={"file": ("rb.xlsx", wb_bytes)},
    )
    imp_id = up.json()["import_id"]
    api_client.post(
        f"/api/v1/examination-imports/{imp_id}/preview",
        json={"worksheet_name": "Sheet1", "column_mapping": {"usn": "USN"}},
    )

    with patch(
        "app.repositories.examination_import_repository.ExaminationImportRepository.replace_rows",
        side_effect=SQLAlchemyError("simulated commit error"),
    ):
        resp = api_client.post(
            f"/api/v1/examination-imports/{imp_id}/commit",
            json={"policy": "insert_only"},
        )
    assert resp.status_code == 400
    after_count = api_client.get("/api/v1/eligibilities", params={"examination_id": ctx["exam_id"]}).json()["total"]
    assert after_count == before_count
