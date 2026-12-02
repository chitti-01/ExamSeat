"""Repository for ExaminationImport and ExaminationImportRow persistence."""

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.examination_import import ExaminationImport, ExaminationImportRow


class ExaminationImportRepository:
    """Encapsulates SQLAlchemy queries for examination eligibility Excel imports."""

    def list_imports(
        self,
        session: Session,
        *,
        examination_id: uuid.UUID | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ExaminationImport], int]:
        stmt = select(ExaminationImport).options(
            joinedload(ExaminationImport.examination),
            joinedload(ExaminationImport.subject),
            joinedload(ExaminationImport.session),
        )
        count_stmt = select(func.count(ExaminationImport.id))

        filters = []
        if examination_id is not None:
            filters.append(ExaminationImport.examination_id == examination_id)
        if status:
            filters.append(ExaminationImport.status == status.strip().lower())

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(session.execute(count_stmt).scalar_one())
        items = list(
            session.execute(
                stmt.order_by(ExaminationImport.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .unique()
            .scalars()
            .all()
        )
        return items, total

    def create_import(self, session: Session, exam_import: ExaminationImport) -> ExaminationImport:
        session.add(exam_import)
        session.flush()
        return self.get_by_id(session, exam_import.id) or exam_import

    def get_by_id(self, session: Session, import_id: uuid.UUID) -> ExaminationImport | None:
        return session.execute(
            select(ExaminationImport)
            .options(
                joinedload(ExaminationImport.examination),
                joinedload(ExaminationImport.subject),
                joinedload(ExaminationImport.session),
            )
            .where(ExaminationImport.id == import_id)
        ).unique().scalar_one_or_none()

    def get_rows(self, session: Session, import_id: uuid.UUID) -> list[ExaminationImportRow]:
        return list(
            session.execute(
                select(ExaminationImportRow)
                .where(ExaminationImportRow.import_id == import_id)
                .order_by(ExaminationImportRow.row_number.asc())
            )
            .scalars()
            .all()
        )

    def replace_rows(
        self,
        session: Session,
        import_id: uuid.UUID,
        rows: list[ExaminationImportRow],
    ) -> list[ExaminationImportRow]:
        session.execute(delete(ExaminationImportRow).where(ExaminationImportRow.import_id == import_id))
        session.flush()
        if rows:
            session.add_all(rows)
            session.flush()
        return self.get_rows(session, import_id)

    def update_import(self, session: Session, exam_import: ExaminationImport) -> ExaminationImport:
        session.add(exam_import)
        session.flush()
        session.refresh(exam_import)
        return exam_import
