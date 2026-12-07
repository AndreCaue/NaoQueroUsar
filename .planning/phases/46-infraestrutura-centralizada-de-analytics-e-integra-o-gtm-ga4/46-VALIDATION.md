---
phase: 46
slug: infraestrutura-centralizada-de-analytics-e-integra-o-gtm-ga4
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-12-07
---

# Phase 46 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Vitest `^2.1.9` |
| **Config file** | `frontend/vitest.config.ts` |
| **Quick run command** | `cd frontend && npx vitest run lib/analytics/ lib/publicEnv.test.ts` |
| **Full suite command** | `cd frontend && npm test` |
| **Build command** | `cd frontend && npm run build` |
| **Estimated runtime** | ~4 seconds (Vitest), ~25 seconds (Next.js build) |

---

## Sampling Rate

- **After every task commit:** Run `cd frontend && npx vitest run lib/analytics/ lib/publicEnv.test.ts`
- **After every plan wave:** Run `cd frontend && npm test`
- **Before `$gsd-verify-work`:** Full suite (`npm test`) and `npm run build` must be green
- **Max feedback latency:** 10 seconds (unit tests)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 46-01-01 | 01 | 1 | ANLY-02 | T-46-01 | `parseGtmId` accepts only `GTM-[A-Z0-9]+`; `.env.example` holds empty/placeholder only | unit | `cd frontend && npx vitest run lib/publicEnv.test.ts` | ✅ | ⬜ pending |
| 46-01-02 | 01 | 1 | ANLY-01, ANLY-04 | T-46-02 | `sanitizer.ts` strips emails, BR phones, CPF/CNPJ, tokens and caps at 100 chars; fallback `[sanitized]`/`[invalid_url]` | unit | `cd frontend && npx vitest run lib/analytics/sanitizer.test.ts` | ❌ W0 (created in task) | ⬜ pending |
| 46-01-03 | 01 | 1 | ANLY-01, ANLY-03 | T-46-03 | `AnalyticsService` initializes `dataLayer`, catches errors silently in prod, logs `[Analytics]` in dev, no-ops when disabled | unit | `cd frontend && npx vitest run lib/analytics/service.test.ts` | ❌ W0 (created in task) | ⬜ pending |
| 46-02-01 | 02 | 2 | ANLY-01, ANLY-02, ANLY-03 | T-46-04 | `AnalyticsProvider` loads GTM with `afterInteractive`, skips `/admin`, wraps `useSearchParams` in `Suspense`, deduplicates `trackPageView` | contract + build | `cd frontend && npx vitest run lib/analytics/contract.test.ts && npm run build` | ❌ W0 (created in task) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing Vitest infrastructure (`frontend/vitest.config.ts`) covers all phase requirements (`include: ["lib/**/*.test.ts"]`). New test files (`lib/analytics/sanitizer.test.ts`, `lib/analytics/service.test.ts`, `lib/analytics/contract.test.ts`) are created alongside their corresponding implementation tasks.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live GTM container firing in browser & GA4 DebugView | ANLY-02 | Requires real `NEXT_PUBLIC_GTM_ID` in `.env.local` / Vercel and external GTM container | Configure `NEXT_PUBLIC_GTM_ID` locally, open `http://localhost:3000`, verify `gtm.js` loads asynchronously and `page_view` appears in `window.dataLayer` and GTM Preview/Tag Assistant. |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 10s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-12-07
