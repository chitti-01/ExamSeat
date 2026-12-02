# ExamSeat — REST API v1 Documentation

## 1. Base URL, Health & Error Envelope
- **Root Health**: `GET /health` -> Application service metadata & status (`200 OK`)
- **API v1 Health**: `GET /api/v1/health` -> API v1 status (`200 OK`)
- **PostgreSQL Health**: `GET /api/v1/health/database` -> PostgreSQL 16 connectivity, version & round-trip latency (`200 OK` or `503 Service Unavailable`)
- **Structured Error Envelope**:
  ```json
  {
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "Human-readable field-specific summary",
      "details": {
        "field_errors": { "password": "..." },
        "errors": []
      },
      "request_id": "uuid"
    }
  }
  ```
  Validation handlers automatically redact sensitive field inputs (`password`, `new_password`, `current_password`, `secret`, `token`, `api_key`) to `"[REDACTED]"`.

---

## 2. Authentication, RBAC Users & Operational Audit
| Endpoint | Method | Permitted Roles | Description |
| --- | --- | --- | --- |
| `/api/v1/auth/bootstrap-status` | `GET` | Public | Returns `{ needs_bootstrap, user_count }` |
| `/api/v1/auth/bootstrap` | `POST` | Public (only when `user_count == 0`) | Provisions initial `SUPER_ADMIN` (`201 Created` or `409 Conflict`) |
| `/api/v1/auth/login` | `POST` | Public (rate-limited) | Authenticates user and returns signed Bearer JWT |
| `/api/v1/auth/logout` | `POST` | Authenticated | Increments `token_version` to revoke current JWT |
| `/api/v1/auth/me` | `GET` | Authenticated | Returns active user profile (`role`, `assigned_room_ids`) |
| `/api/v1/users` | `GET` | `SUPER_ADMIN`, `EXAM_CONTROLLER` | Filterable staff account listing |
| `/api/v1/users` | `POST` | `SUPER_ADMIN` | Creates staff user (`SUPER_ADMIN`, `EXAM_CONTROLLER`, `ADMIN`, `INVIGILATOR`, `VIEWER`) |
| `/api/v1/users/{user_id}` | `GET`, `PATCH` | `SUPER_ADMIN` | View or update profile, role, room scope, or password (blocks demoting last active `SUPER_ADMIN`) |
| `/api/v1/users/{user_id}/deactivate` | `POST` | `SUPER_ADMIN` | Deactivates account and revokes active tokens (blocks last active `SUPER_ADMIN`) |
| `/api/v1/users/{user_id}/activate` | `POST` | `SUPER_ADMIN` | Reactivates account |
| `/api/v1/audit-logs` | `GET` | `SUPER_ADMIN`, `EXAM_CONTROLLER` | Paginated global `system_audit_logs` query |
| `/api/v1/dashboard/summary` | `GET` | Authenticated (5 roles) | Live operational KPIs, schedules, room utilization, subject stats, imports, conflicts, role-scoped audit events |

---

## 3. Master Data & Excel Imports
- **Branches**: `GET/POST /api/v1/branches`, `PUT/DELETE /api/v1/branches/{branch_id}`
- **Students**: `GET/POST /api/v1/students`, `GET/PUT/DELETE /api/v1/students/{student_id}`, `GET /api/v1/students/stats` (`VIEWER` read-only; `ADMIN`+ write)
- **Guided Student Excel Imports**:
  - `POST /api/v1/student-imports/upload` (`.xlsx`/`.xls`)
  - `GET /api/v1/student-imports/{import_id}/worksheets`
  - `POST /api/v1/student-imports/{import_id}/preview`
  - `POST /api/v1/student-imports/{import_id}/commit`
  - `GET /api/v1/student-imports/{import_id}`, `GET /api/v1/student-imports/{import_id}/errors`
- **Campus Infrastructure (Blocks, Rooms, Benches & Physical Seats)**:
  - `GET/POST /api/v1/blocks`, `PUT/DELETE /api/v1/blocks/{block_id}`, `GET /api/v1/blocks/stats`
  - `GET/POST /api/v1/rooms`, `PUT/DELETE /api/v1/rooms/{room_id}`, `GET /api/v1/rooms/stats`
  - `GET/PUT /api/v1/rooms/{room_id}/layout` (saves mixed 2-seater/3-seater benches & active/disabled seats; calculates capacity server-side)
  - `POST/PATCH/DELETE /api/v1/benches` endpoints

