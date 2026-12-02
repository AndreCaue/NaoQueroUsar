---
phase: 37-admin-navigation-polish-and-regression-sweep
verified: 2026-12-02T19:47:37-03:00
status: human_needed
score: 2/4 must-haves verified
overrides_applied: 0
human_verification:
  - test: "Desktop NAV-01 smoke on 4 admin routes (~1280px)"
    expected: "On /admin/paste, /admin/review, /admin/social-posts, /admin/integracoes, '← Voltar para Painel admin' is visible above the h1, does not obscure primary actions, shows a visible focus ring on Tab, and activates to /admin."
    why_human: "Visual placement, overlap, and browser focus behavior cannot be fully confirmed by static code inspection."
  - test: "Mobile NAV-01 smoke on 4 admin routes (~390px)"
    expected: "On the same 4 routes at mobile viewport, the back link is visible above h1, has comfortable tap target, no overlap with primary actions, visible keyboard focus, and navigates to /admin."
    why_human: "Responsive layout/overlap and touch target ergonomics require browser/device verification."
  - test: "Re-run env-blocked backend regression suites against a migrated test DB"
    expected: "`cd backend && pytest tests/test_admin_jobs.py tests/test_extractor.py tests/test_extract_api.py -q` and `cd backend && pytest tests/test_social_draft_prefill.py tests/test_social_publish_pipeline.py -q` exit 0 on a DB with `jobs.social_prefill_failures` applied."
    why_human: "Local test DB schema drift (`jobs.social_prefill_failures` missing) blocked full automated confirmation in this environment; phase 37 did not touch those areas, but SC4 requires regression confirmation."
---

# Phase 37: Admin Navigation Polish and Regression Sweep Verification Report

**Phase Goal:** Admins can return to the admin panel predictably from key admin screens, and v1.6 behaviors are regression-checked
**Verified:** 2026-12-02T19:47:37-03:00
**Status:** human_needed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `/admin/paste`, `/admin/review`, `/admin/social-posts`, and `/admin/integracoes` each show a clearly labeled "Voltar para Painel admin" control that navigates to `/admin`. | ✓ VERIFIED | `frontend/components/admin/AdminBackToPanelLink.tsx` renders `<Link href="/admin">← Voltar para Painel admin</Link>`. All four pages import and render `<AdminBackToPanelLink />` above `<h1>`: `paste/page.tsx:3,9-10`, `review/page.tsx:6,11-12`, `social-posts/page.tsx:6,11-12`, `integracoes/page.tsx:3,8-9`. `AdminChrome.tsx` contains no "Voltar para Painel admin"/"Painel" nav item. `frontend/lib/adminNavigation.contract.test.ts` passed (10/10) in this verification run. |
| 2 | The back control is keyboard accessible with visible focus and does not use `router.back()` or history-dependent behavior. | ✓ VERIFIED | `AdminBackToPanelLink.tsx` includes `min-h-11`, `text-fg-muted`, `hover:text-fg`, `focus-visible:text-fg`, `focus-visible:outline-none`, `focus-visible:ring-2 focus-visible:ring-accent/60` and explicit `href="/admin"`. No `router.back(`, `history.back(`, or `useRouter(` in component or 4 target pages (grep/contract test). Contract test asserts exact label/href/focus classes and absence of history APIs. |
| 3 | The back control works consistently on mobile and desktop layouts without obscuring existing page actions. | ? UNCERTAIN | Code supports non-obtrusive placement (`mb-2`, inline-flex, above h1, no fixed/sticky positioning). `paste/page.tsx` replaces nested `<main>` with `<div className="py-8">` to avoid landmark nesting. However, `37-MANUAL-SMOKE.md` records Desktop/Mobile as pending; no browser smoke was executed. Visual overlap/responsive behavior needs human confirmation. |
| 4 | Targeted regression checks confirm v1.6 city, salary, social draft, and navigation behaviors remain intact across affected admin and public flows. | ? UNCERTAIN | Automated evidence is partial: NAV-01 contract 10/10 pass (re-run here), `test_city_contract_phase34.py` 4/4 pass and `cities.test.ts`+`chatComposer.contract.test.ts` 9/9 pass (recorded in `37-MANUAL-SMOKE.md`). Two backend command sets were env-blocked by local test DB missing `jobs.social_prefill_failures` (model/migration exist: `backend/app/models/job.py`, `backend/alembic/versions/0010_social_draft_readiness.py`), not a Phase 37 code change. Desktop/mobile smoke pending. D-07 active-path old-city scan performed; findings recorded as non-runtime/legacy/doc items. |

