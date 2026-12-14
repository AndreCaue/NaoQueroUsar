# Phase 51: Performance, Testes e Prevenção de Regressões - Research

**Researched:** 2026-12-14
**Domain:** Web Performance (Core Web Vitals / PageSpeed Insights v5) & Frontend Automated Testing (Vitest + jsdom + React Testing Library)
**Confidence:** HIGH

## User Constraints

> Copied verbatim from `.planning/phases/51-performance-testes-e-preven-o-de-regress-es/51-CONTEXT.md`. Planner MUST honor all locked decisions.

### Coleta e Formato do Comparativo PageSpeed (`PERF-01`)
- **D-01:** O comparativo pós-implementação medirá a **Home (`/`)** (para comparação direta com o baseline) e **uma página real de vaga (`/vagas/[id]`)** criada na Fase 50.
- **D-02:** A coleta usará a **API PageSpeed Insights v5** (caso disponível/sem bloqueio por quota) com **fallback para coleta manual guiada em `pagespeed.web.dev`** (instruções exatas dos campos a registrar: Performance Score, LCP, FCP, CLS, TBT e status CrUX — sem fabricar métricas).
- **D-03:** O comparativo antes/depois será registrado em um **novo documento `docs/performance-v1.8.md`**, referenciando o baseline histórico em `docs/auditoria-v1.8.md` (Seção 8) sem sobrescrever o registro da Fase 45.

### Tratamento de Desvios nas Metas Core Web Vitals (`PERF-01`)
- **D-04:** Se alguma métrica pós-implementação **violar as metas** (`LCP > 2,5s`, `TBT/INP > 200ms` ou `CLS > 0,1`), esta fase deve **corrigir a causa raiz** (ex.: carregamento de GTM, `ConsentBanner`, scripts/fontes) e re-medir; se estiver dentro das metas, apenas registrar o comparativo.
- **D-05:** Enquanto os **dados de campo (CrUX)** continuarem indisponíveis em produção (`No Data`), o **TBT (Total Blocking Time)** do Lighthouse Lab será usado como proxy operacional de responsividade para a meta de `≤ 200ms`, registrando explicitamente que `INP` de campo está *indisponível (CrUX)*.

### Profundidade da Suíte Vitest (`PERF-02`)
- **D-06:** Adotar arquitetura **híbrida no Vitest**: manter `environment: "node"` como padrão para testes unitários/contrato em `lib/**/*.test.ts` (preservando os 182 testes atuais rápidos) e adicionar suporte a **`jsdom` + `@testing-library/react`** com diretiva `@vitest-environment jsdom` por arquivo para testes de DOM/componentes React críticos (`AnalyticsProvider`, `ConsentBanner`, chatbots).
- **D-07:** Expandir o `include` em `frontend/vitest.config.ts` para cobrir `lib/**/*.test.ts` e **`components/**/*.test.tsx`**, mantendo os novos testes de componentes co-localizados ao lado de seus respectivos componentes.

### Lacunas de Regressão e Gate de Verificação (`PERF-02`)
- **D-08:** A suíte de não-regressão dos chatbots cobrirá **ambos os chatbots**:
  - **Chatbot público:** envio dos eventos instrumentados sem vazar conteúdo de mensagens, prompts, respostas da IA ou PII, e manutenção do fluxo de busca/clique.
  - **Chatbot admin:** garantia de que nunca dispara eventos de analytics público e continua operando sem regressão.
- **D-09:** Criar um **script único consolidado no `frontend/package.json`** (executando `vitest run`, `tsc --noEmit` e `lint`) como gate de prevenção de regressões, sem adicionar novos workflows de CI externos (`.github/workflows/`).

### the agent's Discretion
- Escolha exata do nome do script consolidado no `frontend/package.json` (ex.: `verify` ou `test:ci`) e dos arquivos específicos de teste `.test.tsx` para cobrir as lacunas de `PERF-02` (consentimento aceito/rejeitado/revogado em DOM, navegação SPA, ad-blocker/GTM indisponível no `AnalyticsProvider`, exclusão admin/dev e chatbots).
- Detalhes de formatação das tabelas Lab vs Campo em `docs/performance-v1.8.md`.

### Deferred Ideas
None — discussion stayed within phase scope.

---

## Project Constraints (from AGENTS.md)

