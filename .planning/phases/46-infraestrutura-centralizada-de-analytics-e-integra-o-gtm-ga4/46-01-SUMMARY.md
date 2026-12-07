# Phase 46 Plan 01 Summary

## Overview

Plan 46-01 construiu o núcleo centralizado, tipado e resiliente da camada de analytics (`frontend/lib/analytics/`) e os helpers de ambiente (`NEXT_PUBLIC_GTM_ID`, `NEXT_PUBLIC_ANALYTICS_ENABLED`), incluindo sanitização rigorosa de PII/URLs e truncamento em 100 caracteres.

## Key Accomplishments

1. **Environment Helpers (`frontend/lib/publicEnv.ts`, `.env.example`)**:
   - Adicionadas variáveis `NEXT_PUBLIC_GTM_ID` e `NEXT_PUBLIC_ANALYTICS_ENABLED`.
   - Implementadas funções `parseGtmId` (validação de padrão `GTM-XXXXXXX`), `getGtmId`, `parseAnalyticsEnabled` e `isAnalyticsEnabled`.
   - Cobertura completa de testes em `frontend/lib/publicEnv.test.ts`.

2. **Types & Sanitizer (`frontend/lib/analytics/types.ts`, `sanitizer.ts`)**:
   - Criados os contratos de tipos `AnalyticsConsent`, `AnalyticsEventMap` (mapeando `page_view`, `job_view`, `job_search`, `filter_applied`, `job_apply_click`, `whatsapp_click`, `email_click`, `search_no_results`, `chatbot_*`) e `AnalyticsEventName`.
   - Implementado sanitizador em `sanitizer.ts` que remove e-mails, telefones BR, CPF, CNPJ, JWTs, Bearer e query params sensíveis de URLs, truncando valores em até 100 caracteres com fallbacks estritos `[sanitized]` e `[invalid_url]`.
   - Suíte unitária determinística com 15 testes em `sanitizer.test.ts`.

3. **AnalyticsService (`frontend/lib/analytics/service.ts`, `index.ts`)**:
   - Centralizado o envio de telemetria em `AnalyticsService.trackEvent` e `AnalyticsService.trackPageView`.
   - Inicialização defensiva `window.dataLayer = window.dataLayer || []` (`D-02`), tratamento `try/catch` global com no-op silencioso em produção quando desativado ou bloqueado (`D-01`), e suporte a `console.debug('[Analytics]', payload)` em ambiente de desenvolvimento (`D-04`).
   - Barrel export público em `frontend/lib/analytics/index.ts`.
   - Suíte unitária em `service.test.ts` validando SSR, no-op, resiliência a erros de `push` e sanitização automática de payload.

## Verification Results

- `cd frontend && npx vitest run lib/publicEnv.test.ts lib/analytics/sanitizer.test.ts lib/analytics/service.test.ts`: **35 passed (35)**
- `cd frontend && npm test`: **88 passed (88)**

## Commits

- `c8f3bd1`: feat(46-01): add GTM_ID and ANALYTICS_ENABLED env helpers in publicEnv
- `6ecd902`: feat(46-01): create analytics types and PII/URL sanitizer
- `2302ff3`: feat(46-01): implement AnalyticsService, trackEvent and trackPageView
