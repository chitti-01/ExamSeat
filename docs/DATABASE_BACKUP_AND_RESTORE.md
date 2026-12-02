# ExamSeat — Database Backup and Restore Procedures

## 1. Persistent Data Scope
Production state resides in two Docker named volumes defined in [`docker-compose.prod.yml`](file:///e:/ExamSeat/infrastructure/docker-compose.prod.yml):
1. **`examseat_pgdata`**: PostgreSQL 16 database (students, branches, blocks/rooms/benches, examinations, allocations, conflict ledgers, audit logs, users, generated report metadata).
2. **`examseat_reports_data`**: Stored binary `.pdf` and `.xlsx` reports under `/var/lib/examseat/reports`.

> **WARNING**: Never run `docker compose down -v` in production, staging, or active development environments where data must persist. Removing volumes deletes `examseat_pgdata`.

## 2. Logical Database Backup (`pg_dump`)
Run scheduled daily backups (custom compressed archive format `-Fc`) using your configured `.env.production` credentials:

```bash
mkdir -p /var/backups/examseat
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

docker exec -t examseat-postgres-prod \
  pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc \
  > "/var/backups/examseat/examseat_${TIMESTAMP}.dump"

# Archive generated report PDF/Excel artifacts alongside the dump
tar -czf "/var/backups/examseat/reports_${TIMESTAMP}.tar.gz" \
  -C /var/lib/docker/volumes/examseat_reports_data/_data .
```

## 3. Restore Verification & Disaster Recovery (`pg_restore`)
1. Stop backend workers cleanly before restoring so no active transactions race against DDL/DML:
   ```bash
   docker compose -f infrastructure/docker-compose.prod.yml --env-file .env.production stop backend
   ```
2. Restore the PostgreSQL dump into a clean or target database:
   ```bash
   cat /var/backups/examseat/examseat_<TIMESTAMP>.dump | \
     docker exec -i examseat-postgres-prod \
     pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner
   ```
3. Ensure schema alignment and start the backend again:
   ```bash
   docker compose -f infrastructure/docker-compose.prod.yml --env-file .env.production up -d backend
   docker exec -t examseat-backend-prod alembic current
   ```

## 4. Retention Policy Recommendation
- Retain automated daily dumps for **30 days**.
- Retain end-of-examination-cycle snapshots + report archives for **institutional audit duration** (e.g., 5 years) in read-only off-host backup storage.
