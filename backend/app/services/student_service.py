"""Business service for reusable Student master management."""

from datetime import datetime, timezone
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import BadRequestError, ConflictError, ResourceNotFoundError
from app.models.student import Student
from app.repositories.branch_repository import BranchRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.student import (
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentStatsResponse,
    StudentUpdate,
)
from app.services.usn_parser import UsnParserService, load_usn_patterns


class StudentService:
    """Manages Student master records, validation, soft deactivation, and USN warnings."""

    def __init__(
        self,
        student_repo: StudentRepository | None = None,
        branch_repo: BranchRepository | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._student_repo = student_repo or StudentRepository()
        self._branch_repo = branch_repo or BranchRepository()
        resolved_settings = settings or get_settings()
        self._usn_parser = UsnParserService(load_usn_patterns(resolved_settings.usn_patterns_json))

    def _to_response(self, student: Student, known_codes: set[str]) -> StudentResponse:
        parse_result = self._usn_parser.parse(student.usn, known_codes)
        warnings = list(parse_result.warnings)
        if (
            parse_result.branch_code
            and parse_result.branch_recognized
            and student.branch
            and parse_result.branch_code != student.branch.code
        ):
            warnings.append(
                f"Parsed USN branch code '{parse_result.branch_code}' differs from assigned branch '{student.branch.code}'."
            )
        if parse_result.admission_year is not None and parse_result.admission_year != student.admission_year:
            warnings.append(
                f"Parsed USN admission year '{parse_result.admission_year}' differs from stored admission year '{student.admission_year}'."
            )

        response = StudentResponse.model_validate(student)
        response.usn_warnings = warnings
        return response

    def list_students(
        self,
        session: Session,
        *,
        search: str | None = None,
        usn: str | None = None,
        name: str | None = None,
        branch_id: uuid.UUID | None = None,
        branch_code: str | None = None,
        admission_year: int | None = None,
        semester: int | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "usn",
        sort_order: str = "asc",
    ) -> StudentListResponse:
        students, total = self._student_repo.list_students(
            session,
            search=search,
            usn=usn,
            name=name,
            branch_id=branch_id,
            branch_code=branch_code,
            admission_year=admission_year,
            semester=semester,
            is_active=is_active,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        known_codes = {branch.code for branch in self._branch_repo.list_all(session)}
        items = [self._to_response(student, known_codes) for student in students]
        return StudentListResponse.create(items=items, total=total, page=page, page_size=page_size)

    def get_stats(self, session: Session) -> StudentStatsResponse:
        stats = self._student_repo.get_stats(session)
        return StudentStatsResponse(**stats)

    def get_student(self, session: Session, student_id: uuid.UUID) -> StudentResponse:
        student = self._student_repo.get_by_id(session, student_id)
        if student is None:
            raise ResourceNotFoundError(
                f"Student '{student_id}' was not found.",
                details={"student_id": str(student_id)},
            )
        known_codes = {branch.code for branch in self._branch_repo.list_all(session)}
        return self._to_response(student, known_codes)

    def create_student(self, session: Session, payload: StudentCreate) -> StudentResponse:
        existing = self._student_repo.get_by_usn(session, payload.usn)
        if existing is not None:
            raise ConflictError(
                f"Student with USN '{payload.usn}' already exists.",
                details={"usn": payload.usn},
            )

        branch = self._branch_repo.get_by_id(session, payload.branch_id)
        if branch is None:
            raise BadRequestError(
                f"Branch '{payload.branch_id}' does not exist.",
                details={"branch_id": str(payload.branch_id)},
            )

        student = Student(
            usn=payload.usn,
            first_name=payload.first_name,
            middle_name=payload.middle_name,
            last_name=payload.last_name,
            full_name=payload.full_name or f"{payload.first_name} {payload.last_name}",
            branch_id=payload.branch_id,
            admission_year=payload.admission_year,
            current_academic_year=payload.current_academic_year,
            semester=payload.semester,
            section=payload.section,
            email=payload.email,
            phone=payload.phone,
            is_active=payload.is_active,
            deactivated_at=None if payload.is_active else datetime.now(timezone.utc),
        )
        try:
            created = self._student_repo.create(session, student)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(
                f"Student with USN '{payload.usn}' already exists.",
                details={"usn": payload.usn},
            ) from exc

        known_codes = {b.code for b in self._branch_repo.list_all(session)}
        return self._to_response(created, known_codes)

    def update_student(
        self,
        session: Session,
        student_id: uuid.UUID,
        payload: StudentUpdate,
    ) -> StudentResponse:
        student = self._student_repo.get_by_id(session, student_id)
        if student is None:
            raise ResourceNotFoundError(
                f"Student '{student_id}' was not found.",
                details={"student_id": str(student_id)},
            )

        if payload.usn is not None and payload.usn != student.usn:
            existing = self._student_repo.get_by_usn(session, payload.usn)
            if existing is not None and existing.id != student_id:
                raise ConflictError(
                    f"Student with USN '{payload.usn}' already exists.",
                    details={"usn": payload.usn},
                )
            student.usn = payload.usn

        if payload.branch_id is not None and payload.branch_id != student.branch_id:
            branch = self._branch_repo.get_by_id(session, payload.branch_id)
            if branch is None:
                raise BadRequestError(
                    f"Branch '{payload.branch_id}' does not exist.",
                    details={"branch_id": str(payload.branch_id)},
                )
            student.branch_id = payload.branch_id

        name_changed = False
        for field in ("first_name", "middle_name", "last_name"):
            value = getattr(payload, field)
            if field in payload.model_fields_set:
                setattr(student, field, value)
                name_changed = True

        if "full_name" in payload.model_fields_set and payload.full_name is not None:
            student.full_name = payload.full_name
        elif name_changed:
            parts = [student.first_name, student.middle_name, student.last_name]
            student.full_name = " ".join(part for part in parts if part)

        for field in (
            "admission_year",
            "current_academic_year",
            "semester",
            "section",
            "email",
            "phone",
        ):
            if field in payload.model_fields_set:
                setattr(student, field, getattr(payload, field))

        if payload.is_active is not None:
            student.is_active = payload.is_active
            student.deactivated_at = None if payload.is_active else (student.deactivated_at or datetime.now(timezone.utc))

        try:
            updated = self._student_repo.update(session, student)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Student update violates unique USN constraint.") from exc

        known_codes = {b.code for b in self._branch_repo.list_all(session)}
        return self._to_response(updated, known_codes)

    def deactivate_student(self, session: Session, student_id: uuid.UUID) -> StudentResponse:
        student = self._student_repo.get_by_id(session, student_id)
        if student is None:
            raise ResourceNotFoundError(
                f"Student '{student_id}' was not found.",
                details={"student_id": str(student_id)},
            )

        if student.is_active:
            student.is_active = False
            student.deactivated_at = datetime.now(timezone.utc)
            student = self._student_repo.update(session, student)
            session.commit()

        known_codes = {b.code for b in self._branch_repo.list_all(session)}
        return self._to_response(student, known_codes)
