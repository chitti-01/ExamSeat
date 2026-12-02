"""Repository for Examination, ExaminationSession, and ExaminationSubject persistence."""

from datetime import date
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.examination import Examination
from app.models.examination_import import ExaminationImport
from app.models.examination_session import ExaminationSession
from app.models.examination_subject import ExaminationSubject
from app.models.student_eligibility import StudentEligibility
from app.models.subject import Subject


class ExaminationRepository:
    """Encapsulates SQLAlchemy queries for Examinations, Sessions, and Subject mappings."""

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
    ) -> tuple[list[Examination], int]:
        stmt = select(Examination)
        count_stmt = select(func.count(Examination.id))

        filters = []
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Examination.code.ilike(term),
                    Examination.name.ilike(term),
                    Examination.description.ilike(term),
                )
            )
        if exam_type:
            filters.append(Examination.exam_type == exam_type.strip().lower().replace(" ", "_"))
        if academic_year:
            filters.append(Examination.academic_year == academic_year.strip())
        if semester is not None:
            filters.append(Examination.semester == semester)
        if status:
            filters.append(Examination.status == status.strip().lower())
        if is_active is not None:
            filters.append(Examination.is_active.is_(is_active))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_columns = {
            "code": Examination.code,
            "name": Examination.name,
            "start_date": Examination.start_date,
            "end_date": Examination.end_date,
            "academic_year": Examination.academic_year,
            "created_at": Examination.created_at,
        }
        sort_col = sort_columns.get(sort_by, Examination.start_date)
        order_expr = sort_col.desc() if sort_order.lower() == "desc" else sort_col.asc()

        total = int(session.execute(count_stmt).scalar_one())
        items = list(
            session.execute(
                stmt.order_by(order_expr, Examination.code.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        return items, total

    def get_counts_for_exam(self, session: Session, exam_id: uuid.UUID) -> tuple[int, int, int]:
        session_count = int(
            session.execute(
                select(func.count(ExaminationSession.id)).where(
                    ExaminationSession.examination_id == exam_id,
                    ExaminationSession.is_active.is_(True),
                )
            ).scalar_one()
        )
        subject_count = int(
            session.execute(
                select(func.count(ExaminationSubject.id)).where(
                    ExaminationSubject.examination_id == exam_id,
                    ExaminationSubject.is_active.is_(True),
                )
            ).scalar_one()
        )
        eligible_count = int(
            session.execute(
                select(func.count(StudentEligibility.id)).where(
                    StudentEligibility.examination_id == exam_id,
                    StudentEligibility.is_active.is_(True),
                )
            ).scalar_one()
        )
        return session_count, subject_count, eligible_count

    def get_stats(self, session: Session) -> dict[str, int]:
        today = date.today()
        total_exams = int(session.execute(select(func.count(Examination.id))).scalar_one())
        upcoming_exams = int(
            session.execute(
                select(func.count(Examination.id)).where(
                    Examination.is_active.is_(True),
                    Examination.status != "archived",
                    Examination.end_date >= today,
                )
            ).scalar_one()
        )
        active_exams = int(
            session.execute(
                select(func.count(Examination.id)).where(
                    Examination.is_active.is_(True),
                    Examination.status != "archived",
                )
            ).scalar_one()
        )
        archived_exams = int(
            session.execute(
                select(func.count(Examination.id)).where(Examination.status == "archived")
            ).scalar_one()
        )
        active_sessions = int(
            session.execute(
                select(func.count(ExaminationSession.id)).where(ExaminationSession.is_active.is_(True))
            ).scalar_one()
        )
        total_subjects = int(
            session.execute(select(func.count(Subject.id)).where(Subject.is_active.is_(True))).scalar_one()
        )
        eligible_count = int(
            session.execute(
                select(func.count(StudentEligibility.id)).where(StudentEligibility.is_active.is_(True))
            ).scalar_one()
        )
        pending_imports = int(
            session.execute(
                select(func.count(ExaminationImport.id)).where(
                    ExaminationImport.status.in_(["uploaded", "previewed"])
                )
            ).scalar_one()
        )
        failed_imports = int(
            session.execute(
                select(func.count(ExaminationImport.id)).where(
                    or_(
                        ExaminationImport.status == "failed",
                        ExaminationImport.failed_count > 0,
                    )
                )
            ).scalar_one()
        )
        return {
            "total_examinations": total_exams,
            "upcoming_examinations": upcoming_exams,
            "active_examinations": active_exams,
            "archived_examinations": archived_exams,
            "active_sessions": active_sessions,
            "total_subjects": total_subjects,
            "eligible_student_count": eligible_count,
            "pending_imports": pending_imports,
            "failed_imports": failed_imports,
        }

    def has_dependents(self, session: Session, exam_id: uuid.UUID) -> bool:
        for model in (ExaminationSession, ExaminationSubject, StudentEligibility, ExaminationImport):
            count = int(
                session.execute(select(func.count(model.id)).where(model.examination_id == exam_id)).scalar_one()
            )
            if count > 0:
                return True
        return False

    def get_by_id(self, session: Session, exam_id: uuid.UUID) -> Examination | None:
        return session.get(Examination, exam_id)

    def get_by_code(self, session: Session, code: str) -> Examination | None:
        normalized = "".join(code.strip().upper().split())
        return session.execute(select(Examination).where(Examination.code == normalized)).scalar_one_or_none()

    def create_examination(self, session: Session, exam: Examination) -> Examination:
        session.add(exam)
        session.flush()
        session.refresh(exam)
        return exam

    def update_examination(self, session: Session, exam: Examination) -> Examination:
        session.add(exam)
        session.flush()
        session.refresh(exam)
        return exam

    def delete_examination(self, session: Session, exam: Examination) -> None:
        session.delete(exam)
        session.flush()

    # --- Sessions ---

    def list_sessions(
        self,
        session: Session,
        exam_id: uuid.UUID,
        *,
        is_active: bool | None = None,
    ) -> list[ExaminationSession]:
        stmt = select(ExaminationSession).where(ExaminationSession.examination_id == exam_id)
        if is_active is not None:
            stmt = stmt.where(ExaminationSession.is_active.is_(is_active))
        return list(
            session.execute(
                stmt.order_by(ExaminationSession.exam_date.asc(), ExaminationSession.start_time.asc())
            )
            .scalars()
            .all()
        )

    def get_session_by_id(self, session: Session, session_id: uuid.UUID) -> ExaminationSession | None:
        return session.get(ExaminationSession, session_id)

    def get_session_by_date_type(
        self,
        session: Session,
        exam_id: uuid.UUID,
        exam_date: date,
        session_type: str,
    ) -> ExaminationSession | None:
        return session.execute(
            select(ExaminationSession).where(
                ExaminationSession.examination_id == exam_id,
                ExaminationSession.exam_date == exam_date,
                ExaminationSession.session_type == session_type.strip().upper(),
            )
        ).scalar_one_or_none()

    def list_sessions_on_date(
        self,
        session: Session,
        exam_id: uuid.UUID,
        exam_date: date,
    ) -> list[ExaminationSession]:
        return list(
            session.execute(
                select(ExaminationSession).where(
                    ExaminationSession.examination_id == exam_id,
                    ExaminationSession.exam_date == exam_date,
                    ExaminationSession.is_active.is_(True),
                )
            )
            .scalars()
            .all()
        )

    def get_session_subject_count(self, session: Session, session_id: uuid.UUID) -> int:
        return int(
            session.execute(
                select(func.count(ExaminationSubject.id)).where(
                    ExaminationSubject.session_id == session_id,
                    ExaminationSubject.is_active.is_(True),
                )
            ).scalar_one()
        )

    def create_session(self, session: Session, exam_session: ExaminationSession) -> ExaminationSession:
        session.add(exam_session)
        session.flush()
        session.refresh(exam_session)
        return exam_session

    def update_session(self, session: Session, exam_session: ExaminationSession) -> ExaminationSession:
        session.add(exam_session)
        session.flush()
        session.refresh(exam_session)
        return exam_session

    # --- Examination Subject Mappings ---

    def list_subject_mappings(
        self,
        session: Session,
        exam_id: uuid.UUID,
        *,
        is_active: bool | None = None,
    ) -> list[ExaminationSubject]:
        stmt = (
            select(ExaminationSubject)
            .options(
                joinedload(ExaminationSubject.subject).joinedload(Subject.branch),
                joinedload(ExaminationSubject.session),
            )
            .where(ExaminationSubject.examination_id == exam_id)
        )
        if is_active is not None:
            stmt = stmt.where(ExaminationSubject.is_active.is_(is_active))
        return list(session.execute(stmt.order_by(ExaminationSubject.created_at.asc())).unique().scalars().all())

    def get_mapping_by_id(self, session: Session, mapping_id: uuid.UUID) -> ExaminationSubject | None:
        return session.execute(
            select(ExaminationSubject)
            .options(
                joinedload(ExaminationSubject.subject).joinedload(Subject.branch),
                joinedload(ExaminationSubject.session),
            )
            .where(ExaminationSubject.id == mapping_id)
        ).unique().scalar_one_or_none()

    def get_mapping_by_exam_and_subject(
        self,
        session: Session,
        exam_id: uuid.UUID,
        subject_id: uuid.UUID,
    ) -> ExaminationSubject | None:
        return session.execute(
            select(ExaminationSubject)
            .options(
                joinedload(ExaminationSubject.subject).joinedload(Subject.branch),
                joinedload(ExaminationSubject.session),
            )
            .where(
                ExaminationSubject.examination_id == exam_id,
                ExaminationSubject.subject_id == subject_id,
            )
        ).unique().scalar_one_or_none()

    def get_mapping_eligibility_count(self, session: Session, mapping_id: uuid.UUID) -> int:
        return int(
            session.execute(
                select(func.count(StudentEligibility.id)).where(
                    StudentEligibility.examination_subject_id == mapping_id,
                    StudentEligibility.is_active.is_(True),
                )
            ).scalar_one()
        )

    def create_subject_mapping(self, session: Session, mapping: ExaminationSubject) -> ExaminationSubject:
        session.add(mapping)
        session.flush()
        return self.get_mapping_by_id(session, mapping.id) or mapping

    def update_subject_mapping(self, session: Session, mapping: ExaminationSubject) -> ExaminationSubject:
        session.add(mapping)
        session.flush()
        session.expire(mapping, ["subject", "session"])
        return self.get_mapping_by_id(session, mapping.id) or mapping

    def delete_subject_mapping(self, session: Session, mapping: ExaminationSubject) -> None:
        session.delete(mapping)
        session.flush()