- **Frontend Stack:** Next.js 16 (`16.4.6`, App Router) + React `19.1.1` + Tailwind CSS `4.3.3` + TypeScript `5.9.2` + dark mode.
- **Locale/Language:** Português (Brasil) — textos, docs e datas em `pt-BR`.
- **Operation/Scope:** Admin único (master); plataforma pública sem login/cadastro.
- **GSD Workflow:** Alterações no repositório devem ser executadas dentro dos planos da fase (`/gsd-execute-phase`), mantendo artefatos e commits rastreáveis.
- **Testing & Quality:** Nunca fabricar métricas ou resultados de testes; reportar exatamente o observado em execuções reais.

---

## Summary

Phase 51 closes the quality and performance verification loop for v1.8 (`PERF-01` and `PERF-02`). On the performance side (`PERF-01`), `docs/auditoria-v1.8.md` (Section 8) already established the pre-v1.8 baseline on `2026-12-07` for `https://empreganoix.com.br/` (Mobile Performance Score `95`, Desktop `99`, CrUX `No Data`; individual Lab metrics in `s`/`ms` were not recorded in the manual baseline). Phase 51 must measure both `/` and a live `/vagas/[id]` page after Phases 46–50 using PageSpeed Insights v5 API (with manual `pagespeed.web.dev` fallback if rate-limited with `429`), record the before/after comparison in `docs/performance-v1.8.md` with strict Lab vs. Field separation (using Lighthouse Lab `TBT` as the `≤ 200ms` proxy while CrUX remains `No Data`), and fix root causes only if any target (`LCP ≤ 2,5s`, `TBT/INP ≤ 200ms`, `CLS ≤ 0,1`) is violated.

On the testing side (`PERF-02`), the frontend already has **29 test files / 182 passing tests** in `frontend/lib/**/*.test.ts` running in `environment: "node"` in ~8s, plus clean `npx tsc --noEmit` (0 errors) and `npm run lint` (0 errors, 16 warnings). However, all existing React component tests (`banner.test.ts`) only use `renderToStaticMarkup` from `react-dom/server` in Node, leaving **DOM-lifecycle gaps** for `AnalyticsProvider` (SPA route tracking, consent reactivity, `/admin/*` exclusion, ad-blocker/disabled resilience), `CookieConsentBanner` + `CookiePreferencesModal` (accept/reject/revoke flow in DOM), `ChatWidget` (public chatbot instrumentation + search/click non-regression), and `ExtractForm` (admin chatbot isolation + extraction flow non-regression).

**Primary recommendation:** Install `jsdom@^26.1.0`, `@testing-library/react@^16.3.3`, `@testing-library/jest-dom@^6.9.1`, and `@types/react-dom@^19.1.0` as `devDependencies` (avoiding `@testing-library/jest-dom@8.0.0` which requires `vitest >=5`), expand `frontend/vitest.config.ts` to include `components/**/*.test.tsx` (and `app/admin/paste/*.test.tsx` or colocate in `components/admin/`), add `// @vitest-environment jsdom` per component test file, and add `"verify": "vitest run && tsc --noEmit && npm run lint"` to `frontend/package.json`.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| CWV Measurement (`PERF-01`) | CDN / Static + Frontend Server (SSR) | Browser / Client | Measures production Vercel delivery of `/` and `/vagas/[id]` via PageSpeed Insights |
| CWV Remediation (if violated) | Browser / Client (`AnalyticsProvider`, `CookieConsentBanner`) | Frontend Server (SSR) | `next/script` `afterInteractive`, fixed-position banner (`CLS = 0`), `next/image` dimensions |
| Analytics & Consent DOM Tests | Browser / Client (simulated via `jsdom`) | — | Tests `useEffect`, `localStorage`, `CustomEvent("nqu_consent_updated")`, `usePathname` |
| Pure Analytics / SEO Contracts | Node (`vitest` default `environment: "node"`) | — | Keeps 182 existing unit/contract tests fast without DOM overhead |
| Regression Gate (`verify` script) | Local Dev / Build CLI (`frontend/package.json`) | — | Runs `vitest run && tsc --noEmit && npm run lint` in a single command |

---

## Standard Stack

