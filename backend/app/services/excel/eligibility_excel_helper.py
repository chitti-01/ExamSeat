"""Excel column suggestion and failed-row report generator for Examination Eligibility imports."""

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from app.models.examination_import import ExaminationImportRow
from app.schemas.examination_import import EligibilityColumnMapping

_ELIGIBILITY_MAPPING_ALIASES: dict[str, tuple[str, ...]] = {
    "usn": ("usn", "university seat number", "seat no", "roll no", "reg no", "registration number"),
    "student_name": ("student name", "full name", "fullname", "name"),
    "branch": ("branch", "branch code", "branch_code", "department", "dept", "program"),
    "subject_code": ("subject code", "subject_code", "sub code", "course code", "subject"),
    "eligibility_status": ("eligibility status", "eligibility", "status"),
    "remarks": ("remarks", "note", "notes", "reason", "comment"),
}


def suggest_eligibility_column_mapping(columns: list[str]) -> EligibilityColumnMapping:
    """Suggest initial column mapping for examination student eligibility sheets."""
    normalized_lookup = {" ".join(col.strip().lower().replace("_", " ").split()): col for col in columns}
    mapping_kwargs: dict[str, str | None] = {}

    for target_field, aliases in _ELIGIBILITY_MAPPING_ALIASES.items():
        matched_col: str | None = None
        for alias in aliases:
            if alias in normalized_lookup:
                matched_col = normalized_lookup[alias]
                break
        if matched_col is None:
            for norm_col, original_col in normalized_lookup.items():
                if any(alias == norm_col or alias in norm_col for alias in aliases):
                    matched_col = original_col
                    break
        mapping_kwargs[target_field] = matched_col

    return EligibilityColumnMapping(**mapping_kwargs)


def build_eligibility_failed_rows_workbook(rows: list[ExaminationImportRow]) -> bytes:
    """Generate an .xlsx workbook containing failed/rejected eligibility import rows."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Failed_Eligibility_Rows"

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
        "Rejection Reasons",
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
