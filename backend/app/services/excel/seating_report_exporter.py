"""OpenPyXL official Excel workbook exporters for committed seating allocations."""

from collections import defaultdict
from io import BytesIO
import re
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.schemas.allocation import (
    AllocationConflictResponse,
    RoomAllocationViewResponse,
    SeatingAllocationDetailResponse,
    UnallocatedStudentResponse,
)

HEADER_FILL = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)
WARN_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
WARN_FONT = Font(color="92400E", bold=True)
ALT_FILL = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")


def _safe_excel_text(value: Any) -> str:
    """Prevent formula injection when values originate from uploaded spreadsheets/user input."""
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def _sanitize_sheet_title(raw: str, used: set[str]) -> str:
    cleaned = re.sub(r"[\\/*?:\[\]]", "-", raw).strip() or "Sheet"
    base = cleaned[:28]
    candidate = cleaned[:31]
    counter = 1
    while candidate in used:
        candidate = f"{base}_{counter}"[:31]
        counter += 1
    used.add(candidate)
    return candidate


def _style_sheet(
    ws: Worksheet,
    headers: list[str],
    rows: list[list[Any]],
    *,
    allocation: SeatingAllocationDetailResponse,
    institution_name: str,
    text_cols: set[int] = frozenset(),
) -> None:
    """Apply provisional banner, styled bold header, frozen pane, auto-filter, and @ text format on USN columns."""
    start_row = 1
    if allocation.is_provisional:
        label = allocation.provisional_label or "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED"
        ws.append([f"{institution_name} | {label} | {allocation.examination_code} ({allocation.session_name})"])
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(1, len(headers)))
        cell = ws.cell(row=1, column=1)
        cell.fill = WARN_FILL
        cell.font = WARN_FONT
        start_row = 2

    ws.append(headers)
    for cell in ws[start_row]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="left", vertical="center")

    for r_idx, row_vals in enumerate(rows):
        excel_row = start_row + 1 + r_idx
        safe_vals = [_safe_excel_text(v) if isinstance(v, str) else v for v in row_vals]
        ws.append(safe_vals)
        for c_idx in range(1, len(headers) + 1):
            c = ws.cell(row=excel_row, column=c_idx)
            if (c_idx - 1) in text_cols:
                c.number_format = "@"
            if r_idx % 2 == 1:
                c.fill = ALT_FILL

    ws.freeze_panes = f"A{start_row + 1}"
    if headers:
        last_col = ws.cell(row=start_row, column=len(headers)).column_letter
        last_row = max(start_row, start_row + len(rows))
        ws.auto_filter.ref = f"A{start_row}:{last_col}{last_row}"

    for col_idx in range(1, max(1, len(headers)) + 1):
        max_len = 0
        col_letter = get_column_letter(col_idx)
        for row_idx in range(start_row, ws.max_row + 1):
            val_str = str(ws.cell(row=row_idx, column=col_idx).value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 14), 46)


