"""Official ReportLab PDF (5 types) and OpenPyXL Excel (4 types) generation and security tests."""

from io import BytesIO
import uuid

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.models.student import Student
from tests.test_allocation_api_and_manual import _seed_api_fixture


PDF_TYPES = [
    ("room_seating_pdf", "landscape"),
    ("student_slips_pdf", "portrait"),
    ("invigilator_report_pdf", "portrait"),
    ("master_report_pdf", "landscape"),
    ("unallocated_report_pdf", "portrait"),
]

XLSX_TYPES = [
    "master_workbook_xlsx",
    "room_workbook_xlsx",
    "student_report_xlsx",
    "invigilator_workbook_xlsx",
]


def test_generate_and_download_all_pdf_and_excel_reports(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seeded = _seed_api_fixture(db_session)
    # Add formula-injection risk name on Student One to verify Excel sanitization
    st1 = db_session.query(Student).filter(Student.id == uuid.UUID(str(seeded["st1_id"]))).first()
    if st1 is not None:
        st1.full_name = "=CMD('calc')"
        db_session.commit()

    alloc_res = api_client.post(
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
    assert alloc_res.status_code == 201, alloc_res.text
    alloc_id = alloc_res.json()["id"]

    # 1. Generate & download all 5 official PDF types
    for report_type, orientation in PDF_TYPES:
        gen = api_client.post(
            "/api/v1/reports/generate",
            json={
                "allocation_id": alloc_id,
                "report_type": report_type,
                "orientation": orientation,
            },
        )
        assert gen.status_code == 201, f"{report_type} failed: {gen.text}"
        meta = gen.json()
        assert meta["file_format"] == "pdf"
        assert meta["is_provisional"] is True
        assert meta["file_size_bytes"] > 500

        dl = api_client.get(f"/api/v1/reports/{meta['id']}/download")
        assert dl.status_code == 200
        assert dl.headers["content-type"].startswith("application/pdf")
        assert dl.content.startswith(b"%PDF")

    # 2. Generate & download all 4 official Excel workbooks
    for report_type in XLSX_TYPES:
        gen = api_client.post(
            "/api/v1/reports/generate",
            json={
                "allocation_id": alloc_id,
                "report_type": report_type,
            },
        )
        assert gen.status_code == 201, f"{report_type} failed: {gen.text}"
        meta = gen.json()
        assert meta["file_format"] == "xlsx"
        assert meta["is_provisional"] is True

        dl = api_client.get(f"/api/v1/reports/{meta['id']}/download")
        assert dl.status_code == 200
        wb = load_workbook(filename=BytesIO(dl.content))
        assert len(wb.sheetnames) >= 1

        if report_type == "master_workbook_xlsx":
            assert "Student Allocation" in wb.sheetnames
            ws = wb["Student Allocation"]
            # Row 1 = Provisional banner, Row 2 = Header, Row 3+ = Data
            usn_cells = [ws.cell(row=r, column=1) for r in range(3, ws.max_row + 1)]
            name_cells = [ws.cell(row=r, column=2).value for r in range(3, ws.max_row + 1)]
            assert any(c.number_format == "@" for c in usn_cells)
            assert any(isinstance(v, str) and v.startswith("'=CMD") for v in name_cells)

    # 3. Verify reports listing filter & pagination + audit event creation
    listed = api_client.get(f"/api/v1/reports?allocation_id={alloc_id}&file_format=pdf")
    assert listed.status_code == 200
    assert listed.json()["total"] == len(PDF_TYPES)

    audits = api_client.get("/api/v1/audit-logs?action=REPORT_GENERATED")
    assert audits.status_code == 200
    assert audits.json()["total"] >= len(PDF_TYPES) + len(XLSX_TYPES)
