"""Business service for Examinations, Examination Sessions, and Subject Mappings."""

from datetime import datetime, timezone
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ResourceNotFoundError
from app.models.examination import Examination
from app.models.examination_session import ExaminationSession
from app.models.examination_subject import ExaminationSubject
from app.repositories.examination_repository import ExaminationRepository
from app.repositories.subject_repository import SubjectRepository
from app.schemas.common import PaginatedResponse
from app.schemas.examination import (
    ExaminationCreate,
    ExaminationDeleteResponse,
    ExaminationResponse,
    ExaminationSessionCreate,
    ExaminationSessionResponse,
    ExaminationSessionUpdate,
    ExaminationStatsResponse,
    ExaminationSubjectCreate,
    ExaminationSubjectDeleteResponse,
    ExaminationSubjectResponse,
    ExaminationSubjectUpdate,
    ExaminationUpdate,
    SubjectResponse,
)


class ExaminationService:
    """Manages Examination cycles, date/time sessions, and subject-session mappings."""

    def __init__(
        self,
        exam_repo: ExaminationRepository | None = None,
        subject_repo: SubjectRepository | None = None,
    ) -> None:
        self._exam_repo = exam_repo or ExaminationRepository()
        self._subject_repo = subject_repo or SubjectRepository()

    def _get_exam_or_404(self, session: Session, exam_id: uuid.UUID) -> Examination:
        exam = self._exam_repo.get_by_id(session, exam_id)
        if exam is None:
            raise ResourceNotFoundError(
                f"Examination '{exam_id}' was not found.",
                details={"examination_id": str(exam_id)},
            )
        return exam

    def _to_exam_response(self, session: Session, exam: Examination) -> ExaminationResponse:
        session_count, subject_count, eligible_count = self._exam_repo.get_counts_for_exam(session, exam.id)
        return ExaminationResponse(
            id=exam.id,
            code=exam.code,
            name=exam.name,
            exam_type=exam.exam_type,
            academic_year=exam.academic_year,
            semester=exam.semester,
            start_date=exam.start_date,
            end_date=exam.end_date,
            description=exam.description,
            status=exam.status,
            is_active=exam.is_active,
            archived_at=exam.archived_at,
            session_count=session_count,
            subject_count=subject_count,
            eligible_student_count=eligible_count,
            created_at=exam.created_at,
            updated_at=exam.updated_at,
        )

    def _to_session_response(self, session: Session, exam_session: ExaminationSession) -> ExaminationSessionResponse:
        subject_count = self._exam_repo.get_session_subject_count(session, exam_session.id)
        return ExaminationSessionResponse(
            id=exam_session.id,
            examination_id=exam_session.examination_id,
            exam_date=exam_session.exam_date,
            session_name=exam_session.session_name,
            session_type=exam_session.session_type,
            start_time=exam_session.start_time,
            end_time=exam_session.end_time,
            reporting_time=exam_session.reporting_time,
            status=exam_session.status,
            is_active=exam_session.is_active,
            instructions=exam_session.instructions,
            subject_count=subject_count,
            created_at=exam_session.created_at,
            updated_at=exam_session.updated_at,
        )

    def _to_mapping_response(self, session: Session, mapping: ExaminationSubject) -> ExaminationSubjectResponse:
        eligible_count = self._exam_repo.get_mapping_eligibility_count(session, mapping.id)
        return ExaminationSubjectResponse(
            id=mapping.id,
            examination_id=mapping.examination_id,
            subject_id=mapping.subject_id,
            session_id=mapping.session_id,
            subject=SubjectResponse.model_validate(mapping.subject),
            session=self._to_session_response(session, mapping.session),
            question_paper_code=mapping.question_paper_code,
            subject_notes=mapping.subject_notes,
            is_active=mapping.is_active,
            eligible_student_count=eligible_count,
            created_at=mapping.created_at,
            updated_at=mapping.updated_at,
        )

    # --- Examinations ---

    def list_examinations(
        self,
        session: Session,
        *,
        search: str | None = None,
        exam_type: str | None = None,
        academic_year: str | None = None,
        semester: int | None = None,
        status: str | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "start_date",
        sort_order: str = "desc",
    ) -> PaginatedResponse[ExaminationResponse]:
        items, total = self._exam_repo.list_examinations(
            session,
            search=search,
            exam_type=exam_type,
            academic_year=academic_year,
            semester=semester,
            status=status,
            is_active=is_active,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return PaginatedResponse.create(
            items=[self._to_exam_response(session, item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_stats(self, session: Session) -> ExaminationStatsResponse:
        return ExaminationStatsResponse(**self._exam_repo.get_stats(session))

    def get_examination(self, session: Session, exam_id: uuid.UUID) -> ExaminationResponse:
        exam = self._get_exam_or_404(session, exam_id)
        return self._to_exam_response(session, exam)

    def create_examination(self, session: Session, payload: ExaminationCreate) -> ExaminationResponse:
        if self._exam_repo.get_by_code(session, payload.code) is not None:
            raise ConflictError(
                f"Examination with code '{payload.code}' already exists.",
                details={"code": payload.code},
            )

        exam = Examination(
            code=payload.code,
            name=payload.name,
            exam_type=payload.exam_type,
            academic_year=payload.academic_year,
            semester=payload.semester,
            start_date=payload.start_date,
            end_date=payload.end_date,
            description=payload.description,
            status=payload.status,
            is_active=payload.is_active,
            archived_at=datetime.now(timezone.utc) if payload.status == "archived" else None,
        )
        try:
            created = self._exam_repo.create_examination(session, exam)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(
                f"Examination with code '{payload.code}' already exists.",
                details={"code": payload.code},
            ) from exc

        return self._to_exam_response(session, created)

    def update_examination(
        self,
        session: Session,
        exam_id: uuid.UUID,
        payload: ExaminationUpdate,
    ) -> ExaminationResponse:
        exam = self._get_exam_or_404(session, exam_id)

        if payload.code is not None and payload.code != exam.code:
            duplicate = self._exam_repo.get_by_code(session, payload.code)
            if duplicate is not None and duplicate.id != exam_id:
                raise ConflictError(
                    f"Examination with code '{payload.code}' already exists.",
                    details={"code": payload.code},
                )
            exam.code = payload.code

        new_start = payload.start_date if payload.start_date is not None else exam.start_date
        new_end = payload.end_date if payload.end_date is not None else exam.end_date
        if new_end < new_start:
            raise BadRequestError("Examination end_date cannot be earlier than start_date.")

        exam.start_date = new_start
        exam.end_date = new_end

        for field in ("name", "exam_type", "academic_year", "semester", "description", "status", "is_active"):
            if field in payload.model_fields_set:
                setattr(exam, field, getattr(payload, field))

        if exam.status == "archived" and exam.archived_at is None:
            exam.archived_at = datetime.now(timezone.utc)
            exam.is_active = False
        elif payload.status is not None and payload.status != "archived":
            exam.archived_at = None

        try:
            updated = self._exam_repo.update_examination(session, exam)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Examination update violates unique code or date constraint.") from exc

        return self._to_exam_response(session, updated)

    def archive_examination(self, session: Session, exam_id: uuid.UUID) -> ExaminationResponse:
        exam = self._get_exam_or_404(session, exam_id)
        exam.status = "archived"
        exam.is_active = False
        exam.archived_at = exam.archived_at or datetime.now(timezone.utc)
        updated = self._exam_repo.update_examination(session, exam)
        session.commit()
        return self._to_exam_response(session, updated)

    def delete_examination(self, session: Session, exam_id: uuid.UUID) -> ExaminationDeleteResponse:
        exam = self._get_exam_or_404(session, exam_id)
        if self._exam_repo.has_dependents(session, exam_id):
            raise ConflictError(
                f"Cannot delete examination '{exam.code}' because sessions, subjects, eligibilities, or imports exist. "
                "Archive or deactivate the examination instead.",
                details={"examination_id": str(exam_id)},
            )

        code = exam.code
        try:
            self._exam_repo.delete_examination(session, exam)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(f"Cannot delete examination '{code}' due to dependent records.") from exc

        return ExaminationDeleteResponse(
            deleted_examination_id=exam_id,
            code=code,
            message=f"Examination '{code}' deleted.",
        )

    # --- Examination Sessions ---

    def list_sessions(
        self,
        session: Session,
        exam_id: uuid.UUID,
        *,
        is_active: bool | None = None,
    ) -> list[ExaminationSessionResponse]:
        self._get_exam_or_404(session, exam_id)
        items = self._exam_repo.list_sessions(session, exam_id, is_active=is_active)
        return [self._to_session_response(session, item) for item in items]

    def _validate_session_window(
        self,
        session: Session,
        exam: Examination,
        *,
        exam_date,
        session_type: str,
        start_time,
        end_time,
        reporting_time,
        is_active: bool,
        exclude_session_id: uuid.UUID | None = None,
    ) -> None:
        if end_time <= start_time:
            raise BadRequestError("Session end_time must be later than start_time.")
        if reporting_time is not None and reporting_time > start_time:
            raise BadRequestError("Session reporting_time cannot be later than start_time.")
        if exam_date < exam.start_date or exam_date > exam.end_date:
            raise BadRequestError(
                f"Session date {exam_date} must fall within examination range "
                f"{exam.start_date} to {exam.end_date}."
            )

        dup = self._exam_repo.get_session_by_date_type(session, exam.id, exam_date, session_type)
        if dup is not None and dup.id != exclude_session_id:
            raise ConflictError(
                f"Session type '{session_type}' already exists on {exam_date} for this examination.",
                details={"exam_date": str(exam_date), "session_type": session_type},
            )

        if is_active:
            same_day = self._exam_repo.list_sessions_on_date(session, exam.id, exam_date)
            for other in same_day:
                if other.id == exclude_session_id:
                    continue
                if start_time < other.end_time and end_time > other.start_time:
                    raise ConflictError(
                        f"Session time {start_time}–{end_time} overlaps with existing active session "
                        f"'{other.session_name}' ({other.start_time}–{other.end_time}).",
                        details={"conflicting_session_id": str(other.id)},
                    )

    def create_session(
        self,
        session: Session,
        exam_id: uuid.UUID,
        payload: ExaminationSessionCreate,
    ) -> ExaminationSessionResponse:
        exam = self._get_exam_or_404(session, exam_id)
        if payload.is_active and (not exam.is_active or exam.status == "archived"):
            raise BadRequestError(
                f"Inactive or archived examination '{exam.code}' cannot accept new active sessions."
            )

        self._validate_session_window(
            session,
            exam,
            exam_date=payload.exam_date,
            session_type=payload.session_type,
            start_time=payload.start_time,
            end_time=payload.end_time,
            reporting_time=payload.reporting_time,
            is_active=payload.is_active,
        )

        exam_session = ExaminationSession(
            examination_id=exam.id,
            exam_date=payload.exam_date,
            session_name=payload.session_name,
            session_type=payload.session_type,
            start_time=payload.start_time,
            end_time=payload.end_time,
            reporting_time=payload.reporting_time,
            status=payload.status,
            is_active=payload.is_active,
            instructions=payload.instructions,
        )
        try:
            created = self._exam_repo.create_session(session, exam_session)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Session conflicts with an existing session for this date and type.") from exc

        return self._to_session_response(session, created)

    def update_session(
        self,
        session: Session,
        session_id: uuid.UUID,
        payload: ExaminationSessionUpdate,
    ) -> ExaminationSessionResponse:
        exam_session = self._exam_repo.get_session_by_id(session, session_id)
        if exam_session is None:
            raise ResourceNotFoundError(
                f"Examination session '{session_id}' was not found.",
                details={"session_id": str(session_id)},
            )
        exam = self._get_exam_or_404(session, exam_session.examination_id)

        target_active = payload.is_active if payload.is_active is not None else exam_session.is_active
        if target_active and (not exam.is_active or exam.status == "archived"):
            raise BadRequestError("Cannot activate session under an inactive or archived examination.")

        target_date = payload.exam_date if payload.exam_date is not None else exam_session.exam_date
        target_type = payload.session_type if payload.session_type is not None else exam_session.session_type
        target_start = payload.start_time if payload.start_time is not None else exam_session.start_time
        target_end = payload.end_time if payload.end_time is not None else exam_session.end_time
        target_reporting = (
            payload.reporting_time if "reporting_time" in payload.model_fields_set else exam_session.reporting_time
        )

        self._validate_session_window(
            session,
            exam,
            exam_date=target_date,
            session_type=target_type,
            start_time=target_start,
            end_time=target_end,
            reporting_time=target_reporting,
            is_active=target_active,
            exclude_session_id=exam_session.id,
        )

        exam_session.exam_date = target_date
        exam_session.session_type = target_type
        exam_session.start_time = target_start
        exam_session.end_time = target_end
        exam_session.reporting_time = target_reporting
        exam_session.is_active = target_active

        for field in ("session_name", "status", "instructions"):
            if field in payload.model_fields_set:
                setattr(exam_session, field, getattr(payload, field))

        updated = self._exam_repo.update_session(session, exam_session)
        session.commit()
        return self._to_session_response(session, updated)

    def deactivate_session(self, session: Session, session_id: uuid.UUID) -> ExaminationSessionResponse:
        exam_session = self._exam_repo.get_session_by_id(session, session_id)
        if exam_session is None:
            raise ResourceNotFoundError(
                f"Examination session '{session_id}' was not found.",
                details={"session_id": str(session_id)},
            )
        exam_session.is_active = False
        exam_session.status = "inactive"
        updated = self._exam_repo.update_session(session, exam_session)
        session.commit()
        return self._to_session_response(session, updated)

    # --- Examination Subject Mapping ---

    def list_subject_mappings(
        self,
        session: Session,
        exam_id: uuid.UUID,
        *,
        is_active: bool | None = None,
    ) -> list[ExaminationSubjectResponse]:
        self._get_exam_or_404(session, exam_id)
        mappings = self._exam_repo.list_subject_mappings(session, exam_id, is_active=is_active)
        return [self._to_mapping_response(session, mapping) for mapping in mappings]

    def map_subject_to_examination(
        self,
        session: Session,
        exam_id: uuid.UUID,
        payload: ExaminationSubjectCreate,
    ) -> ExaminationSubjectResponse:
        exam = self._get_exam_or_404(session, exam_id)
        if not exam.is_active or exam.status == "archived":
            raise BadRequestError("Cannot map subjects to an inactive or archived examination.")

        subject = self._subject_repo.get_by_id(session, payload.subject_id)
        if subject is None:
            raise BadRequestError(f"Subject '{payload.subject_id}' does not exist.")
        if not subject.is_active:
            raise BadRequestError(f"Subject '{subject.code}' is inactive and cannot be mapped.")

        exam_session = self._exam_repo.get_session_by_id(session, payload.session_id)
        if exam_session is None:
            raise BadRequestError(f"Examination session '{payload.session_id}' does not exist.")
        if exam_session.examination_id != exam.id:
            raise BadRequestError("Selected session belongs to a different examination.")
        if not exam_session.is_active:
            raise BadRequestError("Cannot assign a subject to an inactive examination session.")

        existing = self._exam_repo.get_mapping_by_exam_and_subject(session, exam.id, subject.id)
        if existing is not None:
            raise ConflictError(
                f"Subject '{subject.code}' is already mapped to examination '{exam.code}'.",
                details={"subject_id": str(subject.id), "examination_id": str(exam.id)},
            )

        mapping = ExaminationSubject(
            examination_id=exam.id,
            subject_id=subject.id,
            session_id=exam_session.id,
            question_paper_code=payload.question_paper_code,
            subject_notes=payload.subject_notes,
            is_active=payload.is_active,
        )
        created = self._exam_repo.create_subject_mapping(session, mapping)
        session.commit()
        return self._to_mapping_response(session, created)

    def update_subject_mapping(
        self,
        session: Session,
        mapping_id: uuid.UUID,
        payload: ExaminationSubjectUpdate,
    ) -> ExaminationSubjectResponse:
        mapping = self._exam_repo.get_mapping_by_id(session, mapping_id)
        if mapping is None:
            raise ResourceNotFoundError(
                f"Examination subject mapping '{mapping_id}' was not found.",
                details={"mapping_id": str(mapping_id)},
            )

        if payload.session_id is not None and payload.session_id != mapping.session_id:
            new_session = self._exam_repo.get_session_by_id(session, payload.session_id)
            if new_session is None or new_session.examination_id != mapping.examination_id:
                raise BadRequestError("Target session does not belong to this examination.")
            if not new_session.is_active:
                raise BadRequestError("Cannot reassign subject to an inactive examination session.")
            mapping.session_id = new_session.id

        for field in ("question_paper_code", "subject_notes", "is_active"):
            if field in payload.model_fields_set:
                setattr(mapping, field, getattr(payload, field))

        updated = self._exam_repo.update_subject_mapping(session, mapping)
        session.commit()
        return self._to_mapping_response(session, updated)

    def remove_subject_mapping(self, session: Session, mapping_id: uuid.UUID) -> ExaminationSubjectDeleteResponse:
        mapping = self._exam_repo.get_mapping_by_id(session, mapping_id)
        if mapping is None:
            raise ResourceNotFoundError(
                f"Examination subject mapping '{mapping_id}' was not found.",
                details={"mapping_id": str(mapping_id)},
            )

        eligible_count = self._exam_repo.get_mapping_eligibility_count(session, mapping.id)
        if eligible_count > 0:
            raise ConflictError(
                f"Cannot remove subject '{mapping.subject.code}' because {eligible_count} active student "
                "eligibility record(s) exist. Deactivate the mapping or remove eligibilities first.",
                details={"mapping_id": str(mapping_id), "eligible_student_count": eligible_count},
            )

        subject_code = mapping.subject.code
        self._exam_repo.delete_subject_mapping(session, mapping)
        session.commit()
        return ExaminationSubjectDeleteResponse(
            deleted_mapping_id=mapping_id,
            message=f"Subject '{subject_code}' removed from examination.",
        )
