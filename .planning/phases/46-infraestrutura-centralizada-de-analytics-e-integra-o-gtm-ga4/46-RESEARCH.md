# Phase 46: Infraestrutura Centralizada de Analytics e Integração GTM/GA4 — Research

**Researched:** 2026-12-07
**Domain:** Centralized Analytics Layer, Google Tag Manager (GTM) + GA4 Integration, Next.js 16 App Router SPA Navigation, PII Sanitization
**Confidence:** HIGH (all codebase paths, Next.js 16 / React 19 / Vitest 2.1 constraints verified directly)

<user_constraints>
## User Constraints (from 46-CONTEXT.md)

### Locked Decisions
- **D-01:** `trackEvent` e `trackPageView` devem utilizar `try/catch` global com no-op silencioso em produção quando o GTM estiver bloqueado por ad-blocker ou com analytics desativado (`NEXT_PUBLIC_ANALYTICS_ENABLED=false`), evitando quebrar a UI ou poluir o console do usuário final.
- **D-02:** O `AnalyticsService` deve garantir a inicialização segura do array global `window.dataLayer = window.dataLayer || []` antes de realizar o `.push()`, prevenindo a perda de eventos disparados antes ou durante a hidratação inicial do React.
- **D-03:** O sanitizador PII (ANLY-04) deve aplicar fallback seguro com valores neutros (ex: `[sanitized]` / `[invalid_url]`) em caso de strings malformadas ou falha no parser de URLs, sem interromper ou cancelar o disparo do evento.
- **D-04:** Em ambiente de desenvolvimento (`NODE_ENV === 'development'`), os eventos sanitizados disparados via `trackEvent` / `trackPageView` serão exibidos no console através de `console.debug` formatado com a tag `[Analytics]`.

### Claude's Discretion
- Organização interna dos arquivos da camada em `frontend/lib/analytics/` (`provider.tsx`, `service.ts`, `types.ts`, `sanitizer.ts`).
- Estrutura exata de regex e parsers auxiliares do sanitizador de PII (garantindo remoção de e-mail, telefone BR, tokens e truncamento em 100 caracteres).

### Specific Ideas (from 46-CONTEXT.md)
- Garantir que NENHUMA chamada direta a `window.dataLayer.push` exista fora do `AnalyticsService` centralizado.
- Garantir truncamento estrito de valores de parâmetros em 100 caracteres por causa do limite do GA4.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<architectural_responsibility_map>
## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Env var parsing (`NEXT_PUBLIC_GTM_ID`, `NEXT_PUBLIC_ANALYTICS_ENABLED`) | Frontend Server & Browser (`lib/publicEnv.ts`) | — | Next.js inlines `NEXT_PUBLIC_*` at build time via static `process.env.NEXT_PUBLIC_*` access |
| GTM Container Script Loading | Browser/Client (`AnalyticsProvider` via `next/script`) | Frontend Root Layout (`app/layout.tsx`) | `strategy="afterInteractive"` loads GTM asynchronously without blocking FCP/LCP |
| SPA Page View Tracking | Browser/Client (`AnalyticsProvider` with `usePathname` + `useSearchParams`) | — | App Router client navigation does not reload the document; requires hook-based route listener wrapped in `<Suspense>` |
| Event Dispatch & `dataLayer` Guard | Browser/Client (`AnalyticsService`) | — | Single point of contact for `window.dataLayer.push`, SSR-safe (`typeof window !== "undefined"`), global `try/catch` |
| PII & URL Sanitization | Browser/Client (`lib/analytics/sanitizer.ts`) | — | Pure functions run synchronously inside `AnalyticsService` before any `.push()` |
</architectural_responsibility_map>

<research_summary>
## Summary

Phase 46 establishes the foundational, centralized analytics infrastructure for EmpregaNoix (`ANLY-01`..`ANLY-04`). Currently, `frontend/` has zero analytics, GTM, or `dataLayer` code (`[VERIFIED: docs/auditoria-v1.8.md, grep]`). The frontend runs Next.js `16.4.6` with React `19.1.1`, TypeScript `5.9.2`, and Vitest `2.1.9` (`environment: "node"`, matching `lib/**/*.test.ts`). `@next/third-parties` is not installed (`[VERIFIED: frontend/package.json]`).

