"""ReportLab Platypus official PDF seating arrangement report generator."""

from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.allocation import (
    AllocationConflictResponse,
    RoomAllocationViewResponse,
    SeatingAllocationDetailResponse,
    UnallocatedStudentResponse,
)


def _safe(value: Any) -> str:
    if value is None:
        return "—"
    return escape(str(value))


class _NumberedCanvas(canvas.Canvas):
    """Canvas adding institutional page numbers and V-10 template/provisional footer."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._footer_note = kwargs.pop("footer_note", "")
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(total_pages)
            super().showPage()
        super().save()

    def _draw_footer(self, page_count: int) -> None:
        width, _ = self._pagesize
        self.saveState()
        self.setFont("Helvetica", 7.5)
        self.setFillColor(colors.HexColor("#475569"))
        self.drawString(14 * mm, 9 * mm, self._footer_note[:105])
        self.drawRightString(width - 14 * mm, 9 * mm, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()


def _build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ExamTitle",
            parent=base["Heading1"],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#1E3A5F"),
            spaceAfter=2,
        ),
        "subtitle": ParagraphStyle(
            "ExamSubtitle",
            parent=base["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#334155"),
            spaceAfter=6,
        ),
        "section": ParagraphStyle(
            "SectionHeading",
            parent=base["Heading2"],
            fontSize=10.5,
            leading=13,
            textColor=colors.HexColor("#0F172A"),
            spaceBefore=6,
            spaceAfter=4,
        ),
        "cell": ParagraphStyle(
            "CellText",
            parent=base["Normal"],
            fontSize=7.8,
            leading=10,
            textColor=colors.HexColor("#0F172A"),
        ),
        "cell_bold": ParagraphStyle(
            "CellBold",
            parent=base["Normal"],
            fontSize=7.8,
            leading=10,
            fontName="Helvetica-Bold",
            textColor=colors.HexColor("#0F172A"),
        ),
        "provisional": ParagraphStyle(
            "ProvisionalWarn",
            parent=base["Normal"],
            fontSize=8.5,
            leading=11,
            fontName="Helvetica-Bold",
            textColor=colors.HexColor("#92400E"),
        ),
    }


def _header_elements(
    styles: dict[str, ParagraphStyle],
    *,
    institution_name: str,
    report_title: str,
    allocation: SeatingAllocationDetailResponse,
) -> list[Any]:
    elements: list[Any] = [
        Paragraph(_safe(institution_name), styles["title"]),
        Paragraph(
            f"<b>{_safe(report_title)}</b> | {_safe(allocation.examination_code)} — "
            f"{_safe(allocation.examination_name)} | Date: {_safe(allocation.exam_date)} "
            f"({_safe(allocation.session_name)}) | Run: {_safe(allocation.allocation_name)} "
            f"(v{allocation.version_number}, {allocation.status})",
            styles["subtitle"],
        ),
    ]

    if allocation.is_provisional:
        label = allocation.provisional_label or "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED"
        warn_tbl = Table(
            [[Paragraph(f"{_safe(label)} — Subject to University Approval (V-01..V-10).", styles["provisional"])]],
            colWidths=["100%"],
        )
        warn_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF3C7")),
                    ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#D97706")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(warn_tbl)
        elements.append(Spacer(1, 4 * mm))
    return elements


def _styled_table(data: list[list[Any]], col_widths: list[float], repeat_rows: int = 1) -> Table:
    tbl = Table(data, colWidths=col_widths, repeatRows=repeat_rows)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    return tbl


def _render_pdf(
    story: list[Any],
    *,
    orientation: str,
    allocation: SeatingAllocationDetailResponse,
) -> bytes:
    buf = BytesIO()
    pagesize = landscape(A4) if orientation == "landscape" else A4
    doc = SimpleDocTemplate(
        buf,
        pagesize=pagesize,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title=allocation.allocation_name,
    )
    footer_note = (
        f"ExamSeat v{allocation.version_number} ({allocation.status})"
        f"{' | PROVISIONAL (V-10 Template Pending)' if allocation.is_provisional else ''}"
    )
    doc.build(
        story,
        canvasmaker=lambda *a, **kw: _NumberedCanvas(*a, footer_note=footer_note, **kw),
    )
    return buf.getvalue()


def _usable_width(orientation: str) -> float:
    pw, _ = landscape(A4) if orientation == "landscape" else A4
    return pw - 28 * mm


def build_room_seating_pdf(
    *,
    institution_name: str,
    allocation: SeatingAllocationDetailResponse,
    rooms: list[RoomAllocationViewResponse],
    orientation: str = "portrait",
) -> tuple[bytes, int]:
    """Generate A. Room-wise Seating Arrangement PDF displaying benches & seat positions."""
    styles = _build_styles()
    w = _usable_width(orientation)
    story: list[Any] = []
    row_count = 0

    for idx, room in enumerate(rooms):
        if idx > 0:
            story.append(PageBreak())
        story.extend(
            _header_elements(
                styles,
                institution_name=institution_name,
                report_title=f"Room-wise Seating Arrangement — {room.block_code}-{room.room_number}",
                allocation=allocation,
            )
        )
        story.append(
            Paragraph(
                f"Block: <b>{_safe(room.block_name)} ({_safe(room.block_code)})</b> | "
                f"Room: <b>{_safe(room.room_number)}</b> | Floor: {room.floor_number} | "
                f"Capacity: {room.capacity} | Allocated: {room.occupied_seats} | Empty: {room.empty_seats}",
                styles["subtitle"],
            )
        )

        rows: list[list[Any]] = [
            ["Bench", "Seat", "Pos", "USN", "Student Name", "Branch", "Subject", "Elective"]
        ]
        for bench in room.benches:
            for slot in bench.seat_slots:
                row_count += 1
                rows.append(
                    [
                        Paragraph(_safe(bench.bench_number), styles["cell"]),
                        Paragraph(_safe(slot.seat_number), styles["cell"]),
                        Paragraph(_safe(slot.position_label[:1]), styles["cell"]),
                        Paragraph(
                            _safe(slot.student_usn) if slot.is_occupied else ("Disabled" if not slot.seat_is_active else "Empty"),
                            styles["cell_bold"] if slot.is_occupied else styles["cell"],
                        ),
                        Paragraph(_safe(slot.student_full_name) if slot.is_occupied else "—", styles["cell"]),
                        Paragraph(_safe(slot.branch_code) if slot.is_occupied else "—", styles["cell"]),
                        Paragraph(
                            _safe(f"{slot.subject_code} {slot.subject_name or ''}".strip()) if slot.is_occupied else "—",
                            styles["cell"],
                        ),
                        Paragraph(_safe(slot.elective_group_code) if slot.elective_group_code else "Regular", styles["cell"]),
                    ]
                )

        col_widths = [w * 0.08, w * 0.09, w * 0.05, w * 0.14, w * 0.22, w * 0.08, w * 0.22, w * 0.12]
        story.append(_styled_table(rows, col_widths))

    if not rooms:
        story.extend(
            _header_elements(
                styles,
                institution_name=institution_name,
                report_title="Room-wise Seating Arrangement",
                allocation=allocation,
            )
        )
        story.append(Paragraph("No allocated rooms found for the requested scope.", styles["subtitle"]))

    return _render_pdf(story, orientation=orientation, allocation=allocation), row_count


def build_student_slips_pdf(
    *,
    institution_name: str,
    allocation: SeatingAllocationDetailResponse,
    rooms: list[RoomAllocationViewResponse],
    student_id_filter: str | None = None,
    orientation: str = "portrait",
) -> tuple[bytes, int]:
    """Generate B. Student Seating Slips PDF (individual or combined printable slips)."""
    styles = _build_styles()
    w = _usable_width(orientation)
    story: list[Any] = _header_elements(
        styles,
        institution_name=institution_name,
        report_title="Student Examination Seating Slips",
        allocation=allocation,
    )

    slips: list[tuple[RoomAllocationViewResponse, str, Any]] = []
    for room in rooms:
        for bench in room.benches:
            for slot in bench.seat_slots:
                if not slot.is_occupied:
                    continue
                if student_id_filter and str(slot.student_id) != student_id_filter:
                    continue
                slips.append((room, bench.bench_number, slot))

    for idx, (room, bench_number, slot) in enumerate(slips):
        if idx > 0 and idx % 4 == 0:
            story.append(PageBreak())
            story.extend(
                _header_elements(
                    styles,
                    institution_name=institution_name,
                    report_title="Student Examination Seating Slips",
                    allocation=allocation,
                )
            )
        slip_data = [
            [
                Paragraph(f"<b>Student:</b> {_safe(slot.student_full_name)}", styles["cell"]),
                Paragraph(f"<b>USN:</b> {_safe(slot.student_usn)}", styles["cell_bold"]),
            ],
            [
                Paragraph(f"<b>Examination:</b> {_safe(allocation.examination_code)} — {_safe(allocation.examination_name)}", styles["cell"]),
                Paragraph(f"<b>Date / Session:</b> {_safe(allocation.exam_date)} ({_safe(allocation.session_name)})", styles["cell"]),
            ],
            [
                Paragraph(f"<b>Subject:</b> {_safe(slot.subject_code)} — {_safe(slot.subject_name)}", styles["cell"]),
                Paragraph(f"<b>Block / Room:</b> {_safe(room.block_name)} / Room {_safe(room.room_number)}", styles["cell"]),
            ],
            [
                Paragraph(f"<b>Bench:</b> {_safe(bench_number)} | <b>Seat:</b> {_safe(slot.seat_number)}", styles["cell_bold"]),
                Paragraph(f"<b>Status:</b> {_safe(allocation.provisional_label or allocation.status)}", styles["cell"]),
            ],
        ]
        slip_tbl = Table(slip_data, colWidths=[w * 0.52, w * 0.48])
        slip_tbl.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.9, colors.HexColor("#1E3A5F")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(slip_tbl)
        story.append(Spacer(1, 4 * mm))

    if not slips:
        story.append(Paragraph("No assigned student seating slips matched the selected filter.", styles["subtitle"]))

    return _render_pdf(story, orientation=orientation, allocation=allocation), len(slips)


def build_invigilator_report_pdf(
    *,
    institution_name: str,
    allocation: SeatingAllocationDetailResponse,
    rooms: list[RoomAllocationViewResponse],
    orientation: str = "portrait",
) -> tuple[bytes, int]:
    """Generate C. Invigilator Room Chart & Attendance Sheet (no fake signatures)."""
    styles = _build_styles()
    w = _usable_width(orientation)
    story: list[Any] = []
    row_count = 0

    for idx, room in enumerate(rooms):
        if idx > 0:
            story.append(PageBreak())
        story.extend(
            _header_elements(
                styles,
                institution_name=institution_name,
                report_title=f"Invigilator Attendance & Seating Sheet — {room.block_code}-{room.room_number}",
                allocation=allocation,
            )
        )
        subj_dist_str = ", ".join(f"{k}: {v}" for k, v in room.subject_distribution.items()) or "None"
        story.append(
            Paragraph(
                f"Room: <b>{_safe(room.block_code)}-{_safe(room.room_number)}</b> | "
                f"Capacity: {room.capacity} | Assigned Students: {room.occupied_seats} | "
                f"Subjects: {_safe(subj_dist_str)}",
                styles["subtitle"],
            )
        )

        rows: list[list[Any]] = [
            ["#", "Bench / Seat", "USN", "Student Name", "Subject", "Attendance (P/A)", "Student Signature"]
        ]
        seq = 1
        for bench in room.benches:
            for slot in bench.seat_slots:
                if not slot.is_occupied:
                    continue
                row_count += 1
                rows.append(
                    [
                        Paragraph(str(seq), styles["cell"]),
                        Paragraph(_safe(f"{bench.bench_number} / {slot.seat_number}"), styles["cell"]),
                        Paragraph(_safe(slot.student_usn), styles["cell_bold"]),
                        Paragraph(_safe(slot.student_full_name), styles["cell"]),
                        Paragraph(_safe(slot.subject_code), styles["cell"]),
                        Paragraph("", styles["cell"]),
                        Paragraph("", styles["cell"]),
                    ]
                )
                seq += 1

        col_widths = [w * 0.05, w * 0.14, w * 0.15, w * 0.25, w * 0.11, w * 0.14, w * 0.16]
        story.append(_styled_table(rows, col_widths))
        story.append(Spacer(1, 8 * mm))

        sig_tbl = Table(
            [
                [
                    Paragraph("Invigilator Name: ______________________________", styles["subtitle"]),
                    Paragraph("Invigilator Signature & Date: ________________________", styles["subtitle"]),
                ]
            ],
            colWidths=[w * 0.5, w * 0.5],
        )
        story.append(sig_tbl)

    if not rooms:
        story.extend(
            _header_elements(
                styles,
                institution_name=institution_name,
                report_title="Invigilator Attendance & Seating Sheet",
                allocation=allocation,
            )
        )
        story.append(Paragraph("No rooms available for the requested invigilator report.", styles["subtitle"]))

    return _render_pdf(story, orientation=orientation, allocation=allocation), row_count


def build_master_report_pdf(
    *,
    institution_name: str,
    allocation: SeatingAllocationDetailResponse,
    rooms: list[RoomAllocationViewResponse],
    conflicts: list[AllocationConflictResponse],
    orientation: str = "portrait",
) -> tuple[bytes, int]:
    """Generate D. Master Examination Seating Overview PDF."""
    styles = _build_styles()
    w = _usable_width(orientation)
    story: list[Any] = _header_elements(
        styles,
        institution_name=institution_name,
        report_title="Master Examination Seating Report",
        allocation=allocation,
    )

    summary_rows = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "Examination",
            _safe(f"{allocation.examination_code} ({allocation.examination_name})"),
            "Session",
            _safe(f"{allocation.exam_date} · {allocation.session_name}"),
        ],
        [
            "Total Eligible",
            str(allocation.total_students),
            "Allocated Students",
            str(allocation.allocated_students),
        ],
        [
            "Unallocated",
            str(allocation.unallocated_students),
            "Rooms Used / Seats",
            f"{allocation.total_rooms_used} / {allocation.total_available_seats}",
        ],
        [
            "Open Conflicts",
            str(allocation.open_conflict_count),
            "Rule Compliance",
            _safe(allocation.rule_compliance_status),
        ],
    ]
    story.append(_styled_table(summary_rows, [w * 0.2, w * 0.3, w * 0.2, w * 0.3]))
    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph("Room-wise Summary", styles["section"]))
    room_rows: list[list[Any]] = [["Block", "Room", "Capacity", "Occupied", "Empty", "Subjects", "Elective Groups"]]
    for r in rooms:
        room_rows.append(
            [
                _safe(r.block_code),
                _safe(r.room_number),
                str(r.capacity),
                str(r.occupied_seats),
                str(r.empty_seats),
                Paragraph(_safe(", ".join(f"{k}:{v}" for k, v in r.subject_distribution.items()) or "—"), styles["cell"]),
                Paragraph(_safe(", ".join(f"{k}:{v}" for k, v in r.elective_group_distribution.items()) or "—"), styles["cell"]),
            ]
        )
    story.append(_styled_table(room_rows, [w * 0.1, w * 0.1, w * 0.1, w * 0.1, w * 0.1, w * 0.27, w * 0.23]))

    if allocation.elective_groups:
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph("Elective Group Summary", styles["section"]))
        eg_rows: list[list[Any]] = [["Group Code", "Subject", "Eligible", "Assigned", "Overflow", "Policy"]]
        for eg in allocation.elective_groups:
            eg_rows.append(
                [
                    _safe(eg.group_code),
                    _safe(eg.subject_code),
                    str(eg.student_count),
                    str(eg.assigned_count),
                    str(eg.overflow_count),
                    _safe(eg.overflow_policy),
                ]
            )
        story.append(_styled_table(eg_rows, [w * 0.18, w * 0.15, w * 0.12, w * 0.12, w * 0.12, w * 0.31]))

    if conflicts:
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph("Conflicts & Unresolved Policy Notices", styles["section"]))
        c_rows: list[list[Any]] = [["Severity", "Rule", "Code", "Description", "Status"]]
        for c in conflicts[:40]:
            c_rows.append(
                [
                    _safe(c.severity),
                    _safe(c.rule_id),
                    Paragraph(_safe(c.conflict_code), styles["cell"]),
                    Paragraph(_safe(c.message[:180]), styles["cell"]),
                    _safe(c.resolution_status),
                ]
            )
        story.append(_styled_table(c_rows, [w * 0.12, w * 0.08, w * 0.22, w * 0.46, w * 0.12]))

    return _render_pdf(story, orientation=orientation, allocation=allocation), len(rooms)


def build_unallocated_report_pdf(
    *,
    institution_name: str,
    allocation: SeatingAllocationDetailResponse,
    unallocated: list[UnallocatedStudentResponse],
    conflicts: list[AllocationConflictResponse],
    orientation: str = "portrait",
) -> tuple[bytes, int]:
    """Generate E. Unallocated Students Report PDF."""
    styles = _build_styles()
    w = _usable_width(orientation)
    story: list[Any] = _header_elements(
        styles,
        institution_name=institution_name,
        report_title="Unallocated Students & Capacity Exception Report",
        allocation=allocation,
    )

    if not unallocated:
        story.append(Paragraph("All eligible candidates were assigned physical seats (0 unallocated).", styles["subtitle"]))
    else:
        rows: list[list[Any]] = [["USN", "Student Name", "Branch", "Subject", "Elective Group", "Reason"]]
        for u in unallocated:
            rows.append(
                [
                    Paragraph(_safe(u.usn), styles["cell_bold"]),
                    Paragraph(_safe(u.full_name), styles["cell"]),
                    _safe(u.branch_code),
                    _safe(u.subject_code),
                    _safe(u.elective_group_code or "—"),
                    Paragraph(_safe(u.reason), styles["cell"]),
                ]
            )
        story.append(_styled_table(rows, [w * 0.14, w * 0.22, w * 0.09, w * 0.12, w * 0.13, w * 0.30]))

    if conflicts:
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph("Associated Conflicts", styles["section"]))
        c_rows: list[list[Any]] = [["Severity", "Code", "Message"]]
        for c in conflicts[:30]:
            c_rows.append([_safe(c.severity), _safe(c.conflict_code), Paragraph(_safe(c.message), styles["cell"])])
        story.append(_styled_table(c_rows, [w * 0.15, w * 0.25, w * 0.60]))

    return _render_pdf(story, orientation=orientation, allocation=allocation), len(unallocated)
