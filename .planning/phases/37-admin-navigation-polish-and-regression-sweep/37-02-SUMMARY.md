---
phase: 37-admin-navigation-polish-and-regression-sweep
plan: 02
subsystem: testing/admin
tags: [vitest, pytest, regression, smoke-checklist, nav-01, v1.6]

# Dependency graph
requires:
  - phase: 37-admin-navigation-polish-and-regression-sweep
    provides: NAV-01 AdminBackToPanelLink implementation and static contract guard (37-01)
provides:
  - Manual desktop/mobile NAV-01 smoke checklist artifact for four admin routes
  - Targeted v1.6 regression sweep evidence with D-07 active-path old-city drift scan notes
affects: [phase-37-verification, admin-navigation, v1.6-regression]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Phase manual smoke artifact: auditable desktop/mobile checklist with explicit automated command list and honest result status"

key-files:
  created:
    - .planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md
  modified: []

key-decisions:
  - "Recorded automated regression sweep as blocked by local test DB schema drift (missing jobs.social_prefill_failures) rather than marking pass; frontend/NAV-01/city-contract commands passed."
  - "D-07 old-city scan limited to active frontend/app, frontend/components, frontend/lib, backend/app, backend/tests; historical .planning/milestones excluded."

patterns-established:
  - "Regression sweep reporting: record exact command outcomes and env blockers in 37-MANUAL-SMOKE.md Notes; never mark Desktop/Mobile pass without browser execution."

requirements-completed: [NAV-01]

# Metrics
duration: 10min
completed: 2026-12-02
---

# Phase 37 Plan 02: Manual Smoke and Regression Sweep Summary

**Auditable NAV-01 desktop/mobile smoke checklist created with targeted v1.6 regression sweep results, D-07 active-path drift scan, and explicit env-blocked backend schema findings**

## Performance

- **Duration:** 10 min
- **Started:** 2026-12-02T22:26:00Z
- **Completed:** 2026-12-02T22:36:00Z
- **Tasks:** 2
- **Files modified:** 1

## Accomplishments
- Created `37-MANUAL-SMOKE.md` with desktop (~1280px) and mobile (~390px) NAV-01 checklists for `/admin/paste`, `/admin/review`, `/admin/social-posts`, and `/admin/integracoes`, plus v1.6 regression spot checks and targeted command list.
- Ran targeted regression commands: NAV-01 contract (10/10 pass), city contract (4/4 pass), frontend cities/chatComposer contracts (9/9 pass).
- Performed D-07 scoped old-city drift inspection in active code/runtime/test paths only (excluding `.planning/milestones`) and recorded findings without applying out-of-scope fixes.

## Task Commits

Each task was committed atomically:

1. **Task 1: Create Phase 37 manual smoke checklist artifact** - `26eb776` (docs)
2. **Task 2: Run targeted v1.6 regression sweep commands** - `b66bdd3` (docs)

**Plan metadata:** recorded in final docs commit for this plan.

## Files Created/Modified
- `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md` - Manual NAV-01 desktop/mobile checklist, v1.6 spot checks, automated command list, and honest sweep/D-07 notes.

## Decisions Made
- Kept Desktop and Mobile smoke status as `pending` because no browser smoke was executed in this run (D-05/D-06).
- Recorded automated regression sweep as `blocked (environment schema drift)` instead of `pass`: two backend DB-dependent command sets failed with `UndefinedColumnError: column jobs.social_prefill_failures does not exist`, indicating local test DB schema is behind the current model. This is documented as an environment blocker, not attributed to Phase 37 changes.

## Deviations from Plan

### Environment Blockers

**1. [Rule 3 - Blocking] Local test DB schema drift blocked full backend regression command exits**
- **Found during:** Task 2
- **Issue:** `pytest tests/test_admin_jobs.py tests/test_extractor.py tests/test_extract_api.py -q` returned 77 passed, 34 failed; `pytest tests/test_social_draft_prefill.py tests/test_social_publish_pipeline.py -q` returned 11 passed, 6 errors. Failures/errors shared root cause: `asyncpg.exceptions.UndefinedColumnError: column jobs.social_prefill_failures does not exist`.
- **Impact:** Could not confirm exit-0 for those two backend command sets in this environment. Frontend NAV-01/city/chatComposer and backend city-contract suites passed.
- **Fix applied:** None to product code (out of scope / environment issue). Recorded honest status and evidence in `37-MANUAL-SMOKE.md`.
- **Files modified:** `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md`
- **Commit:** `b66bdd3`

---

**Total deviations:** 1 environment blocker documented
**Impact on plan:** NAV-01 checklist artifact and D-07 scan completed. Automated sweep evidence is partial due local DB schema drift; no Phase 37 code regressions identified by passing suites.

## Issues Encountered
- `rg` was unavailable in PowerShell; verification used PowerShell `Select-String`/`.Contains()` checks.
- D-07 scan found old-city tokens in active paths: legal jurisdiction text (`frontend/app/(public)/termos-de-uso/page.tsx`), stale API doc example (`frontend/lib/api.ts`), extractor comment (`backend/app/services/extraction/extractor.py`), and guard/legacy test fixtures. No confirmed runtime contract leak; no out-of-scope edits made.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Phase 37 plan artifacts are complete: NAV-01 implementation (37-01) and manual smoke/regression sweep artifact (37-02).
- Desktop/mobile browser smoke remains pending human execution in `37-MANUAL-SMOKE.md`.
- Local test DB should be migrated to include `jobs.social_prefill_failures` before treating the two env-blocked backend command sets as green.

## Self-Check: PASSED

- FOUND: .planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md
- FOUND: .planning/phases/37-admin-navigation-polish-and-regression-sweep/37-02-SUMMARY.md
- FOUND: 26eb776
- FOUND: b66bdd3

---
*Phase: 37-admin-navigation-polish-and-regression-sweep*
*Completed: 2026-12-02*
