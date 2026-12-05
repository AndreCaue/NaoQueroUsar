---
phase: 40-structured-outputs-and-no-hallucination-policy
plan: 02
subsystem: api
tags: [python, extraction, groq, validation, grounding, tdd]
requires:
  - phase: 40-structured-outputs-and-no-hallucination-policy
    provides: semantic salary/contact helpers and JobCandidate.salary_original provenance
provides:
  - Extractor grounding-first semantic validation for salary/contact before persistence
  - D-15 zero-valid-batch pt-BR warning without invented rows
  - Runner merge/context propagation of salary_original provenance
affects: [extraction, admin-review, job-runner]
tech-stack:
  added: []
  patterns: [grounding-then-normalize salary gate, invalid-contact cleanup before discard, zero-valid batch alert]
key-files:
  created: []
  modified:
    - backend/app/services/extraction/extractor.py
    - backend/app/services/extraction/job_runner.py
    - backend/tests/test_extractor.py
key-decisions:
  - "Salary is grounded first, then clipped/normalized via semantic assessment; ungrounded salary never becomes a fact and falls back to A combinar with existing needs_review reason."
  - "Malformed grounded email is cleaned with explicit pt-BR reason; row is discarded only when no valid contact remains (D-05/D-09)."
  - "Zero-valid batches return an actionable pt-BR warning (D-15) without overriding cap warnings and without inventing rows."
patterns-established:
  - "Extractor consumes semantic helpers (normalize_salary_text/validate_contact_email) as the single semantic gate."
  - "salary_original provenance is carried only in extraction candidate/context metadata, not public job fields."
requirements-completed: [ADM-AI-05, ADM-AI-07]
duration: 18min
completed: 2026-12-05
---

# Phase 40 Plan 02: Structured Outputs and No-Hallucination Policy Summary

**Grounding-first extractor validation that canonicalizes evidenced salaries, cleans invalid contacts, preserves salary provenance, and flags zero-valid batches in pt-BR.**

## Performance

- **Duration:** 18 min
- **Started:** 2026-12-05T15:40:00Z
- **Completed:** 2026-12-05T15:58:30Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Integrated `normalize_salary_text`/`validate_contact_email` into `extractor._process_row` with grounding-first ordering (D-07): grounded salaries are clipped then normalized canonically, ungrounded salaries become `A combinar` with needs_review reason, and ambiguous salary assessments add explicit pt-BR reasons.
- Enforced D-09 contact cleanup: malformed grounded email is cleared (`contato de e-mail inválido; valor ignorado`) while a valid grounded phone keeps the row; rows are discarded only when no valid contact remains.
- Added D-15 batch alert (`Nenhuma vaga válida identificada neste lote...`) when a batch yields zero kept rows, without overriding cap warnings and without inventing rows.
- Preserved `salary_original` in runner extraction context (`_candidate_to_context` / `_context_to_candidate`) so merge/retry boundaries keep internal provenance without DB/public contract changes.

## Task Commits

Each task was committed atomically:

1. **Task 1: Enforce grounding-first semantic validation in extractor (salary/contact/D-15) (RED)** - `7e72b5b` (test)
2. **Task 1: Enforce grounding-first semantic validation in extractor (salary/contact/D-15) (GREEN)** - `3d4e5da` (feat)
3. **Task 2: Preserve salary provenance in runner merge/context paths** - `8270f2a` (feat)

## Files Created/Modified
- `backend/app/services/extraction/extractor.py` - Uses semantic helpers, grounds-then-normalizes salary, cleans invalid email, sets `salary_original`, and emits D-15 zero-valid warning.
- `backend/app/services/extraction/job_runner.py` - Carries `salary_original` in extraction merge/context metadata only.
- `backend/tests/test_extractor.py` - Adds regression coverage for D-09 contact cleanup, grounded/ambiguous/ungrounded salary handling, provenance preservation, and D-15 alert.

## Decisions Made
- Kept grounding as the evidence gate before salary normalization (D-07); normalization never creates evidence for ungrounded values.
- Treated invalid grounded email as cleanable contact data (needs_review reason) rather than immediate discard when another valid contact exists (D-09).
- Preserved salary provenance only in internal extraction context (`salary_original`), not in Job schema/public API.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Updated existing salary-format expectation to canonical BRL output**
- **Found during:** Task 1 (GREEN verification)
- **Issue:** Existing extractor test expected `R$ 3.500` while Phase 40 D-01/D-07 requires canonical text normalization (`R$ 3.500,00`) for grounded salary evidence.
- **Fix:** Updated the existing test expectation to canonical format and kept grounding evidence in the source text.
- **Files modified:** backend/tests/test_extractor.py
- **Verification:** `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py -q`
- **Committed in:** 7e72b5b (part of task test commit)

**2. [Rule 1 - Bug] Aligned complement-merge salary assertion with canonical normalization**
- **Found during:** Task 1 (GREEN verification)
- **Issue:** Existing complement-merge test expected pre-canonical `R$ 2.500`; extractor now normalizes grounded salary to `R$ 2.500,00`.
- **Fix:** Adjusted the assertion to the canonical normalized value.
- **Files modified:** backend/tests/test_extractor.py
- **Verification:** `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py -q`
- **Committed in:** 7e72b5b (part of task test commit)

---

**Total deviations:** 2 auto-fixed (2 Rule 1 test-alignment fixes caused by Phase 40 canonicalization behavior)
**Impact on plan:** No scope creep; fixes kept tests consistent with mandated D-01/D-07 salary normalization.

## Issues Encountered
- `tests/test_extraction_job_runner.py` passed (15 passed) but emitted known environment/runtime warnings about unawaited `Connection._cancel` coroutines during teardown; not caused by this plan's changes.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Extractor now enforces the Phase 40 grounding/semantic gate and exposes provenance needed by runner context.
- Ready for `40-03-PLAN.md`.

## Self-Check: PASSED

- FOUND: .planning/phases/40-structured-outputs-and-no-hallucination-policy/40-02-SUMMARY.md
- FOUND: backend/app/services/extraction/extractor.py
- FOUND: backend/app/services/extraction/job_runner.py
- FOUND commit: 7e72b5b
- FOUND commit: 3d4e5da
- FOUND commit: 8270f2a

---
*Phase: 40-structured-outputs-and-no-hallucination-policy*
*Completed: 2026-12-05*
