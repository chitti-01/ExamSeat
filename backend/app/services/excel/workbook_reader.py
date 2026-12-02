"""Safe Excel workbook inspection and row extraction service (.xlsx and .xls)."""

from pathlib import Path
from typing import Any
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
import pandas as pd
from xlrd.biffh import XLRDError

from app.core.exceptions import BadRequestError
from app.schemas.student_import import ColumnMapping, WorksheetInfo

ALLOWED_EXCEL_EXTENSIONS = frozenset({".xlsx", ".xls"})

_MAPPING_ALIASES: dict[str, tuple[str, ...]] = {
    "usn": ("usn", "university seat number", "seat no", "roll no", "reg no", "registration number"),
    "first_name": ("first name", "firstname", "first_name", "given name"),
    "middle_name": ("middle name", "middlename", "middle_name"),
    "last_name": ("last name", "lastname", "last_name", "surname", "family name"),
    "full_name": ("full name", "fullname", "full_name", "student name", "name"),
    "branch": ("branch", "branch code", "branch_code", "department", "dept", "program"),
    "admission_year": ("admission year", "admission_year", "adm year", "batch", "year of admission"),
    "current_academic_year": ("academic year", "current academic year", "current_academic_year", "study year"),
    "semester": ("semester", "sem"),
    "section": ("section", "sec", "division"),
    "email": ("email", "email address", "e-mail", "mail"),
    "phone": ("phone", "phone number", "mobile", "contact", "mobile number"),
}


def validate_excel_upload(filename: str | None, content: bytes, max_size_bytes: int) -> str:
    """Validate uploaded Excel filename, extension, non-emptiness, and size."""
    if not filename or not filename.strip():
        raise BadRequestError("Uploaded file must have a valid filename.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXCEL_EXTENSIONS:
        raise BadRequestError(
            f"Unsupported file format '{ext or 'unknown'}'. Only .xlsx and .xls workbooks are supported."
        )

    if not content:
        raise BadRequestError("Uploaded Excel file is empty.")

    if len(content) > max_size_bytes:
        raise BadRequestError(
            f"File exceeds maximum allowed size of {max_size_bytes // (1024 * 1024)} MB."
        )

    return ext


def _normalize_cell_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, int):
        return str(value)
    text = str(value).strip()
    return text if text != "" else None


def _normalize_header(header: Any, index: int) -> str:
    if header is None or (isinstance(header, float) and pd.isna(header)):
        return f"Column_{index + 1}"
    text = " ".join(str(header).strip().split())
    return text or f"Column_{index + 1}"


def _deduplicate_headers(headers: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    unique: list[str] = []
    for header in headers:
        count = seen.get(header, 0) + 1
        seen[header] = count
        unique.append(header if count == 1 else f"{header} ({count})")
    return unique


def list_worksheets(file_path: Path) -> list[WorksheetInfo]:
    """Read worksheet names and dimensions safely without executing macros."""
    ext = file_path.suffix.lower()
    try:
        if ext == ".xlsx":
            workbook = load_workbook(filename=file_path, read_only=True, data_only=True)
            try:
                infos: list[WorksheetInfo] = []
                for sheet_name in workbook.sheetnames:
                    ws = workbook[sheet_name]
                    row_count = max((ws.max_row or 1) - 1, 0)
                    col_count = ws.max_column or 0
                    infos.append(WorksheetInfo(name=sheet_name, row_count=row_count, column_count=col_count))
                return infos
            finally:
                workbook.close()

        if ext == ".xls":
            excel_file = pd.ExcelFile(file_path, engine="xlrd")
            infos = []
            for sheet_name in excel_file.sheet_names:
                df = excel_file.parse(sheet_name=sheet_name, dtype=object)
                infos.append(
                    WorksheetInfo(
                        name=str(sheet_name),
                        row_count=int(len(df.index)),
                        column_count=int(len(df.columns)),
                    )
                )
            return infos
    except BadRequestError:
        raise
    except (InvalidFileException, BadZipFile, XLRDError, ValueError, KeyError, OSError, EOFError) as exc:
        raise BadRequestError(
            "Unable to read Excel workbook. Ensure the file is a valid, unencrypted .xlsx or .xls workbook.",
            details={"reason": str(exc)},
        ) from exc

    raise BadRequestError(f"Unsupported Excel extension '{ext}'.")


def read_worksheet_rows(
    file_path: Path,
    worksheet_name: str,
) -> tuple[list[str], list[tuple[int, dict[str, Any]]]]:
    """Extract normalized headers and 1-based Excel data rows from a worksheet."""
    ext = file_path.suffix.lower()
    try:
        if ext == ".xlsx":
            workbook = load_workbook(filename=file_path, read_only=True, data_only=True)
            try:
                if worksheet_name not in workbook.sheetnames:
                    raise BadRequestError(f"Worksheet '{worksheet_name}' was not found in workbook.")
                ws = workbook[worksheet_name]
                raw_rows = list(ws.iter_rows(values_only=True))
                if not raw_rows:
                    raise BadRequestError(f"Worksheet '{worksheet_name}' is empty.")

                raw_headers = list(raw_rows[0])
                while raw_headers and raw_headers[-1] is None:
                    raw_headers.pop()
                if not raw_headers:
                    raise BadRequestError(f"Worksheet '{worksheet_name}' does not contain a header row.")

                headers = _deduplicate_headers([_normalize_header(col, idx) for idx, col in enumerate(raw_headers)])
                rows: list[tuple[int, dict[str, Any]]] = []
                for excel_row_idx, raw_row in enumerate(raw_rows[1:], start=2):
                    values = list(raw_row[: len(headers)])
                    while len(values) < len(headers):
                        values.append(None)
                    row_dict = {
                        headers[col_idx]: _normalize_cell_value(values[col_idx])
                        for col_idx in range(len(headers))
                    }
                    if any(val is not None for val in row_dict.values()):
                        rows.append((excel_row_idx, row_dict))
                return headers, rows
            finally:
                workbook.close()

        if ext == ".xls":
            excel_file = pd.ExcelFile(file_path, engine="xlrd")
            if worksheet_name not in excel_file.sheet_names:
                raise BadRequestError(f"Worksheet '{worksheet_name}' was not found in workbook.")
            df = excel_file.parse(sheet_name=worksheet_name, dtype=object)
            headers = _deduplicate_headers([_normalize_header(col, idx) for idx, col in enumerate(df.columns)])
            rows = []
            for idx, series in enumerate(df.to_dict(orient="records"), start=2):
                row_dict = {
                    headers[col_idx]: _normalize_cell_value(val)
                    for col_idx, (_, val) in enumerate(series.items())
                }
                if any(val is not None for val in row_dict.values()):
                    rows.append((idx, row_dict))
            return headers, rows
    except BadRequestError:
        raise
    except (InvalidFileException, BadZipFile, XLRDError, ValueError, KeyError, OSError, EOFError) as exc:
        raise BadRequestError(
            "Unable to parse selected worksheet.",
            details={"worksheet": worksheet_name, "reason": str(exc)},
        ) from exc

    raise BadRequestError(f"Unsupported Excel extension '{ext}'.")


def suggest_column_mapping(columns: list[str]) -> ColumnMapping:
    """Suggest initial column mapping by matching common university header aliases."""
    normalized_lookup = {" ".join(col.strip().lower().replace("_", " ").split()): col for col in columns}
    mapping_kwargs: dict[str, str | None] = {}

    for target_field, aliases in _MAPPING_ALIASES.items():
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

    return ColumnMapping(**mapping_kwargs)
