"""Guided Student Excel import service: upload, worksheet inspect, preview, commit, and error reporting."""

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import uuid

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.models.branch import Branch
from app.models.student import Student
from app.models.student_import import StudentImport, StudentImportRow
from app.repositories.branch_repository import BranchRepository
from app.repositories.student_import_repository import StudentImportRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.student_import import (
    ColumnMapping,
    ImportCommitRequest,
    ImportCommitResponse,
    ImportDetailResponse,
    ImportErrorsResponse,
    ImportPreviewRequest,
    ImportPreviewResponse,
    ImportPreviewRowResponse,
    ImportPreviewSummary,
    ImportReportSummary,
    ImportUploadResponse,
    RowOverride,
    WorksheetsResponse,
)
from app.services.excel.error_report_exporter import build_failed_rows_workbook
from app.services.excel.workbook_reader import (
    list_worksheets,
    read_worksheet_rows,
    suggest_column_mapping,
    validate_excel_upload,
)
from app.services.usn_parser import UsnParserService, load_usn_patterns, normalize_usn


def _split_full_name(full_name: str) -> tuple[str, str | None, str]:
    parts = [part for part in full_name.strip().split() if part]
    if len(parts) == 1:
        return parts[0], None, parts[0]
    if len(parts) == 2:
        return parts[0], None, parts[1]
    return parts[0], " ".join(parts[1:-1]), parts[-1]


def _parse_optional_int(raw: Any, field_label: str, min_val: int, max_val: int, errors: list[str]) -> int | None:
    if raw is None or str(raw).strip() == "":
        return None
    try:
        value = int(float(str(raw).strip()))
    except ValueError:
        errors.append(f"{field_label} '{raw}' is not a valid integer.")
        return None
    if value < min_val or value > max_val:
        errors.append(f"{field_label} '{value}' must be between {min_val} and {max_val}.")
        return None
    return value


