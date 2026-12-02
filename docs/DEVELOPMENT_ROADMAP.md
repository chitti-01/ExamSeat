# ExamSeat — Development Roadmap

## Phase 1: Project Initialization & Foundation *(Completed)*
- Monorepo scaffolding, PostgreSQL 16 Docker Compose, FastAPI core, SQLAlchemy 2.0 + Alembic baseline, and React admin shell.

## Phase 2: Student Management & Guided Excel Import *(Completed on `feature/student-management`)*
- Configurable `Branch` master, reusable `Student` master, configurable `UsnParserService` (`2082408047` hypothesis), and guided 7-step Excel student onboarding.

## Phase 3A: Block, Room & Physical Seating Configuration *(Completed on `feature/room-management`)*
- `Block`, `Room`, `Bench`, and `SeatPosition` relational schema, visual Room Layout Editor (mixed 3-seater/2-seater benches, seat toggles), and authoritative backend capacity calculator.

## Phase 3B: Examination, Subject, Session & Student Eligibility Management *(Completed on `feature/examination-management`)*
- `Examination`, `ExaminationSession`, reusable `Subject`, `ExaminationSubject`, `ElectiveGroup`, `StudentEligibility`, and `ExaminationImport` / `ExaminationImportRow` models & Alembic migration (`d97e8cf2b558`).
- Configurable examination types & session labels, time-overlap & date-window validation, safe archival/deletion.
- Guided Excel examination eligibility import validating strictly against the Student master registry (rejecting unknown USNs without auto-creating students), plus `.xlsx` failed-row reports and multi-branch elective groups.
- Full frontend Examination Management workspace and live Dashboard statistics.

## Phase 4: Regular & Elective Seating Allocation Engines *(Next)*
**Prerequisites:** Formal university confirmation of unresolved rules `V-01` through `V-09` in `docs/ALLOCATION_RULES.md`.
- Regular seating allocation engine (`app/services/allocation/`) mapping `Senior – Junior – Senior` (3-seater) and `Junior – Senior` (2-seater) onto physical `SeatPosition` entities.
- Elective seating allocation engine (`app/services/elective/`) with configurable room/block grouping and conflict reporting when cohorts exceed capacity.

## Phase 5: Official Reports & Exports (Excel & PDF)
**Prerequisites:** Confirmation of official university templates (`V-10`).
- OpenPyXL Excel room-wise seating exports and ReportLab printable PDF hall notices & invigilator charts.

## Phase 6: Authentication, Audit & Production Hardening
- Role-based access control, audit logs, CI/CD, and production deployment hardening.