### Core (Already Installed in `frontend/package.json`)
| Library | Version | Purpose | Status |
|---------|---------|---------|--------|
| `vitest` | `^2.1.9` | Test runner | Installed [VERIFIED: `frontend/package.json`] |
| `next` | `16.4.6` | App Router framework | Installed [VERIFIED: `frontend/package.json`] |
| `react` / `react-dom` | `19.1.1` | UI runtime | Installed [VERIFIED: `frontend/package.json`] |
| `typescript` | `5.9.2` | Type checking (`tsc --noEmit`) | Installed [VERIFIED: `frontend/package.json`] |
| `eslint` / `eslint-config-next` | `^9.39.5` / `16.4.6` | Linting (`npm run lint`) | Installed [VERIFIED: `frontend/package.json`] |

### Supporting (To Install in `frontend/devDependencies`)
| Library | Recommended Version | Purpose | Why This Version |
|---------|---------------------|---------|------------------|
| `jsdom` | `^26.1.0` | DOM environment for `@vitest-environment jsdom` | Compatible with `vitest@2.1.9` on Windows without `@napi-rs/canvas` peer dependency (`jsdom@31.3.0` adds `@napi-rs/canvas` peerDep) [VERIFIED: npm registry] |
| `@testing-library/react` | `^16.3.3` | React 19 component rendering & queries | `peerDependencies`: `react: ^18.0.0 \|\| ^19.0.0`, `react-dom: ^18.0.0 \|\| ^19.0.0` [VERIFIED: npm registry] |
| `@testing-library/jest-dom` | `^6.9.1` | DOM matchers (`toBeInTheDocument`, etc.) | **CRITICAL:** v8.0.0 requires `vitest >=5 <6`; v6.9.1/v6.10.0 supports `vitest@2.1.9` and `@testing-library/dom@^10` [VERIFIED: npm registry] |
| `@types/react-dom` | `^19.1.0` | TypeScript types for `react-dom` | Matches `react-dom@19.1.1` and resolves `@testing-library/react` peerDep + removes `@ts-expect-error` in `banner.test.ts` [VERIFIED: npm registry] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `jsdom` | `happy-dom` | Locked decision **D-06** specifies `jsdom` + `@testing-library/react`. |
| `@testing-library/jest-dom@^6.9.1` | Vitest built-in assertions only | `jest-dom` gives cleaner DOM assertions (`toBeInTheDocument`, `toHaveAttribute`) and matches Context `code_context`. |
| `@vitejs/plugin-react` | `esbuild: { jsx: "automatic" }` in `vitest.config.ts` | `tsconfig.json` already uses `"jsx": "react-jsx"`; Vite's built-in esbuild transforms `.tsx` automatically without needing `@vitejs/plugin-react` (unless React Refresh is needed, which it isn't in tests). |

**Installation:**
```bash
cd frontend
npm install -D jsdom@^26.1.0 @testing-library/react@^16.3.3 @testing-library/jest-dom@^6.9.1 @types/react-dom@^19.1.0
```

---

## Package Legitimacy Audit

> Verified via `npm view` against the npm registry (`2026-12-14`). `slopcheck` CLI is installed (`slopcheck install` mutates packages so metadata was verified read-only via `npm view`).

| Package | Registry | Created | Source Repo | `postinstall` script | Disposition |
|---------|----------|---------|-------------|----------------------|-------------|
| `jsdom` (`^26.1.0`) | npm | `2011-11-21` (15 yrs) | `github.com/jsdom/jsdom` | None | Approved [VERIFIED: npm registry] |
| `@testing-library/react` (`^16.3.3`) | npm | `2019-05-30` (7 yrs) | `github.com/testing-library/react-testing-library` | None | Approved [VERIFIED: npm registry] |
| `@testing-library/jest-dom` (`^6.9.1`) | npm | `2019-07-08` (7 yrs) | `github.com/testing-library/jest-dom` | None | Approved (pin `<7` / `^6.9.1`; **do not use v8.0.0** due to `vitest >=5` peerDep) [VERIFIED: npm registry] |
| `@types/react-dom` (`^19.1.0`) | npm | `2016-05-17` (10 yrs) | `github.com/DefinitelyTyped/DefinitelyTyped` | None | Approved [VERIFIED: npm registry] |

**Packages removed due to `[SLOP]` verdict:** None.
**Packages flagged as `[SUS]`:** None.

---

## Architecture Patterns