**Score:** 2/4 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `frontend/components/admin/AdminBackToPanelLink.tsx` | Shared admin back-to-panel link component | ✓ VERIFIED | Exists (12 lines). Exports `AdminBackToPanelLink`, imports Next `Link`, hardcodes `href="/admin"`, exact label `← Voltar para Painel admin`, accessible focus classes, no history APIs. |
| `frontend/lib/adminNavigation.contract.test.ts` | Static NAV-01 contract guard for 4 admin pages | ✓ VERIFIED | Exists (58 lines). Covers 4 target pages, exact label/href/focus/min-h-11, and absence of `router.back`/`history.back`/`useRouter`. Passed 10/10. |
| `frontend/app/admin/paste/page.tsx` | Paste admin page with back link above h1 | ✓ VERIFIED | Imports/renders `AdminBackToPanelLink` above h1; uses `<div className="py-8">` (no nested main). |
| `frontend/app/admin/review/page.tsx` | Review admin page with back link above h1 | ✓ VERIFIED | Imports/renders `AdminBackToPanelLink` above h1; preserves client/Suspense/ReviewQueue. |
| `frontend/app/admin/social-posts/page.tsx` | Social posts admin page with back link above h1 | ✓ VERIFIED | Imports/renders `AdminBackToPanelLink` above h1; preserves client/Suspense/SocialPostsClient. |
| `frontend/app/admin/integracoes/page.tsx` | Integracoes admin page with back link above h1 | ✓ VERIFIED | Imports/renders `AdminBackToPanelLink` above h1; preserves Suspense/IntegrationsClient. |
| `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md` | Manual desktop/mobile smoke checklist for NAV-01 and v1.6 spot checks | ✓ VERIFIED | Exists (42 lines). Contains desktop/mobile checklists for all 4 routes, v1.6 spot checks, targeted command list, and honest pending/blocked result status. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `frontend/components/admin/AdminBackToPanelLink.tsx` | `/admin` | `next/link href` | ✓ WIRED | `href="/admin"` present; component renders Link. |
| `frontend/app/admin/paste/page.tsx` | `frontend/components/admin/AdminBackToPanelLink.tsx` | import/render above h1 | ✓ WIRED | Import at line 3, render at line 9 before h1 line 10. |
| `frontend/app/admin/review/page.tsx` | `frontend/components/admin/AdminBackToPanelLink.tsx` | import/render above h1 | ✓ WIRED | Import at line 6, render at line 11 before h1 line 12. |
| `frontend/app/admin/social-posts/page.tsx` | `frontend/components/admin/AdminBackToPanelLink.tsx` | import/render above h1 | ✓ WIRED | Import at line 6, render at line 11 before h1 line 12. |
| `frontend/app/admin/integracoes/page.tsx` | `frontend/components/admin/AdminBackToPanelLink.tsx` | import/render above h1 | ✓ WIRED | Import at line 3, render at line 8 before h1 line 9. |
| `37-MANUAL-SMOKE.md` | NAV-01/v1.6 regression checks | manual checklist + command list | ✓ WIRED | Checklist includes 4 routes, exact label, and targeted commands including `test_city_contract_phase34.py`, salary-related backend tests, and social draft/publish pipeline tests. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `AdminBackToPanelLink.tsx` | n/a (static navigation link) | n/a | n/a | N/A - no dynamic data rendered |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| NAV-01 static contract holds across 4 admin pages | `cd frontend; npx vitest run lib/adminNavigation.contract.test.ts --reporter=verbose` | 10 passed / 0 failed | ✓ PASS |
| Phase 37 commits exist in git history | `git log --oneline --max-count=5 --all -- <phase files>` | Found `b66bdd3`, `26eb776`, `1e7b001`, `6db2496` | ✓ PASS |
| Backend salary/social regression suites on current local DB | Not re-run as full green claim; smoke artifact records env-blocked outcome | 77 passed/34 failed or 11 passed/6 errors, root cause `jobs.social_prefill_failures` missing in local test DB | ? SKIP - environment schema drift; not attributable to Phase 37 |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| NAV-01 | 37-01, 37-02 | Admin sees explicit "Voltar para Painel admin" link to `/admin` on `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes`, with clear label and keyboard/visible focus; no `router.back()`. | ✓ SATISFIED | Code implementation verified in all 4 target pages and shared component; contract test passed 10/10; AdminChrome unchanged. REQUIREMENTS.md marks NAV-01 `[x]` / Complete (Phase 37). Browser smoke remains pending for layout/overlap confirmation (human verification). |

