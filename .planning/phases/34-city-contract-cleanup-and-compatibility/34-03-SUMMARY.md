---
phase: 34-city-contract-cleanup-and-compatibility
plan: 03
subsystem: frontend-board-admin
tags: [cities, filters, nextjs, vitest, url-contract]

# Dependency graph
requires:
  - phase: 34-02
    provides: Backend 4-city contract, API/filter parity, and city contract tests
provides:
  - Frontend 4-city contract in lib/cities with safe explicit alias resolution
  - Public/admin city chip UIs fixed to 4 supported cities in pt-BR alphabetical order
  - URL filter parsing that ignores unknown/old city slugs (D-14)
affects: [35-salary-normalization, 36-social-draft-auto-fill, 37-admin-nav-polish]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Frontend city contract mirrors backend canonical 4-city whitelist with explicit safe aliases only"
    - "Unknown public city URL params parse to null (no redirect/400) so board renders with no city filter"

key-files:
  created:
    - frontend/lib/filters.test.ts
  modified:
    - frontend/lib/cities.ts
    - frontend/lib/filters.ts
    - frontend/app/(public)/page.tsx
    - frontend/components/board/BoardToolbar.tsx
    - frontend/components/admin/CityChips.tsx
    - frontend/lib/cities.test.ts
    - frontend/lib/chatApply.test.ts

key-decisions:
  - "Kept BoardToolbar availableCities prop for compatibility but rendered fixed CITY_OPTIONS for visibility (D-13)."
  - "Added parseCitySlug/parseFiltersFromSearchParams exports to make D-14 URL parsing explicit and testable."

patterns-established:
  - "City UI visibility is contract-driven (CITY_OPTIONS), not data-availability-driven."
  - "City filter parsing accepts only supported slugs; old/unknown slugs are ignored."

requirements-completed: [CITY-01, CITY-03]

# Metrics
duration: 8min
completed: 2026-11-29
---

# Phase 34 Plan 03: Frontend City Contract Cleanup Summary

**4-city frontend whitelist with fixed pt-BR city chips and URL parsing that ignores legacy/unknown city slugs without breaking the public board**

## Performance

- **Duration:** 8 min
- **Started:** 2026-11-29T15:43:00Z
- **Completed:** 2026-11-29T15:51:26Z
- **Tasks:** 1
- **Files modified:** 7

## Accomplishments
- Replaced frontend city contract with the v1.6 4-city whitelist (`americana`, `nova-odessa`, `santa-barbara-doeste`, `sumare`) in fixed pt-BR alphabetical order.
- Enforced D-13/D-14 behavior: public/admin city chips always render the 4 supported cities, and unknown/old `?city=` URL slugs parse to `null` instead of filtering or redirecting.
- Added/updated frontend unit tests for city contract and filter parsing; targeted verification passed.

## Task Commits

Each task was committed atomically:

1. **Task 1: Replace frontend city contract, fixed 4-city UI behavior, and update frontend tests** - `4c1291b` (feat)

**Plan metadata:** `pending` (docs: complete plan)

## Files Created/Modified
- `frontend/lib/cities.ts` - New 4-city CitySlug/CITY_OPTIONS/CITY_ALIASES and safe-only city resolution helpers.
- `frontend/lib/filters.ts` - Added parseCitySlug/parseFiltersFromSearchParams; unknown/old city slugs ignored as null.
- `frontend/app/(public)/page.tsx` - Removed availableCities-based redirect; board keeps 4-city UI contract and tolerates unknown URL city params.
- `frontend/components/board/BoardToolbar.tsx` - Renders fixed CITY_OPTIONS chips; no visibility filtering by availableCities.
- `frontend/components/admin/CityChips.tsx` - Continues using shared CITY_OPTIONS (now 4-city contract).
- `frontend/lib/cities.test.ts` - Updated contract tests for 4 cities, safe aliases, and rejected old/ambiguous/remoto/SBO inputs.
- `frontend/lib/filters.test.ts` - Added D-14 parsing tests for old/unknown slugs and supported city/sort/page/q behavior.
- `frontend/lib/chatApply.test.ts` - Updated stale city fixture to supported v1.6 city after contract change.

## Decisions Made
- Kept `availableCities` plumbing in BoardToolbar props to avoid unnecessary interface churn while making CITY_OPTIONS the visibility source of truth (D-13).
- Exposed `parseCitySlug` and `parseFiltersFromSearchParams` from `frontend/lib/filters.ts` to align code with plan contract and D-14 tests.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Updated stale chatApply tests broken by new city whitelist**
- **Found during:** Task 1 (verification after contract replacement)
- **Issue:** `frontend/lib/chatApply.test.ts` still expected legacy `sao-paulo`, which now correctly normalizes to `null` under the v1.6 4-city contract.
- **Fix:** Replaced legacy `sao-paulo` fixtures with supported `americana` while preserving test intent.
- **Files modified:** frontend/lib/chatApply.test.ts
- **Verification:** `npm test -- lib/chatApply.test.ts` and `npm test -- lib` passed.
- **Committed in:** `4c1291b` (part of task commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 1 bug)
**Impact on plan:** Fix was directly caused by the contract change and necessary for correctness. No scope creep.

## Issues Encountered
None - plan executed as written, with one directly-caused test fixture update documented above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Frontend city contract is aligned to the 4-city whitelist and D-14 URL compatibility behavior.
- Ready for remaining Phase 34 plan reconciliation/orchestration; no blockers from this plan.

## Self-Check: PASSED

- FOUND: .planning/phases/34-city-contract-cleanup-and-compatibility/34-03-SUMMARY.md
- FOUND: frontend/lib/cities.ts
- FOUND: frontend/lib/filters.ts
- FOUND: frontend/lib/filters.test.ts
- FOUND commit: 4c1291b

---
*Phase: 34-city-contract-cleanup-and-compatibility*
*Completed: 2026-11-29*
