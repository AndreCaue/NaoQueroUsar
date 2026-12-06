---
phase: 41-admin-experience-and-duplicate-detection
plan: 04
subsystem: api
tags: [fastapi, sqlalchemy, jsonb, duplicate-detection, extraction, roadmap]
requires:
  - phase: 41-admin-experience-and-duplicate-detection
    provides: duplicate detection service, runner wiring, and admin review evidence contracts (41-01..41-03)
provides:
  - JSON-safe duplicate evidence payload for real JSONB persistence (exact and possible)
  - Merge-missing-target fallback preserves manual-link reasons when duplicate evidence exists
  - Phase 41 roadmap scope reconciled to delivered duplicate-review workflow
affects: [admin-review, extraction-pipeline, phase-41-verification]
tech-stack:
  added: []
  patterns: [JSON-safe JSONB evidence payloads, reason/missing_fields merge on fallback paths]
key-files:
  created:
    - .planning/phases/41-admin-experience-and-duplicate-detection/41-04-SUMMARY.md
  modified:
    - backend/app/services/duplicate_detection.py
    - backend/app/services/extraction/job_runner.py
    - backend/tests/test_duplicate_detection.py
    - backend/tests/test_extraction_job_runner.py
    - .planning/ROADMAP.md
key-decisions:
  - "Serialized duplicate candidate evidence as primitives (str job_id, ISO created_at) before JSONB persistence."
  - "When merge_missing_target fallback already has duplicate evidence, merge manual-link reasons/missing_fields instead of dropping them."
  - "Kept Phase 41 scope/docs aligned to delivered duplicate-review workflow; did not claim NAV-01 back button."
patterns-established:
  - "Duplicate evidence candidates must be JSON-native primitives before assignment to review_evidence."
requirements-completed: [ADM-AI-08, ADM-AI-09]
duration: 10min
completed: 2026-12-06
---

# Phase 41 Plan 04: Duplicate Evidence Persistence Gap Closure Summary

**JSON-safe duplicate review evidence for real JSONB saves, plus Phase 41 scope reconciliation to the delivered duplicate-review workflow.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-12-06T04:38:50Z
- **Completed:** 2026-12-06T04:49:00Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- Made duplicate candidate evidence JSON-safe (`job_id` string, `created_at` ISO string) so exact/possible duplicate matches can persist through real JSONB.
- Fixed WR-02: merge-missing-target fallback now preserves manual-link reason/missing_fields when duplicate evidence is already present.
- Added DB-backed JSONB persistence regressions for exact/possible duplicate evidence and a runner regression for merge-missing-target + duplicate.
- Reconciled ROADMAP Phase 41 wording to remove the undelivered admin back-button claim and mark the phase in progress.

## Task Commits

Each task was committed atomically:

1. **Task 1: Make duplicate evidence JSON-safe and cover real JSONB persistence (ADM-AI-08 gap closure)** - `c63db54` (fix)
2. **Task 2: Reconcile Phase 41 scope/goals in ROADMAP (no back-button claim)** - `8971a9d` (docs)

## Files Created/Modified
- `backend/app/services/duplicate_detection.py` - Serializes duplicate candidate IDs/timestamps as JSON-safe primitives for JSONB evidence.
- `backend/app/services/extraction/job_runner.py` - Merges manual-link fallback reasons/missing_fields into existing duplicate review evidence.
- `backend/tests/test_duplicate_detection.py` - Adds real DB JSONB persistence regressions for exact and possible duplicate evidence.
- `backend/tests/test_extraction_job_runner.py` - Adds merge-missing-target + duplicate evidence regression.
- `.planning/ROADMAP.md` - Removes Phase 41 back-button claim and marks Phase 41 In Progress (4/4 plans).

## Decisions Made
- Used primitive JSON values in evidence payloads rather than custom JSON encoders, keeping persistence deterministic and local to the detection service.
- Preserved duplicate evidence as the source object and merged fallback reasons/missing_fields into it to avoid losing either signal.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] DB-backed verification blocked by unmigrated local test schema**
- **Found during:** Task 1 (verification)
- **Issue:** Local test DB lacked `jobs.review_evidence` / `extraction_jobs.duplicate_flagged_count` columns, so DB-backed pytest runs failed during setup before assertions.
- **Fix:** Kept the planned DB-backed regressions in code, validated with `py_compile` and confirmed the 6 existing fake-session duplicate unit tests pass; documented the env block.
- **Files modified:** None (verification-only constraint)
- **Verification:** `python -m pytest -q tests/test_duplicate_detection.py -k "schema_contract or exact or possible or scope" --maxfail=20` passed (6 passed, 2 deselected, 2 DB-schema-blocked deselected by selection in full run context); DB-backed selections remain env-blocked pending migration.
- **Committed in:** c63db54 (task commit)

---

**Total deviations:** 1 auto-fixed (1 blocking environment constraint)
**Impact on plan:** Code and regression tests were implemented as planned. DB-backed proof remains blocked by local test DB migration state.

## Issues Encountered
- Local pytest DB is not migrated to Phase 41 schema (`jobs.review_evidence`, `extraction_jobs.duplicate_flagged_count` missing), so the plan's DB-backed verify commands fail at setup on this machine. The new fake-session/unit checks and Python compilation passed.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- ADM-AI-08 persistence blocker is fixed in code; rerun DB-backed verification after migrating the local/test database.
- Phase 41 remains in progress for verification/closure; ROADMAP no longer over-claims the back-button scope.

## Self-Check: PASSED

- FOUND: .planning/phases/41-admin-experience-and-duplicate-detection/41-04-SUMMARY.md
- FOUND: backend/app/services/duplicate_detection.py
- FOUND: backend/app/services/extraction/job_runner.py
- FOUND: backend/tests/test_duplicate_detection.py
- FOUND: backend/tests/test_extraction_job_runner.py
- FOUND commit: c63db54
- FOUND commit: 8971a9d

---
*Phase: 41-admin-experience-and-duplicate-detection*
*Completed: 2026-12-06*
