---
phase: 35-salary-default-normalization
plan: 01
subsystem: backend-api
tags: [salary, normalization, pydantic, extraction, admin, fastapi, pytest]

requires:
  - phase: 34-city-contract-cleanup-and-compatibility
    provides: Canonical 4-city contract and stable write boundaries for job records
provides:
  - "Admin PUT salary normalization: explicit null/blank/whitespace -> A combinar, omitted preserved, explicit non-empty trimmed"
  - "Admin approve salary normalization: missing/blank/whitespace -> A combinar, explicit non-empty preserved as-is"
  - "Extraction salary normalization at write boundary: missing/blank/whitespace -> A combinar, explicit non-empty trimmed"
  - "Defensive extraction API persistence normalization for salary before bulk_create_pending"
affects: [36-social-draft-autofill, 37-admin-nav-polish, admin-review, extraction]

tech-stack:
  added: []
  patterns:
    - "Write-boundary salary normalization (no DB backfill, no UI fallback)"
    - "Pydantic field_validator(mode='before') for explicit-field normalization with exclude_unset preservation"

key-files:
  created:
    - .planning/phases/35-salary-default-normalization/35-01-SUMMARY.md
  modified:
    - backend/app/schemas/job.py
    - backend/app/crud/jobs.py
    - backend/app/services/extraction/extractor.py
    - backend/app/api/v1/extract.py
    - backend/tests/test_admin_jobs.py
    - backend/tests/test_extractor.py
    - backend/tests/test_extract_api.py

key-decisions:
  - "Normalize salary only on touched write boundaries (admin PUT/approve, extraction persist); omitted admin salary never mutates"
  - "Treat blank/whitespace minor extraction fields as absent before grounding to avoid spurious needs_review reasons"
  - "Add defensive salary normalization in extract API row building to guarantee persisted A combinar even when extractor output is bypassed/mocked"

patterns-established:
  - "Salary normalization contract: omitted -> unchanged; explicit blank/null/whitespace -> A combinar; explicit non-empty -> trimmed"

requirements-completed: [SALR-01, SALR-02]

duration: 25min
completed: 2026-11-29
---

# Phase 35 Plan 01: Salary Default Normalization Summary

**Salary write-boundary normalization for admin and extraction paths so touched jobs persist `"A combinar"` when salary is missing, while preserving omitted and explicit non-empty values without backfill.**

## Performance

- **Duration:** 25 min
- **Started:** 2026-11-29T20:05:00Z
- **Completed:** 2026-11-29T20:30:00Z
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments
- Added `JobUpdate._normalize_salary` field validator to normalize explicit null/blank/whitespace salary to `"A combinar"` and trim explicit non-empty values, while leaving omitted fields out of `model_fields_set` so `exclude_unset` preserves D-01.
- Updated `approve_job` to normalize only missing/blank/whitespace salary to `"A combinar"` and leave explicit non-empty salary untouched (D-06, no unnecessary trim/mutation).
- Normalized extraction salary after clipping in `extractor._process_row`, and added defensive normalization in `extract.py` before persistence; blank minor fields are treated as absent before grounding to avoid spurious `needs_review` reasons.

## task Commits

Each task was committed atomically:

1. **Task 1: Normalize salary on admin write boundaries (SALR-02)** - `9ea271f` (feat)
2. **Task 2: Normalize salary on extraction write boundary (SALR-01)** - `cee5eff` (feat)

**Plan metadata:** `a66d96d` (docs: complete plan)

## Files Created/Modified
- `backend/app/schemas/job.py` - Added `JobUpdate._normalize_salary` before-validator for explicit salary normalization.
- `backend/app/crud/jobs.py` - `approve_job` normalizes missing/blank/whitespace salary to `"A combinar"` without mutating non-empty salary.
- `backend/app/services/extraction/extractor.py` - Normalizes extracted salary to `"A combinar"` or trimmed value; skips grounding for blank minor fields.
- `backend/app/api/v1/extract.py` - Defensive salary normalization before building persisted rows.
- `backend/tests/test_admin_jobs.py` - SALR-02 regression tests for PUT omit/blank/null/whitespace/trim and approve normalization/preservation.
- `backend/tests/test_extractor.py` - SALR-01 extractor normalization tests, including ungrounded salary deterministic outcome.
- `backend/tests/test_extract_api.py` - Extraction endpoint persisted salary normalization regression test.

## Decisions Made
- Kept normalization strictly at write boundaries (no DB migration/backfill, no UI presentation fallback), per D-08/D-09.
- Preserved D-06 exactly for approve: explicit non-empty salary is not trimmed/mutated, even if it contains surrounding whitespace in stored data.
- Added defensive normalization in `extract.py` (small Rule 2 completeness deviation) so SALR-01 holds at the persistence boundary even if a caller provides a salary-missing candidate.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] Defensive salary normalization at extract API persistence boundary**
- **Found during:** Task 2 (SALR-01 extraction boundary)
- **Issue:** Plan only normalized in `extractor.py`; a mocked/alternate extractor result with missing salary could still persist null through `extract.py` row building.
- **Fix:** Normalized `candidate.salary` to `"A combinar"` when building rows in `backend/app/api/v1/extract.py`.
- **Files modified:** backend/app/api/v1/extract.py
- **Verification:** `test_extract_normalizes_missing_salary_to_a_combinar` passes; full targeted suite passes.
- **Committed in:** cee5eff (Task 2 commit)

**2. [Rule 1 - Bug] Avoid spurious needs_review for blank/whitespace minor extraction fields**
- **Found during:** Task 2 (SALR-01 extraction boundary)
- **Issue:** Whitespace-only salary was marked ungrounded before normalization, producing `save_needs_review` with a spurious grounding reason.
- **Fix:** In `_process_row`, treat blank/whitespace minor fields as absent (`None`) before grounding checks.
- **Files modified:** backend/app/services/extraction/extractor.py
- **Verification:** `test_blank_or_whitespace_salary_normalized_to_a_combinar` passes with salary `"A combinar"`; targeted suite passes.
- **Committed in:** cee5eff (Task 2 commit)

---

**Total deviations:** 2 auto-fixed (1 missing critical, 1 bug)
**Impact on plan:** Both fixes strengthen correctness and keep normalization deterministic. No scope creep; no backfill/UI changes.

## Issues Encountered
- Pytest on Windows emitted CRLF/LF warnings and slowapi/asyncio debug logs; test outcomes were unaffected. All targeted verification passed (`108 passed`).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- SALR-01/SALR-02 write-boundary contracts are in place with regression coverage.
- Phase 35 has 1/1 plans complete; ready for phase verification and transition to Phase 36 (social draft auto-prefill/readiness UX), which depends on stable Phase 34/35 contracts.

---
*Phase: 35-salary-default-normalization*
*Completed: 2026-11-29*