**Orphaned requirements for Phase 37:** None. REQUIREMENTS traceability maps only NAV-01 to Phase 37; both plans declare `requirements: [NAV-01]`.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| Phase 37 modified implementation files | - | No TODO/FIXME/placeholder/stub patterns found in `AdminBackToPanelLink.tsx`, 4 target pages, or `adminNavigation.contract.test.ts` | ℹ️ Info | No anti-patterns detected in phase implementation scope. |
| `37-MANUAL-SMOKE.md` | 39-42 | Desktop/Mobile pending; automated sweep marked blocked (env schema drift) | ℹ️ Info | Honest reporting; prevents false confidence. Not a Phase 37 code defect. |

### Human Verification Required

### 1. Desktop NAV-01 smoke

**Test:** At ~1280px, open `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes` while authenticated as admin. Confirm the "← Voltar para Painel admin" link appears above the h1, does not obscure primary actions, receives visible focus on Tab, and navigates to `/admin` on activation.
**Expected:** Link is visible, unobtrusive, keyboard-focusable with visible ring, and always routes to `/admin`.
**Why human:** Visual layout/overlap and browser keyboard-focus behavior need interactive verification.

### 2. Mobile NAV-01 smoke

**Test:** At ~390px viewport, repeat the same 4-route checks. Confirm tap target comfort, no overlap with primary actions, visible focus, and navigation to `/admin`.
**Expected:** Same NAV-01 behavior with no mobile layout obstruction.
**Why human:** Responsive layout and touch ergonomics cannot be proven statically.

### 3. Backend regression suites on migrated test DB

**Test:** On a test database with current migrations applied (including `jobs.social_prefill_failures`), run `cd backend && pytest tests/test_admin_jobs.py tests/test_extractor.py tests/test_extract_api.py -q` and `cd backend && pytest tests/test_social_draft_prefill.py tests/test_social_publish_pipeline.py -q`.
**Expected:** Both commands exit 0.
**Why human:** This environment had schema drift unrelated to Phase 37; rerun on a migrated DB is needed to fully confirm SC4 regression coverage.

### Gaps Summary

No code gaps found in the Phase 37 NAV-01 implementation. The shared back link is present, explicit, accessible by static contract, and wired into all four target admin pages; AdminChrome remains unchanged. Phase status is `human_needed` because browser desktop/mobile smoke is still pending and two backend regression command sets were blocked by local test DB schema drift, preventing full automated confirmation of ROADMAP SC4.

---

_Verified: 2026-12-02T19:47:37-03:00_
_Verifier: OpenCode (gsd-verifier)_