Using a native `next/script` (`strategy="afterInteractive"`) loader inside a dedicated `'use client'` `AnalyticsProvider` (mounted in `frontend/app/layout.tsx`) is cleaner, lighter, and gives us full control over `NEXT_PUBLIC_ANALYTICS_ENABLED`, `NEXT_PUBLIC_GTM_ID` validation, `/admin` path exclusion readiness, and future Phase 47 Consent Mode v2 integration without adding an extra npm dependency.

**Primary recommendation:** Build a modular, dependency-free `frontend/lib/analytics/` layer (`types.ts`, `sanitizer.ts`, `service.ts`, `provider.tsx`, `index.ts`) backed by `publicEnv.ts` helpers, wired once into `frontend/app/layout.tsx`, and covered by comprehensive Vitest unit + contract tests.
</research_summary>

<standard_stack>
## Standard Stack

### Core (Existing in `frontend/package.json`)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `next` | `16.4.6` | App Router, `next/script`, `usePathname`, `useSearchParams` | Already installed; `next/script` handles async non-blocking GTM injection natively |
| `react` | `19.1.1` | `Suspense`, `useEffect`, `useRef` | Already installed; `Suspense` required around `useSearchParams()` in App Router |
| `typescript` | `5.9.2` | Strict event/parameter typing (`AnalyticsEventMap`) | Already installed |
| `vitest` | `^2.1.9` | Unit & contract testing (`lib/**/*.test.ts`) | Already installed and configured in `frontend/vitest.config.ts` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Native `next/script` GTM loader | `@next/third-parties/google` | Adding `@next/third-parties` introduces a new dependency and makes conditional disabling (`NEXT_PUBLIC_ANALYTICS_ENABLED=false`), `/admin` suppression, and Consent Mode v2 ordering less explicit. Native `next/script` is zero-dependency and standard. |
</standard_stack>

<architecture_patterns>
## Architecture Patterns

### Recommended Project Structure
```text
frontend/
├── lib/
│   ├── publicEnv.ts                  # Add parseGtmId, getGtmId, parseAnalyticsEnabled, isAnalyticsEnabled
│   └── analytics/
│       ├── types.ts                  # AnalyticsEventMap, AnalyticsConsent, EventPayload types
│       ├── sanitizer.ts              # Pure PII + URL + 100-char truncation sanitizer
│       ├── service.ts                # AnalyticsService singleton + trackEvent + trackPageView
│       ├── provider.tsx              # 'use client' AnalyticsProvider (GTM script + SPA page_view)
│       ├── index.ts                  # Barrel exports for consumers
│       ├── sanitizer.test.ts         # Unit tests for ANLY-04 & D-03
│       ├── service.test.ts           # Unit tests for ANLY-01, ANLY-03, D-01, D-02, D-04
│       └── contract.test.ts          # Static contract tests (no direct dataLayer outside service, env vars, layout wiring)
├── app/
│   └── layout.tsx                    # Wrap {children} with <AnalyticsProvider>
└── .env.example                      # Document NEXT_PUBLIC_GTM_ID and NEXT_PUBLIC_ANALYTICS_ENABLED
```

### Pattern 1: Environment Variable Parsing (`frontend/lib/publicEnv.ts`)
- Follow the exact existing pattern of `parseAdsEnabled` / `isAdsEnabled`:
  - **Static property access** (`process.env.NEXT_PUBLIC_GTM_ID`, `process.env.NEXT_PUBLIC_ANALYTICS_ENABLED`) is mandatory in Next.js so client bundles inline the values at build time.
  - `parseGtmId(value: string | undefined): string | null`: trims whitespace and validates `/^GTM-[A-Z0-9]+$/i`. Returns `null` if absent, empty, or invalid (prevents injecting broken/arbitrary scripts).
  - `parseAnalyticsEnabled(value: string | undefined): boolean`: returns `false` for `false`, `0`, `off`, `no`, `disabled` (case-insensitive, trimmed). Defaults to `true` when absent/empty, **while actual GTM script injection also requires `getGtmId() !== null`**. This ensures local dev without a GTM ID never loads GTM, while `NEXT_PUBLIC_ANALYTICS_ENABLED=false` explicitly kills all analytics even if a GTM ID is configured.

