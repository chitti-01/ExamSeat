"""Business service for reusable Subject master management."""

from datetime import datetime, timezone
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ResourceNotFoundError
from app.models.subject import Subject
from app.repositories.branch_repository import BranchRepository
from app.repositories.subject_repository import SubjectRepository
from app.schemas.common import PaginatedResponse
from app.schemas.examination import SubjectCreate, SubjectResponse, SubjectUpdate


class SubjectService:
    """Manages reusable academic Subject records independent of specific examinations."""

    def __init__(
        self,
        subject_repo: SubjectRepository | None = None,
        branch_repo: BranchRepository | None = None,
    ) -> None:
        self._subject_repo = subject_repo or SubjectRepository()
        self._branch_repo = branch_repo or BranchRepository()

    def list_subjects(
        self,
        session: Session,
        *,
        search: str | None = None,
        branch_id: uuid.UUID | None = None,
        semester: int | None = None,
        category: str | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "code",
        sort_order: str = "asc",
    ) -> PaginatedResponse[SubjectResponse]:
        items, total = self._subject_repo.list_subjects(
            session,
            search=search,
            branch_id=branch_id,
            semester=semester,
            category=category,
            is_active=is_active,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return PaginatedResponse.create(
            items=[SubjectResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_subject(self, session: Session, subject_id: uuid.UUID) -> SubjectResponse:
        subject = self._subject_repo.get_by_id(session, subject_id)
        if subject is None:
            raise ResourceNotFoundError(
                f"Subject '{subject_id}' was not found.",
                details={"subject_id": str(subject_id)},
            )
        return SubjectResponse.model_validate(subject)

    def create_subject(self, session: Session, payload: SubjectCreate) -> SubjectResponse:
        if self._subject_repo.get_by_code(session, payload.code) is not None:
            raise ConflictError(
                f"Subject with code '{payload.code}' already exists.",
                details={"code": payload.code},
            )

        if payload.branch_id is not None and self._branch_repo.get_by_id(session, payload.branch_id) is None:
            raise BadRequestError(f"Branch '{payload.branch_id}' does not exist.")

        subject = Subject(
            code=payload.code,
            name=payload.name,
            branch_id=payload.branch_id,
            semester=payload.semester,
            category=payload.category,
            credits=payload.credits,
            is_active=payload.is_active,
            deactivated_at=None if payload.is_active else datetime.now(timezone.utc),
        )
        try:
            created = self._subject_repo.create(session, subject)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(
                f"Subject with code '{payload.code}' already exists.",
                details={"code": payload.code},
            ) from exc

        return SubjectResponse.model_validate(created)

    def update_subject(self, session: Session, subject_id: uuid.UUID, payload: SubjectUpdate) -> SubjectResponse:
        subject = self._subject_repo.get_by_id(session, subject_id)
        if subject is None:
            raise ResourceNotFoundError(
                f"Subject '{subject_id}' was not found.",
                details={"subject_id": str(subject_id)},
            )

        if payload.code is not None and payload.code != subject.code:
            duplicate = self._subject_repo.get_by_code(session, payload.code)
            if duplicate is not None and duplicate.id != subject_id:
                raise ConflictError(
                    f"Subject with code '{payload.code}' already exists.",
                    details={"code": payload.code},
                )
            subject.code = payload.code

        if "branch_id" in payload.model_fields_set and payload.branch_id is not None:
            if self._branch_repo.get_by_id(session, payload.branch_id) is None:
                raise BadRequestError(f"Branch '{payload.branch_id}' does not exist.")

        for field in ("name", "branch_id", "semester", "category", "credits"):
            if field in payload.model_fields_set:
                setattr(subject, field, getattr(payload, field))

        if payload.is_active is not None:
            subject.is_active = payload.is_active
            subject.deactivated_at = None if payload.is_active else (subject.deactivated_at or datetime.now(timezone.utc))

        try:
            updated = self._subject_repo.update(session, subject)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Subject update violates unique code constraint.") from exc

        return SubjectResponse.model_validate(updated)

    def deactivate_subject(self, session: Session, subject_id: uuid.UUID) -> SubjectResponse:
        subject = self._subject_repo.get_by_id(session, subject_id)
        if subject is None:
            raise ResourceNotFoundError(
                f"Subject '{subject_id}' was not found.",
                details={"subject_id": str(subject_id)},
            )
        if subject.is_active:
            subject.is_active = False
            subject.deactivated_at = datetime.now(timezone.utc)
            subject = self._subject_repo.update(session, subject)
            session.commit()
        return SubjectResponse.model_validate(subject)
