---
phase: 34-city-contract-cleanup-and-compatibility
plan: 01
subsystem: api
tags: [fastapi, pydantic, extraction, intent, cities, groq]
requires: []
provides:
  - "Backend canonical 4-city whitelist (Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré) with fixed pt-BR alphabetical slug/order and safe aliases"
  - "Extraction normalization/needs_review reasons for Remoto and out-of-whitelist cities with no silent coercion"
  - "Intent chat city mapping that never applies Remoto as a city filter and uses only the 4-city contract"
affects: ["34-02 (API/tests/fixtures sweep)", "35+", "public/admin city filters", "chat intent", "extraction pipeline"]
tech-stack:
  added: []
  patterns:
    - "Canonical city contract centralized in backend/app/services/cities.py with tested adapters"
    - "No silent coercion: out-of-whitelist/remote inputs become needs_review/ignored with explicit pt-BR reasons"
key-files:
  created: []
  modified:
    - "backend/app/services/cities.py"
    - "backend/app/services/extraction/extractor.py"
    - "backend/app/schemas/job.py"
    - "backend/app/services/intent/mapper.py"
key-decisions:
  - "Kept intent/schema and crud logic unchanged where no old-city assumptions remained; only core mapping/validation files updated in this plan"
  - "Explicit remote-like detection in extraction and intent returns clear pt-BR messages and never coerces to a supported city"
patterns-established:
  - "4-city only: resolve_city/intent/extraction reject legacy capitals and Remoto/SBO with explicit messaging"
requirements-completed: [CITY-01, CITY-03]
duration: 6min
completed: 2026-11-29
---

# Phase 34 Plan 01: City Contract Cleanup and Compatibility (Core) Summary

**Backend canonical contract switched to 4 regional cities with no silent coercion in extraction/intent/admin validation.**

## Performance

- **Duration:** 6 min
- **Started:** 2026-11-29T14:36:04Z
- **Completed:** 2026-11-29T14:41:52Z
- **Tasks:** 1
- **Files modified:** 4

## Accomplishments
- Replaced canonical city whitelist, slugs, aliases, and fixed order in `backend/app/services/cities.py` with the 4-city regional set and explicit safe variants.
- Updated extraction city normalization and needs_review reasons to flag Remoto and non-whitelisted cities in pt-BR without coercion.
- Updated intent mapping to remove legacy cities/Remoto-as-city behavior, align conflict detection to 4 cities, and clarify remote outside coverage.
- Updated admin `JobUpdate` city validation message to the exact 4-city supported list.

## Task Commits

Each task was committed atomically:

1. **Task 1: Replace backend canonical city contract and core adapters** - `b058707` (feat)

**Plan metadata:** (pending docs commit after SUMMARY)

_Note: TDD was not required for this task._

## Files Created/Modified
- `backend/app/services/cities.py` - Canonical aliases, slugs, fixed order (Americana/Nova Odessa/Santa Bárbara d'Oeste/Sumaré).
- `backend/app/services/extraction/extractor.py` - 4-city allowed set, safe variants, Remoto/out-of-whitelist needs_review reasons.
- `backend/app/schemas/job.py` - `JobUpdate.city` validation message lists only supported 4 cities.
- `backend/app/services/intent/mapper.py` - 4-city raw patterns, remote outside coverage handling, no Remoto/capital city application.

## Decisions Made
- Did not modify `backend/app/services/intent/schema.py` or `backend/app/crud/jobs.py` because they contained no hardcoded legacy city assumptions requiring changes.
- Added explicit remote-like handling in intent (`remote_outside_coverage`) with clear pt-BR messaging for work_mode/city text.

## Deviations from Plan

None - plan executed as written.

## Issues Encountered
- Console encoding garbled accented output during local shell checks; validation was performed via Python assertions/reads confirming the intended values/strings.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Core backend contract is aligned to the 4 cities; ready for 34-02 to sweep API routes, tests, and fixtures for legacy city/Remoto assumptions.

---
*Phase: 34-city-contract-cleanup-and-compatibility*
*Completed: 2026-11-29*

## Self-Check: PASSED

- FOUND: .planning/phases/34-city-contract-cleanup-and-compatibility/34-01-SUMMARY.md
- FOUND commit: b058707