class StudentImportService:
    """Orchestrates the multi-step guided Excel student import workflow."""

    def __init__(
        self,
        import_repo: StudentImportRepository | None = None,
        student_repo: StudentRepository | None = None,
        branch_repo: BranchRepository | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._import_repo = import_repo or StudentImportRepository()
        self._student_repo = student_repo or StudentRepository()
        self._branch_repo = branch_repo or BranchRepository()
        self._settings = settings or get_settings()
        self._usn_parser = UsnParserService(load_usn_patterns(self._settings.usn_patterns_json))

    def _get_import_or_404(self, session: Session, import_id: uuid.UUID) -> StudentImport:
        student_import = self._import_repo.get_by_id(session, import_id)
        if student_import is None:
            raise ResourceNotFoundError(
                f"Student import '{import_id}' was not found.",
                details={"import_id": str(import_id)},
            )
        return student_import

    def _get_workbook_path(self, student_import: StudentImport) -> Path:
        path = Path(student_import.stored_file_path)
        if not path.exists():
            raise ResourceNotFoundError(
                "Uploaded workbook file is no longer available in temporary storage.",
                details={"import_id": str(student_import.id)},
            )
        return path

    def upload_workbook(
        self,
        session: Session,
        *,
        filename: str | None,
        content: bytes,
    ) -> ImportUploadResponse:
        max_bytes = self._settings.import_max_file_size_mb * 1024 * 1024
        ext = validate_excel_upload(filename, content, max_bytes)

        temp_dir = Path(self._settings.import_temp_dir)
        temp_dir.mkdir(parents=True, exist_ok=True)
        import_id = uuid.uuid4()
        stored_path = temp_dir / f"{import_id}{ext}"
        stored_path.write_bytes(content)

        try:
            worksheets = list_worksheets(stored_path)
        except Exception:
            stored_path.unlink(missing_ok=True)
            raise

        student_import = StudentImport(
            id=import_id,
            original_filename=Path(filename or "upload.xlsx").name,
            stored_file_path=str(stored_path.resolve()),
            file_size_bytes=len(content),
            status="uploaded",
            summary_metadata={"worksheets": [ws.model_dump() for ws in worksheets]},
        )
        created = self._import_repo.create_import(session, student_import)
        session.commit()

        return ImportUploadResponse(
            import_id=created.id,
            original_filename=created.original_filename,
            file_size_bytes=created.file_size_bytes,
            status=created.status,
            worksheets=worksheets,
            created_at=created.created_at,
        )

    def get_worksheets(
        self,
        session: Session,
        import_id: uuid.UUID,
        *,
        worksheet_name: str | None = None,
    ) -> WorksheetsResponse:
        student_import = self._get_import_or_404(session, import_id)
        file_path = self._get_workbook_path(student_import)
        worksheets = list_worksheets(file_path)

        columns: list[str] = []
        sample_rows: list[dict[str, Any]] = []
        suggested_mapping: ColumnMapping | None = None

        target_sheet = worksheet_name or (worksheets[0].name if len(worksheets) == 1 else None)
        if target_sheet:
            columns, rows = read_worksheet_rows(file_path, target_sheet)
            sample_rows = [row_dict for _, row_dict in rows[:5]]
            suggested_mapping = suggest_column_mapping(columns)

        return WorksheetsResponse(
            import_id=student_import.id,
            original_filename=student_import.original_filename,
            worksheets=worksheets,
            selected_worksheet=target_sheet,
            columns=columns,
            sample_rows=sample_rows,
            suggested_mapping=suggested_mapping,
        )

    def _validate_rows(
        self,
        session: Session,
        raw_rows: list[tuple[int, dict[str, Any]]],
        mapping: ColumnMapping,
        overrides_by_row: dict[int, RowOverride],
    ) -> tuple[list[StudentImportRow], ImportPreviewSummary, dict[str, Branch]]:
        branches = self._branch_repo.list_all(session)
        branches_by_code: dict[str, Branch] = {b.code.upper(): b for b in branches}
        branches_by_name: dict[str, Branch] = {b.name.strip().upper(): b for b in branches}
        branches_by_display: dict[str, Branch] = {b.display_name.strip().upper(): b for b in branches}
        known_codes = set(branches_by_code.keys())

        def _extract(raw_row: dict[str, Any], col_name: str | None) -> Any:
            if not col_name:
                return None
            return raw_row.get(col_name)

        # First pass: determine normalized USNs to count in-file duplicates accurately.
        extracted_usns: list[str] = []
        for row_num, raw_dict in raw_rows:
            override = overrides_by_row.get(row_num)
            raw_usn = override.usn if override and override.usn is not None else _extract(raw_dict, mapping.usn)
            norm = normalize_usn(str(raw_usn)) if raw_usn is not None else ""
            if norm:
                extracted_usns.append(norm)

        usn_counts = Counter(extracted_usns)
        existing_students = self._student_repo.get_by_usns(session, list(usn_counts.keys()))

        seen_usns: set[str] = set()
        built_rows: list[StudentImportRow] = []

        valid_records = 0
        invalid_records = 0
        duplicate_usns = 0
        existing_database_records = 0
        missing_mandatory_fields = 0
        unknown_branch_codes = 0
        usn_parsing_warnings = 0

        for row_num, raw_dict in raw_rows:
            override = overrides_by_row.get(row_num)
            errors: list[str] = []
            warnings: list[str] = []
            had_missing_mandatory = False
            had_unknown_branch = False

            raw_usn = override.usn if override and override.usn is not None else _extract(raw_dict, mapping.usn)
            norm_usn = normalize_usn(str(raw_usn)) if raw_usn is not None else ""
            if not norm_usn:
                errors.append("Missing mandatory field: USN.")
                had_missing_mandatory = True

            # Parse USN via configurable parser (never silently invent unknown values).
            parse_result = self._usn_parser.parse(norm_usn, known_codes) if norm_usn else None
            if parse_result:
                warnings.extend(parse_result.warnings)
                if parse_result.warnings:
                    usn_parsing_warnings += 1

            # Resolve name fields
            first_name = (
                override.first_name
                if override and override.first_name is not None
                else _extract(raw_dict, mapping.first_name)
            )
            middle_name = (
                override.middle_name
                if override and override.middle_name is not None
                else _extract(raw_dict, mapping.middle_name)
            )
            last_name = (
                override.last_name
                if override and override.last_name is not None
                else _extract(raw_dict, mapping.last_name)
            )
            full_name = (
                override.full_name
                if override and override.full_name is not None
                else _extract(raw_dict, mapping.full_name)
            )

            first_str = " ".join(str(first_name).strip().split()) if first_name else ""
            middle_str = " ".join(str(middle_name).strip().split()) if middle_name else None
            last_str = " ".join(str(last_name).strip().split()) if last_name else ""
            full_str = " ".join(str(full_name).strip().split()) if full_name else ""

            if (not first_str or not last_str) and full_str:
                split_first, split_middle, split_last = _split_full_name(full_str)
                first_str = first_str or split_first
                middle_str = middle_str or split_middle
                last_str = last_str or split_last

            if not full_str and (first_str or last_str):
                parts = [first_str, middle_str, last_str]
                full_str = " ".join(part for part in parts if part)

            if not first_str or not last_str or not full_str:
                errors.append("Missing mandatory student name (first/last name or full name).")
                had_missing_mandatory = True

            # Resolve Branch: explicit override -> mapped Excel branch column -> recognized USN branch code
            explicit_branch_val = (
                override.branch_code
                if override and override.branch_code is not None
                else _extract(raw_dict, mapping.branch)
            )
            resolved_branch: Branch | None = None
            if explicit_branch_val is not None and str(explicit_branch_val).strip():
                branch_key = " ".join(str(explicit_branch_val).strip().upper().split())
                resolved_branch = (
                    branches_by_code.get(branch_key)
                    or branches_by_name.get(branch_key)
                    or branches_by_display.get(branch_key)
                )
                if resolved_branch is None:
                    errors.append(f"Unknown branch code or name: '{explicit_branch_val}'.")
                    had_unknown_branch = True
            elif parse_result and parse_result.branch_code:
                resolved_branch = branches_by_code.get(parse_result.branch_code)
                if resolved_branch is None:
                    errors.append(
                        f"Unknown branch code '{parse_result.branch_code}' extracted from USN; "
                        "register the branch or specify branch manually."
                    )
                    had_unknown_branch = True
            else:
                errors.append("Branch is required and could not be verified from USN.")
                had_missing_mandatory = True

            if resolved_branch and not resolved_branch.is_active:
                warnings.append(f"Branch '{resolved_branch.code}' is currently marked inactive.")

            # Resolve Admission Year: explicit override -> mapped Excel column -> unambiguous USN year
            raw_adm_year = (
                override.admission_year
                if override and override.admission_year is not None
                else _extract(raw_dict, mapping.admission_year)
            )
            admission_year = _parse_optional_int(raw_adm_year, "Admission year", 1990, 2100, errors)
            if admission_year is None and raw_adm_year is None:
                if parse_result and parse_result.admission_year is not None and not parse_result.is_ambiguous:
                    admission_year = parse_result.admission_year
                else:
                    errors.append("Admission year is required and could not be unambiguously parsed from USN.")
                    had_missing_mandatory = True

            # Optional numeric/text fields
            raw_acad_year = (
                override.current_academic_year
                if override and override.current_academic_year is not None
                else _extract(raw_dict, mapping.current_academic_year)
            )
            current_academic_year = _parse_optional_int(
                raw_acad_year, "Current academic year", 1, 10, errors
            )

            raw_semester = (
                override.semester
                if override and override.semester is not None
                else _extract(raw_dict, mapping.semester)
            )
            semester = _parse_optional_int(raw_semester, "Semester", 1, 16, errors)

            raw_section = (
                override.section
                if override and override.section is not None
                else _extract(raw_dict, mapping.section)
            )
            section = str(raw_section).strip().upper()[:16] if raw_section else None

            raw_email = (
                override.email
                if override and override.email is not None
                else _extract(raw_dict, mapping.email)
            )
            email: str | None = None
            if raw_email is not None and str(raw_email).strip():
                email_candidate = str(raw_email).strip().lower()
                if "@" not in email_candidate:
                    errors.append(f"Invalid email address '{raw_email}'.")
                else:
                    email = email_candidate

            raw_phone = (
                override.phone
                if override and override.phone is not None
                else _extract(raw_dict, mapping.phone)
            )
            phone = str(raw_phone).strip()[:32] if raw_phone else None

            # Duplicate check inside the same worksheet
            is_duplicate_in_file = False
            if norm_usn:
                if norm_usn in seen_usns:
                    is_duplicate_in_file = True
                    errors.append(f"Duplicate USN '{norm_usn}' in uploaded worksheet.")
                else:
                    seen_usns.add(norm_usn)

            existing_student = existing_students.get(norm_usn) if norm_usn else None

            if is_duplicate_in_file:
                row_status = "duplicate_in_file"
                duplicate_usns += 1
                invalid_records += 1
            elif errors:
                row_status = "invalid"
                invalid_records += 1
            elif existing_student is not None:
                row_status = "valid_existing"
                existing_database_records += 1
                valid_records += 1
            else:
                row_status = "valid_new"
                valid_records += 1

            if had_missing_mandatory:
                missing_mandatory_fields += 1
            if had_unknown_branch:
                unknown_branch_codes += 1

            normalized_data = (
                {
                    "usn": norm_usn,
                    "first_name": first_str,
                    "middle_name": middle_str,
                    "last_name": last_str,
                    "full_name": full_str,
                    "branch_id": str(resolved_branch.id) if resolved_branch else None,
                    "branch_code": resolved_branch.code if resolved_branch else None,
                    "admission_year": admission_year,
                    "current_academic_year": current_academic_year,
                    "semester": semester,
                    "section": section,
                    "email": email,
                    "phone": phone,
                }
                if not errors
                else None
            )

            built_rows.append(
                StudentImportRow(
                    row_number=row_num,
                    raw_data=raw_dict,
                    normalized_data=normalized_data,
                    normalized_usn=norm_usn or None,
                    status=row_status,
                    action_taken=None,
                    validation_errors=errors,
                    warnings=warnings,
                    student_id=existing_student.id if existing_student else None,
                )
            )

        summary = ImportPreviewSummary(
            total_rows=len(built_rows),
            valid_records=valid_records,
            invalid_records=invalid_records,
            duplicate_usns=duplicate_usns,
            existing_database_records=existing_database_records,
            missing_mandatory_fields=missing_mandatory_fields,
            unknown_branch_codes=unknown_branch_codes,
            usn_parsing_warnings=usn_parsing_warnings,
        )
        return built_rows, summary, branches_by_code

    def preview_import(
        self,
        session: Session,
        import_id: uuid.UUID,
        payload: ImportPreviewRequest,
    ) -> ImportPreviewResponse:
        student_import = self._get_import_or_404(session, import_id)
        if student_import.status == "committed":
            raise BadRequestError("Import batch has already been committed.")

        file_path = self._get_workbook_path(student_import)
        _, raw_rows = read_worksheet_rows(file_path, payload.worksheet_name)
        if not raw_rows:
            raise BadRequestError(f"Worksheet '{payload.worksheet_name}' contains no data rows.")

        overrides_by_row = {override.row_number: override for override in payload.row_overrides}
        built_rows, summary, _ = self._validate_rows(session, raw_rows, payload.column_mapping, overrides_by_row)
        for row in built_rows:
            row.import_id = student_import.id

        stored_rows = self._import_repo.replace_rows(session, student_import.id, built_rows)

        student_import.selected_worksheet = payload.worksheet_name
        student_import.column_mapping = payload.column_mapping.model_dump()
        student_import.status = "previewed"
        student_import.total_rows = summary.total_rows
        student_import.valid_rows = summary.valid_records
        student_import.invalid_rows = summary.invalid_records
        student_import.duplicate_rows = summary.duplicate_usns
        student_import.existing_rows = summary.existing_database_records
        student_import.warning_count = sum(len(row.warnings) for row in stored_rows)
        student_import.summary_metadata = {
            **(student_import.summary_metadata or {}),
            "preview_summary": summary.model_dump(),
            "row_overrides": [override.model_dump() for override in payload.row_overrides],
        }
        self._import_repo.update_import(session, student_import)
        session.commit()

        return ImportPreviewResponse(
            import_id=student_import.id,
            selected_worksheet=payload.worksheet_name,
            status=student_import.status,
            column_mapping=payload.column_mapping,
            summary=summary,
            rows=[ImportPreviewRowResponse.model_validate(row) for row in stored_rows],
        )

    def commit_import(
        self,
        session: Session,
        import_id: uuid.UUID,
        payload: ImportCommitRequest,
    ) -> ImportCommitResponse:
        student_import = self._get_import_or_404(session, import_id)
        if student_import.status == "committed":
            raise BadRequestError("Import batch has already been committed.")
        if student_import.status != "previewed" or not student_import.selected_worksheet or not student_import.column_mapping:
            raise BadRequestError("Import must be previewed before committing.")

        file_path = self._get_workbook_path(student_import)
        mapping = ColumnMapping(**student_import.column_mapping)
        _, raw_rows = read_worksheet_rows(file_path, student_import.selected_worksheet)

        prior_overrides = [
            RowOverride(**item)
            for item in (student_import.summary_metadata or {}).get("row_overrides", [])
        ]
        merged_overrides: dict[int, RowOverride] = {ov.row_number: ov for ov in prior_overrides}
        for ov in payload.row_overrides:
            merged_overrides[ov.row_number] = ov

        validated_rows, summary, _ = self._validate_rows(session, raw_rows, mapping, merged_overrides)
        for row in validated_rows:
            row.import_id = student_import.id

        usns_to_fetch = [
            row.normalized_usn for row in validated_rows if row.normalized_usn and row.status in {"valid_new", "valid_existing"}
        ]
        existing_students = self._student_repo.get_by_usns(session, usns_to_fetch)

        inserted_count = 0
        updated_count = 0
        skipped_count = 0
        failed_count = 0
        warning_count = 0

        try:
            for row in validated_rows:
                warning_count += len(row.warnings)
                if row.status in {"invalid", "duplicate_in_file"} or not row.normalized_data:
                    row.status = "failed"
                    row.action_taken = "failed"
                    failed_count += 1
                    continue

                data = row.normalized_data
                usn = data["usn"]
                existing_student = existing_students.get(usn)

                if existing_student is None:
                    new_student = Student(
                        usn=usn,
                        first_name=data["first_name"],
                        middle_name=data["middle_name"],
                        last_name=data["last_name"],
                        full_name=data["full_name"],
                        branch_id=uuid.UUID(data["branch_id"]),
                        admission_year=data["admission_year"],
                        current_academic_year=data["current_academic_year"],
                        semester=data["semester"],
                        section=data["section"],
                        email=data["email"],
                        phone=data["phone"],
                        is_active=True,
                    )
                    session.add(new_student)
                    session.flush()
                    existing_students[usn] = new_student
                    row.student_id = new_student.id
                    row.status = "inserted"
                    row.action_taken = "inserted"
                    inserted_count += 1
                    continue

                # Existing student conflict policy handling (never silently overwrite)
                row.student_id = existing_student.id
                if payload.policy == "insert_only":
                    row.validation_errors = [
                        *row.validation_errors,
                        f"Student with USN '{usn}' already exists (policy: insert_only).",
                    ]
                    row.status = "failed"
                    row.action_taken = "failed"
                    failed_count += 1
                elif payload.policy == "skip_existing":
                    row.status = "skipped"
                    row.action_taken = "skipped"
                    skipped_count += 1
                elif payload.policy == "update_existing":
                    existing_student.first_name = data["first_name"]
                    existing_student.middle_name = data["middle_name"]
                    existing_student.last_name = data["last_name"]
                    existing_student.full_name = data["full_name"]
                    existing_student.branch_id = uuid.UUID(data["branch_id"])
                    existing_student.admission_year = data["admission_year"]
                    if data["current_academic_year"] is not None:
                        existing_student.current_academic_year = data["current_academic_year"]
                    if data["semester"] is not None:
                        existing_student.semester = data["semester"]
                    if data["section"] is not None:
                        existing_student.section = data["section"]
                    if data["email"] is not None:
                        existing_student.email = data["email"]
                    if data["phone"] is not None:
                        existing_student.phone = data["phone"]
                    session.add(existing_student)
                    session.flush()
                    row.status = "updated"
                    row.action_taken = "updated"
                    updated_count += 1

            stored_rows = self._import_repo.replace_rows(session, student_import.id, validated_rows)
            committed_at = datetime.now(timezone.utc)
            student_import.import_policy = payload.policy
            student_import.status = "committed"
            student_import.total_rows = summary.total_rows
            student_import.valid_rows = summary.valid_records
            student_import.invalid_rows = summary.invalid_records
            student_import.duplicate_rows = summary.duplicate_usns
            student_import.existing_rows = summary.existing_database_records
            student_import.inserted_count = inserted_count
            student_import.updated_count = updated_count
            student_import.skipped_count = skipped_count
            student_import.failed_count = failed_count
            student_import.warning_count = warning_count
            student_import.committed_at = committed_at
            self._import_repo.update_import(session, student_import)
            session.commit()
        except SQLAlchemyError as exc:
            session.rollback()
            raise BadRequestError(
                "Import transaction rolled back due to a database integrity error.",
                details={"reason": str(exc)},
            ) from exc

        report = ImportReportSummary(
            total_rows=student_import.total_rows,
            inserted_records=inserted_count,
            updated_records=updated_count,
            skipped_records=skipped_count,
            failed_records=failed_count,
            warnings=warning_count,
        )
        return ImportCommitResponse(
            import_id=student_import.id,
            status=student_import.status,
            policy=payload.policy,
            committed_at=committed_at,
            report=report,
            rows=[ImportPreviewRowResponse.model_validate(row) for row in stored_rows],
        )

    def get_import_detail(self, session: Session, import_id: uuid.UUID) -> ImportDetailResponse:
        student_import = self._get_import_or_404(session, import_id)
        rows = self._import_repo.get_rows(session, import_id)
        return ImportDetailResponse(
            import_id=student_import.id,
            original_filename=student_import.original_filename,
            file_size_bytes=student_import.file_size_bytes,
            selected_worksheet=student_import.selected_worksheet,
            status=student_import.status,
            policy=student_import.import_policy,
            total_rows=student_import.total_rows,
            valid_rows=student_import.valid_rows,
            invalid_rows=student_import.invalid_rows,
            duplicate_rows=student_import.duplicate_rows,
            existing_rows=student_import.existing_rows,
            inserted_count=student_import.inserted_count,
            updated_count=student_import.updated_count,
            skipped_count=student_import.skipped_count,
            failed_count=student_import.failed_count,
            warning_count=student_import.warning_count,
            summary_metadata=student_import.summary_metadata,
            committed_at=student_import.committed_at,
            created_at=student_import.created_at,
            updated_at=student_import.updated_at,
            rows=[ImportPreviewRowResponse.model_validate(row) for row in rows],
        )

    def get_failed_rows(self, session: Session, import_id: uuid.UUID) -> list[StudentImportRow]:
        self._get_import_or_404(session, import_id)
        rows = self._import_repo.get_rows(session, import_id)
        return [
            row
            for row in rows
            if row.status in {"failed", "invalid", "duplicate_in_file"} or bool(row.validation_errors)
        ]

    def get_import_errors_json(self, session: Session, import_id: uuid.UUID) -> ImportErrorsResponse:
        failed_rows = self.get_failed_rows(session, import_id)
        return ImportErrorsResponse(
            import_id=import_id,
            total_failed_or_invalid=len(failed_rows),
            rows=[ImportPreviewRowResponse.model_validate(row) for row in failed_rows],
        )

    def get_import_errors_excel(self, session: Session, import_id: uuid.UUID) -> tuple[str, bytes]:
        student_import = self._get_import_or_404(session, import_id)
        failed_rows = self.get_failed_rows(session, import_id)
        workbook_bytes = build_failed_rows_workbook(failed_rows)
        stem = Path(student_import.original_filename).stem
        download_name = f"{stem}_failed_rows.xlsx"
        return download_name, workbook_bytes