### 1. Hybrid Vitest Configuration (`D-06`, `D-07`)
Keep `environment: "node"` as the global default in `frontend/vitest.config.ts` so all 29 existing test files in `lib/**/*.test.ts` continue executing at Node speed without DOM setup overhead. Add `components/**/*.test.tsx` (and `app/**/*.test.tsx` if testing `app/admin/paste/ExtractForm.tsx` co-located, or import `@/app/admin/paste/ExtractForm` from `components/admin/ExtractForm.test.tsx`) to `include`.

Each `.test.tsx` file opts into `jsdom` via a docblock on line 1:
```typescript
// @vitest-environment jsdom
```
And imports `@testing-library/jest-dom/vitest` (or calls `cleanup()` in `afterEach` since `globals: false` is set in `vitest.config.ts` — **critical pitfall**, see below!).

### 2. Gap Analysis: Existing Tests vs `PERF-02` Requirements

| `PERF-02` Requirement | Already Covered (`lib/**/*.test.ts`) | Remaining Gap (DOM / Component Integration) | Target Test File |
|----------------------|--------------------------------------|---------------------------------------------|------------------|
| Envio tipado de eventos | `service.test.ts`, `contract.test.ts`, `events.test.ts`, `contactEvents.test.ts`, `chatbotEvents.test.ts` | Covered | — |
| Ausência de duplicidade (`job_view` + `page_view`) | `viewDeduplication.test.ts` (covers `trackJobViewOnce`) | `AnalyticsProvider` `lastTrackedUrlRef` deduplication on re-render with same `pathname + searchParams` | `components/analytics/AnalyticsProvider.test.tsx` (or `lib/analytics/provider.test.tsx`) |
| Navegação SPA | None (only `usePathname` mentioned in contract) | `AnalyticsProvider` firing `trackPageView` on `usePathname`/`useSearchParams` transitions | Same `AnalyticsProvider` DOM test |
| Consentimento (aceito / rejeitado / revogado) | `consent.test.ts`, `banner.test.ts` (SSR `renderToStaticMarkup` only) | Real DOM click flow: `CookieConsentBanner` (Aceitar / Rejeitar) + `CookiePreferencesModal` (alterar/revogar) + `AnalyticsProvider` reacting to `nqu_consent_updated` (loads GTM only when `"granted"`, stops tracking on `"denied"`) | `components/privacy/CookieConsentBanner.test.tsx` |
| Exclusão admin / dev | `internalTraffic.test.ts`, `chatbotEvents.test.ts` | `AnalyticsProvider` on `/admin/*` does NOT render `gtm-consent-default` or `gtm-loader` and never calls `trackPageView` | `AnalyticsProvider` DOM test |
| Sanitização PII | `sanitizer.test.ts`, `events.test.ts`, `service.test.ts` | Covered (plus verify `ChatWidget` never sends message text/PII in DOM flow) | `components/board/chat/ChatWidget.test.tsx` |
| Modo desativado / ad-blocker | `service.test.ts` (SSR + `isAnalyticsEnabled=false` + `dataLayer` throw) | `AnalyticsProvider` with `NEXT_PUBLIC_ANALYTICS_ENABLED=false`, empty `GTM_ID`, or `next/script` blocked/failing — renders children cleanly without error | `AnalyticsProvider` DOM test |
| Não-regressão chatbot público | `chatbotEvents.test.ts`, `chatApply.test.ts`, `chatFocus.test.ts`, `chatSession.test.ts` | `ChatWidget` DOM flow: open -> send message -> results -> click job (`chatbot_open`, `chatbot_message_sent`, `chatbot_results_returned`, `chatbot_job_click`, `chatbot_no_results`, `chatbot_error`) without message/prompt/PII, and search/click works even when analytics consent is denied | `components/board/chat/ChatWidget.test.tsx` |
| Não-regressão chatbot admin | `chatbotEvents.test.ts` (source-file grep) | `ExtractForm` (`app/admin/paste/ExtractForm.tsx`) renders, submits extraction, and never calls `trackEvent` or pushes to `window.dataLayer` | `components/admin/ExtractForm.test.tsx` (or `app/admin/paste/ExtractForm.test.tsx` if `app/**/*.test.tsx` added) |

*Note on `D-07` and `AnalyticsProvider` location:* `AnalyticsProvider` lives at `frontend/lib/analytics/provider.tsx`. If `vitest.config.ts` has `include: ["lib/**/*.test.ts", "components/**/*.test.tsx"]`, then a `.test.tsx` file placed in `lib/analytics/provider.test.tsx` would NOT match `lib/**/*.test.ts` unless `lib/**/*.test.tsx` is also included in `vitest.config.ts`. Recommended `include`:
```ts
include: ["lib/**/*.test.{ts,tsx}", "components/**/*.test.tsx"]
```
This preserves `D-07` while allowing `provider.test.tsx` to be co-located with `lib/analytics/provider.tsx` (or placed in `components/`).

