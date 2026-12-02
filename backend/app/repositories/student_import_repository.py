"""Repository for StudentImport and StudentImportRow persistence."""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.student_import import StudentImport, StudentImportRow


class StudentImportRepository:
    """Encapsulates SQLAlchemy persistence for Excel import batches and rows."""

    def create_import(self, session: Session, student_import: StudentImport) -> StudentImport:
        session.add(student_import)
        session.flush()
        session.refresh(student_import)
        return student_import

    def get_by_id(self, session: Session, import_id: uuid.UUID) -> StudentImport | None:
        return session.get(StudentImport, import_id)

    def get_rows(self, session: Session, import_id: uuid.UUID) -> list[StudentImportRow]:
        return list(
            session.execute(
                select(StudentImportRow)
                .where(StudentImportRow.import_id == import_id)
                .order_by(StudentImportRow.row_number.asc())
            )
            .scalars()
            .all()
        )

    def replace_rows(
        self,
        session: Session,
        import_id: uuid.UUID,
        rows: list[StudentImportRow],
    ) -> list[StudentImportRow]:
        session.execute(delete(StudentImportRow).where(StudentImportRow.import_id == import_id))
        session.flush()
        if rows:
            session.add_all(rows)
            session.flush()
        return self.get_rows(session, import_id)

    def update_import(self, session: Session, student_import: StudentImport) -> StudentImport:
        session.add(student_import)
        session.flush()
        session.refresh(student_import)
        return student_import
