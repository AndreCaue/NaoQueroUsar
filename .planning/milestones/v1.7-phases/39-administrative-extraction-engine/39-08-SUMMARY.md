---
phase: 39-administrative-extraction-engine
plan: 08
subsystem: api
tags: [fastapi, extraction, groq, sqlalchemy, pytest, tdd]

# Dependency graph
requires:
  - phase: 39-06
    provides: D-14 complement merge-in-place path and merge context (job_id) in extraction runner
  - phase: 39-07
    provides: runner lease/recovery hardening and safe batch failure handling around D-14 persistence
provides:
  - CandidateOutcome imported in extraction runner so D-14 fallback branches no longer NameError
  - D-14 fallback regressions for missing merge target context and missing merge target row
  - apply_complement_merge hardened to fill only missing/empty DB fields (never overwrite non-empty values)
affects: [39-verification, admin-extraction-review, extraction-job-runner]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "D-14 fallback must degrade to manual-review needs_review row (never crash, never duplicate merged save)"
    - "Complement merge treats domain placeholder 'A combinar' as missing but never overwrites real non-empty fields"

key-files:
  created: []
  modified:
    - backend/app/services/extraction/job_runner.py
    - backend/app/crud/jobs.py
    - backend/tests/test_extraction_job_runner.py

key-decisions:
  - "Kept D-14 safe fallback as one manual-review needs_review row when merge target cannot be resolved/applied"
  - "Treated 'A combinar' (salary placeholder) as missing in apply_complement_merge so existing D-14 merge-in-place still fills placeholder fields without overwriting real values"

patterns-established:
  - "Runner fallback paths must use explicit CandidateOutcome values (no implicit symbol reliance)"
  - "DB-layer complement merge is conservative: fill missing/empty only; never touch status/publish fields"

requirements-completed: [ADM-AI-02]

# Metrics
duration: 15min
completed: 2026-12-05
---

# Phase 39 Plan 08: D-14 Fallback NameError & Merge Guard Summary

**D-14 complement-merge fallbacks now degrade safely to manual-review rows (no NameError/crash) and DB-layer merge updates only missing fields without overwriting existing job data.**

## Performance

- **Duration:** 15 min
- **Started:** 2026-12-05T02:03:00Z
- **Completed:** 2026-12-05T02:18:30Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Imported `CandidateOutcome` in `job_runner.py`, closing the NameError in both D-14 fallback branches (missing merge-target context and merge-target row not found).
- Added regression tests proving both fallback paths persist exactly one `needs_review` manual-linkage row, mark batch `ok` with warning, and do not crash the runner.
- Hardened `apply_complement_merge` to update only missing/empty DB fields (including the `A combinar` placeholder) and never overwrite existing non-empty values or status/publish fields.

## Task Commits

Each task was committed atomically:

1. **Task 1: Import CandidateOutcome and add D-14 fallback regression tests** - `14136e5` (fix)
2. **Task 2: Harden apply_complement_merge to never overwrite non-empty fields (DB-layer D-14 guard)** - `8b81de6` (test)

**Plan metadata:** recorded in docs commit for this plan

## Files Created/Modified
- `backend/app/services/extraction/job_runner.py` - imports `CandidateOutcome` so D-14 fallback branches can persist safe manual-review outcomes.
- `backend/app/crud/jobs.py` - makes `apply_complement_merge` conservative (fills missing/empty fields only; updates `updated_at` only when changed).
- `backend/tests/test_extraction_job_runner.py` - adds regressions for missing merge target context, missing merge target row, and non-overwrite guard.

## Decisions Made
- Kept the safe fallback behavior as a single `needs_review` row for manual linkage (no duplicate merged save, no runner crash), matching plan intent.
- Treated `"A combinar"` as a missing placeholder in complement merges to preserve existing D-14 merge-in-place semantics while still preventing overwrites of real values.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Preserved D-14 merge semantics for "A combinar" salary placeholder**
- **Found during:** Task 2 (harden apply_complement_merge)
- **Issue:** Plan's literal `_missing` check (`None`/blank only) treated `"A combinar"` as non-empty, which blocked filling salary and broke the existing `d14_complement_updates_previous_saved_job_without_duplicate` expectation.
- **Fix:** Considered `"A combinar"` (case-insensitive, trimmed) as missing for merge-target fields and not-present for candidate values, keeping the never-overwrite guarantee for real data.
- **Files modified:** backend/app/crud/jobs.py
- **Verification:** `pytest tests/test_extraction_job_runner.py -k "d14_merge_does_not_overwrite_existing_nonempty_fields or d14_complement_updates_previous_saved_job_without_duplicate" -q` (2 passed); full `-k "d14"` (4 passed).
- **Committed in:** 8b81de6 (task 2 commit)

---

**Total deviations:** 1 auto-fixed (1 bug/correctness)
**Impact on plan:** Fix required for correctness and to preserve existing D-14 merge behavior. No scope creep.

## Authentication Gates

None.

## Issues Encountered
- Full test run emitted known Windows/asyncio sqlite `Connection._cancel` RuntimeWarnings and PowerShell returned native stderr as exit code 1, but pytest reported all selected tests passing.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Phase 39 gap-closure plan 39-08 is complete; D-14 fallback safety and DB merge guard are covered by regressions.
- Full `tests/test_extraction_job_runner.py` suite passed (15 passed, 6 warnings, 10m9s) after changes.

## Self-Check: PASSED

- FOUND: `.planning/phases/39-administrative-extraction-engine/39-08-SUMMARY.md`
- FOUND: `14136e5`
- FOUND: `8b81de6`

---
*Phase: 39-administrative-extraction-engine*
*Completed: 2026-12-05*