### 3. PageSpeed Insights v5 Protocol (`PERF-01`)
1. **Target URLs (`D-01`):**
   - Home: `https://empreganoix.com.br/`
   - Live job detail page: `https://empreganoix.com.br/vagas/<id>` (obtain an active `<id>` from `https://empreganoix.com.br/sitemap.xml` or `/api/v1/public/jobs` at execution time — never hardcode an expired UUID).
2. **Strategies:** Both `mobile` and `desktop`.
3. **API v5 Collection (`D-02`):**
   ```
   https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=<ENCODED_URL>&strategy=mobile&category=performance
   ```
   (Append `&key=$PAGESPEED_API_KEY` if set; currently `PAGESPEED_API_KEY` is unset in this environment, and Phase 45 saw `429 Too Many Requests` without a key).
4. **Fallback (`D-02`):** If API returns `429` or is blocked, emit an explicit `checkpoint:human-verify` with exact instructions for `https://pagespeed.web.dev/` to collect for both URLs (Mobile + Desktop):
   - **Lighthouse Lab:** Performance Score (0–100), `LCP` (s), `FCP` (s), `CLS` (unitless), `TBT` (ms).
   - **CrUX Field Data:** `INP` (ms), `LCP` (s), `CLS` (unitless), `TTFB` (s), or explicit *"dados de campo indisponíveis (CrUX) — No Data"*.
5. **Targets & Remediation (`D-04`, `D-05`):**
   - `LCP ≤ 2,5s`
   - `INP ≤ 200ms` (operational proxy: Lighthouse Lab `TBT ≤ 200ms` while CrUX is `No Data`)
   - `CLS ≤ 0,1`
   - Inspecting current code (`app/layout.tsx`, `app/(public)/layout.tsx`, `lib/analytics/provider.tsx`, `components/privacy/CookieConsentBanner.tsx`):
     - GTM uses `next/script` `strategy="afterInteractive"` and only loads after `consent === "granted"`.
     - `CookieConsentBanner` uses `fixed bottom-0` (no document flow shift / CLS = 0).
     - Header logo uses `next/image` with static import (`Logo` from `assets/logo2.png`), which sets intrinsic `width`/`height` (no CLS).
     - Therefore, CWV is expected to remain within targets, but must be verified by actual measurement.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Browser DOM in Node tests | Custom `vi.stubGlobal("window", ...)` for React component lifecycle | `jsdom` via `@vitest-environment jsdom` | `useEffect`, `CustomEvent`, `localStorage`, and DOM event bubbling require real DOM APIs |
| React component mounting & event firing | `renderToStaticMarkup` + regex on source files | `@testing-library/react` (`render`, `screen`, `fireEvent`, `waitFor`) | `renderToStaticMarkup` does not execute `useEffect` hooks or user clicks |
| DOM assertion helpers | Manual `el.getAttribute(...) !== null` checks | `@testing-library/jest-dom/vitest` | Standard readable assertions (`toBeInTheDocument`, `toHaveTextContent`) |

---

## Common Pitfalls

### Pitfall 1: `globals: false` + `@testing-library/react` Auto-Cleanup
**What goes wrong:** In `frontend/vitest.config.ts`, `globals: false` is set. `@testing-library/react` only registers automatic `afterEach(cleanup)` when `afterEach` is global (`globals: true`). Without explicit `afterEach(cleanup)`, rendered DOM from test 1 leaks into test 2 in the same file!
**How to avoid:** Always add `afterEach(() => { cleanup(); })` in every `.test.tsx` file.

### Pitfall 2: `@testing-library/jest-dom` v8.0.0 Peer Dependency Mismatch
**What goes wrong:** Installing `@testing-library/jest-dom` without a version constraint installs `8.0.0`, which declares `peerDependencies: { vitest: ">=5 <6" }`, causing `npm install` `ERESOLVE` errors against `vitest@^2.1.9`.
**How to avoid:** Pin `@testing-library/jest-dom@^6.9.1`.

