# ExamSeat — Performance Benchmark Report

## 1. Benchmark Methodology
Both SQLite 3 (in-memory) and **live PostgreSQL 16 (`examseat-postgres-dev`)** were benchmarked across **100, 500, 1,000, 2,000, and 5,000 students** (4 engineering branches `208`/`209`/`210`/`211`, 60 active seats per room across 20 three-seater benches per room, Python 3.13.6). All timings measure wall-clock seconds (`time.perf_counter()`), and peak Python allocation memory was tracked with `tracemalloc.get_traced_memory()`.

---

## 2. Measured Live PostgreSQL 16 Scale Results (Temporary DB `examseat_perf_verify`)
- **Script**: [`pg_perf_bench.py`](file:///C:/Users/chitt/.gemini/antigravity/brain/207e648d-25b2-4a99-8024-ad5e2c4999fc/scratch/pg_perf_bench.py)
- Includes end-to-end Excel student upload/preview/commit (`StudentImportService`), readiness validation, regular seating allocation + PostgreSQL persistence, Master `.xlsx` generation, Master `.pdf` generation, All-Room `.pdf` generation, and grouped `/api/v1/dashboard/summary` query latency.

| Students (`N`) | Rooms | Allocated | Student Excel Import (s) | Readiness Check (s) | Allocation + Commit (s) | Master XLSX (s) | Master PDF (s) | All-Room PDF (s) | Dashboard Summary (s) | Peak Traced Mem (MB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 2 | 100 | 2.1717 | 0.6194 | 0.9325 | 0.6793 | 0.1575 | 2.4822 | 0.3993 | 8.42 |
| 500 | 10 | 500 | 8.4800 | 1.1264 | 2.8577 | 2.2675 | 0.2328 | 11.5221 | 0.3608 | 15.94 |
| 1,000 | 19 | 1,000 | 13.4626 | 1.5393 | 4.1713 | 3.0294 | 0.2227 | 17.6428 | 0.2868 | 27.69 |
| 2,000 | 37 | 2,000 | 24.8315 | 3.3519 | 8.4954 | 6.6230 | 0.4498 | 29.8045 | 0.2936 | 49.33 |
| 5,000 | 92 | 5,000 | 56.8278 | 6.7362 | 19.5833 | 13.2914 | 0.6994 | 73.2279 | 0.3125 | 96.30 |

---

## 3. Baseline SQLite In-Memory Results
- **Script**: [`perf_bench_5.py`](file:///C:/Users/chitt/.gemini/antigravity/brain/207e648d-25b2-4a99-8024-ad5e2c4999fc/scratch/perf_bench_5.py)

| Students (`N`) | Rooms | Allocated | Readiness Check (s) | Allocation + Commit (s) | Master Workbook XLSX (s) | Master Report PDF (s) | All-Room Seating PDF (s) | XLSX Size (KB) | Master PDF (KB) | Room PDF (KB) | Peak Traced Mem (MB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 2 | 100 | 0.3027 | 0.2650 | 0.4036 | 0.0837 | 1.3325 | 16.7 | 3.9 | 17.2 | 7.14 |
| 500 | 10 | 500 | 0.5325 | 0.7615 | 1.1897 | 0.1376 | 6.0646 | 36.2 | 5.4 | 74.4 | 10.07 |
| 1,000 | 19 | 1,000 | 1.0360 | 1.5338 | 2.2597 | 0.1694 | 12.1965 | 60.5 | 5.8 | 140.9 | 16.02 |
| 2,000 | 37 | 2,000 | 2.2093 | 3.3490 | 4.6038 | 0.2634 | 25.3854 | 108.8 | 7.7 | 281.1 | 35.51 |
| 5,000 | 92 | 5,000 | 5.7061 | 8.2835 | 10.8324 | 0.5194 | 59.5275 | 253.6 | 12.2 | 694.3 | 63.57 |

---

## 4. Operational Findings & Scaling Architecture Notes
1. **Dashboard Summary Aggregation**: Thanks to grouped SQLAlchemy `COUNT`/`GROUP BY` aggregations in [`dashboard_service.py`](file:///e:/ExamSeat/backend/app/services/dashboard_service.py) without N+1 queries, `/api/v1/dashboard/summary` consistently returns in **`~0.29–0.40 s`** on live PostgreSQL 16 from 100 through **5,000 students**.
2. **Seating Allocation Engine Throughput**: Full regular seating allocation and PostgreSQL persistence for **5,000 students / 92 rooms** finishes in **19.58 s** (with `tracemalloc` active) and stays under **96.3 MB** peak Python memory.
3. **Full-Campus PDF Generation**: `master_report_pdf` runs in **0.70 s** at 5,000 students. Generating all 92 room tables together in `room_seating_pdf` takes **73.23 s** (~0.80 s per 60-seat room Platypus layout), safely inside the **120 s** Nginx `proxy_read_timeout` in [`nginx.conf`](file:///e:/ExamSeat/frontend/nginx.conf), while single-hall downloads (`room_id`) complete in under 1 s.
