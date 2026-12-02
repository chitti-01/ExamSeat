"""Guided Excel Examination Student Eligibility import service."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import uuid

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.models.examination_import import ExaminationImport, ExaminationImportRow
from app.models.examination_subject import ExaminationSubject
from app.models.student_eligibility import StudentEligibility
from app.repositories.branch_repository import BranchRepository
from app.repositories.eligibility_repository import EligibilityRepository
from app.repositories.examination_import_repository import ExaminationImportRepository
from app.repositories.examination_repository import ExaminationRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.common import PaginatedResponse
from app.schemas.examination_import import (
    EligibilityColumnMapping,
    EligibilityCommitRequest,
    EligibilityCommitResponse,
    EligibilityImportErrorsResponse,
    EligibilityImportReportSummary,
    EligibilityImportRowResponse,
    EligibilityPreviewRequest,
    EligibilityPreviewResponse,
    EligibilityPreviewSummary,
    EligibilityUploadResponse,
    EligibilityWorksheetsResponse,
    ExaminationImportDetailResponse,
    ExaminationImportSummaryResponse,
)
from app.services.excel.eligibility_excel_helper import (
    build_eligibility_failed_rows_workbook,
    suggest_eligibility_column_mapping,
)
from app.services.excel.workbook_reader import (
    list_worksheets,
    read_worksheet_rows,
    validate_excel_upload,
)
from app.services.usn_parser import UsnParserService, load_usn_patterns, normalize_usn


class ExaminationImportService:
    """Validates and commits examination student eligibility Excel rosters."""

    def __init__(
        self,
        import_repo: ExaminationImportRepository | None = None,
        exam_repo: ExaminationRepository | None = None,
        eligibility_repo: EligibilityRepository | None = None,
        student_repo: StudentRepository | None = None,
        branch_repo: BranchRepository | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._import_repo = import_repo or ExaminationImportRepository()
        self._exam_repo = exam_repo or ExaminationRepository()
        self._eligibility_repo = eligibility_repo or EligibilityRepository()
        self._student_repo = student_repo or StudentRepository()
        self._branch_repo = branch_repo or BranchRepository()
        self._settings = settings or get_settings()
        self._usn_parser = UsnParserService(load_usn_patterns(self._settings.usn_patterns_json))

    def _get_import_or_404(self, session: Session, import_id: uuid.UUID) -> ExaminationImport:
        exam_import = self._import_repo.get_by_id(session, import_id)
        if exam_import is None:
            raise ResourceNotFoundError(
                f"Examination eligibility import '{import_id}' was not found.",
                details={"import_id": str(import_id)},
            )
        return exam_import

    def _get_workbook_path(self, exam_import: ExaminationImport) -> Path:
        path = Path(exam_import.stored_file_path)
        if not path.exists():
            raise ResourceNotFoundError(
                "Uploaded Excel workbook is no longer available in temporary storage.",
                details={"import_id": str(exam_import.id)},
            )
        return path

    def _to_summary_response(self, row: ExaminationImport) -> ExaminationImportSummaryResponse:
        return ExaminationImportSummaryResponse(
            import_id=row.id,
            examination_id=row.examination_id,
            examination_code=row.examination.code,
            subject_id=row.subject_id,
            subject_code=row.subject.code,
            subject_name=row.subject.name,
            session_id=row.session_id,
            session_name=row.session.session_name,
            elective_group_id=row.elective_group_id,
            original_filename=row.original_filename,
            file_size_bytes=row.file_size_bytes,
            selected_worksheet=row.selected_worksheet,
            status=row.status,
            policy=row.import_policy,
            total_rows=row.total_rows,
            valid_rows=row.valid_rows,
            invalid_rows=row.invalid_rows,
            unknown_usn_rows=row.unknown_usn_rows,
            duplicate_usn_rows=row.duplicate_usn_rows,
            duplicate_eligibility_rows=row.duplicate_eligibility_rows,
            inserted_count=row.inserted_count,
            updated_count=row.updated_count,
            skipped_count=row.skipped_count,
            failed_count=row.failed_count,
            warning_count=row.warning_count,
            committed_at=row.committed_at,
            created_at=row.created_at,
        )

    def list_imports(
        self,
        session: Session,
        *,
        examination_id: uuid.UUID | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[ExaminationImportSummaryResponse]:
        items, total = self._import_repo.list_imports(
            session,
            examination_id=examination_id,
            status=status,
            page=page,
            page_size=page_size,
        )
        return PaginatedResponse.create(
            items=[self._to_summary_response(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    def upload_workbook(
        self,
        session: Session,
        *,
        examination_id: uuid.UUID,
        subject_id: uuid.UUID,
        session_id: uuid.UUID | None,
        elective_group_id: uuid.UUID | None,
        filename: str | None,
        content: bytes,
    ) -> EligibilityUploadResponse:
        exam = self._exam_repo.get_by_id(session, examination_id)
        if exam is None or not exam.is_active or exam.status == "archived":
            raise BadRequestError("Target examination is missing, inactive, or archived.")

        mapping = self._exam_repo.get_mapping_by_exam_and_subject(session, examination_id, subject_id)
        if mapping is None or not mapping.is_active:
            raise BadRequestError("Selected subject is not actively mapped to this examination.")

        target_session_id = session_id or mapping.session_id
        exam_session = self._exam_repo.get_session_by_id(session, target_session_id)
        if exam_session is None or exam_session.examination_id != examination_id or not exam_session.is_active:
            raise BadRequestError("Selected examination session is invalid or inactive.")

        if elective_group_id is not None:
            group = self._eligibility_repo.get_elective_group_by_id(session, elective_group_id)
            if group is None or group.examination_subject_id != mapping.id:
                raise BadRequestError("Elective group does not belong to the selected examination subject.")

        max_bytes = self._settings.import_max_file_size_mb * 1024 * 1024
        ext = validate_excel_upload(filename, content, max_bytes)

        temp_dir = Path(self._settings.import_temp_dir) / "examinations"
        temp_dir.mkdir(parents=True, exist_ok=True)
        import_id = uuid.uuid4()
        stored_path = temp_dir / f"{import_id}{ext}"
        stored_path.write_bytes(content)

        try:
            worksheets = list_worksheets(stored_path)
        except Exception:
            stored_path.unlink(missing_ok=True)
            raise

        exam_import = ExaminationImport(
            id=import_id,
            examination_id=exam.id,
            subject_id=mapping.subject_id,
            examination_subject_id=mapping.id,
            session_id=target_session_id,
            elective_group_id=elective_group_id,
            original_filename=Path(filename or "eligibility.xlsx").name,
            stored_file_path=str(stored_path.resolve()),
            file_size_bytes=len(content),
            status="uploaded",
            summary_metadata={"worksheets": [ws.model_dump() for ws in worksheets]},
        )
        created = self._import_repo.create_import(session, exam_import)
        session.commit()

        return EligibilityUploadResponse(
            import_id=created.id,
            examination_id=created.examination_id,
            subject_id=created.subject_id,
            session_id=created.session_id,
            elective_group_id=created.elective_group_id,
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
    ) -> EligibilityWorksheetsResponse:
        exam_import = self._get_import_or_404(session, import_id)
        file_path = self._get_workbook_path(exam_import)
        worksheets = list_worksheets(file_path)

        columns: list[str] = []
        sample_rows: list[dict[str, Any]] = []
        suggested_mapping: EligibilityColumnMapping | None = None

        target_sheet = worksheet_name or (worksheets[0].name if len(worksheets) == 1 else None)
        if target_sheet:
            columns, rows = read_worksheet_rows(file_path, target_sheet)
            sample_rows = [row_dict for _, row_dict in rows[:5]]
            suggested_mapping = suggest_eligibility_column_mapping(columns)

        return EligibilityWorksheetsResponse(
            import_id=exam_import.id,
            original_filename=exam_import.original_filename,
            worksheets=worksheets,
            selected_worksheet=target_sheet,
            columns=columns,
            sample_rows=sample_rows,
            suggested_mapping=suggested_mapping,
        )

    def _validate_rows(
        self,
        session: Session,
        exam_import: ExaminationImport,
        mapping_obj: ExaminationSubject,
        raw_rows: list[tuple[int, dict[str, Any]]],
        col_mapping: EligibilityColumnMapping,
    ) -> tuple[list[ExaminationImportRow], EligibilityPreviewSummary]:
        known_branch_codes = {branch.code.upper() for branch in self._branch_repo.list_all(session)}

        def _extract(raw_row: dict[str, Any], col_name: str | None) -> Any:
            return raw_row.get(col_name) if col_name else None

        extracted_usns: list[str] = []
        for _, raw_dict in raw_rows:
            raw_usn = _extract(raw_dict, col_mapping.usn)
            norm = normalize_usn(str(raw_usn)) if raw_usn is not None else ""
            if norm:
                extracted_usns.append(norm)

        students_by_usn = self._student_repo.get_by_usns(session, list(set(extracted_usns)))
        student_ids = [student.id for student in students_by_usn.values()]
        existing_eligibilities = self._eligibility_repo.get_by_student_ids_for_exam_subject(
            session,
            exam_import.examination_id,
            exam_import.subject_id,
            student_ids,
        )

        target_subject = mapping_obj.subject
        is_elective_subject = "elective" in target_subject.category.lower()

        seen_usns: set[str] = set()
        built_rows: list[ExaminationImportRow] = []

        valid_rows = 0
        invalid_rows = 0
        existing_students_count = 0
        unknown_usns_count = 0
        duplicate_usns_count = 0
        duplicate_eligibility_count = 0
        branch_mismatches_count = 0
        subject_mismatches_count = 0
        missing_required_count = 0

        for row_num, raw_dict in raw_rows:
            errors: list[str] = []
            warnings: list[str] = []

            raw_usn = _extract(raw_dict, col_mapping.usn)
            norm_usn = normalize_usn(str(raw_usn)) if raw_usn is not None else ""
            if not norm_usn:
                errors.append("Missing required USN.")
                missing_required_count += 1

            # Parse USN using existing configurable parser for diagnostics (never auto-creates students)
            parse_result = self._usn_parser.parse(norm_usn, known_branch_codes) if norm_usn else None
            if parse_result and parse_result.warnings:
                warnings.extend(parse_result.warnings)

            # In-file duplicate check
            is_dup_in_file = False
            if norm_usn:
                if norm_usn in seen_usns:
                    is_dup_in_file = True
                    errors.append(f"Duplicate USN '{norm_usn}' in uploaded worksheet.")
                    duplicate_usns_count += 1
                else:
                    seen_usns.add(norm_usn)

            # Master student check (NEVER auto-create missing students)
            student = students_by_usn.get(norm_usn) if norm_usn else None
            if norm_usn and student is None:
                errors.append(
                    f"Unknown USN '{norm_usn}': student does not exist in Student master registry."
                )
                unknown_usns_count += 1
            elif student is not None:
                existing_students_count += 1
                if not student.is_active:
                    errors.append(f"Student '{norm_usn}' is inactive in the Student master registry.")

            # Subject code mismatch check (if mapped)
            raw_subject_code = _extract(raw_dict, col_mapping.subject_code)
            if raw_subject_code is not None and str(raw_subject_code).strip():
                excel_subj = "".join(str(raw_subject_code).strip().upper().split())
                if excel_subj != target_subject.code:
                    errors.append(
                        f"Subject mismatch: Excel row has '{excel_subj}' but selected subject is '{target_subject.code}'."
                    )
                    subject_mismatches_count += 1

            # Branch mismatch check (Excel branch vs master student branch, and non-elective subject branch)
            had_branch_mismatch = False
            raw_branch = _extract(raw_dict, col_mapping.branch)
            if student is not None and raw_branch is not None and str(raw_branch).strip():
                excel_branch = " ".join(str(raw_branch).strip().upper().split())
                if excel_branch not in {
                    student.branch.code.upper(),
                    student.branch.display_name.strip().upper(),
                    student.branch.name.strip().upper(),
                }:
                    warnings.append(
                        f"Branch mismatch: Excel branch '{raw_branch}' differs from master student branch "
                        f"'{student.branch.code} ({student.branch.display_name})'."
                    )
                    had_branch_mismatch = True

            if (
                student is not None
                and not is_elective_subject
                and target_subject.branch_id is not None
                and student.branch_id != target_subject.branch_id
            ):
                warnings.append(
                    f"Student branch '{student.branch.code}' differs from subject's primary branch "
                    f"'{target_subject.branch.code if target_subject.branch else ''}'."
                )
                had_branch_mismatch = True

            if had_branch_mismatch:
                branch_mismatches_count += 1

            # Name check warning (never overrides master student)
            raw_name = _extract(raw_dict, col_mapping.student_name)
            if student is not None and raw_name is not None and str(raw_name).strip():
                excel_name = " ".join(str(raw_name).strip().lower().split())
                if excel_name != " ".join(student.full_name.strip().lower().split()):
                    warnings.append(
                        f"Name '{raw_name}' differs from master record '{student.full_name}' (master preserved)."
                    )

            raw_status = _extract(raw_dict, col_mapping.eligibility_status)
            eligibility_status = (
                " ".join(str(raw_status).strip().lower().split()).replace(" ", "_")
                if raw_status
                else "eligible"
            )
            raw_remarks = _extract(raw_dict, col_mapping.remarks)
            remarks = str(raw_remarks).strip()[:1000] if raw_remarks else None

            existing_eligibility = existing_eligibilities.get(student.id) if student else None

            if is_dup_in_file:
                row_status = "duplicate_in_file"
                invalid_rows += 1
            elif errors:
                row_status = "invalid"
                invalid_rows += 1
            elif existing_eligibility is not None:
                row_status = "duplicate_eligibility"
                duplicate_eligibility_count += 1
                valid_rows += 1
            else:
                row_status = "valid_new"
                valid_rows += 1

            normalized_data = (
                {
                    "student_id": str(student.id),
                    "usn": student.usn,
                    "full_name": student.full_name,
                    "branch_code": student.branch.code,
                    "eligibility_status": eligibility_status,
                    "remarks": remarks,
                }
                if not errors and student is not None
                else None
            )

            built_rows.append(
                ExaminationImportRow(
                    import_id=exam_import.id,
                    row_number=row_num,
                    raw_data=raw_dict,
                    normalized_data=normalized_data,
                    normalized_usn=norm_usn or None,
                    student_id=student.id if student else None,
                    eligibility_id=existing_eligibility.id if existing_eligibility else None,
                    status=row_status,
                    action_taken=None,
                    validation_errors=errors,
                    warnings=warnings,
                )
            )

        summary = EligibilityPreviewSummary(
            total_rows=len(built_rows),
            valid_rows=valid_rows,
            invalid_rows=invalid_rows,
            existing_students=existing_students_count,
            unknown_usns=unknown_usns_count,
            duplicate_usns=duplicate_usns_count,
            duplicate_eligibility_records=duplicate_eligibility_count,
            branch_mismatches=branch_mismatches_count,
            subject_mismatches=subject_mismatches_count,
            missing_required_fields=missing_required_count,
        )
        return built_rows, summary

    def preview_import(
        self,
        session: Session,
        import_id: uuid.UUID,
        payload: EligibilityPreviewRequest,
    ) -> EligibilityPreviewResponse:
        exam_import = self._get_import_or_404(session, import_id)
        if exam_import.status == "committed":
            raise BadRequestError("Import batch has already been committed.")

        mapping_obj = self._exam_repo.get_mapping_by_id(session, exam_import.examination_subject_id)
        if mapping_obj is None:
            raise BadRequestError("Linked examination subject mapping no longer exists.")

        file_path = self._get_workbook_path(exam_import)
        _, raw_rows = read_worksheet_rows(file_path, payload.worksheet_name)
        if not raw_rows:
            raise BadRequestError(f"Worksheet '{payload.worksheet_name}' contains no data rows.")

        built_rows, summary = self._validate_rows(
            session,
            exam_import,
            mapping_obj,
            raw_rows,
            payload.column_mapping,
        )
        stored_rows = self._import_repo.replace_rows(session, exam_import.id, built_rows)

        exam_import.selected_worksheet = payload.worksheet_name
        exam_import.column_mapping = payload.column_mapping.model_dump()
        exam_import.status = "previewed"
        exam_import.total_rows = summary.total_rows
        exam_import.valid_rows = summary.valid_rows
        exam_import.invalid_rows = summary.invalid_rows
        exam_import.existing_student_rows = summary.existing_students
        exam_import.unknown_usn_rows = summary.unknown_usns
        exam_import.duplicate_usn_rows = summary.duplicate_usns
        exam_import.duplicate_eligibility_rows = summary.duplicate_eligibility_records
        exam_import.branch_mismatch_rows = summary.branch_mismatches
        exam_import.subject_mismatch_rows = summary.subject_mismatches
        exam_import.warning_count = sum(len(r.warnings) for r in stored_rows)
        exam_import.summary_metadata = {
            **(exam_import.summary_metadata or {}),
            "preview_summary": summary.model_dump(),
        }
        self._import_repo.update_import(session, exam_import)
        session.commit()

        return EligibilityPreviewResponse(
            import_id=exam_import.id,
            selected_worksheet=payload.worksheet_name,
            status=exam_import.status,
            column_mapping=payload.column_mapping,
            summary=summary,
            rows=[EligibilityImportRowResponse.model_validate(row) for row in stored_rows],
        )

    def commit_import(
        self,
        session: Session,
        import_id: uuid.UUID,
        payload: EligibilityCommitRequest,
    ) -> EligibilityCommitResponse:
        exam_import = self._get_import_or_404(session, import_id)
        if exam_import.status == "committed":
            raise BadRequestError("Import batch has already been committed.")
        if exam_import.status != "previewed" or not exam_import.selected_worksheet or not exam_import.column_mapping:
            raise BadRequestError("Import must be previewed before committing.")

        mapping_obj = self._exam_repo.get_mapping_by_id(session, exam_import.examination_subject_id)
        if mapping_obj is None:
            raise BadRequestError("Linked examination subject mapping no longer exists.")

        file_path = self._get_workbook_path(exam_import)
        col_mapping = EligibilityColumnMapping(**exam_import.column_mapping)
        _, raw_rows = read_worksheet_rows(file_path, exam_import.selected_worksheet)
        validated_rows, summary = self._validate_rows(
            session,
            exam_import,
            mapping_obj,
            raw_rows,
            col_mapping,
        )

        student_ids = [
            uuid.UUID(row.normalized_data["student_id"])
            for row in validated_rows
            if row.normalized_data and row.status in {"valid_new", "duplicate_eligibility"}
        ]
        existing_eligibilities = self._eligibility_repo.get_by_student_ids_for_exam_subject(
            session,
            exam_import.examination_id,
            exam_import.subject_id,
            student_ids,
        )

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
                student_id = uuid.UUID(data["student_id"])
                existing_row = existing_eligibilities.get(student_id)

                if existing_row is None:
                    new_elig = StudentEligibility(
                        student_id=student_id,
                        examination_id=exam_import.examination_id,
                        subject_id=exam_import.subject_id,
                        examination_subject_id=exam_import.examination_subject_id,
                        session_id=exam_import.session_id,
                        elective_group_id=exam_import.elective_group_id,
                        eligibility_status=data["eligibility_status"],
                        validation_status="validated",
                        import_source="excel",
                        import_id=exam_import.id,
                        remarks=data["remarks"],
                        is_active=True,
                    )
                    session.add(new_elig)
                    session.flush()
                    existing_eligibilities[student_id] = new_elig
                    row.eligibility_id = new_elig.id
                    row.status = "inserted"
                    row.action_taken = "inserted"
                    inserted_count += 1
                    continue

                row.eligibility_id = existing_row.id
                if payload.policy == "insert_only":
                    row.validation_errors = [
                        *row.validation_errors,
                        f"Student '{data['usn']}' already has an eligibility record for this subject (policy: insert_only).",
                    ]
                    row.status = "failed"
                    row.action_taken = "failed"
                    failed_count += 1
                elif payload.policy == "skip_existing":
                    row.status = "skipped"
                    row.action_taken = "skipped"
                    skipped_count += 1
                elif payload.policy == "update_existing":
                    existing_row.eligibility_status = data["eligibility_status"]
                    existing_row.session_id = exam_import.session_id
                    if exam_import.elective_group_id is not None:
                        existing_row.elective_group_id = exam_import.elective_group_id
                    if data["remarks"] is not None:
                        existing_row.remarks = data["remarks"]
                    existing_row.is_active = True
                    existing_row.validation_status = "validated"
                    existing_row.import_id = exam_import.id
                    session.add(existing_row)
                    session.flush()
                    row.status = "updated"
                    row.action_taken = "updated"
                    updated_count += 1

            stored_rows = self._import_repo.replace_rows(session, exam_import.id, validated_rows)
            committed_at = datetime.now(timezone.utc)
            exam_import.import_policy = payload.policy
            exam_import.status = "committed"
            exam_import.total_rows = summary.total_rows
            exam_import.valid_rows = summary.valid_rows
            exam_import.invalid_rows = summary.invalid_rows
            exam_import.existing_student_rows = summary.existing_students
            exam_import.unknown_usn_rows = summary.unknown_usns
            exam_import.duplicate_usn_rows = summary.duplicate_usns
            exam_import.duplicate_eligibility_rows = summary.duplicate_eligibility_records
            exam_import.branch_mismatch_rows = summary.branch_mismatches
            exam_import.subject_mismatch_rows = summary.subject_mismatches
            exam_import.inserted_count = inserted_count
            exam_import.updated_count = updated_count
            exam_import.skipped_count = skipped_count
            exam_import.failed_count = failed_count
            exam_import.warning_count = warning_count
            exam_import.committed_at = committed_at
            self._import_repo.update_import(session, exam_import)
            session.commit()
        except SQLAlchemyError as exc:
            session.rollback()
            raise BadRequestError(
                "Eligibility import transaction rolled back due to a database integrity error.",
                details={"reason": str(exc)},
            ) from exc

        report = EligibilityImportReportSummary(
            total_rows=exam_import.total_rows,
            inserted_records=inserted_count,
            updated_records=updated_count,
            skipped_records=skipped_count,
            failed_records=failed_count,
            warnings=warning_count,
        )
        return EligibilityCommitResponse(
            import_id=exam_import.id,
            status=exam_import.status,
            policy=payload.policy,
            committed_at=committed_at,
            report=report,
            rows=[EligibilityImportRowResponse.model_validate(row) for row in stored_rows],
        )

    def get_import_detail(self, session: Session, import_id: uuid.UUID) -> ExaminationImportDetailResponse:
        exam_import = self._get_import_or_404(session, import_id)
        rows = self._import_repo.get_rows(session, import_id)
        summary = self._to_summary_response(exam_import)
        return ExaminationImportDetailResponse(
            **summary.model_dump(),
            rows=[EligibilityImportRowResponse.model_validate(row) for row in rows],
        )

    def get_failed_rows(self, session: Session, import_id: uuid.UUID) -> list[ExaminationImportRow]:
        self._get_import_or_404(session, import_id)
        rows = self._import_repo.get_rows(session, import_id)
        return [
            row
            for row in rows
            if row.status in {"failed", "invalid", "duplicate_in_file"} or bool(row.validation_errors)
        ]

    def get_import_errors_json(self, session: Session, import_id: uuid.UUID) -> EligibilityImportErrorsResponse:
        failed_rows = self.get_failed_rows(session, import_id)
        return EligibilityImportErrorsResponse(
            import_id=import_id,
            total_failed_or_invalid=len(failed_rows),
            rows=[EligibilityImportRowResponse.model_validate(row) for row in failed_rows],
        )

    def get_import_errors_excel(self, session: Session, import_id: uuid.UUID) -> tuple[str, bytes]:
        exam_import = self._get_import_or_404(session, import_id)
        failed_rows = self.get_failed_rows(session, import_id)
        workbook_bytes = build_eligibility_failed_rows_workbook(failed_rows)
        stem = Path(exam_import.original_filename).stem
        return f"{stem}_eligibility_errors.xlsx", workbook_bytes