### Pitfall 3: `next/script` in `jsdom`
**What goes wrong:** `next/script` with `strategy="afterInteractive"` may not execute inline `dangerouslySetInnerHTML` in `jsdom` the same way a browser does, or `next/navigation` (`usePathname`, `useSearchParams`, `useRouter`) throws outside Next.js App Router context.
**How to avoid:**
- Mock `next/navigation` (`usePathname`, `useSearchParams`, `useRouter`) with `vi.mock("next/navigation", ...)`.
- Mock `next/script` in `AnalyticsProvider` tests as a lightweight `<script data-testid={id} ... />` element so tests can deterministically assert whether `gtm-consent-default` and `gtm-loader` are mounted or omitted based on route (`/admin/*`), `isInternalTraffic`, `isAnalyticsEnabled()`, and `consent`.

### Pitfall 4: `useEffect` `isMounted` + `localStorage` in `CookieConsentBanner`
**What goes wrong:** `CookieConsentBanner` returns `null` until `useEffect` sets `isMounted = true` and reads `getStoredConsent()`.
**How to avoid:** Clear `window.localStorage.clear()` in `beforeEach` and use `screen.findBy...` or `waitFor` when asserting banner visibility.

### Pitfall 5: `frontend/package.json` `verify` Script Syntax on Windows/Linux
**What goes wrong:** Using PowerShell-specific syntax in `package.json` breaks cross-platform execution.
**How to avoid:** `npm` runs scripts via `cmd.exe` on Windows and `sh` on Linux, both of which support `&&`:
`"verify": "vitest run && tsc --noEmit && npm run lint"`.

---

## Code Examples

### Hybrid Vitest Config (`frontend/vitest.config.ts`)
```typescript
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const rootDir = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  resolve: {
    alias: {
      "@": rootDir,
    },
  },
  test: {
    environment: "node",
    include: ["lib/**/*.test.{ts,tsx}", "components/**/*.test.tsx"],
    globals: false,
  },
});
```

### Per-File `jsdom` Test Boilerplate (`globals: false`)
```tsx
// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});
```

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Node.js | Vitest, `tsc`, `eslint` | ✓ | `v22.23.4` | — |
| npm | Installing devDeps, running `verify` | ✓ | `10.9.9` | — |
| `PAGESPEED_API_KEY` | Automated PSI v5 API without rate limit | ✗ | — | Try unauthenticated PSI v5 API; fallback to guided manual collection on `pagespeed.web.dev` (`D-02`) |
| Production URL `https://empreganoix.com.br/` | Live CWV measurement (`PERF-01`) | External (Vercel) | — | If `429`/offline, human checkpoint with `pagespeed.web.dev` instructions |

---

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Vitest `^2.1.9` (`node` default + `@vitest-environment jsdom` per `.test.tsx` file) |
| Config file | `frontend/vitest.config.ts` |
| Quick run command | `cd frontend && npx vitest run <file>` |
| Full suite command | `cd frontend && npm run verify` (`vitest run && tsc --noEmit && npm run lint`) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PERF-01 | Comparativo CWV `/` e `/vagas/[id]` (Lab vs Campo, metas LCP/INP(TBT)/CLS) em `docs/performance-v1.8.md` | Measurement / Manual Fallback | PSI v5 API / `pagespeed.web.dev` | ❌ Wave 1 (`docs/performance-v1.8.md`) |
| PERF-02 | Envio tipado, sanitização PII, UTM, deduplicação unitária | Unit (Node) | `cd frontend && npx vitest run lib/analytics/` | ✅ Existing (12 files) |
| PERF-02 | `AnalyticsProvider`: SPA `page_view` dedup, `/admin/*` exclusion, consent reactivity, ad-blocker/disabled resilience | Component DOM (`jsdom`) | `cd frontend && npx vitest run lib/analytics/provider.test.tsx` | ❌ Wave 0 |
| PERF-02 | `CookieConsentBanner` + `CookiePreferencesModal`: accept / reject / revoke in DOM | Component DOM (`jsdom`) | `cd frontend && npx vitest run components/privacy/CookieConsentBanner.test.tsx` | ❌ Wave 0 |
| PERF-02 | `ChatWidget` (público): eventos sem PII/mensagens + fluxo busca/clique mesmo com consentimento negado | Component DOM (`jsdom`) | `cd frontend && npx vitest run components/board/chat/ChatWidget.test.tsx` | ❌ Wave 0 |
| PERF-02 | `ExtractForm` (admin): zero eventos de analytics público + fluxo de extração sem regressão | Component DOM (`jsdom`) | `cd frontend && npx vitest run components/admin/ExtractForm.test.tsx` | ❌ Wave 0 |
| PERF-02 | Gate consolidado (`vitest run && tsc --noEmit && npm run lint`) | Verification Gate | `cd frontend && npm run verify` | ❌ Wave 0 (`package.json` script) |