def _save_bytes(wb: Workbook) -> bytes:
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_master_workbook_xlsx(
    *,
    institution_name: str,
    allocation: SeatingAllocationDetailResponse,
    rooms: list[RoomAllocationViewResponse],
    unallocated: list[UnallocatedStudentResponse],
    conflicts: list[AllocationConflictResponse],
) -> tuple[bytes, int]:
    """Generate A. 7-sheet Master Seating Workbook."""
    wb = Workbook()
    used_names: set[str] = set()

    # 1. Examination Summary
    ws1 = wb.active
    ws1.title = _sanitize_sheet_title("Examination Summary", used_names)
    summary_rows = [
        ["Institution", institution_name],
        ["Examination Code", allocation.examination_code],
        ["Examination Name", allocation.examination_name],
        ["Session", f"{allocation.exam_date} · {allocation.session_name}"],
        ["Allocation Run", f"{allocation.allocation_name} (v{allocation.version_number})"],
        ["Workflow Status", allocation.status],
        ["Provisional Flag", allocation.provisional_label or "Confirmed"],
        ["Total Eligible Students", allocation.total_students],
        ["Allocated Students", allocation.allocated_students],
        ["Unallocated Students", allocation.unallocated_students],
        ["Rooms Used", allocation.total_rooms_used],
        ["Available Physical Seats", allocation.total_available_seats],
        ["Open Conflicts", allocation.open_conflict_count],
        ["Created By", allocation.created_by],
        ["Approved By", allocation.approved_by or "Pending"],
        ["Published By", allocation.published_by or "Pending"],
    ]
    _style_sheet(ws1, ["Field", "Value"], summary_rows, allocation=allocation, institution_name=institution_name)

    # 2. Student Allocation (text @ format on USN column 0)
    ws2 = wb.create_sheet(_sanitize_sheet_title("Student Allocation", used_names))
    student_rows: list[list[Any]] = []
    subj_counts: dict[tuple[str, str], int] = defaultdict(int)
    for r in rooms:
        for b in r.benches:
            for s in b.seat_slots:
                if not s.is_occupied:
                    continue
                subj_counts[(s.subject_code or "UNK", s.subject_name or "")] += 1
                student_rows.append(
                    [
                        s.student_usn or "",
                        s.student_full_name or "",
                        s.branch_code or "",
                        s.subject_code or "",
                        s.subject_name or "",
                        s.elective_group_code or "Regular",
                        r.block_code,
                        r.room_number,
                        b.bench_number,
                        s.seat_number,
                        s.assignment_status or "assigned",
                        "Yes" if s.is_manual_override else "No",
                    ]
                )
    _style_sheet(
        ws2,
        ["USN", "Student Name", "Branch", "Subject Code", "Subject Name", "Elective Group", "Block", "Room", "Bench", "Seat", "Status", "Manual Override"],
        student_rows,
        allocation=allocation,
        institution_name=institution_name,
        text_cols={0},
    )

    # 3. Room-wise Allocation
    ws3 = wb.create_sheet(_sanitize_sheet_title("Room-wise Allocation", used_names))
    room_summary_rows = [
        [
            r.block_code,
            r.block_name,
            r.room_number,
            r.floor_number,
            r.capacity,
            r.occupied_seats,
            r.empty_seats,
            ", ".join(f"{k}:{v}" for k, v in r.subject_distribution.items()),
            ", ".join(f"{k}:{v}" for k, v in r.elective_group_distribution.items()),
        ]
        for r in rooms
    ]
    _style_sheet(
        ws3,
        ["Block Code", "Block Name", "Room Number", "Floor", "Capacity", "Occupied", "Empty", "Subjects", "Elective Groups"],
        room_summary_rows,
        allocation=allocation,
        institution_name=institution_name,
    )

    # 4. Subject-wise Summary
    ws4 = wb.create_sheet(_sanitize_sheet_title("Subject-wise Summary", used_names))
    subj_rows = [[code, name, cnt] for (code, name), cnt in sorted(subj_counts.items())]
    _style_sheet(
        ws4,
        ["Subject Code", "Subject Name", "Allocated Count"],
        subj_rows,
        allocation=allocation,
        institution_name=institution_name,
    )

    # 5. Elective Groups
    ws5 = wb.create_sheet(_sanitize_sheet_title("Elective Groups", used_names))
    eg_rows = [
        [
            eg.group_code,
            eg.group_name,
            eg.subject_code,
            eg.student_count,
            eg.assigned_count,
            eg.overflow_count,
            eg.grouping_policy,
            eg.overflow_policy,
            ", ".join(eg.assigned_room_labels),
            eg.conflict_explanation or "",
        ]
        for eg in allocation.elective_groups
    ]
    _style_sheet(
        ws5,
        ["Group Code", "Group Name", "Subject", "Eligible", "Assigned", "Overflow", "Grouping Policy", "Overflow Policy", "Assigned Rooms", "Conflict Explanation"],
        eg_rows,
        allocation=allocation,
        institution_name=institution_name,
    )

    # 6. Unallocated Students
    ws6 = wb.create_sheet(_sanitize_sheet_title("Unallocated Students", used_names))
    unalloc_rows = [
        [
            u.usn,
            u.full_name,
            u.branch_code,
            u.subject_code,
            u.subject_name,
            u.elective_group_code or "",
            u.reason,
        ]
        for u in unallocated
    ]
    _style_sheet(
        ws6,
        ["USN", "Student Name", "Branch", "Subject Code", "Subject Name", "Elective Group", "Reason"],
        unalloc_rows,
        allocation=allocation,
        institution_name=institution_name,
        text_cols={0},
    )

    # 7. Conflict Report
    ws7 = wb.create_sheet(_sanitize_sheet_title("Conflict Report", used_names))
    conf_rows = [
        [
            c.severity,
            c.rule_id or "",
            c.conflict_code,
            c.message,
            c.recommended_resolution or "",
            c.resolution_status,
            c.resolution_notes or "",
        ]
        for c in conflicts
    ]
    _style_sheet(
        ws7,
        ["Severity", "Rule ID", "Code", "Message", "Recommended Resolution", "Status", "Notes"],
        conf_rows,
        allocation=allocation,
        institution_name=institution_name,
    )

    return _save_bytes(wb), len(student_rows)