### Pattern 2: Typed Event Layer & Centralized `AnalyticsService` (`ANLY-01`, `D-01`, `D-02`, `D-04`)
- `types.ts`:
  - `AnalyticsConsentStatus = "granted" | "denied"`
  - `AnalyticsConsent`: `{ analytics_storage: AnalyticsConsentStatus; ad_storage: AnalyticsConsentStatus; ad_user_data: AnalyticsConsentStatus; ad_personalization: AnalyticsConsentStatus }` (ready for Phase 47 Consent Mode v2).
  - `AnalyticsEventMap`: typed map containing `page_view` (`{ page_path: string; page_title?: string; page_location?: string }`) and extensible/typed structure for downstream Phase 48/49 events (`job_view`, `job_search`, `filter_applied`, `job_apply_click`, `whatsapp_click`, `email_click`, `search_no_results`, `chatbot_open`, `chatbot_message_sent`, `chatbot_results_returned`, `chatbot_job_click`, `chatbot_no_results`, `chatbot_error`) or typed generic parameter values (`string | number | boolean`).
- `service.ts`:
  - Only module in the entire codebase allowed to access `window.dataLayer`.
  - SSR guard: `if (typeof window === "undefined") return;`
  - Global `try { ... } catch { /* silent no-op in prod (D-01) */ }`.
  - Enabled check: `if (!isAnalyticsEnabled()) return;` (silent no-op when disabled).
  - Safe initialization (`D-02`): `window.dataLayer = window.dataLayer || [];` before `.push(...)`.
  - Sanitizes all parameters via `sanitizeEventParams(params)` before pushing `{ event: eventName, ...sanitizedParams }`.
  - Dev logging (`D-04`): if `process.env.NODE_ENV === "development"`, emit `console.debug("[Analytics]", payload)`.

### Pattern 3: PII & URL Sanitizer (`ANLY-04`, `D-03`)
- GA4 enforces a **100-character limit** on event parameter values.
- `sanitizeString(value: string): string`:
  - Replaces emails (`/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g`) with `[sanitized]`.
  - Replaces Brazilian phone numbers (`/(?:\+?55\s?)?(?:\(?\d{2}\)?\s?)?(?:9\d{4}|\d{4})[-.\s]?\d{4}\b/g`) with `[sanitized]`.
  - Replaces Brazilian CPF/CNPJ (`/\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b/g`, `/\b\d{2}\.?\d{3}\.?\d{3}\/?\d{4}-?\d{2}\b/g`) with `[sanitized]`.
  - Replaces JWTs (`/\beyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b/g`), Bearer tokens (`/\bBearer\s+[A-Za-z0-9._-]+\b/gi`), and inline secret/token key-value pairs (`/\b(?:token|auth|secret|password|senha|api_?key|access_token)=[^\s&]+/gi`) with `[sanitized]`.
  - Truncates output to `MAX_PARAM_LENGTH = 100` (`result.slice(0, 100)`).
  - Wrapped in `try/catch` returning `"[sanitized]"` on any unexpected failure (`D-03`).
- `sanitizeUrl(rawUrl: string): string`:
  - Parses using `new URL(rawUrl, "https://empreganoix.com.br")` (handles both relative paths like `/?q=dev` and full URLs).
  - Strips hash fragments (`parsed.hash = ""`) to avoid leaking OAuth/session fragments.
  - Filters `searchParams`: strips known sensitive keys (`token`, `access_token`, `auth`, `key`, `api_key`, `secret`, `password`, `senha`, `email`, `e-mail`, `phone`, `telefone`, `tel`, `whatsapp`, `cpf`, `cnpj`, `code`, `session`) and sanitizes remaining parameter values with `sanitizeString`.
  - Returns normalized path + query (or origin + path + query for external/full URLs), truncated to 100 chars.
  - If `rawUrl` is empty/whitespace or `new URL` throws or protocol is unsafe (`javascript:`, `data:`), returns `"[invalid_url]"` (`D-03`).

