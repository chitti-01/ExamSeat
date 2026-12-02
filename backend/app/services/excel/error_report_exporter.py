"""OpenPyXL exporter for failed/invalid student import rows."""

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from app.models.student_import import StudentImportRow


def build_failed_rows_workbook(rows: list[StudentImportRow]) -> bytes:
    """Generate an .xlsx workbook containing failed or invalid import rows."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Failed_Import_Rows"

    raw_keys: list[str] = []
    seen_keys: set[str] = set()
    for row in rows:
        for key in row.raw_data.keys():
            if key not in seen_keys:
                seen_keys.add(key)
                raw_keys.append(key)

    headers = [
        "Row Number",
        "Normalized USN",
        "Status",
        "Action Taken",
        "Validation Errors",
        "Warnings",
        *raw_keys,
    ]
    sheet.append(headers)

    header_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in sheet[1]:
        cell.fill = header_fill
        cell.font = header_font

    for row in rows:
        errors_text = "; ".join(row.validation_errors) if row.validation_errors else ""
        warnings_text = "; ".join(row.warnings) if row.warnings else ""
        sheet.append(
            [
                row.row_number,
                row.normalized_usn or "",
                row.status,
                row.action_taken or "",
                errors_text,
                warnings_text,
                *[row.raw_data.get(key, "") for key in raw_keys],
            ]
        )

    for col in sheet.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=12)
        sheet.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 14), 48)

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
