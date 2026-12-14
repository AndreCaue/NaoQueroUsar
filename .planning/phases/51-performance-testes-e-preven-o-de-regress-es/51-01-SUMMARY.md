---
phase: 51
plan: 01
subsystem: testing
tags: [vitest, jsdom, testing-library, analytics, consent]
requires:
  - phase: 46-consentimento-infra-analytics
    provides: AnalyticsProvider, CookieConsentBanner, CookiePreferencesModal, consent storage
provides:
  - Hybrid Vitest configuration (node default + per-file @vitest-environment jsdom)
  - Real-DOM lifecycle tests for AnalyticsProvider (SPA routing, /admin/* exclusion, consent reactivity, ad-blocker resilience)
  - Real-DOM flow tests for CookieConsentBanner and CookiePreferencesModal (accept, reject, revoke, Escape close)
affects: [51-02, frontend-tests]
tech-stack:
  added: [jsdom@^26.1.0, "@testing-library/react@^16.3.3", "@testing-library/jest-dom@^6.9.1", "@types/react-dom@~19.1.0"]
  patterns: [per-file @vitest-environment jsdom directive, explicit cleanup/restoreAllMocks under globals: false]
key-files:
  created:
    - frontend/lib/analytics/provider.test.tsx
    - frontend/components/privacy/CookieConsentBanner.test.tsx
  modified:
    - frontend/package.json
    - frontend/package-lock.json
    - frontend/vitest.config.ts
key-decisions:
  - "Pinned @types/react-dom@~19.1.0 to match @types/react@19.1.13 without upgrading React types"
  - "Kept environment: 'node' and globals: false in vitest.config.ts so existing 29 Node test files run without DOM overhead"
patterns-established:
  - "DOM test files begin with // @vitest-environment jsdom and call cleanup() in afterEach"
requirements-completed: [PERF-02]
duration: 6min
completed: 2026-12-14
---

# Phase 51 Plan 01: Hybrid Vitest DOM Setup & Analytics/Consent Tests Summary

**Hybrid Vitest environment (`node` default + `jsdom` per file) configured with `@testing-library/react`, covering `AnalyticsProvider` and `CookieConsentBanner`/`CookiePreferencesModal` in real DOM.**

## Performance

- **Duration:** ~6 min
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments
- Installed `jsdom`, `@testing-library/react`, `@testing-library/jest-dom@^6.9.1`, and `@types/react-dom@~19.1.0` in `frontend/package.json`.
- Expanded `frontend/vitest.config.ts` `include` to `["lib/**/*.test.{ts,tsx}", "components/**/*.test.tsx"]` while preserving `environment: "node"` and `globals: false`.
- Created `frontend/lib/analytics/provider.test.tsx` (5 tests): default-denied GTM script behavior, reactive `nqu_consent_updated` (`granted`/`denied`), SPA route deduplication, `/admin/*` & internal traffic suppression, and disabled/ad-blocker safety.
- Created `frontend/components/privacy/CookieConsentBanner.test.tsx` (4 tests): initial equal-prominence Reject/Accept banner, Accept persistence + `dataLayer` + `nqu_consent_updated`, Reject persistence, and `CookiePreferencesModal` inspect/revoke/re-accept/Escape flow.

## Verification
- `cd frontend && npx vitest run` — 29 existing Node test files (182 tests) passed.
- `cd frontend && npx vitest run lib/analytics/provider.test.tsx components/privacy/CookieConsentBanner.test.tsx` — 2 new DOM test files (9 tests) passed.

## Deviations from Plan
- Adjusted `@types/react-dom` from `^19.1.0` to `~19.1.0` because `^19.1.0` resolved to `19.3.0` which conflicts with the pinned `@types/react@19.1.13` peer dependency.

## Next Phase Readiness
- Ready for `51-02` (DOM non-regression tests for `ChatWidget` and `ExtractForm` + `npm run verify`).
