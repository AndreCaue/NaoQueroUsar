---
phase: 40-structured-outputs-and-no-hallucination-policy
plan: 01
subsystem: api
tags: [python, pydantic, extraction, groq, validation, tdd]
requires:
  - phase: 39-administrative-extraction-engine
    provides: extraction schema/extractor/grounding pipeline and test patterns
provides:
  - Centralized pure salary normalization/assessment with pt-BR canonical text and ambiguity reasons
  - Conservative contact email format validation helper for extraction pipeline
  - JobCandidate.salary_original internal provenance field (no public/schema contract change)
affects: [40-02-extractor-integration, extraction, admin-review]
tech-stack:
  added: []
  patterns: [pure semantic validation module, grounding-then-normalize salary assessment, internal provenance field on extraction candidate]
key-files:
  created:
    - backend/app/services/extraction/semantic.py
  modified:
    - backend/app/services/extraction/schema.py
    - backend/tests/test_extraction_core.py
key-decisions:
  - "Salary normalization is text-only canonical (D-01) with best-effort ambiguous cases marked needs_review (D-02/D-08/D-10)."
  - "Ambiguity/implausibility reasons are explicit pt-BR strings; absent salary remains A combinar without invented amount."
  - "salary_original provenance stays internal to JobCandidate/context (D-04); EXTRACTION_JSON_SCHEMA remains strict shape-only (D-14)."
patterns-established:
  - "Semantic normalization/validation lives in backend/app/services/extraction/semantic.py as pure functions (D-12)."
  - "SalaryAssessment carries canonical/original/needs_review/reason/ambiguous/changed for deterministic extractor decisions."
requirements-completed: [ADM-AI-06, ADM-AI-07]
duration: 8min
completed: 2026-12-05
---

# Phase 40 Plan 01: Structured Outputs and No-Hallucination Policy Summary

**Deterministic pt-BR salary canonicalization/ambiguity assessment plus conservative email validation in a pure extraction semantic module, with internal salary provenance on JobCandidate.**

## Performance

- **Duration:** 8 min
- **Started:** 2026-12-05T18:29:00Z
- **Completed:** 2026-12-05T18:37:17Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Added `backend/app/services/extraction/semantic.py` with `SalaryAssessment`, `normalize_salary_text`, and `validate_contact_email` (pure stdlib-only helpers, no DB/FastAPI/Groq).
- Implemented conservative salary handling: canonical BRL text for explicit amounts/ranges, `A combinar` for absent input, best-effort + `needs_review` for ambiguous evidence, and safe invalid handling for zero/negative/inverted/garbage values.
- Extended `JobCandidate` with internal `salary_original` provenance (D-04) while keeping `EXTRACTION_JSON_SCHEMA` strict/simple and unchanged (D-14).
- Added deterministic TDD coverage in `backend/tests/test_extraction_core.py` for canonical, ambiguous, absent, implausible, and invalid-email cases.

## Task Commits

Each task was committed atomically:

1. **Task 1: Create centralized salary/contact semantic module with TDD matrix (RED)** - `fc16bed` (test)
2. **Task 1: Create centralized salary/contact semantic module with TDD matrix (GREEN)** - `231e8d3` (feat)
3. **Task 2: Add salary provenance field to JobCandidate (internal contract only)** - `a7706af` (feat)

## Files Created/Modified
- `backend/app/services/extraction/semantic.py` - Pure salary/contact semantic assessment helpers and exported API.
- `backend/app/services/extraction/schema.py` - Adds internal `JobCandidate.salary_original` provenance field; JSON schema unchanged.
- `backend/tests/test_extraction_core.py` - Salary/email semantic matrix tests (canonical/ambiguous/absent/implausible/invalid).

## Decisions Made
- Kept salary as canonical text only (`R$ 2.500,00`, range, `A combinar`) and never introduced numeric/structured salary fields (D-01).
- Treated ambiguous-but-evidenced salary strings as best-effort normalization plus explicit `needs_review` reason containing "salário ambíguo..." (D-02/D-10).
- Preserved original salary only as internal extraction provenance (`JobCandidate.salary_original`) without public contract changes (D-04).
- Kept semantic business rules in post-parse code, not in strict JSON schema (D-12/D-14).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required

None - no external service configuration required.

## Known Stubs
None.

## Threat Flags
None - no new network endpoints, auth paths, file access patterns, or trust-boundary schema changes introduced. New semantic module is pure in-process validation/normalization used by existing pipeline.

## Next Phase Readiness
- Semantic salary/email helpers and `salary_original` provenance are ready for Plan 40-02 extractor/runner integration.
- No blockers.

## Self-Check: PASSED

- FOUND: backend/app/services/extraction/semantic.py
- FOUND: backend/app/services/extraction/schema.py (salary_original present)
- FOUND: .planning/phases/40-structured-outputs-and-no-hallucination-policy/40-01-SUMMARY.md
- FOUND commit: fc16bed
- FOUND commit: 231e8d3
- FOUND commit: a7706af

---
*Phase: 40-structured-outputs-and-no-hallucination-policy*
*Completed: 2026-12-05*
