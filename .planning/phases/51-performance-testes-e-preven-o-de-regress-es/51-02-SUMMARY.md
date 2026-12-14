---
phase: 51
plan: 02
subsystem: testing
tags: [vitest, jsdom, chatwidget, extractform, privacy, verify-gate]
requires:
  - phase: 51-01
    provides: Hybrid Vitest config with jsdom + @testing-library/react
provides:
  - Real-DOM non-regression and analytics privacy tests for public ChatWidget
  - Real-DOM non-regression and analytics isolation tests for admin ExtractForm
  - Consolidated npm run verify gate (vitest run && tsc --noEmit && npm run lint)
affects: [frontend-ci, regression-prevention]
tech-stack:
  added: []
  patterns: [serialized trackEvent payload assertions for zero-PII verification, admin-to-public analytics isolation tests]
key-files:
  created:
    - frontend/components/board/chat/ChatWidget.test.tsx
    - frontend/components/admin/ExtractForm.test.tsx
  modified:
    - frontend/package.json
    - frontend/lib/analytics/banner.test.ts
    - frontend/lib/analytics/privacyPage.test.ts
key-decisions:
  - "Removed obsolete @ts-expect-error directives in banner.test.ts and privacyPage.test.ts now that @types/react-dom is installed"
patterns-established:
  - "Single frontend quality gate via npm run verify (vitest run && tsc --noEmit && npm run lint)"
requirements-completed: [PERF-02]
duration: 12min
completed: 2026-12-14
---

# Phase 51 Plan 02: Chatbot Non-Regression Tests & Consolidated Verify Gate Summary

**Real-DOM non-regression and analytics privacy/isolation tests for `ChatWidget` and `ExtractForm`, plus consolidated `npm run verify` gate passing with 0 errors.**

## Performance

- **Duration:** ~12 min
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments
- Created `frontend/components/board/chat/ChatWidget.test.tsx` (3 tests): verifies `chatbot_open`, `chatbot_message_sent`, `chatbot_results_returned`, `chatbot_job_click`, `chatbot_no_results`, and `chatbot_error`, asserts serialized `trackEvent` payloads contain zero user query text, AI interpretation text, email, or phone PII, and confirms normal operation when consent is `"denied"`.
- Created `frontend/components/admin/ExtractForm.test.tsx` (1 test): verifies admin extraction submission and summary rendering (`Resumo da extração`, `Status: Concluído`, `Salvas (pendentes): 1`) with zero calls to `trackEvent`/`trackPageView` and empty `window.dataLayer`.
- Added `"verify": "vitest run && tsc --noEmit && npm run lint"` to `frontend/package.json` without adding any `.github/workflows/` files.
- Verified `npm run verify` passes end-to-end: 33 test files (195 tests), `tsc --noEmit` 0 errors, `npm run lint` 0 errors.

## Deviations from Plan
- Removed two obsolete `// @ts-expect-error @types/react-dom is not installed in devDependencies` comments in `frontend/lib/analytics/banner.test.ts` and `frontend/lib/analytics/privacyPage.test.ts` because installing `@types/react-dom` in `51-01` made them unused `tsc --noEmit` errors (`TS2578`).

## Next Phase Readiness
- `PERF-02` fully verified; awaiting `51-03` Task 2 human checkpoint for `PERF-01` PageSpeed Insights metrics.
