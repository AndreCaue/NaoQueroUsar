---
phase: 39-administrative-extraction-engine
plan: 01
subsystem: api
tags: [fastapi, sqlalchemy, alembic, pydantic, extraction, async-jobs]
requires:
  - phase: 38-admin-ux-seguranca-de-extracao
    provides: Admin extraction baseline contracts and extraction core/schemas
provides:
  - ExtractionJob/ExtractionJobBatch/ExtractionDiscardedItem persistence models and status enums
  - Alembic 0011 migration for async extraction job state tables
  - Async extraction job/batch/discarded-item API response schemas
  - High configurable extraction safeguards (5MB text, 500 jobs, 200 batches, stale-run threshold)
affects: [39-02, 39-03, 39-04, 39-05, admin-extract]
tech-stack:
  added: []
  patterns: [async extraction job state machine persisted in Postgres, per-batch discarded-item traceability rows]
key-files:
  created:
    - backend/app/models/extraction_job.py
    - backend/alembic/versions/0011_extraction_jobs.py
  modified:
    - backend/app/models/__init__.py
    - backend/alembic/env.py
    - backend/app/schemas/extract.py
    - backend/app/core/config.py
    - backend/.env.example
    - backend/tests/conftest.py
key-decisions:
  - "Persist discarded extraction items as rows (reason+snippet+batch linkage) instead of only aggregate counters for D-15/D-16 auditability"
  - "Raise extraction input cap to 5,242,880 bytes as a technical safeguard while keeping job/batch ceilings configurable"
patterns-established:
  - "Extraction job status enums: queued/running/completed/partial/failed/cancelled (job) and queued/running/ok/failed/cancelled (batch)"
  - "Job/batch polling contract carries cap/cancel/warning state and discarded item details"
requirements-completed: [ADM-AI-01]
duration: 8min
completed: 2026-12-04
---

# Phase 39 Plan 01: Administrative Extraction Engine Summary

**Async extraction job persistence foundation with batch/discarded-item audit tables and polling-safe API contracts for high-volume admin pastes**

## Performance

- **Duration:** 8 min
- **Started:** 2026-12-04T16:19:00Z
- **Completed:** 2026-12-04T16:27:00Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments
- Added `ExtractionJob`, `ExtractionJobBatch`, and `ExtractionDiscardedItem` SQLAlchemy models with explicit status enums, counters, timestamps, cancel/cap/warning fields, and original/normalized/input text traceability.
- Created Alembic migration `0011_extraction_jobs` creating job/batch/discarded-item tables and Postgres enums; registered models in exports and Alembic env.
- Extended extract schemas with async job/batch/discarded-item polling contracts and added high configurable safeguards (`EXTRACT_MAX_TEXT_BYTES=5_242_880`, `EXTRACT_MAX_JOBS=500`, `EXTRACT_MAX_BATCHES=200`, `EXTRACT_STALE_RUNNING_SECONDS=300`).

## Task Commits

Each task was committed atomically:

1. **Task 1: Add ExtractionJob/Batch models and migration** - `3cfd22a` (feat)
2. **Task 2: Add async extraction schemas and high-cap config** - `78a52f0` (feat)

## Files Created/Modified
- `backend/app/models/extraction_job.py` - Extraction job/batch/discarded-item models and status enums for durable async extraction state.
- `backend/alembic/versions/0011_extraction_jobs.py` - Migration creating extraction job tables/enums with FK/index/unique constraints.
- `backend/app/models/__init__.py` - Exports extraction models/enums.
- `backend/alembic/env.py` - Registers extraction models for Alembic metadata/autogenerate.
- `backend/tests/conftest.py` - Clears extraction tables before job cleanup for deterministic DB tests.
- `backend/app/schemas/extract.py` - Adds `ExtractionJobResponse`, `ExtractionBatchResponse`, `ExtractionDiscardedItemResponse`, and cap alert contract.
- `backend/app/core/config.py` - Raises extraction caps and adds batch/stale-run safeguard settings.
- `backend/.env.example` - Documents new extraction safeguard defaults.

## Decisions Made
- Used JSON column for `last_candidate_context` (batch-level minimal merge context) to support future D-14 retry/restart recovery without cross-job coupling.
- Kept existing sync extract request/summary schemas intact for compatibility until Plan 04 switches callers.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] PowerShell heredoc/`&&` incompatibility during execution commands**
- **Found during:** Task 1
- **Issue:** `cat << 'PY'` and `&&` command chaining are not valid in Windows PowerShell 5.1.
- **Fix:** Used the write tool for file creation and ran commands as separate PowerShell statements.
- **Files modified:** None (execution method only)
- **Verification:** Files created and verification commands completed
- **Committed in:** N/A (no code change)

---

**Total deviations:** 1 auto-fixed (1 blocking execution-environment issue)
**Impact on plan:** No scope creep; only command execution method adjusted for Windows PowerShell.

## Issues Encountered
- `pytest tests/test_extraction_core.py -q` reported 1 pre-existing unrelated failure (`test_chunk_does_not_split_protected_contact_tokens`) while 32 other tests passed; this test and extraction chunking logic were not modified by this plan. The Task 1/2 import/py_compile/acceptance checks for this plan passed.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None - this plan adds persistence/contracts/config only; no UI or runtime wiring stubs were introduced.

## Threat Flags

None - no new network endpoints or auth paths were added. New persistence stores extraction text in DB as planned; logging/raw-text exposure is deferred to runner/API plans (T-39-03 mitigation in Plan 04).

## Next Phase Readiness
- Models, migration, schemas, and config are in place for Plan 02/03 extraction pipeline work and Plan 04 async admin endpoints.
- Plan 04 should enforce admin auth, cap/batch validation, safe state transitions, and no-raw-text logging per threat model.

## Self-Check: PASSED

- FOUND: `.planning/phases/39-administrative-extraction-engine/39-01-SUMMARY.md`
- FOUND: `backend/app/models/extraction_job.py`
- FOUND: `backend/alembic/versions/0011_extraction_jobs.py`
- FOUND: `backend/app/schemas/extract.py`
- FOUND: `3cfd22a` (Task 1 commit)
- FOUND: `78a52f0` (Task 2 commit)

---
*Phase: 39-administrative-extraction-engine*
*Completed: 2026-12-04*