### Sampling Rate
- **Per task commit:** `cd frontend && npx vitest run <modified-test-file>`
- **Per wave merge:** `cd frontend && npm run verify`
- **Phase gate:** `npm run verify` green (0 test failures, 0 TS errors, 0 ESLint errors) + `docs/performance-v1.8.md` complete before `$gsd-verify-work`.

### Wave 0 Gaps
- [ ] Install `jsdom@^26.1.0`, `@testing-library/react@^16.3.3`, `@testing-library/jest-dom@^6.9.1`, `@types/react-dom@^19.1.0` in `frontend/package.json`
- [ ] Update `frontend/vitest.config.ts` `include` to `["lib/**/*.test.{ts,tsx}", "components/**/*.test.tsx"]`
- [ ] Add `"verify": "vitest run && tsc --noEmit && npm run lint"` to `frontend/package.json`
- [ ] Create DOM tests: `lib/analytics/provider.test.tsx`, `components/privacy/CookieConsentBanner.test.tsx`, `components/board/chat/ChatWidget.test.tsx`, `components/admin/ExtractForm.test.tsx`

---

## Security Domain

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | No | No auth changes in Phase 51 (admin routes mocked in tests) |
| V3 Session Management | No | Consent `localStorage` only (`nqu_consent_v1`) |
| V4 Access Control | Yes | Tests verify `/admin/*` and `TOKEN_KEY` sessions are excluded from public analytics/GTM |
| V5 Input Validation | Yes | Existing `sanitizer.ts` + new `ChatWidget` DOM tests assert no PII/prompts/messages leak to `dataLayer` |
| V6 Cryptography | No | No crypto in Phase 51 |

### Known Threat Patterns for Frontend Analytics & Testing
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| PII / prompt leakage via chatbot or search events | Information Disclosure | `ChatWidget.test.tsx` asserts `dataLayer` payloads never contain message text, prompts, AI responses, emails, or phones |
| Admin behavioral leakage to public GA4 | Information Disclosure | `provider.test.tsx` & `ExtractForm.test.tsx` assert `/admin/*` never mounts GTM or pushes to `dataLayer` |
| Tracking without consent (LGPD / Consent Mode v2) | Repudiation / Compliance | `CookieConsentBanner.test.tsx` & `provider.test.tsx` assert `gtm-loader` is never mounted until `consent === "granted"` |

---

## Sources

### Primary (HIGH confidence)
- Codebase inspection: `frontend/vitest.config.ts`, `frontend/package.json`, `frontend/tsconfig.json`, `frontend/lib/analytics/provider.tsx`, `frontend/lib/analytics/service.ts`, `frontend/lib/analytics/consent.ts`, `frontend/lib/analytics/internalTraffic.ts`, `frontend/components/privacy/CookieConsentBanner.tsx`, `frontend/components/privacy/CookiePreferencesModal.tsx`, `frontend/components/board/chat/ChatWidget.tsx`, `frontend/app/admin/paste/ExtractForm.tsx`, `docs/auditoria-v1.8.md` (Section 8).
- Live command verification (`2026-12-14`): `npm test` (29 files, 182 tests passing), `npx tsc --noEmit` (exit 0), `npm run lint` (exit 0, 0 errors, 16 warnings).
- npm registry verification (`npm view`): `jsdom@26.1.0`/`31.3.0`, `@testing-library/react@16.3.3`, `@testing-library/jest-dom@6.9.1`/`8.0.0`, `@types/react-dom@19.1.0`.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all package versions and peerDependencies verified directly against `frontend/package.json` and npm registry.
- Architecture & gaps: HIGH — all 29 existing test files and target React components inspected directly.
- Performance (`PERF-01`): HIGH — baseline in `docs/auditoria-v1.8.md` and `PAGESPEED_API_KEY=unset` verified; manual `pagespeed.web.dev` fallback path ready per `D-02`.

**Research date:** 2026-12-14
**Valid until:** 2027-01-13 (30 days)