### Pattern 4: Non-Blocking GTM & SPA Navigation (`ANLY-02`, `ANLY-03`)
- `AnalyticsProvider` (`'use client'`):
  - Uses `usePathname()` and `useSearchParams()` inside a child component wrapped in `<Suspense fallback={null}>` so Next.js 16 App Router static/SSR rendering is never de-opted.
  - Deduplicates `trackPageView` using a `useRef<string | null>(null)` tracking the last sent URL (`pathname + search`) so React 19 StrictMode double-effects in development do not emit duplicate `page_view` pushes for the same URL.
  - Injects GTM via `next/script` (`id="gtm-loader"`, `strategy="afterInteractive"`) **only** when `isAnalyticsEnabled()` is `true` AND `gtmId` is valid AND `!pathname?.startsWith("/admin")`.
  - Note: Phase 47 (`PRIV-01`, `PRIV-04`) will build on this exact injection point to add Consent Mode v2 default `'denied'` before GTM and full admin/auth session exclusion.

### Common Pitfalls to Avoid
1. **Dynamic `process.env[key]` in Next.js client bundles:** Fails to inline `NEXT_PUBLIC_*` vars. Always use `process.env.NEXT_PUBLIC_GTM_ID` and `process.env.NEXT_PUBLIC_ANALYTICS_ENABLED` directly.
2. **`useSearchParams()` without `<Suspense>`:** Causes `next build` errors on static/public routes (`/doacoes`, `/privacidade`, `/termos-de-uso`). Always wrap the tracker child in `<Suspense fallback={null}>`.
3. **Vitest `environment: "node"`:** `window` and `document` do not exist by default in Node Vitest. Tests for `AnalyticsService` must stub `globalThis.window` (e.g. `vi.stubGlobal("window", { dataLayer: [] })`) and restore with `vi.unstubAllGlobals()` in `afterEach`.
4. **Regex `lastIndex` bug:** Never share stateful `/g` regex instances across calls without resetting or creating inside function / using `.replace(REGEX, ...)` (`.replace` resets `lastIndex`, whereas `.test` with `/g` mutates `lastIndex`).
</architecture_patterns>

<validation_architecture>
## Validation Architecture

### Test Infrastructure
| Property | Value |
|----------|-------|
| **Framework** | Vitest `^2.1.9` |
| **Config file** | `frontend/vitest.config.ts` (`environment: "node"`, `include: ["lib/**/*.test.ts"]`, `globals: false`) |
| **Quick run command** | `cd frontend && npx vitest run lib/analytics/ lib/publicEnv.test.ts` |
| **Full suite command** | `cd frontend && npm test` |
| **Typecheck & Build command** | `cd frontend && npm run build` |
| **Estimated runtime** | ~3–5 seconds (unit tests), ~20–30 seconds (build) |

### Phase 46 Verification Strategy (Nyquist)
| Check | Method | Pass Criterion |
|-------|--------|----------------|
| Env helpers (`ANLY-02`) | `frontend/lib/publicEnv.test.ts` | `parseGtmId` validates `GTM-*` and rejects invalid; `parseAnalyticsEnabled` handles flags cleanly; `.env.example` documents both vars |
| PII & URL Sanitizer (`ANLY-04`, `D-03`) | `frontend/lib/analytics/sanitizer.test.ts` | Strips emails, BR phones, CPF/CNPJ, JWT/Bearer/token query params, truncates >100 chars, returns `[invalid_url]`/`[sanitized]` on malformed input |
| `AnalyticsService` (`ANLY-01`, `ANLY-03`, `D-01`, `D-02`, `D-04`) | `frontend/lib/analytics/service.test.ts` | Initializes `window.dataLayer`, sanitizes before push, handles SSR (`window` undefined), silent no-op when disabled or when `dataLayer.push` throws, `console.debug("[Analytics]", ...)` in development |
| Architecture & Layout Contracts (`ANLY-01`, `ANLY-02`, `ANLY-03`) | `frontend/lib/analytics/contract.test.ts` | Zero direct `dataLayer` references outside `lib/analytics/service.ts`; `app/layout.tsx` mounts `AnalyticsProvider`; `provider.tsx` uses `Suspense` + `usePathname` + `useSearchParams` + `afterInteractive` |
| Full Suite & Production Build | `cd frontend && npm test && npm run build` | All existing + new Vitest tests pass; Next.js 16 production build succeeds with zero TypeScript/Suspense errors |
</validation_architecture>

---

## RESEARCH COMPLETE

Summary ready for `gsd-planner` and `46-VALIDATION.md` generation.
