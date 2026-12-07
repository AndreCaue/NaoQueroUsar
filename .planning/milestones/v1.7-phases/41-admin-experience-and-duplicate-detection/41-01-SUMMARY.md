---
phase: 41-admin-experience-and-duplicate-detection
plan: 01
subsystem: api
tags: [fastapi, sqlalchemy, pydantic, alembic, duplicate-detection, admin-review]

requires:
  - phase: 40-structured-outputs-and-no-hallucination-policy
    provides: grounded extraction candidates and stable job/admin contracts
provides:
  - Additive job review_evidence persistence and admin/extraction duplicate count contracts
  - Deterministic exact/possible duplicate matcher with explainable evidence
  - ADM-AI-08 unit coverage for scope, matching, and no-auto-discard behavior
affects: [41-02, 41-03, admin-review, extraction-pipeline]

tech-stack:
  added: []
  patterns: [deterministic duplicate evidence payloads, bounded ORM lookback prefilters]

key-files:
  created:
    - backend/alembic/versions/0013_job_review_evidence_duplicate_counts.py
    - backend/app/services/duplicate_detection.py
    - backend/tests/test_duplicate_detection.py
  modified:
    - backend/app/models/job.py
    - backend/app/models/extraction_job.py
    - backend/app/schemas/job.py
    - backend/app/schemas/extract.py
    - backend/app/core/config.py
    - backend/app/crud/jobs.py
    - backend/app/crud/extraction_jobs.py

key-decisions:
  - "Kept duplicate detection deterministic and evidence-only (no LLM, no auto-discard/mutation)."
  - "Bound candidate lookup by in-scope status + 30-day created_at window with cheap city/contact prefilters."
  - "Exposed duplicate evidence/counts only on admin/extraction contracts; JobPublic remains unchanged."

patterns-established:
  - "Duplicate evidence shape: kind/duplicate_type/score/matched_fields/reason/candidates."
  - "Exact match requires same normalized title+city plus same normalized phone or email."

requirements-completed: [ADM-AI-08, ADM-AI-09]

duration: 5min
completed: 2026-12-06
---

# Phase 41 Plan 01: Duplicate Detection Foundation Summary

**Deterministic duplicate-evidence foundation with additive admin/extraction contracts and ADM-AI-08 unit coverage.**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-06T03:10:00Z
- **Completed:** 2026-12-06T03:15:00Z
- **Tasks:** 2
- **Files modified:** 10

## Accomplishments
- Added additive persistence/contracts for duplicate review evidence (`jobs.review_evidence`) and extraction duplicate counters.
- Implemented `duplicate_detection.py` with explainable exact/possible matching, D-02 scope filters, and no-auto-discard behavior.
- Added deterministic unit tests covering exact/possible matches, scope exclusions, and evidence shape.

## Task Commits

Each task was committed atomically:

1. **Task 1: Add additive review-evidence persistence and admin/extraction contracts** - `a4ff3bb` (feat)
2. **Task 2: Implement deterministic duplicate detection service with ADM-AI-08 unit tests** - `6c4e27b` (feat)

## Files Created/Modified
- `backend/alembic/versions/0013_job_review_evidence_duplicate_counts.py` - additive migration for review evidence and duplicate counters.
- `backend/app/models/job.py` - adds nullable `review_evidence` JSONB column.
- `backend/app/models/extraction_job.py` - adds `duplicate_flagged_count` to extraction job/batch models.
- `backend/app/schemas/job.py` - adds admin-only duplicate evidence/count schemas; keeps `JobPublic` contact/evidence-free.
- `backend/app/schemas/extract.py` - exposes additive duplicate counter in extraction responses.
- `backend/app/core/config.py` - adds `DUPLICATE_LOOKBACK_DAYS` default (30).
- `backend/app/crud/jobs.py` - persists `review_evidence` in bulk create.
- `backend/app/crud/extraction_jobs.py` - aggregates duplicate counts and resets/propagates batch duplicate counters.
- `backend/app/services/duplicate_detection.py` - deterministic exact/possible duplicate matcher and evidence builder.
- `backend/tests/test_duplicate_detection.py` - ADM-AI-08 unit tests for contract/scope/matching/no mutation.

## Decisions Made
- Used ORM filters (`status`, `created_at` window, published expiry guard, cheap city/contact prefilter) to keep lookup bounded and parameterized.
- Treated duplicate detection as evidence-only (returns dict/None) so save-time wiring can flag `needs_review` without silent discard (Plan 02).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] Propagated duplicate counter through batch ok/reset flows**
- **Found during:** Task 1 (contract wiring)
- **Issue:** `duplicate_flagged_count` existed on models but batch update/reset paths did not carry/reset it, which would lose counters once wired.
- **Fix:** Added `duplicate_flagged_count` argument/assignment in `mark_batch_ok()` and reset it in `reset_failed_batch_for_retry()`.
- **Files modified:** backend/app/crud/extraction_jobs.py
- **Verification:** Task 1 compile/import check passed; Task 2 tests passed.
- **Committed in:** a4ff3bb (part of Task 1 commit)

**2. [Rule 2 - Missing Critical] Case-insensitive email prefilter**
- **Found during:** Task 2 (duplicate matcher implementation)
- **Issue:** Raw email equality prefilter could miss case-variant matches in DB prefiltering.
- **Fix:** Used `func.lower(Job.contact_email) == cand_email` for parameterized case-insensitive prefilter.
- **Files modified:** backend/app/services/duplicate_detection.py
- **Verification:** `pytest -q tests/test_duplicate_detection.py` passed.
- **Committed in:** 6c4e27b (part of Task 2 commit)

---

**Total deviations:** 2 auto-fixed (2 missing critical)
**Impact on plan:** Both fixes were necessary for correct counter/evidence behavior. No scope creep.

## Issues Encountered
- None. Verification used local compile/import and unit tests only (no DB migration applied in this worktree).

## User Setup Required

None - no external service configuration required.

## Known Stubs

None - this plan adds backend contracts/detection logic only; no UI stubs introduced.

## Threat Flags

None - no new network endpoints or auth paths added. Duplicate evidence is admin-schema-only (`JobPublic` unchanged) and DB lookups use parameterized SQLAlchemy filters.

## Next Phase Readiness
- Plan 02 can wire `find_duplicate_candidate()` into extraction/save-time flow to set `needs_review` + `review_evidence` and increment duplicate counters.
- Plan 03 can render admin-only duplicate evidence/counts using the new schemas.

## Self-Check: PASSED

- FOUND: .planning/phases/41-admin-experience-and-duplicate-detection/41-01-SUMMARY.md
- FOUND: backend/app/services/duplicate_detection.py
- FOUND: backend/alembic/versions/0013_job_review_evidence_duplicate_counts.py
- FOUND: backend/tests/test_duplicate_detection.py
- FOUND commit: a4ff3bb
- FOUND commit: 6c4e27b

---
*Phase: 41-admin-experience-and-duplicate-detection*
*Completed: 2026-12-06*
