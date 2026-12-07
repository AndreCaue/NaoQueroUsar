# Phase 46 Plan 02 Summary

## Overview

Plan 46-02 implementou o `AnalyticsProvider` client-side com carregamento assíncrono não-bloqueante do Google Tag Manager (`next/script` com `strategy="afterInteractive"`) e rastreamento automático de navegação SPA (`usePathname` + `useSearchParams` em `Suspense`), conectou-o ao root layout `frontend/app/layout.tsx` e validou todos os contratos arquiteturais e o build de produção do Next.js 16.

## Key Accomplishments

1. **AnalyticsProvider & Root Layout (`frontend/lib/analytics/provider.tsx`, `index.ts`, `frontend/app/layout.tsx`)**:
   - Criado `AnalyticsProvider` (`'use client'`) com carregamento condicional do script único do GTM apenas quando `isAnalyticsEnabled()` é `true`, `getGtmId()` retorna um container válido e a rota atual não pertence a `/admin`.
   - Criado `AnalyticsRouteTracker` encapsulado em `<Suspense fallback={null}>` utilizando `usePathname()` e `useSearchParams()` para disparar `trackPageView` em navegações SPA sem duplicidade em StrictMode (`lastTrackedUrlRef`) e sem desotimizar rotas estáticas.
   - Integrado `<AnalyticsProvider>{children}</AnalyticsProvider>` em `frontend/app/layout.tsx` preservando `<html lang="pt-BR" className="dark">` e `viewport`.
   - Reexportado `AnalyticsProvider` em `frontend/lib/analytics/index.ts`.

2. **Contract Tests & Production Build (`frontend/lib/analytics/contract.test.ts`, `service.test.ts`)**:
   - Criados testes de contrato estático em `frontend/lib/analytics/contract.test.ts` garantindo isolamento de `window.dataLayer` (apenas `service.ts` e o snippet padrão do GTM em `provider.tsx`), montagem em `app/layout.tsx`, uso de `Suspense` + `afterInteractive` + supressão de `/admin`, e documentação no `.env.example`.
   - Ajustado `frontend/lib/analytics/service.test.ts` para usar `vi.stubEnv("NODE_ENV", ...)` em vez de atribuição direta à propriedade somente-leitura `process.env.NODE_ENV`, garantindo compilação limpa no `tsc` do `next build`.

## Verification Results

- `cd frontend && npx vitest run lib/analytics/contract.test.ts`: **4 passed (4)**
- `cd frontend && npm test`: **14 test files, 92 passed (92)**
- `cd frontend && npm run lint`: **0 errors** (14 warnings pré-existentes em outros arquivos)
- `cd frontend && NEXT_PUBLIC_API_URL=http://localhost:8000 npm run build`: **exit 0** (compilação, TypeScript e geração estática de todas as 13 rotas incluindo `/doacoes`, `/privacidade` e `/termos-de-uso`)

## Commits

- `f3abfa7`: feat(46-02): add AnalyticsProvider client component and mount in root layout
- `b3b5dfe`: test(46-02): add architectural contract tests and fix NODE_ENV stubbing in service.test.ts
