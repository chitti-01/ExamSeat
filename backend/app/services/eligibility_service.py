"""Business service for Student Eligibility and Multi-Branch Elective Groups."""

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ResourceNotFoundError
from app.models.elective_group import ElectiveGroup
from app.models.student_eligibility import StudentEligibility
from app.repositories.eligibility_repository import EligibilityRepository
from app.repositories.examination_repository import ExaminationRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.common import PaginatedResponse
from app.schemas.examination import (
    BranchCountItem,
    ElectiveGroupCreate,
    ElectiveGroupResponse,
    ElectiveGroupUpdate,
    StudentEligibilityCreate,
    StudentEligibilityResponse,
    StudentEligibilityUpdate,
)


class EligibilityService:
    """Manages examination-specific student eligibilities and multi-branch elective groups."""

    def __init__(
        self,
        eligibility_repo: EligibilityRepository | None = None,
        exam_repo: ExaminationRepository | None = None,
        student_repo: StudentRepository | None = None,
    ) -> None:
        self._eligibility_repo = eligibility_repo or EligibilityRepository()
        self._exam_repo = exam_repo or ExaminationRepository()
        self._student_repo = student_repo or StudentRepository()

    def _to_eligibility_response(self, row: StudentEligibility) -> StudentEligibilityResponse:
        return StudentEligibilityResponse(
            id=row.id,
            student_id=row.student_id,
            student_usn=row.student.usn,
            student_name=row.student.full_name,
            student_branch_code=row.student.branch.code,
            student_branch_name=row.student.branch.display_name,
            examination_id=row.examination_id,
            examination_code=row.examination.code,
            subject_id=row.subject_id,
            subject_code=row.subject.code,
            subject_name=row.subject.name,
            subject_category=row.subject.category,
            examination_subject_id=row.examination_subject_id,
            session_id=row.session_id,
            session_name=row.session.session_name,
            exam_date=row.session.exam_date,
            elective_group_id=row.elective_group_id,
            elective_group_code=row.elective_group.group_code if row.elective_group else None,
            eligibility_status=row.eligibility_status,
            validation_status=row.validation_status,
            import_source=row.import_source,
            import_id=row.import_id,
            remarks=row.remarks,
            is_active=row.is_active,
            registered_at=row.registered_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def _to_elective_group_response(self, session: Session, group: ElectiveGroup) -> ElectiveGroupResponse:
        student_count, breakdown_rows = self._eligibility_repo.get_elective_branch_breakdown(
            session,
            group.id,
            group.examination_subject_id,
        )
        subject = group.examination_subject.subject
        return ElectiveGroupResponse(
            id=group.id,
            examination_id=group.examination_id,
            examination_subject_id=group.examination_subject_id,
            subject_code=subject.code,
            subject_name=subject.name,
            group_code=group.group_code,
            group_name=group.group_name,
            grouping_policy=group.grouping_policy,
            overflow_policy=group.overflow_policy,
            notes=group.notes,
            is_active=group.is_active,
            student_count=student_count,
            branch_breakdown=[
                BranchCountItem(branch_code=code, branch_name=name, student_count=cnt)
                for code, name, cnt in breakdown_rows
            ],
            created_at=group.created_at,
            updated_at=group.updated_at,
        )

    # --- Eligibilities ---

    def list_eligibilities(
        self,
        session: Session,
        *,
        examination_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        session_id: uuid.UUID | None = None,
        elective_group_id: uuid.UUID | None = None,
        branch_id: uuid.UUID | None = None,
        eligibility_status: str | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[StudentEligibilityResponse]:
        rows, total = self._eligibility_repo.list_eligibilities(
            session,
            examination_id=examination_id,
            subject_id=subject_id,
            session_id=session_id,
            elective_group_id=elective_group_id,
            branch_id=branch_id,
            eligibility_status=eligibility_status,
            is_active=is_active,
            search=search,
            page=page,
            page_size=page_size,
        )
        return PaginatedResponse.create(
            items=[self._to_eligibility_response(row) for row in rows],
            total=total,
            page=page,
            page_size=page_size,
        )

    def create_eligibility(
        self,
        session: Session,
        payload: StudentEligibilityCreate,
    ) -> StudentEligibilityResponse:
        student = self._student_repo.get_by_id(session, payload.student_id)
        if student is None:
            raise BadRequestError(f"Student '{payload.student_id}' does not exist.")
        if not student.is_active:
            raise BadRequestError(f"Student '{student.usn}' is inactive in the master registry.")

        exam = self._exam_repo.get_by_id(session, payload.examination_id)
        if exam is None or not exam.is_active or exam.status == "archived":
            raise BadRequestError("Target examination is missing, inactive, or archived.")

        mapping = self._exam_repo.get_mapping_by_exam_and_subject(
            session,
            payload.examination_id,
            payload.subject_id,
        )
        if mapping is None or not mapping.is_active:
            raise BadRequestError("Subject is not actively mapped to the selected examination.")

        target_session_id = payload.session_id or mapping.session_id
        if target_session_id != mapping.session_id:
            target_session = self._exam_repo.get_session_by_id(session, target_session_id)
            if target_session is None or target_session.examination_id != payload.examination_id:
                raise BadRequestError("Selected session does not belong to this examination.")

        if payload.elective_group_id is not None:
            group = self._eligibility_repo.get_elective_group_by_id(session, payload.elective_group_id)
            if group is None or group.examination_id != payload.examination_id:
                raise BadRequestError("Elective group does not belong to this examination.")
            if group.examination_subject_id != mapping.id:
                raise BadRequestError("Elective group does not match the selected examination subject.")

        existing = self._eligibility_repo.get_by_student_exam_subject(
            session,
            payload.student_id,
            payload.examination_id,
            payload.subject_id,
        )
        if existing is not None:
            raise ConflictError(
                f"Eligibility record already exists for student '{student.usn}' and subject '{mapping.subject.code}'.",
                details={"student_id": str(student.id), "subject_id": str(mapping.subject_id)},
            )

        eligibility = StudentEligibility(
            student_id=student.id,
            examination_id=exam.id,
            subject_id=mapping.subject_id,
            examination_subject_id=mapping.id,
            session_id=target_session_id,
            elective_group_id=payload.elective_group_id,
            eligibility_status=payload.eligibility_status,
            validation_status="validated",
            import_source="manual",
            remarks=payload.remarks,
            is_active=payload.is_active,
        )
        try:
            created = self._eligibility_repo.create(session, eligibility)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Duplicate student eligibility record.") from exc

        return self._to_eligibility_response(created)

    def update_eligibility(
        self,
        session: Session,
        eligibility_id: uuid.UUID,
        payload: StudentEligibilityUpdate,
    ) -> StudentEligibilityResponse:
        row = self._eligibility_repo.get_by_id(session, eligibility_id)
        if row is None:
            raise ResourceNotFoundError(
                f"Eligibility record '{eligibility_id}' was not found.",
                details={"eligibility_id": str(eligibility_id)},
            )

        if "elective_group_id" in payload.model_fields_set and payload.elective_group_id is not None:
            group = self._eligibility_repo.get_elective_group_by_id(session, payload.elective_group_id)
            if group is None or group.examination_subject_id != row.examination_subject_id:
                raise BadRequestError("Elective group does not match this examination subject.")

        for field in ("eligibility_status", "validation_status", "elective_group_id", "remarks", "is_active"):
            if field in payload.model_fields_set:
                setattr(row, field, getattr(payload, field))

        updated = self._eligibility_repo.update(session, row)
        session.commit()
        return self._to_eligibility_response(updated)

    def remove_eligibility(self, session: Session, eligibility_id: uuid.UUID) -> StudentEligibilityResponse:
        """Safely deactivate eligibility without modifying the Student master record."""
        row = self._eligibility_repo.get_by_id(session, eligibility_id)
        if row is None:
            raise ResourceNotFoundError(
                f"Eligibility record '{eligibility_id}' was not found.",
                details={"eligibility_id": str(eligibility_id)},
            )
        row.is_active = False
        row.eligibility_status = "removed"
        updated = self._eligibility_repo.update(session, row)
        session.commit()
        return self._to_eligibility_response(updated)

    # --- Elective Groups ---

    def list_elective_groups(
        self,
        session: Session,
        *,
        examination_id: uuid.UUID | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> PaginatedResponse[ElectiveGroupResponse]:
        groups, total = self._eligibility_repo.list_elective_groups(
            session,
            examination_id=examination_id,
            is_active=is_active,
            search=search,
            page=page,
            page_size=page_size,
        )
        return PaginatedResponse.create(
            items=[self._to_elective_group_response(session, g) for g in groups],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_elective_group(self, session: Session, group_id: uuid.UUID) -> ElectiveGroupResponse:
        group = self._eligibility_repo.get_elective_group_by_id(session, group_id)
        if group is None:
            raise ResourceNotFoundError(
                f"Elective group '{group_id}' was not found.",
                details={"group_id": str(group_id)},
            )
        return self._to_elective_group_response(session, group)

    def create_elective_group(self, session: Session, payload: ElectiveGroupCreate) -> ElectiveGroupResponse:
        mapping = self._exam_repo.get_mapping_by_id(session, payload.examination_subject_id)
        if mapping is None or mapping.examination_id != payload.examination_id:
            raise BadRequestError("Examination subject mapping does not belong to the selected examination.")
        if "elective" not in mapping.subject.category.lower():
            raise BadRequestError(
                f"Subject '{mapping.subject.code}' has category '{mapping.subject.category}'; "
                "elective groups require an elective subject."
            )

        if self._eligibility_repo.get_elective_group_by_code(session, payload.examination_id, payload.group_code):
            raise ConflictError(
                f"Elective group code '{payload.group_code}' already exists in this examination.",
                details={"group_code": payload.group_code},
            )

        group = ElectiveGroup(
            examination_id=payload.examination_id,
            examination_subject_id=mapping.id,
            group_code=payload.group_code,
            group_name=payload.group_name,
            grouping_policy=payload.grouping_policy,
            overflow_policy=payload.overflow_policy,
            notes=payload.notes,
            is_active=payload.is_active,
        )
        created = self._eligibility_repo.create_elective_group(session, group)
        session.commit()
        return self._to_elective_group_response(session, created)

    def update_elective_group(
        self,
        session: Session,
        group_id: uuid.UUID,
        payload: ElectiveGroupUpdate,
    ) -> ElectiveGroupResponse:
        group = self._eligibility_repo.get_elective_group_by_id(session, group_id)
        if group is None:
            raise ResourceNotFoundError(
                f"Elective group '{group_id}' was not found.",
                details={"group_id": str(group_id)},
            )

        if payload.group_code is not None and payload.group_code != group.group_code:
            dup = self._eligibility_repo.get_elective_group_by_code(
                session, group.examination_id, payload.group_code
            )
            if dup is not None and dup.id != group.id:
                raise ConflictError(f"Elective group code '{payload.group_code}' already exists in this examination.")
            group.group_code = payload.group_code

        for field in ("group_name", "grouping_policy", "overflow_policy", "notes", "is_active"):
            if field in payload.model_fields_set:
                setattr(group, field, getattr(payload, field))

        updated = self._eligibility_repo.update_elective_group(session, group)
        session.commit()
        return self._to_elective_group_response(session, updated)

    def deactivate_elective_group(self, session: Session, group_id: uuid.UUID) -> ElectiveGroupResponse:
        group = self._eligibility_repo.get_elective_group_by_id(session, group_id)
        if group is None:
            raise ResourceNotFoundError(
                f"Elective group '{group_id}' was not found.",
                details={"group_id": str(group_id)},
            )
        group.is_active = False
        updated = self._eligibility_repo.update_elective_group(session, group)
        session.commit()
        return self._to_elective_group_response(session, updated)
