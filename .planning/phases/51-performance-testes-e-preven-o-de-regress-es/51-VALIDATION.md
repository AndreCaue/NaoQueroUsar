---
phase: 51
slug: performance-testes-e-preven-o-de-regress-es
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-14
---

# Phase 51 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Vitest `^2.1.9` (`node` default + `@vitest-environment jsdom` per `.test.tsx` file) |
| **Config file** | `frontend/vitest.config.ts` |
| **Quick run command** | `cd frontend && npx vitest run <file>` |
| **Full suite command** | `cd frontend && npm run verify` (`vitest run && tsc --noEmit && npm run lint`) |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd frontend && npx vitest run <modified-test-file>`
- **After every plan wave:** Run `cd frontend && npm run verify`
- **Before `$gsd-verify-work`:** Full suite must be green (`npm run verify` exit 0)
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 51-01-01 | 01 | 1 | PERF-02 | — | Hybrid Vitest config (`node` + `jsdom`) | config | `cd frontend && npx vitest run` | ✅ | ⬜ pending |
| 51-01-02 | 01 | 1 | PERF-02 | T-51-02 / T-51-03 | `/admin/*` excluded, GTM blocked until `consent === "granted"`, ad-blocker safe | component (`jsdom`) | `cd frontend && npx vitest run lib/analytics/provider.test.tsx` | ❌ W0 | ⬜ pending |
| 51-01-03 | 01 | 1 | PERF-02 | T-51-03 | Accept / Reject / Revoke consent in DOM without premature tracking | component (`jsdom`) | `cd frontend && npx vitest run components/privacy/CookieConsentBanner.test.tsx` | ❌ W0 | ⬜ pending |
| 51-02-01 | 02 | 2 | PERF-02 | T-51-01 | Public `ChatWidget` events contain no PII/messages/prompts; search works when denied | component (`jsdom`) | `cd frontend && npx vitest run components/board/chat/ChatWidget.test.tsx` | ❌ W0 | ⬜ pending |
| 51-02-02 | 02 | 2 | PERF-02 | T-51-02 | Admin `ExtractForm` never dispatches public analytics | component (`jsdom`) | `cd frontend && npx vitest run components/admin/ExtractForm.test.tsx` | ❌ W0 | ⬜ pending |
| 51-02-03 | 02 | 2 | PERF-02 | — | Consolidated verification gate (`vitest run && tsc --noEmit && npm run lint`) | gate | `cd frontend && npm run verify` | ❌ W0 | ⬜ pending |
| 51-03-01 | 03 | 1 | PERF-01 | — | Post-implementation CWV comparison (`/` & `/vagas/[id]`, Lab vs CrUX Field) in `docs/performance-v1.8.md` | measurement / manual fallback | PSI v5 API / `pagespeed.web.dev` | ❌ W1 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Install `jsdom@^26.1.0`, `@testing-library/react@^16.3.3`, `@testing-library/jest-dom@^6.9.1`, `@types/react-dom@^19.1.0` in `frontend/package.json`
- [ ] Update `frontend/vitest.config.ts` `include` to `["lib/**/*.test.{ts,tsx}", "components/**/*.test.tsx"]`
- [ ] Add `"verify": "vitest run && tsc --noEmit && npm run lint"` to `frontend/package.json`
- [ ] Create DOM tests: `lib/analytics/provider.test.tsx`, `components/privacy/CookieConsentBanner.test.tsx`, `components/board/chat/ChatWidget.test.tsx`, `components/admin/ExtractForm.test.tsx`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| PageSpeed Insights live CWV collection (`/` and `/vagas/[id]`, Mobile + Desktop) if PSI v5 API returns `429` without `PAGESPEED_API_KEY` | PERF-01 | External Lighthouse/CrUX service rate-limits unauthenticated API calls | Run `pagespeed.web.dev` for `https://empreganoix.com.br/` and one live `/vagas/[id]` URL (Mobile + Desktop) and record Performance Score, LCP, FCP, CLS, TBT, and CrUX status in `docs/performance-v1.8.md` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
