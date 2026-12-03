---
phase: 34-city-contract-cleanup-and-compatibility
plan: 02
subsystem: api
tags: [fastapi, pytest, public-api, admin-api, cities, contract]
requires:
  - phase: 34-01
    provides: Canonical 4-city backend contract in cities/extraction/intent/schema core
provides:
  - "Public and admin API copy/validation aligned to 4-city contract (Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré)"
  - "Backend test/fixture/seed sweep removes legacy capital/Remoto assumptions and covers D-05/D-06/D-07/D-11/D-14 behavior"
  - "Phase 34 parity guard test locks resolver/extractor/intent alignment and no-coercion invariants"
affects: [34-04, 35, public-search, admin-review, chat, extraction]
tech-stack:
  added: []
  patterns:
    - "Fixed 4-city active city list returned by API (no active-only DB subset)"
    - "Legacy public city URLs ignored leniently (200, no filter) while admin invalid city fails closed with explicit 4-city pt-BR message"
key-files:
  created:
    - backend/tests/test_city_contract_phase34.py
    - backend/scripts/seed_dev.py
  modified:
    - backend/app/api/v1/public.py
    - backend/app/api/v1/admin.py
    - backend/app/crud/jobs.py
    - backend/tests/conftest.py
    - backend/tests/test_extractor.py
    - backend/tests/test_extraction_core.py
    - backend/tests/test_intent_mapper.py
    - backend/tests/test_public_api.py
    - backend/tests/test_public_search.py
    - backend/tests/test_admin_jobs.py
    - backend/tests/test_admin_expire.py
    - backend/scripts/seed.py
key-decisions:
  - "Aligned crud.list_active_cities to return ACTIVE_CITY_SLUG_ORDER so public available_cities is the fixed 4-city set (D-13/B1-a)"
  - "Rewrote intent mapper tests around the 4-city/D-06 contract instead of preserving legacy MVP capital mappings"
patterns-established:
  - "Parity guard: test_city_contract_phase34.py asserts resolver, extractor, and intent agree on 4-city contract and no silent Remoto/SBO/capital coercion"
requirements-completed: [CITY-01, CITY-03]
duration: 35min
completed: 2026-11-29
---

# Phase 34 Plan 02: City Contract Cleanup and Compatibility (API/Tests) Summary

**Public/admin API, fixtures, seeds, and backend tests now enforce the 4-city regional contract with lenient public legacy-city handling and explicit pt-BR admin validation.**

## Performance

- **Duration:** 35 min
- **Started:** 2026-11-29T15:00:00Z
- **Completed:** 2026-11-29T15:35:00Z
- **Tasks:** 2
- **Files modified:** 14

## Accomplishments
- Updated public chat guidance to list only Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré and state Remoto is outside regional coverage (D-07), keeping D-14 lenient ignore behavior.
- Updated admin invalid-city 422 detail to the exact 4-city pt-BR message (D-11) and aligned `list_active_cities` to fixed 4-city order (D-13).
- Swept backend fixtures/tests/seed data to 4-city contract; rewrote intent mapper expectations for D-06/remote-outside-coverage and removed legacy capital/Remoto assumptions.
- Added `test_city_contract_phase34.py` parity guard covering resolver aliases/order, extractor alignment/reasons, and intent remote-not-applied/no-coercion invariants.

## Task Commits

Each task was committed atomically:

1. **Task 1: Align backend API copy/tests/fixtures/seed to 4-city contract** - `6cbb96d` (feat)
2. **Task 2: Add Phase 34 parity/contract guard test** - `8a33a1e` (test)

