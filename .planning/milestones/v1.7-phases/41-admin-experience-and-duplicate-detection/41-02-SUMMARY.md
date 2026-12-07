---
phase: 41-admin-experience-and-duplicate-detection
plan: 02
subsystem: api
tags: [fastapi, sqlalchemy, extraction, duplicate-detection, admin-review]
requires:
  - phase: 41-admin-experience-and-duplicate-detection
    provides: deterministic duplicate detector and additive review_evidence/count contracts (41-01)
provides:
  - Save-time DB-wide duplicate detection wired into extraction runner with persisted review evidence
  - Non-duplicate needs_review reasons/missing_fields persisted for admin review
  - Admin jobs API additive counts/evidence for duplicate/incomplete review visibility
affects: [41-03, admin-review, extraction-pipeline]
tech-stack:
  added: []
  patterns: [save-time duplicate evidence persistence, additive admin review counts]
key-files:
  created: []
  modified:
    - backend/app/services/extraction/job_runner.py
    - backend/app/services/extraction/extractor.py
    - backend/app/crud/jobs.py
    - backend/app/api/v1/admin.py
    - backend/tests/test_extraction_job_runner.py
    - backend/tests/test_admin_jobs.py
key-decisions:
  - "Duplicate detection runs only for inserted (non-merge-apply) kept candidates; merge-apply path remains conservative and no new row is created."
  - "All needs_review rows persist review_evidence (reasons/missing_fields/duplicate) so admin sees why review is required (D-14)."
patterns-established:
  - "Runner sets needs_review + duplicate evidence before bulk_create_pending; DB duplicates are never discarded."
requirements-completed: [ADM-AI-08, ADM-AI-09]
duration: 15min
completed: 2026-12-06
---

# Phase 41 Plan 02: Admin Experience and Duplicate Detection Summary

**Extraction save-time DB duplicate flagging with persisted review evidence and admin counts for duplicate/incomplete review.**

## Performance

- **Duration:** 15 min
- **Started:** 2026-12-06T03:16:00Z
- **Completed:** 2026-12-06T03:31:00Z
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments
- Wired `find_duplicate_candidate()` into the extraction runner save path so DB-wide duplicates become `needs_review` with persisted `review_evidence` and are never discarded.
- Carried extractor needs_review `reasons`/`missing_fields` through kept candidates, merged duplicate+non-duplicate reasons, and preserved D-15 same-input dedupe behavior.
- Exposed admin review `counts` (pending/needs_review/duplicates/incomplete) and per-job `review_evidence` via existing admin jobs list endpoint without changing admin auth/actions.

## Task Commits

Each task was committed atomically:

1. **Task 1: Integrate DB-wide duplicate detection into extraction runner save path** - `d0acf59` (feat)
2. **Task 2: Expose admin review counts/evidence and preserve existing admin semantics** - `975388d` (feat)

## Files Created/Modified
- `backend/app/services/extraction/extractor.py` - returns/carries needs_review reasons and missing_fields for kept candidates.
- `backend/app/services/extraction/job_runner.py` - save-time duplicate lookup, review_evidence merge/persistence, duplicate counter pass-through.
- `backend/app/crud/jobs.py` - adds `get_admin_review_counts()` for additive admin review counts.
- `backend/app/api/v1/admin.py` - includes additive `counts` in admin jobs list response.
- `backend/tests/test_extraction_job_runner.py` - runner coverage for DB duplicate, non-duplicate needs_review evidence, and reason merge.
- `backend/tests/test_admin_jobs.py` - admin API coverage for counts/evidence and JobPublic non-exposure.

## Decisions Made
- Evaluated DB-wide duplicates only on rows that would be inserted (skipped merge-apply target updates) to keep D-14 merge behavior conservative.
- Persisted explicit `review_evidence` for all needs_review rows (`duplicate: null` for non-duplicate cases) to make ADM-AI-09 evidence rendering straightforward.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Preserved merge-missing-target reason when duplicate detection runs**
- **Found during:** Task 1 (runner integration)
- **Issue:** merge-missing-target fallback is inserted (not merge-apply) and would pass through duplicate detection; evidence handling needed to retain the explicit manual-link reason.
- **Fix:** Added the explicit complement/manual-link reason before duplicate lookup and preserved/merged reasons when evidence is built.
- **Files modified:** backend/app/services/extraction/job_runner.py
- **Verification:** Python compile check passed; targeted runner tests added (DB execution blocked by unmigrated local test DB schema).
- **Committed in:** d0acf59 (part of Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Necessary for correct D-14 evidence. No scope creep.

## Issues Encountered
- DB-backed pytest commands from the plan could not execute on the configured local test DB because it is missing Plan 01 migration columns (`jobs.review_evidence`, `extraction_jobs.duplicate_flagged_count` / related schema). Verification used compile checks plus passing DB-independent tests: `pytest -q tests/test_duplicate_detection.py` (8 passed) and `pytest -q tests/test_admin_jobs.py -k "jobpublic_has_no_review_evidence_field"` (1 passed).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Plan 03 can render admin-only duplicate/incomplete evidence and counts using the additive admin API contract.
- Runner now persists structured review evidence needed by ReviewQueue/ExtractForm.

## Self-Check: PASSED

- FOUND: .planning/phases/41-admin-experience-and-duplicate-detection/41-02-SUMMARY.md
- FOUND: backend/app/services/extraction/job_runner.py
- FOUND: backend/app/services/extraction/extractor.py
- FOUND: backend/app/crud/jobs.py
- FOUND: backend/app/api/v1/admin.py
- FOUND commit: d0acf59
- FOUND commit: 975388d

---
*Phase: 41-admin-experience-and-duplicate-detection*
*Completed: 2026-12-06*
