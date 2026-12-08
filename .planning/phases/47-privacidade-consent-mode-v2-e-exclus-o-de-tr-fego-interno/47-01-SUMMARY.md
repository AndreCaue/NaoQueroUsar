---
phase: 47
plan: 01
subsystem: analytics-privacy
tags: [consent-mode-v2, gtm, internal-traffic, lgpd, vitest]
dependency_graph:
  requires: []
  provides:
    - consent.ts (getStoredConsent, setStoredConsent)
    - internalTraffic.ts (isInternalTraffic)
    - Consent Mode v2 Basic in AnalyticsProvider and AnalyticsService
  affects:
    - frontend/lib/analytics/*
    - docs/analytics-internal-traffic.md
tech_stack:
  added: []
  patterns:
    - Google Consent Mode v2 Basic (all 4 signals denied by default, GTM gated on consent === 'granted')
    - Internal traffic suppression (admin routes, admin token, dev/localhost, preview, webdriver)
key_files:
  created:
    - frontend/lib/analytics/consent.ts
    - frontend/lib/analytics/internalTraffic.ts
    - frontend/lib/analytics/consent.test.ts
    - frontend/lib/analytics/internalTraffic.test.ts
    - docs/analytics-internal-traffic.md
  modified:
    - frontend/lib/analytics/types.ts
    - frontend/lib/analytics/provider.tsx
    - frontend/lib/analytics/service.ts
    - frontend/lib/analytics/index.ts
    - frontend/lib/analytics/service.test.ts
    - frontend/lib/analytics/contract.test.ts
decisions:
  - "Consent Mode v2 Basic: 4 default signals ('ad_storage', 'ad_user_data', 'ad_personalization', 'analytics_storage') set to 'denied', ad signals remain permanently 'denied'."
  - "GTM script tag is omitted from DOM until storedConsent === 'granted' and !isInternalTraffic(pathname)."
metrics:
  duration: "~15 min"
  completed_date: "2026-12-08"
---

# Phase 47 Plan 01: Google Consent Mode v2 (Basic) e Exclusão de Tráfego Interno Summary

Implementação da infraestrutura de consentimento técnico sob **Google Consent Mode v2 Basic**, bloqueio completo de tráfego interno e suíte de testes unitários e de contrato.

## What Was Built
1. **Gerenciamento de Consentimento (`frontend/lib/analytics/consent.ts`, `types.ts`):**
   - `CONSENT_STORAGE_KEY = "nqu_cookie_consent"` e interface `StoredConsent`.
   - `getStoredConsent()` para leitura resiliente de `localStorage` (seguro contra SSR e JSON inválido).
   - `setStoredConsent(choice)` para persistência e emissão do evento global `nqu_consent_updated`.
2. **Exclusão de Tráfego Interno (`frontend/lib/analytics/internalTraffic.ts`):**
   - `isInternalTraffic(pathname)` bloqueando coleta quando: `!isAnalyticsEnabled()`, rota `/admin/*`, presença de `nqu_admin_token`, `navigator.webdriver === true`, `localhost` / `127.0.0.1` ou ambientes Vercel preview.
3. **Integração no Provider e Service (`provider.tsx`, `service.ts`, `index.ts`):**
   - `AnalyticsProvider` injeta script inline `gtm-consent-default` com todos os 4 sinais `'denied'` e só monta `gtm-loader` e `AnalyticsRouteTracker` quando `storedConsent === "granted"` e `!isInternalTraffic(pathname)`.
   - `AnalyticsService` bloqueia envios ao `dataLayer` quando não há consentimento concedido ou em tráfego interno, e implementa `updateConsent` disparando `gtag('consent', 'update', ...)` e `consent_update`.
4. **Testes e Documentação:**
   - Criados `consent.test.ts` (8 testes) e `internalTraffic.test.ts` (8 testes).
   - Atualizados `service.test.ts` (11 testes) e `contract.test.ts` (5 testes).
   - Documentado guia de exclusão de tráfego interno no GA4 em `docs/analytics-internal-traffic.md`.

## Verification Results
- `npm --prefix frontend test lib/analytics` → 5 test files, 47/47 tests passed.
- `./frontend/node_modules/.bin/tsc -p frontend/tsconfig.json --noEmit` → 0 errors.

## Commits
- `d145c17` — `feat(47-01): implement Consent Mode v2 Basic and internal traffic exclusion`
- `d4c195e` — `test(47-01): add unit and contract tests for consent and internal traffic`
- `4ffcb4d` — `docs(47-01): document GA4 internal traffic exclusion guide`
