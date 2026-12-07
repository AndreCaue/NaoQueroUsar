---
phase: 39-administrative-extraction-engine
plan: 04
subsystem: api
tags: [fastapi, sqlalchemy, asyncio, extraction, admin-api, testing]
requires:
  - phase: 39-01
    provides: ExtractionJob/Batch/DiscardedItem models, migration, async response schemas, extraction config caps
  - phase: 39-03
    provides: Per-batch extractor seam, D-13/D-14/D-15 safety rules, cap warning metadata
provides:
  - Async extraction job CRUD with atomic batch claim, stale-run reclaim, retry reset, and idempotent aggregate recompute
  - Sequential per-batch job runner with per-batch commit, cancel/cap handling, discard traceability persistence, and D-14 merge-context reload
  - Admin async extraction endpoints for create/status/cancel/retry with path-alias compatibility for /admin/extract
affects: [39-05, admin-extract-ui, review-queue]
tech-stack:
  added: []
  patterns: [per-batch DB transactions with async_session_factory-owned sessions, atomic queued->running batch claim, stale-running reclaim before status/cancel/retry]
key-files:
  created:
    - backend/app/crud/extraction_jobs.py
    - backend/app/services/extraction/job_runner.py
    - backend/tests/test_extraction_job_runner.py
  modified:
    - backend/app/api/v1/extract.py
    - backend/tests/test_extract_api.py
key-decisions:
  - "Kept POST /admin/extract as path-only alias to POST /admin/extractions returning ExtractionJobResponse (intentional sync->async contract break)."
  - "Runner persists batch outcomes and recomputes job aggregates from batch rows to keep retry/cap/stale-reclaim idempotent."
  - "Cap-hit handling cancels remaining queued batches with explicit pt-BR warning (no silent drop) while preserving saved rows and original text."
patterns-established:
  - "Async extraction control plane: create persisted job, launch background runner, poll status, cancel, retry failed batch only."
  - "Stale-running recovery path (`Processamento interrompido; reprocesse o lote.`) is invoked by runner start and status/cancel/retry endpoints."
requirements-completed: [ADM-AI-01, ADM-AI-02, ADM-AI-03]
duration: 35min
completed: 2026-12-04
---

# Phase 39 Plan 04: Async Extraction Job Runner and Admin API Summary

**Async admin extraction jobs with per-batch persisted processing, cancel/retry/stale-reclaim control, and D-15/D-16 discarded-item traceability exposed by polling endpoints.**

## Performance

- **Duration:** 35 min
- **Started:** 2026-12-04T16:32:49Z
- **Completed:** 2026-12-04T17:08:00Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- Added extraction job/batch CRUD with atomic queued-batch claim, stale-running reclaim, failed-batch retry reset, discarded-item replacement/listing, and idempotent aggregate recomputation/finalization.
- Implemented `run_extraction_job` to process batches sequentially with per-batch sessions/commits, D-06 cumulative cap enforcement, D-14 merge-context reload, D-15/D-16 discarded-item persistence, timeout/error mapping to pt-BR, and best-effort `ensure_social_drafts` after successful saved-row commits.
- Replaced the sync extract API with async job endpoints (`POST /admin/extractions`, alias `POST /admin/extract`, `GET /admin/extractions/{job_id}`, cancel, retry failed batch) including stale-run read repair and cap/discarded-item response serialization.

## Task Commits

Each task was committed atomically:

1. **Task 1: Create CRUD and job runner for sequential per-batch processing** - `262dfb2` (feat)
2. **Task 2: Expose async extraction job admin endpoints** - `bdb8620` (feat)

## Files Created/Modified
- `backend/app/crud/extraction_jobs.py` - CRUD/state transitions for extraction jobs, batches, discarded items, stale reclaim, and retry/reset.
- `backend/app/services/extraction/job_runner.py` - Sequential async runner with per-batch commit, cap/cancel/timeout handling, merge-context and draft-prefill hooks.
- `backend/app/api/v1/extract.py` - Admin async extraction create/status/cancel/retry endpoints with path alias and no-raw-text logging.
- `backend/tests/test_extraction_job_runner.py` - Runner coverage for retry, aggregate recompute, cancel, stale reclaim, duplicate-runner noop, cap, discarded items, and merge context.
- `backend/tests/test_extract_api.py` - API contract coverage for async create/status/alias/cap warning/discarded items/retry validation/auth/size/key checks.

## Decisions Made
- Used an explicit path alias (`/admin/extract` -> same async handler) rather than keeping legacy sync summary behavior, per plan contract decision.
- Enforced idempotency by recomputing job aggregates from persisted batch rows and by guarding batch claims/runner startup.
- Kept social draft prefill as a best-effort post-commit hook in the runner so async extraction preserves the existing prefill side effect without failing batch persistence.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Applied migration/table creation on the configured test database**
- **Found during:** Task 1 (runner tests)
- **Issue:** `extraction_*` tables were missing in the configured DB, causing conftest cleanup/setup to fail with `UndefinedTableError`.
- **Fix:** Ran `alembic upgrade head` and ensured tables existed on the resolved test DB before rerunning tests.
- **Files modified:** None (database state only)
- **Verification:** `pytest tests/test_extraction_job_runner.py -q` collected and executed tests after migration.
- **Committed in:** N/A (no code change)

**2. [Rule 1 - Bug] Stabilized runner tests for shared committed DB state**
- **Found during:** Task 2 (full verification)
- **Issue:** Runner tests used titles/queries that collided with leftover committed rows in the shared test DB, producing false negatives.
- **Fix:** Scoped assertions to test-specific titles and kept the required named test cases/behaviors intact.
- **Files modified:** `backend/tests/test_extraction_job_runner.py`
- **Verification:** `cd backend && pytest tests/test_extract_api.py tests/test_extraction_job_runner.py -q` (18 passed)
- **Committed in:** `bdb8620` (part of Task 2 commit)

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 bug)
**Impact on plan:** No scope creep; fixes were required to execute and verify the planned async extraction flow in this environment.

## Issues Encountered
- Local asyncpg/pytest teardown emitted occasional `RuntimeWarning: coroutine 'Connection._cancel' was never awaited` warnings after passing tests; test assertions and outcomes passed.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None - API and runner are wired to persisted job/batch state and covered by async tests.

## Threat Flags

None - new admin endpoints remain `require_admin`-protected, batch inputs are processed through existing sanitized extraction/preprocess flow, and responses/logs avoid raw pasted text.

## Next Phase Readiness
- Plan 04 async extraction control plane is in place for UI integration and phase verification.
- Full plan verification passed: `pytest tests/test_extract_api.py tests/test_extraction_job_runner.py -q` (18 passed).

## Self-Check: PASSED

- FOUND: `.planning/phases/39-administrative-extraction-engine/39-04-SUMMARY.md`
- FOUND: `262dfb2` (Task 1)
- FOUND: `bdb8620` (Task 2)

---
*Phase: 39-administrative-extraction-engine*
*Completed: 2026-12-04*
