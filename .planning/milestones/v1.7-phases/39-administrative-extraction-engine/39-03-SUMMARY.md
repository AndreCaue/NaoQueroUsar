---
phase: 39-administrative-extraction-engine
plan: 03
subsystem: api
tags: [fastapi, groq, extraction, pydantic, pytest]
requires:
  - phase: 39-02
    provides: chunking and preprocessing contracts for batch-safe extraction
provides:
  - Per-batch `extract_single_batch` seam for async extraction jobs
  - D-13 multi-city split, D-14 complement guard, D-15 same-input dedupe
  - Job-scoped cap warning metadata (`cap_reached`, `warning_message`)
affects: [39-04-extraction-job-runner, admin-extract-api, review-queue]
tech-stack:
  added: []
  patterns: [per-batch extraction seam, conservative complement merge, cumulative cap enforcement]
key-files:
  created: []
  modified:
    - backend/app/services/extraction/extractor.py
    - backend/tests/test_extractor.py
key-decisions:
  - "Kept legacy `extract_jobs` as a chunked wrapper over `extract_single_batch` to preserve existing callers/tests."
  - "Applied D-14 merge only for explicit markers and only with safe context (single-candidate batch + previous_candidate); unmatched markers become needs_review for manual linkage."
  - "Enforced D-06 as job-scoped cumulative capacity with pt-BR cap warning while preserving original-text guidance."
patterns-established:
  - "Batch extraction returns structured warning metadata instead of silently dropping overflow rows."
  - "Same-input duplicates are flagged with pt-BR reason and snippet (no DB-wide dedupe)."
requirements-completed: [ADM-AI-02, ADM-AI-03]
duration: 15min
completed: 2026-12-04
---

# Phase 39 Plan 03: Per-batch Extractor Safety Rules Summary

**Per-batch Groq extraction seam with conservative multi-city split, complement-merge guardrails, same-input dedupe, and cumulative cap warnings for admin job runners.**

## Performance

- **Duration:** 15 min
- **Started:** 2026-12-04T16:08:00Z
- **Completed:** 2026-12-04T16:23:45Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- Added `extract_single_batch(...)` as a single-call extraction seam (no internal chunk loop) for async per-batch job execution.
- Implemented D-13/D-14/D-15 safety rules: supported-city expansion, explicit-marker complement handling with safe manual-review fallback, and conservative same-input duplicate signaling.
- Added D-06 job-scoped cumulative cap enforcement with `cap_reached`/`warning_message` while keeping legacy `extract_jobs` chunking behavior and shared `dead_models`.

## Task Commits

Each task was committed atomically:

1. **Task 1: Add extractor tests for per-batch API and D-13-D-16 rules** - `d117aff` (test)
2. **Task 2: Implement extract_single_batch and multi-vacancy safety rules** - `2bb15a3` (feat)

## Files Created/Modified
- `backend/app/services/extraction/extractor.py` - Adds per-batch extraction API, safety-rule helpers, and cap warning metadata.
- `backend/tests/test_extractor.py` - Adds regression coverage for D-13/D-14/D-15/D-06 and per-batch/cumulative-cap behavior.

## Decisions Made
- Preserved `extract_jobs` as the legacy full-text entrypoint by chunking and delegating to per-batch logic, so existing callers/tests keep working.
- Treated complement markers conservatively: merge only with explicit marker and safe context; otherwise emit a pt-BR manual-review needs_review path (D-14).
- Kept dedupe same-input only (D-15) with a conservative key and explicit pt-BR discard reason.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Corrected cumulative-cap test fixture to include grounding evidence**
- **Found during:** Task 2 (verification)
- **Issue:** The new cumulative-cap test used a batch text that did not contain row titles/contacts, so grounding correctly discarded rows and hid the cap assertion.
- **Fix:** Updated the test input to include grounded vacancy evidence while preserving the plan's required assertions and test name.
- **Files modified:** `backend/tests/test_extractor.py`
- **Verification:** `cd backend && pytest tests/test_extractor.py tests/test_extraction_core.py -q`
- **Committed in:** `2bb15a3` (part of Task 2 commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Test-only correction aligned with existing grounding contract; no scope creep.

## Issues Encountered
- None beyond the grounding-evidence test fixture correction noted above.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Extractor now exposes the per-batch seam and safety metadata required by the async extraction job runner (Plan 04).
- Ready for `39-04-PLAN.md` to wire job/batch execution and persistence around `extract_single_batch`.

## Known Stubs
None.

## Self-Check: PASSED

- FOUND: `.planning/phases/39-administrative-extraction-engine/39-03-SUMMARY.md`
- FOUND: `d117aff`
- FOUND: `2bb15a3`

---
*Phase: 39-administrative-extraction-engine*
*Completed: 2026-12-04*
