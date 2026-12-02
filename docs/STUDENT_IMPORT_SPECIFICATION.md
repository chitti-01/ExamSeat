# ExamSeat — Guided Student Excel Import Specification

## 1. Overview

The Student Import workflow converts university Excel rosters (`.xlsx` and `.xls`) into validated, reusable `students` records through an auditable 6-stage backend pipeline (7 steps in the frontend wizard).

**Key Guarantees:**
- Existing database students are **never silently overwritten**.
- Malformed, empty, oversized, or unsupported files are rejected safely with HTTP `400`.
- Commit executes inside a single SQLAlchemy transaction with automatic rollback on unexpected database errors.
- Every row's outcome (`inserted`, `updated`, `skipped`, `failed`) and validation errors/warnings are persisted in `student_import_rows`.

---

## 2. Supported Formats & Limits

| Property | Default / Behavior | Configurable Via |
| --- | --- | --- |
| Supported extensions | `.xlsx` (`openpyxl` read-only mode), `.xls` (`pandas` + `xlrd`) | `ALLOWED_EXCEL_EXTENSIONS` |
| Max upload size | `10 MB` | `IMPORT_MAX_FILE_SIZE_MB` |
| Temporary upload directory | `backend/tmp/imports` (gitignored) | `IMPORT_TEMP_DIR` |

---

## 3. Guided Workflow & API Endpoints

### Step 1 — Upload (`POST /api/v1/student-imports/upload`)
- Validates filename, extension (`.xlsx`/`.xls`), non-empty bytes, and size limit.
- Stores temporary workbook under `IMPORT_TEMP_DIR/<import_id><ext>`.
- Inspects worksheet names and row/column counts (protects against corrupt ZIP/BIFF files).
- Creates `StudentImport` record with `status = "uploaded"`.

### Step 2 — Worksheet Selection (`GET /api/v1/student-imports/{import_id}/worksheets?worksheet=...`)
- Lists available worksheets.
- When `worksheet` is specified (or automatically when a workbook has 1 worksheet), extracts normalized headers, up to 5 sample rows, and a best-effort `suggested_mapping` across common header aliases.

### Step 3 — Column Mapping
Supports mapping Excel columns to:
- `usn` *(mandatory)*
- `first_name`, `middle_name`, `last_name`, `full_name` *(either `full_name` or `first_name` + `last_name` required)*
- `branch` *(optional if USN unambiguously extracts a registered branch code; otherwise required)*
- `admission_year` *(optional if USN unambiguously extracts admission year; otherwise required)*
- `current_academic_year`, `semester`, `section`, `email`, `phone` *(optional)*

### Step 4 & 5 — Preview & Manual Validation Corrections (`POST /api/v1/student-imports/{import_id}/preview`)
Validates every non-empty row and returns summary counters:
- `total_rows`
- `valid_records` (`valid_new` + `valid_existing`)
- `invalid_records` (`invalid` + `duplicate_usns`)
- `duplicate_usns` (duplicate normalized USNs within the same worksheet)
- `existing_database_records` (USNs already present in `students`)
- `missing_mandatory_fields`
- `unknown_branch_codes`
- `usn_parsing_warnings`

Supports optional `row_overrides` so operators can correct USNs, names, branch codes, or admission years prior to commit without editing the original Excel file.

### Step 6 — Confirmation & Commit (`POST /api/v1/student-imports/{import_id}/commit`)
Requires one explicit conflict policy (`policy`):
1. **`insert_only`**: Inserts `valid_new` rows; marks existing DB USNs as `failed` (never overwrites).
2. **`update_existing`**: Inserts `valid_new` rows; updates existing DB student records with mapped/overridden values and marks `updated`.
3. **`skip_existing`**: Inserts `valid_new` rows; leaves existing DB student records untouched and marks `skipped`.

All invalid or in-file duplicate rows are always recorded as `failed`.

### Step 7 — Import Report & Error Export
- `GET /api/v1/student-imports/{import_id}`: Full batch status, counts, and row audit list.
- `GET /api/v1/student-imports/{import_id}/errors?format=json`: Failed/invalid rows JSON.
- `GET /api/v1/student-imports/{import_id}/errors?format=xlsx`: Downloadable styled OpenPyXL workbook containing row numbers, USNs, statuses, validation errors, warnings, and original Excel columns.