---

## 4. Examinations, Subjects, Eligibilities & Electives
- **Examinations**: `GET/POST /api/v1/examinations`, `GET/PUT/DELETE /api/v1/examinations/{exam_id}`, `POST /api/v1/examinations/{exam_id}/archive`, `GET /api/v1/examinations/stats`
- **Sessions**: `GET/POST /api/v1/examinations/{exam_id}/sessions`, `PUT/DELETE /api/v1/examination-sessions/{session_id}`
- **Subjects & Mapping**: `GET/POST /api/v1/subjects`, `PUT/DELETE /api/v1/subjects/{subject_id}`; `GET/POST /api/v1/examinations/{exam_id}/subjects`, `PUT/DELETE /api/v1/examination-subjects/{mapping_id}`
- **Elective Groups**: `GET/POST /api/v1/elective-groups`, `PUT/DELETE /api/v1/elective-groups/{group_id}`
- **Student Eligibilities**: `GET/POST /api/v1/eligibilities`, `DELETE /api/v1/eligibilities/{id}`
- **Eligibility Excel Imports** (never auto-creates unknown student master rows):
  - `GET /api/v1/examination-imports`, `POST /api/v1/examination-imports/upload`
  - `GET /api/v1/examination-imports/{import_id}/worksheets`
  - `POST /api/v1/examination-imports/{import_id}/preview`, `POST /api/v1/examination-imports/{import_id}/commit`
  - `GET /api/v1/examination-imports/{import_id}/errors`

---

## 5. Seating Allocations, Governance & Official Reports
- **University Policies (`R-01`–`R-06`, `V-01`–`V-10`)**:
  - `GET /api/v1/allocation-policies`
  - `PATCH /api/v1/allocation-policies/{rule_id}` (`SUPER_ADMIN` / `EXAM_CONTROLLER`)
- **Allocation Workflow**:
  - `GET /api/v1/allocations`, `GET /api/v1/allocations/stats`
  - `POST /api/v1/allocations/readiness`, `POST /api/v1/allocations/preview` (zero DB persistence)
  - `POST /api/v1/allocations` (`regular` | `elective` | `combined`)
  - `GET /api/v1/allocations/{id}`, `GET /api/v1/allocations/{id}/rooms` (server-side room scoping for `INVIGILATOR`), `GET /api/v1/allocations/{id}/unallocated`, `GET /api/v1/allocations/{id}/conflicts`, `GET /api/v1/allocations/{id}/audit`
  - Manual Overrides (blocked with `409 Conflict` when `status` is `PUBLISHED` or `ARCHIVED`):
    - `POST /api/v1/allocations/{id}/assignments`
    - `PATCH/DELETE /api/v1/allocations/{id}/assignments/{assignment_id}`
    - `POST /api/v1/allocations/{id}/swap`
  - Lifecycle & Governance:
    - `POST /api/v1/allocations/{id}/commit`, `PATCH /api/v1/allocations/{id}/status`
    - `POST /api/v1/allocations/{id}/regenerate` (creates `vN+1`)
    - `POST /api/v1/allocations/{id}/approve` (`SUPER_ADMIN` / `EXAM_CONTROLLER`; requires `acknowledge_provisional=true` + `reason` while `is_provisional=true`)
    - `POST /api/v1/allocations/{id}/publish` (`SUPER_ADMIN` / `EXAM_CONTROLLER`; transitions `APPROVED` -> `PUBLISHED` and locks manual edits)
- **Official PDF & Excel Reports**:
  - `POST /api/v1/reports/generate`: Generates committed `pdf` (`room_seating_pdf`, `student_slips_pdf`, `invigilator_report_pdf`, `master_report_pdf`, `unallocated_report_pdf`) or `xlsx` (`master_workbook_xlsx`, `room_workbook_xlsx`, `student_report_xlsx`, `invigilator_workbook_xlsx`) artifacts (`INVIGILATOR` scoped strictly to assigned `room_id`s).
  - `GET /api/v1/reports`, `GET /api/v1/reports/{report_id}`, `GET /api/v1/reports/{report_id}/download`
