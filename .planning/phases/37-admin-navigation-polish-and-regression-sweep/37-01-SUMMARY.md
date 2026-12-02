---
phase: 37-admin-navigation-polish-and-regression-sweep
plan: 01
subsystem: ui/admin
tags: [nextjs, tailwind, admin, navigation, accessibility, vitest]

# Dependency graph
requires:
  - phase: 36-social-draft-auto-prefill-and-readiness-ux
    provides: Stable admin social/review surfaces used by v1.6 regression scope
provides:
  - Shared AdminBackToPanelLink component with explicit /admin navigation
  - NAV-01 back-to-panel control on paste, review, social-posts, and integracoes admin pages
  - Static NAV-01 contract test guarding label, href, focus styling, and no history-dependent navigation
affects: [37-02-regression-sweep, admin-navigation, admin-ui]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Admin content back-link pattern: shared AdminBackToPanelLink above page h1 with explicit href=/admin"
    - "Static source-contract Vitest guard for admin navigation invariants"

key-files:
  created:
    - frontend/components/admin/AdminBackToPanelLink.tsx
    - frontend/lib/adminNavigation.contract.test.ts
  modified:
    - frontend/app/admin/paste/page.tsx
    - frontend/app/admin/review/page.tsx
    - frontend/app/admin/social-posts/page.tsx
    - frontend/app/admin/integracoes/page.tsx

key-decisions:
  - "Used a shared AdminBackToPanelLink component to keep NAV-01 label, href, and focus styling consistent across the four admin pages (D-01, D-02, D-03)."
  - "Replaced the nested <main> in /admin/paste with a content div because AdminChrome already renders the page main landmark."

patterns-established:
  - "Admin back navigation: render AdminBackToPanelLink as first content child above h1; never use router.back()/history.back()."

requirements-completed: [NAV-01]

# Metrics
duration: 5min
completed: 2026-12-02
---

# Phase 37 Plan 01: Admin Navigation Polish Summary

**Shared explicit “Voltar para Painel admin” link added above h1 on four admin screens with NAV-01 static contract coverage**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-02T22:17:21Z
- **Completed:** 2026-12-02T22:22:20Z
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments
- Added a Vitest static contract guard for NAV-01 covering exact label, `href="/admin"`, focus-visible styling, and absence of history-dependent navigation.
- Created `AdminBackToPanelLink` as a server-compatible shared component with muted, keyboard-visible styling and explicit `/admin` destination.
- Wired the back link above the `h1` on `/admin/paste`, `/admin/review`, `/admin/social-posts`, and `/admin/integracoes`, while keeping AdminChrome unchanged.

## Task Commits

Each task was committed atomically:

1. **Task 1: Add NAV-01 static contract test guard** - `6db2496` (test)
2. **Task 2: Create AdminBackToPanelLink and wire NAV-01 into 4 admin pages** - `1e7b001` (feat)

**Plan metadata:** recorded in final docs commit for this plan.

## Files Created/Modified
- `frontend/components/admin/AdminBackToPanelLink.tsx` - Shared explicit back-to-admin link with NAV-01 label, href, and accessible focus styling.
- `frontend/lib/adminNavigation.contract.test.ts` - Static contract test guarding NAV-01 invariants across target admin pages.
- `frontend/app/admin/paste/page.tsx` - Renders back link above h1 and replaces nested main with content div.
- `frontend/app/admin/review/page.tsx` - Renders back link above h1.
- `frontend/app/admin/social-posts/page.tsx` - Renders back link above h1.
- `frontend/app/admin/integracoes/page.tsx` - Renders back link above h1.

## Decisions Made
- Used a shared `AdminBackToPanelLink` component to prevent label/style drift across the four NAV-01 target pages.
- Kept `AdminChrome` unchanged (D-04); the back link lives in page content above the `h1` (D-01).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- The plan's Task 1 Node one-liner verification command was mangled by PowerShell quoting around the arrow character; file content was verified with `Select-String` and the Task 2 Vitest contract run confirmed the guard passes.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- NAV-01 implementation and static guard are in place for the four target admin screens.
- Ready for `37-02-PLAN.md` manual smoke checklist and targeted v1.6 regression sweep.

## Self-Check: PASSED

- FOUND: frontend/components/admin/AdminBackToPanelLink.tsx
- FOUND: frontend/lib/adminNavigation.contract.test.ts
- FOUND: frontend/app/admin/paste/page.tsx
- FOUND: frontend/app/admin/review/page.tsx
- FOUND: frontend/app/admin/social-posts/page.tsx
- FOUND: frontend/app/admin/integracoes/page.tsx
- FOUND: 6db2496
- FOUND: 1e7b001

---
*Phase: 37-admin-navigation-polish-and-regression-sweep*
*Completed: 2026-12-02*
