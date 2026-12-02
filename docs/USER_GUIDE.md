# ExamSeat — User & Operations Guide

## 1. Roles & Permissions
| Role | Primary Responsibilities |
| --- | --- |
| **SUPER_ADMIN** | System administration, staff account provisioning/deactivation, room assignment scoping for invigilators, system settings, full allocation/report control. |
| **EXAM_CONTROLLER** | Reviews seating conflicts, grants formal approval (`APPROVE`), locks & releases notice-board seating (`PUBLISH`), views users and system audit logs, generates official PDF/Excel sets. |
| **ADMIN** | Manages student records, Excel imports, blocks/rooms/benches, examinations/sessions, subject eligibility uploads, runs seating allocations and previews, generates reports. |
| **INVIGILATOR** | Views room layouts and downloads official reports strictly for their assigned examination halls. |
| **VIEWER** | Read-only inspection of generated seating runs and report history. |

## 2. Standard Examination Cycle Workflow
1. **Sign In & Live Dashboard (`/login`, `/`)**: Open `/login` (with built-in password visibility toggle and validation hints). On first launch, create the initial `SUPER_ADMIN` account (username >= 3 non-space chars, valid email, password >= 8 chars with at least 1 letter and 1 number). Once signed in, the Dashboard (`/`) displays live student/room/seat KPIs, upcoming exam sessions, room utilization bars, subject counts, recent imports, open conflicts, and recent audit activity.
2. **Verify Master Data**:
   - **Students (`/students`)**: Maintain `Branch` codes and upload student master Excel sheets using the guided 7-step mapper.
   - **Blocks & Rooms (`/blocks-rooms`)**: Configure buildings, rooms, mixed 2-seater/3-seater benches, and disable damaged physical seats.
3. **Configure Examination & Eligibility (`/examinations`)**:
   - Create an examination, add dated `FN`/`AN` time-slotted sessions, map reusable subjects (`regular` or `elective`), define elective groups, and import session eligibility rosters. Unknown USNs are flagged cleanly in downloadable failed-row Excel error reports.
4. **Generate & Preview Seating (`/regular-seating`, `/elective-seating`, `/allocations/new`)**:
   - Select session, room/block scope, and policy options (`row_major`, `column_major`, or `serpentine`; reserved accommodation seats).
   - Run **Readiness Check** and **Preview Seating** (zero DB writes) before committing.
5. **Review, Adjust & Publish (`/allocations/:id`)**:
   - Inspect interactive room bench grids, move/swap individual students with mandatory audit reasons, and resolve/acknowledge conflicts.
   - Controller clicks **Approve Run** (explicitly acknowledging provisional banner if `V-01`–`V-10` remain unconfirmed) and then **Publish Seating**. Once `PUBLISHED`, manual edits are locked; further updates create an audited `v(N+1)` version cleanly.
6. **Download Official Reports (`/reports`)**:
   - Filter by Examination, Session, and Allocation Run, select orientation/room scope, and download any of the 5 printable ReportLab PDFs or 4 OpenPyXL Excel workbooks.
7. **Users, Audit Logs & Settings (`/users`, `/audit-logs`, `/settings`)**:
   - `SUPER_ADMIN` manages users/roles (`EXAM_CONTROLLER` read-only) and room assignments; `/audit-logs` tracks system-wide actions; `/settings` governs `R-01`–`R-06` and `V-01`–`V-10` defaults with full change history.

## 3. Running Locally for Development
```powershell
# 1. Start PostgreSQL 16 container (from repository root)
docker compose -f infrastructure\docker-compose.yml -f infrastructure\docker-compose.dev.yml --env-file .env up -d

# 2. Apply migrations & start FastAPI backend
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 3. Start Vite frontend (in another terminal)
cd frontend
npm run dev
```

## 3. Provisional Notice Reminder
Whenever university policy checklist items `V-01`–`V-10` remain `UNRESOLVED`, ExamSeat displays a visible amber **`PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED`** notice across allocation screens and stamps it inside all generated PDF and Excel headers/footers.
