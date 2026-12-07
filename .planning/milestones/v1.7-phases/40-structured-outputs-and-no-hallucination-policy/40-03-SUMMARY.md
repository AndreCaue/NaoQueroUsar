---
phase: 40-structured-outputs-and-no-hallucination-policy
plan: 03
subsystem: api
tags: [python, extraction, fastapi, testing, groq]
requires:
  - phase: 40-structured-outputs-and-no-hallucination-policy
    provides: extractor D-15 zero-valid warning and semantic validation from plans 40-01/40-02
provides:
  - Runner persistence contract for D-15 zero-valid batches (OK batch + explicit pt-BR alert, no invented rows)
  - Regression coverage for D-13 invalid-schema batch isolation with actionable pt-BR error
  - API smoke proof that extraction status exposes warning/discard reason fields for zero-valid batches
affects: [extraction, admin-review, extraction-status-api]
tech-stack:
  added: []
  patterns: [zero-valid batch is explicit OK alert (not silent success, not invented job), per-batch failure isolation preserved]
key-files:
  created: []
  modified:
    - backend/app/services/extraction/job_runner.py
    - backend/tests/test_extraction_job_runner.py
    - backend/tests/test_extract_api.py
key-decisions:
  - "Kept D-15 handling non-fatal: runner preserves extractor warning on zero-kept batches and persists alert via existing mark_batch_ok/recompute path."
  - "Did not change extraction API/schema; verified contract through status endpoint smoke test."
patterns-established:
  - "Zero-valid extraction batches surface pt-BR warning_message and discarded reasons while saving zero Job rows."
requirements-completed: [ADM-AI-06, ADM-AI-05]
duration: 25min
completed: 2026-12-05
---

# Phase 40 Plan 03: Structured Outputs and No-Hallucination Policy Summary

**Runner-enforced D-15/D-13 batch outcome contract: zero-valid batches finish OK with explicit pt-BR alert and no invented rows, while invalid-schema batches fail in isolation with actionable errors.**

## Performance

- **Duration:** 25 min
- **Started:** 2026-12-05T16:15:00Z
- **Completed:** 2026-12-05T16:39:56Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Added a defensive runner guard so extractor `warning_message` is preserved when a batch persists zero kept jobs (D-15), keeping the batch OK with an explicit pt-BR alert and no placeholder/invented Job rows.
- Added runner regressions proving D-15 zero-valid batch persistence (warning + discarded reason + zero rows) and D-13 isolation (invalid-schema batch fails with actionable pt-BR error while prior OK batch remains saved).
- Added API contract smoke test confirming `GET /api/v1/admin/extractions/{id}` exposes zero-valid batch `warning_message` and aggregated `discarded_items` reasons without schema changes.

## Task Commits

Each task was committed atomically:

1. **Task 1: Persist D-15 zero-valid-job batch alert in runner and test it** - `19e37ca` (feat)
2. **Task 2: Confirm API exposes warning/discard reasons contract (smoke test)** - `92babcb` (test)

## Files Created/Modified
- `backend/app/services/extraction/job_runner.py` - Preserves D-15 zero-valid `warning_message` on the zero-kept persistence path before `mark_batch_ok`.
- `backend/tests/test_extraction_job_runner.py` - Adds D-15 zero-valid alert/no-invented-rows regression and D-13 invalid-schema batch isolation regression.
- `backend/tests/test_extract_api.py` - Adds status-endpoint smoke test for zero-valid warning/discard reason visibility.

## Decisions Made
- Kept the change minimal in runner persistence (defensive guard only); existing mark/recompute/finalize flow already propagates batch warning to job-level.
- Preserved existing D-13 behavior (exception -> `mark_batch_failed` with `_pt_br_error`) and verified it with an explicit invalid-schema regression.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Full extraction suite emitted known Windows/SQLAlchemy/asyncpg teardown `RuntimeWarning: coroutine 'Connection._cancel' was never awaited` warnings (also noted in 40-02). Tests passed; no product-code changes made.

## User Setup Required

None - no external service configuration required.

## Known Stubs
None.

## Threat Flags
None - no new network endpoints, auth paths, file access patterns, or trust-boundary schema changes. Changes are limited to batch outcome persistence/tests on existing admin extraction flow.

## Next Phase Readiness
- Phase 40 plan set (40-01/40-02/40-03) delivers structured-output/no-hallucination contract with D-13/D-15 safety and admin-visible reasons.
- Ready for phase verification/transition by orchestrator.

## Self-Check: PASSED

- FOUND: .planning/phases/40-structured-outputs-and-no-hallucination-policy/40-03-SUMMARY.md
- FOUND: backend/app/services/extraction/job_runner.py
- FOUND: backend/tests/test_extraction_job_runner.py
- FOUND: backend/tests/test_extract_api.py
- FOUND commit: 19e37ca
- FOUND commit: 92babcb
- VERIFIED: `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extraction_job_runner.py -q` (17 passed)
- VERIFIED: `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extract_api.py -q` (12 passed)
- VERIFIED: `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py tests/test_extract_api.py tests/test_extraction_job_runner.py -q` (156 passed, 6 warnings, known teardown noise)

---
*Phase: 40-structured-outputs-and-no-hallucination-policy*
*Completed: 2026-12-05*
