# ExamSeat — Performance Benchmark Report

## 1. Benchmark Methodology & Environment Disclosure
- **Script**: [`perf_bench_5.py`](file:///C:/Users/chitt/.gemini/antigravity/brain/207e648d-25b2-4a99-8024-ad5e2c4999fc/scratch/perf_bench_5.py) (executed via `E:\ExamSeat\backend\.venv\Scripts\python.exe`, Python 3.13.6)
- **Database Engine Measured**: SQLite 3 in-memory (`StaticPool`) — Docker Desktop Linux Engine (`npipe:////./pipe/dockerDesktopLinuxEngine`) was offline on the benchmark Windows workstation, so PostgreSQL 16 disk I/O and network round-trip latency are not represented in the DB commit timings below.
- **Scenario Setup**: 4 engineering branches (`208`, `209`, `210`, `211`), 60 active seats per room (`20` three-seater benches per room), equal branch split across `N` eligible students, full provisional deterministic regular allocation commit + in-memory export generation, measured using `time.perf_counter()` and `tracemalloc.get_traced_memory()`.

## 2. Measured Scale Results (100 – 5,000 Students)

| Students (`N`) | Rooms | Allocated | Readiness Check (s) | Allocation + Commit (s) | Master Workbook XLSX (s) | Master Report PDF (s) | All-Room Seating PDF (s) | XLSX Size (KB) | Master PDF (KB) | Room PDF (KB) | Peak Traced Mem (MB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 2 | 100 | 0.3027 | 0.2650 | 0.4036 | 0.0837 | 1.3325 | 16.7 | 3.9 | 17.2 | 7.14 |
| 500 | 10 | 500 | 0.5325 | 0.7615 | 1.1897 | 0.1376 | 6.0646 | 36.2 | 5.4 | 74.4 | 10.07 |
| 1,000 | 19 | 1,000 | 1.0360 | 1.5338 | 2.2597 | 0.1694 | 12.1965 | 60.5 | 5.8 | 140.9 | 16.02 |
| 2,000 | 37 | 2,000 | 2.2093 | 3.3490 | 4.6038 | 0.2634 | 25.3854 | 108.8 | 7.7 | 281.1 | 35.51 |
| 5,000 | 92 | 5,000 | 5.7061 | 8.2835 | 10.8324 | 0.5194 | 59.5275 | 253.6 | 12.2 | 694.3 | 63.57 |

## 3. Operational Observations & Scaling Guidance
1. **AllocationThroughput**: Even at **5,000 students / 92 rooms**, deterministic regular allocation and assignment persistence complete in **8.28 s** with only **63.57 MB** peak Python allocation memory.
2. **Excel Workbook Export**: The 7-sheet `master_workbook_xlsx` scales linearly with student rows (**10.83 s** for 5,000 students, **253.6 KB** output).
3. **PDF Generation Characteristics**:
   - Controller `master_report_pdf` completes in **0.52 s** for 5,000 students (`92` room summary rows).
   - Full-campus `room_seating_pdf` across **92 rooms simultaneously** takes **59.53 s** (~0.65 s per 60-seat room Platypus table). [`nginx.conf`](file:///e:/ExamSeat/frontend/nginx.conf) configures `proxy_read_timeout 120s` to accommodate campus-wide PDF requests without gateway timeouts, and room-filtered exports (`room_id`) run in under 1 second per hall.
4. **PostgreSQL Production Note**: Re-run an end-to-end scale smoke test against PostgreSQL 16 once the production/staging container host is online to confirm connection-pool latency under concurrent multi-user load.
