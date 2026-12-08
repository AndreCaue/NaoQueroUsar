---
phase: 47
slug: privacidade-consent-mode-v2-e-exclus-o-de-tr-fego-interno
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-12-08
---

# Phase 47 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Vitest 2.1.9 |
| **Config file** | `frontend/vitest.config.ts` |
| **Quick run command** | `npm --prefix frontend test lib/analytics` |
| **Full suite command** | `npm --prefix frontend test` |
| **Estimated runtime** | ~6 seconds |

---

## Sampling Rate

- **After every task commit:** Run `npm --prefix frontend test lib/analytics`
- **After every plan wave:** Run `npm --prefix frontend test`
- **Before `$gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 47-01-01 | 01 | 1 | PRIV-01 | T-47-01 | Initial consent defaults to 'denied' for all 4 signals before GTM loads; ad signals stay denied | unit / contract | `npm --prefix frontend test lib/analytics/consent.test.ts` | ❌ W0 | ⬜ pending |
| 47-01-02 | 01 | 1 | PRIV-04 | T-47-02 | Internal traffic, admin sessions, dev, preview and webdriver block GTM & dataLayer push | unit / contract | `npm --prefix frontend test lib/analytics/internalTraffic.test.ts` | ❌ W0 | ⬜ pending |
| 47-02-01 | 02 | 2 | PRIV-02 | T-47-03 | Banner persists choice in localStorage and offers equal Accept/Reject buttons without dark patterns | unit / component | `npm --prefix frontend test lib/analytics/banner.test.ts` | ❌ W0 | ⬜ pending |
| 47-02-02 | 02 | 2 | PRIV-03 | T-47-04 | Privacy page reflects Consent Mode v2 / LGPD and provides in-page preferences modal / button | contract / page | `npm --prefix frontend test lib/analytics/privacyPage.test.ts` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `frontend/lib/analytics/consent.test.ts` — Unit tests for Consent Mode v2 default initialization and update logic
- [ ] `frontend/lib/analytics/internalTraffic.test.ts` — Unit tests for internal traffic exclusion (admin token, NODE_ENV, webdriver, localhost)
- [ ] `frontend/lib/analytics/banner.test.ts` — Component contract tests for banner visibility, choice persistence, and re-opening

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Verificação visual do layout da barra de consentimento e não sobreposição com o ChatLauncher no mobile | PRIV-02 | Layout e sobreposição responsiva em viewport reduzido | Abrir site em modo responsivo mobile, verificar se a barra do rodapé não bloqueia o botão "Chat" nem os links do rodapé |
| Teste de filtro no GA4 com DebugView | PRIV-04 | Requer console do Google Analytics 4 em ambiente real | Acessar GA4 em modo de visualização com parâmetro `?gtm_debug=true` e validar que tráfego admin não gera eventos no servidor GA4 |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 10s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending 2026-12-08
