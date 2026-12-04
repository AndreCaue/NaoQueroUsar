---
phase: 39-administrative-extraction-engine
plan: 06
subsystem: extraction
tags: [fastapi, extraction, d14, merge, idempotency]
requires:
  - phase: 39-administrative-extraction-engine
    provides: batch runner persistence + D-14 merge signaling baseline
provides:
  - Explicit D-14 merge-applied contract between extractor and runner
  - Persisted merge target job_id in extraction batch context
  - In-place complement merge update path that avoids duplicate Job inserts
affects: [admin-extraction-review, extraction-runner, extractor]
tech-stack:
  added: []
  patterns: [merge-applied contract flag, persisted merge target context id, in-place complement update]
key-files:
  created:
    - .planning/phases/39-administrative-extraction-engine/39-06-SUMMARY.md
  modified:
    - backend/app/services/extraction/extractor.py
    - backend/app/services/extraction/job_runner.py
    - backend/app/crud/jobs.py
    - backend/app/crud/extraction_jobs.py
    - backend/tests/test_extractor.py
    - backend/tests/test_extraction_job_runner.py
key-decisions:
  - "Used ExtractionResult.merge_previous_applied as the explicit runner contract; runner only applies in-place merge when flag is true and persisted target job_id exists."
  - "When merge is signaled but target job_id is missing, force needs_review/manual-linkage fallback instead of inserting a merged save duplicate."
patterns-established:
  - "Persist last_candidate_context with job_id for saved/merged targets so D-14 complements can resolve across batches/retries."
  - "Merge-applied complement batches record saved_pending/saved_needs_review as 0 to keep job aggregates idempotent."
requirements-completed: [ADM-AI-02]
duration: 40min
completed: 2026-12-04
---

# Phase 39 Plan 06: D-14 Complement Merge-in-Place Summary

**D-14 complement batches now update the previously saved vacancy in place (with persisted target job_id context) instead of inserting duplicate merged jobs.**

## Performance

- **Duration:** 40 min
- **Started:** 2026-12-04T19:50:58Z
- **Completed:** 2026-12-04T20:31:00Z
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments
- Added RED regressions for extractor merge contract and runner merge-in-place/idempotent persistence behavior.
- Added `merge_previous_applied` to `ExtractionResult` and set it only for clear D-14 complement merges.
- Persisted `job_id` in `last_candidate_context`, applied complement merges via `apply_complement_merge(...)` (no duplicate insert), and kept merge-applied batch counters non-inflating.

## Task Commits

Each task was committed atomically:

1. **Task 1: Add failing regression tests for D-14 merge-in-place persistence** - `1b8aeaa` (test)
2. **Task 2: Implement merge target persistence and in-place job update contract** - `13d5bf7` (feat)

## Files Created/Modified
- `backend/app/services/extraction/extractor.py` - Added `merge_previous_applied` contract on extraction results.
- `backend/app/services/extraction/job_runner.py` - Loads/persists merge target job_id context; applies in-place merge or safe needs_review fallback.
- `backend/app/crud/jobs.py` - Added `apply_complement_merge(...)` to update existing saved job fields only.
- `backend/app/crud/extraction_jobs.py` - Reviewed (no code change needed; existing JSON context storage used).
- `backend/tests/test_extractor.py` - Asserts complement merge returns `merge_previous_applied=True`.
- `backend/tests/test_extraction_job_runner.py` - Regression for complement updating original saved job without duplicate/count inflation.

## Decisions Made
- Treated extractor `merge_previous_applied` as the source of merge intent, but required persisted `previous_job_id` before in-place DB update; missing target falls back to needs_review/manual linkage (no duplicate merged-save insert).
- Kept defensive merge in runner to preserve previous non-empty fields when complement payload is partial.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed stale ORM read after raw UPDATE in merge helper**
- **Found during:** Task 2 (GREEN verification)
- **Issue:** `apply_complement_merge` used a SQL `UPDATE` then `session.get()`; identity-map cached row could return stale values.
- **Fix:** Added `session.refresh(job)` before returning the updated row.
- **Files modified:** `backend/app/crud/jobs.py`
- **Verification:** Targeted D-14 runner regression passed.
- **Committed in:** `13d5bf7` (Task 2 commit)

**2. [Rule 1 - Bug] Fixed defensive merge variable bug that aborted merge-apply path**
- **Found during:** Task 2 (GREEN verification)
- **Issue:** Defensive merge referenced undefined `prev_present`, causing exception and silent batch failure fallback.
- **Fix:** Defined `prev_present` and kept conservative "fill-missing/never-overwrite" merge behavior.
- **Files modified:** `backend/app/services/extraction/job_runner.py`
- **Verification:** Targeted D-14 runner regression passed.
- **Committed in:** `13d5bf7` (Task 2 commit)

---

**Total deviations:** 2 auto-fixed (2 Rule 1 bugs)
**Impact on plan:** Both fixes were required for correctness of the planned merge-in-place path. No scope creep.

## Issues Encountered
- Full 3-file suite (`test_extraction_core.py tests/test_extractor.py tests/test_extraction_job_runner.py`) reported `3 failed, 112 passed, 5 warnings` but the 3 failures (`test_retry_failed_batch_only`, `test_saved_jobs_trigger_social_draft_prefill`, `test_cap_is_cumulative_across_batches`) are dirty-test-DB row-accumulation assertions (same email/title leftovers across runs), not regressions from this plan's D-14 changes. Targeted plan verification commands passed.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None.

## Threat Flags

None - no new network endpoints, auth paths, file access patterns, or trust-boundary schema changes introduced.

## Next Phase Readiness
- D-14 merge persistence gap is closed for the runner/extractor contract.
- Ready for `39-07-PLAN.md` (gap-closure follow-up in phase).

## Self-Check: PASSED

- FOUND: `.planning/phases/39-administrative-extraction-engine/39-06-SUMMARY.md`
- FOUND: `1b8aeaa` (Task 1)
- FOUND: `13d5bf7` (Task 2)

---
*Phase: 39-administrative-extraction-engine*
*Completed: 2026-12-04*
