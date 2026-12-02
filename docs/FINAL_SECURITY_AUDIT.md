# ExamSeat — Final Security Audit & Hardening Checklist

## 1. Authentication & Credential Security
- **Password Hashing & Validation Redaction**: Salted `hashlib.scrypt` (`n=16384`, `r=8`, `p=1`) with constant-time comparison (`hmac.compare_digest`). No plaintext passwords are stored, returned in schemas, or leaked in validation errors — [`exceptions.py`](file:///e:/ExamSeat/backend/app/core/exceptions.py) redacts `"input"` to `"[REDACTED]"` for all sensitive fields (`password`, `new_password`, `current_password`, `secret`, `token`, `api_key`) and logs only field names (`fields`) without values.
- **Last Active SUPER_ADMIN Guard**: [`auth_service.py`](file:///e:/ExamSeat/backend/app/services/auth_service.py) rejects demoting or deactivating the last active `SUPER_ADMIN` account (`409 Conflict`).
- **Session Tokens**: HS256 signed JWT Bearer tokens containing `sub`, `username`, `role`, `ver` (`token_version`), `iat`, `exp`, and `jti`. `POST /api/v1/auth/logout`, role mutations, and account deactivation immediately increment `User.token_version`, invalidating previously issued JWTs cleanly.
- **Brute-Force Protection**: In-memory sliding-window [`LoginRateLimiter`](file:///e:/ExamSeat/backend/app/core/security.py) keys attempts per `(ip_address, username)` and enforces HTTP `429 Too Many Requests` (`TooManyRequestsError`). Note: in multi-worker/multi-replica horizontal deployments behind Nginx, backing rate limiting at the reverse-proxy layer (`limit_req_zone`) is recommended in addition to per-worker defense.
- **Initial Bootstrap Safety**: `POST /api/v1/auth/bootstrap` is strictly enabled only when `SELECT count(id) FROM users == 0`; subsequent requests fail with `409 Conflict`.

## 2. Authorization (RBAC) & Object-Level Access Control (IDOR)
- **Role Matrix Enforcement** across all `/api/v1/*` routes (`require_roles` / `require_method_roles`):
  - `SUPER_ADMIN`: Full user management (`POST/PATCH /users`, activate/deactivate), policy governance, allocations, reports, system audit logs.
  - `EXAM_CONTROLLER`: Allocation creation, manual overrides, conflict resolution, `APPROVE` & `PUBLISH`, user roster read, system audit log read, all official report generation/downloads.
  - `ADMIN`: Student/Room/Exam management, allocation generation/preview/overrides, official report generation/downloads. Blocked from `APPROVE`, `PUBLISH`, and user/role mutations (`403`).
  - `INVIGILATOR`: Read allocations and download/generate reports strictly scoped to `User.assigned_room_ids`. Unassigned room IDs in `/allocations/{id}/rooms` are filtered out server-side, and unassigned `room_id` report generation or downloads raise `403 Forbidden`.
  - `VIEWER`: Strictly read-only (`GET` access to allocations, rooms, reports). All write operations fail with `403 Forbidden`.

## 3. Input Validation, Storage & Export Security
- **Spreadsheet Formula Injection Guard**: [`seating_report_exporter.py`](file:///e:/ExamSeat/backend/app/services/excel/seating_report_exporter.py) prefixes leading `=`, `+`, `-`, `@`, `\t`, and `\r` characters with `'` across exported cells and enforces explicit Excel `@` (text) format on USNs so numeric IDs like `2082408047` never truncate or convert to scientific notation.
- **Report Path Traversal Prevention**: [`report_service.py`](file:///e:/ExamSeat/backend/app/services/report_service.py) resolves generated report files under `REPORTS_STORAGE_DIR/<uuid>.<ext>` and asserts `target_path.is_relative_to(storage_root)`.
- **Upload Size & Format Validation**: FastAPI import services validate file extensions (`.xlsx`/`.xls`) and enforce `IMPORT_MAX_FILE_SIZE_MB`, alongside Nginx `client_max_body_size 25M`.
- **Exception & Header Hardening**: Global FastAPI exception handlers mask internal stack traces in production (`APP_ENV=production`, `DEBUG=false`), returning structured JSON error envelopes. [`nginx.conf`](file:///e:/ExamSeat/frontend/nginx.conf) emits `X-Frame-Options: SAMEORIGIN`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, and `Permissions-Policy`.

## 4. Residual Operational Recommendations Before Production Go-Live
1. Supply strong cryptographic values (`>= 48` random characters) for `AUTH_SECRET_KEY` and `POSTGRES_PASSWORD` in `.env.production` (never reuse example values).
2. Terminate TLS 1.3 at an institutional load balancer or host Nginx/Certbot proxy in front of port `80` and configure `CORS_ORIGINS` strictly to `https://<examseat-domain>`.
3. Enable Nginx `limit_req_zone` on `/api/v1/auth/login` when scaling Uvicorn beyond 1 worker.
