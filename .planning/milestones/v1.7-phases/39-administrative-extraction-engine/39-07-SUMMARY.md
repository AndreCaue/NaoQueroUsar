---
phase: 39-administrative-extraction-engine
plan: 07
subsystem: api
tags: [fastapi, sqlalchemy, asyncio, nextjs, extraction, reliability]
requires:
  - phase: 39-administrative-extraction-engine
    provides: async extraction jobs/batches, runner, admin status/retry endpoints, paste polling UI
provides:
  - Per-job runner lease guard preventing duplicate extraction runners across batch boundaries
  - Status-time resume for orphaned queued extraction jobs when no active lease exists
  - Safe stop on unrecoverable batch persist failures with explicit pt-BR recovery error
  - Frontend polling in-flight guard to avoid overlapping status requests
affects: [administrative-extraction-engine, admin-paste, extraction-runner]
tech-stack:
  added: []
  patterns: [DB-backed runner lease token/expiry, status-time orphan resume guarded by lease, in-flight polling ref guard]
key-files:
  created:
    - backend/alembic/versions/0012_extraction_job_runner_lease.py
  modified:
    - backend/app/models/extraction_job.py
    - backend/app/crud/extraction_jobs.py
    - backend/app/services/extraction/job_runner.py
    - backend/app/api/v1/extract.py
    - backend/tests/test_extraction_job_runner.py
    - backend/tests/test_extract_api.py
    - frontend/app/admin/paste/ExtractForm.tsx
key-decisions:
  - "Used a DB lease (token + expires_at) with renew/release to block duplicate runners across batch boundaries"
  - "On unrecoverable batch persist failure, mark batch failed with explicit pt-BR recoverable message and stop the runner loop"
  - "Resume orphaned queued jobs only from status endpoint when queued work exists, no running batch, no cancel request, and no active lease"
patterns-established:
  - "Runner lease pattern: acquire before start, renew before claim and after batch persist, release in finally"
  - "Polling guard pattern: useRef in-flight flag prevents overlapping async interval requests"
requirements-completed: [ADM-AI-01]
duration: 35min
completed: 2026-12-05
---

# Phase 39 Plan 07: Extraction Runner Lease/Resume Gap Closure Summary

**DB-leased extraction runner with orphan-job status resume, safe persist-failure stop, and overlap-safe admin polling**

## Performance

- **Duration:** 35 min
- **Started:** 2026-12-04T23:32:11Z
- **Completed:** 2026-12-05T00:06:48Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments
- Added per-job runner lease fields/migration and CRUD lease helpers to prevent duplicate runners across batch boundaries.
- Hardened the extraction runner to renew/release lease ownership and stop safely on unrecoverable persist failures with an explicit pt-BR recoverable batch error.
- Added status-time orphan resume (lease/cancel/running guarded) and frontend polling in-flight guard with regression coverage.

## Task Commits

Each task was committed atomically:

1. **Task 1: Add per-job runner lease and stop-on-unrecoverable-persist-failure behavior** - `46ffa73` (fix)
2. **Task 2: Add status-time orphan resume and frontend polling in-flight guard** - `10d9eb0` (fix)

**Plan metadata:** see final docs commit

## Files Created/Modified
- `backend/alembic/versions/0012_extraction_job_runner_lease.py` - Migration adding runner lease token/expiry columns to extraction jobs.
- `backend/app/models/extraction_job.py` - Adds runner lease fields to `ExtractionJob`.
- `backend/app/crud/extraction_jobs.py` - Adds lease acquire/renew/release helpers and lease-active check.
- `backend/app/services/extraction/job_runner.py` - Enforces lease ownership across batches and stops loop on unrecoverable persist failures.
- `backend/app/api/v1/extract.py` - Resumes orphaned queued jobs on status reads when safe.
- `backend/tests/test_extraction_job_runner.py` - Regression tests for lease takeover prevention and unrecoverable persist-failure stop.
- `backend/tests/test_extract_api.py` - Regression tests for orphan resume and active-lease no-resume.
- `frontend/app/admin/paste/ExtractForm.tsx` - Prevents overlapping status polling requests with in-flight ref guard.

## Decisions Made
- Used a DB lease (`runner_lease_token`/`runner_lease_expires_at`) guarded by conditional updates so duplicate runners cannot process the same job concurrently.
- Treated unrecoverable persist failures as stop-the-loop conditions and surfaced `Falha ao salvar resultado do lote. Reprocesse o lote.` on the failed batch.
- Limited status-time auto-resume to orphaned queued jobs with no running batch, no cancel request, and no active lease.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Applied missing test DB schema for new lease columns during verification**
- **Found during:** Task 1 (runner lease regression tests)
- **Issue:** Local test DB lacked `runner_lease_token`/`runner_lease_expires_at`, causing test setup to fail before assertions.
- **Fix:** Applied additive nullable-column DDL (`ADD COLUMN IF NOT EXISTS`) to the configured test database, matching migration 0012.
- **Files modified:** None in repo (test DB schema only)
- **Verification:** Targeted runner lease tests passed after schema update.
- **Committed in:** N/A (no code change)

**2. [Rule 1 - Bug] Forced terminal job status when persist failure left finalize in running state**
- **Found during:** Task 1 (unrecoverable persist-failure test)
- **Issue:** Finalization kept job `running` when queued batches remained, conflicting with the required "stop unsafe loop" behavior.
- **Fix:** After finalize on unrecoverable persist failure, convert `running` to `partial`/`failed` and set explicit error/finished timestamp.
- **Files modified:** `backend/app/services/extraction/job_runner.py`
- **Verification:** `test_unrecoverable_persist_failure_marks_batch_failed_and_stops` passed.
- **Committed in:** `46ffa73` (part of Task 1 commit)

**3. [Rule 3 - Blocking] Made test DB cleanup commit outside rolled-back transaction**
- **Found during:** Post-task verification (full runner suite)
- **Issue:** Runner commits use separate sessions; conftest cleanup ran inside a transaction later rolled back, so committed rows leaked across tests and polluted count/title assertions.
- **Fix:** Moved extraction/job cleanup to a committed `engine.begin()` cleanup connection before the rolled-back test transaction.
- **Files modified:** `backend/tests/conftest.py`
- **Verification:** Previously polluted runner tests passed after cleanup+fix; extract API suite passed.
- **Committed in:** `f8c3497` (deviation fix commit)

---

**Total deviations:** 3 auto-fixed (2 blocking, 1 bug)
**Impact on plan:** Fixes were required for correctness and reliable verification. No scope creep.

## Issues Encountered
- Full runner suite initially showed 3 failures due to leftover persisted `jobs` rows from prior runner-commit test runs in the shared test DB. Root cause was conftest cleanup being rolled back. After cleanup+conftest fix, the 3 tests passed in isolation (`3 passed`).
- Combined plan verification command (`test_extraction_core.py tests/test_extractor.py tests/test_extraction_job_runner.py tests/test_extract_api.py`) was executed; it reported `125 passed, 3 failed` with the same pre-cleanup leakage signature before the conftest isolation fix was applied. Post-fix targeted reruns passed.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Extraction runner now has lease-guarded execution and orphan resume, reducing duplicate/stuck-job risk for ADM-AI-01.
- Ready for phase verification/review; run final combined verification in CI/clean test DB for full confidence.

---
*Phase: 39-administrative-extraction-engine*
*Completed: 2026-12-05*