def build_room_workbook_xlsx(
    *,
    institution_name: str,
    allocation: SeatingAllocationDetailResponse,
    rooms: list[RoomAllocationViewResponse],
) -> tuple[bytes, int]:
    """Generate B. Room-wise Workbook (one dedicated worksheet per room)."""
    wb = Workbook()
    used_names: set[str] = set()
    total_rows = 0

    for idx, room in enumerate(rooms):
        ws = wb.active if idx == 0 else wb.create_sheet()
        ws.title = _sanitize_sheet_title(f"{room.block_code}-{room.room_number}", used_names)
        rows: list[list[Any]] = []
        for bench in room.benches:
            for slot in bench.seat_slots:
                rows.append(
                    [
                        room.block_code,
                        room.room_number,
                        bench.bench_number,
                        slot.seat_number,
                        slot.position_label,
                        slot.student_full_name or ("Disabled" if not slot.seat_is_active else "Empty"),
                        slot.student_usn or "",
                        slot.subject_code or "",
                        slot.elective_group_code or ("Regular" if slot.is_occupied else ""),
                    ]
                )
        total_rows += len(rows)
        _style_sheet(
            ws,
            ["Block", "Room", "Bench", "Physical Seat", "Position", "Student Name", "USN", "Subject", "Elective Group"],
            rows,
            allocation=allocation,
            institution_name=institution_name,
            text_cols={6},
        )

    if not rooms:
        ws = wb.active
        ws.title = "Rooms"
        _style_sheet(
            ws,
            ["Block", "Room", "Bench", "Physical Seat", "Position", "Student Name", "USN", "Subject", "Elective Group"],
            [],
            allocation=allocation,
            institution_name=institution_name,
        )

    return _save_bytes(wb), total_rows


def build_student_report_xlsx(
    *,
    institution_name: str,
    allocation: SeatingAllocationDetailResponse,
    rooms: list[RoomAllocationViewResponse],
) -> tuple[bytes, int]:
    """Generate C. Flat Student-wise Seating Report Workbook."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Student_Seating_List"
    rows: list[list[Any]] = []

    for room in rooms:
        for bench in room.benches:
            for slot in bench.seat_slots:
                if not slot.is_occupied:
                    continue
                rows.append(
                    [
                        slot.student_full_name or "",
                        slot.student_usn or "",
                        slot.branch_code or "",
                        f"{slot.subject_code or ''} - {slot.subject_name or ''}",
                        str(allocation.exam_date),
                        allocation.session_name,
                        room.block_code,
                        room.room_number,
                        bench.bench_number,
                        slot.seat_number,
                    ]
                )

    rows.sort(key=lambda item: (str(item[1]), str(item[6]), str(item[7])))
    _style_sheet(
        ws,
        ["Student Name", "USN", "Branch", "Subject", "Exam Date", "Session", "Block", "Room", "Bench", "Seat"],
        rows,
        allocation=allocation,
        institution_name=institution_name,
        text_cols={1},
    )
    return _save_bytes(wb), len(rows)


def build_invigilator_workbook_xlsx(
    *,
    institution_name: str,
    allocation: SeatingAllocationDetailResponse,
    rooms: list[RoomAllocationViewResponse],
) -> tuple[bytes, int]:
    """Generate D. Invigilator Room Attendance & Signature Workbook."""
    wb = Workbook()
    used_names: set[str] = set()
    total_rows = 0

    for idx, room in enumerate(rooms):
        ws = wb.active if idx == 0 else wb.create_sheet()
        ws.title = _sanitize_sheet_title(f"Inv_{room.block_code}-{room.room_number}", used_names)
        rows: list[list[Any]] = []
        for bench in room.benches:
            for slot in bench.seat_slots:
                if not slot.is_occupied:
                    continue
                total_rows += 1
                rows.append(
                    [
                        f"{room.block_code}-{room.room_number}",
                        bench.bench_number,
                        slot.seat_number,
                        slot.student_usn or "",
                        slot.student_full_name or "",
                        slot.subject_code or "",
                        "",
                        "",
                        "",
                    ]
                )
        _style_sheet(
            ws,
            ["Room", "Bench", "Seat", "USN", "Student Name", "Subject", "Attendance (P/A)", "Student Signature", "Invigilator Initials"],
            rows,
            allocation=allocation,
            institution_name=institution_name,
            text_cols={3},
        )

    if not rooms:
        ws = wb.active
        ws.title = "Invigilator_Sheets"
        _style_sheet(
            ws,
            ["Room", "Bench", "Seat", "USN", "Student Name", "Subject", "Attendance (P/A)", "Student Signature", "Invigilator Initials"],
            [],
            allocation=allocation,
            institution_name=institution_name,
        )

    return _save_bytes(wb), total_rows