## Files Created/Modified
- `backend/app/api/v1/public.py` - Chat city guidance updated to 4-city regional coverage; Remoto explicitly outside coverage.
- `backend/app/api/v1/admin.py` - Invalid admin city filter returns explicit 4-city pt-BR 422.
- `backend/app/crud/jobs.py` - `list_active_cities` returns fixed `ACTIVE_CITY_SLUG_ORDER`.
- `backend/tests/conftest.py` - Seed fixtures use supported 4-city values.
- `backend/tests/test_extractor.py` - Extraction normalize/remote/out-of-whitelist expectations aligned to 4-city/D-05 contract.
- `backend/tests/test_extraction_core.py` - Grounding/normalization expectations aligned to supported city forms.
- `backend/tests/test_intent_mapper.py` - Intent contract rewritten for 4-city mappings and remote-outside-coverage behavior.
- `backend/tests/test_public_api.py` - Public API fixtures/assertions aligned to 4-city contract.
- `backend/tests/test_public_search.py` - Search/filter/available-cities tests aligned to 4-city fixed set and legacy ignore behavior.
- `backend/tests/test_admin_jobs.py` - Admin list/update city validation aligned to explicit 4-city 422.
- `backend/tests/test_admin_expire.py` - Fixture city aligned to supported contract.
- `backend/scripts/seed.py` - Dev seed data uses supported 4-city set.
- `backend/scripts/seed_dev.py` - Dev seed script copy aligned to 4-city set.
- `backend/tests/test_city_contract_phase34.py` - Parity/contract guard for resolver/extractor/intent no-coercion invariants.

## Decisions Made
- Included `backend/app/crud/jobs.py` and `backend/scripts/seed.py` in Task 1 because they contained contract-facing legacy behavior/data needed for 34-02 acceptance.
- Kept public legacy-city handling lenient (ignored, 200) per D-14; only admin invalid city path fails closed with explicit 4-city message.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed encoding corruption introduced during bulk test patching**
- **Found during:** Task 1/2 verification
- **Issue:** PowerShell/scripted replacements introduced mojibake/replacement chars in Python test strings, causing assertion/syntax failures.
- **Fix:** Rewrote affected strings/files with explicit UTF-8 content and cleared stale `__pycache__`.
- **Files modified:** `backend/tests/test_public_search.py`, `backend/tests/test_city_contract_phase34.py`, `backend/tests/test_extraction_core.py`, `backend/tests/test_admin_jobs.py`
- **Verification:** `python -m pytest tests/test_city_contract_phase34.py -q`; plan verify suites green
- **Committed in:** `6cbb96d`, `8a33a1e`

**2. [Rule 1 - Bug] Preserved accent-insensitive search test intent under 4-city data**
- **Found during:** Task 1 full verification
- **Issue:** `test_search_matches_company_ignoring_accents` still searched for old "sao paulo" company terms after fixture migration.
- **Fix:** Updated fixture/company/search terms to accented 4-city-compatible data (`Sumaré Soluções` / `sumare`).
- **Files modified:** `backend/tests/test_public_search.py`
- **Verification:** `python -m pytest tests/test_public_search.py::test_search_matches_company_ignoring_accents -q`
- **Committed in:** `6cbb96d`

---

**Total deviations:** 2 auto-fixed (2 Rule 1 bugs)
**Impact on plan:** Both fixes required for correctness/verification; no scope creep.

## Issues Encountered
- Console encoding on Windows displayed accented strings as mojibake in some command output; file contents were verified by UTF-8 reads and passing pytest.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Backend API/copy/tests/seed are aligned to the 4-city contract; ready for Phase 34 Plan 04 cleanup/migration work (no Alembic cleanup migration performed here, per D-12).
- Plan verify commands pass: 149 passed in targeted 34-02 backend suite, 4 passed in parity guard.

---
*Phase: 34-city-contract-cleanup-and-compatibility*
*Completed: 2026-11-29*

## Self-Check: PASSED

- FOUND: .planning/phases/34-city-contract-cleanup-and-compatibility/34-02-SUMMARY.md
- FOUND: backend/tests/test_city_contract_phase34.py
- FOUND: backend/scripts/seed_dev.py
- FOUND commit: 6cbb96d
- FOUND commit: 8a33a1e
