# Architecture Research — v1.8 Analytics, Observabilidade, SEO e Inteligência Comportamental

**Project:** EmpregaNoix (`frontend/` Next.js 16.4.6 App Router)
**Date:** 2026-12-06

---

## 1. Existing App Router Layout & Boundaries

- `frontend/app/layout.tsx`: Root layout (`<html lang="pt-BR" className="dark"><body>{children}</body></html>`). Minimal, wraps both `(public)` and `admin`.
- `frontend/app/(public)/layout.tsx`: Public layout with `metadata`, header (`Doações`), `<main>`, footer (`Privacidade`, `Termos de Uso`).
- `frontend/app/admin/layout.tsx`: Admin layout wrapping `/admin`, `/admin/login`, `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes`.
- `frontend/components/board/`: Public board UI (`BoardToolbar.tsx`, `JobGrid.tsx`, `JobCard.tsx`, `JobDetailDialog.tsx`, `RevealContact.tsx`, `SortDropdown.tsx`, `Pagination.tsx`, `ReportJobDialog.tsx`, `chat/*`).

## 2. Centralized Analytics Architecture (`frontend/lib/analytics/`)

```
frontend/lib/analytics/
  types.ts              # AnalyticsEventMap, EventPayload<K>, ConsentState
  consent.ts            # AnalyticsConsent (read/write/subscribe, Consent Mode v2 default/update)
  sanitize.ts           # Strip PII, emails, phones, tokens from URLs/params; enforce 100-char limit
  service.ts            # AnalyticsService (init, trackEvent, trackPageView, env/admin/test guards, dedupe)
  index.ts              # Public exports: trackEvent, trackPageView, AnalyticsConsent, etc.
frontend/components/analytics/
  AnalyticsProvider.tsx # Client provider: SPA route page_view, consent state, admin route exclusion
  ConsentBanner.tsx     # Responsive LGPD banner (Aceitar / Rejeitar) + preference modal trigger
  GtmScripts.tsx        # Consent default script + GTM loader (only when enabled & non-admin)
```

### Key Architectural Guarantees
1. **No direct `window.dataLayer.push` in UI components:** All components call `trackEvent(name, params)` from `AnalyticsService`.
2. **Environment & Exclusion Guards:**
   - Disabled when `NEXT_PUBLIC_ANALYTICS_ENABLED !== "true"` or `NEXT_PUBLIC_GTM_ID` is missing/invalid.
   - Disabled in `NODE_ENV === "test"` or `process.env.NODE_ENV === "development"` (unless explicitly overridden in isolated unit tests).
   - Disabled on `/admin` and `/admin/*` routes, and when an authenticated admin session token is detected in storage/cookie.
3. **Consent Mode v2 Basic Ordering:**
   - `ConsentModeDefaults` script runs synchronously in `<head>` before GTM `<Script>`.
   - If user has not consented (`analytics_storage: 'denied'`), `AnalyticsService` does not push behavioral events (or GTM blocks tags via Consent Overview) and `ConsentBanner` prompts non-intrusively.
4. **Ad-Blocker & SSR Resilience:**
   - All `window` / `dataLayer` / `localStorage` access guarded with `typeof window !== "undefined"` and `try/catch`.
   - Never blocks rendering or throws if GTM script fails to load.
5. **SPA Navigation & Dedupe:**
   - `AnalyticsProvider` listens to `usePathname()` (ignoring `/admin/*`) and fires `trackPageView` once per route change (sanitized path, preserving UTM on initial entry, no duplicate firing on mount + pathname effect).
   - `job_view` uses a per-open ref/guard in `JobDetailDialog` (and page-level guard if `/vagas/[id]` is added) so React 19 StrictMode / state updates never double-count.

## 3. Suggested Build Order (8 Phases from Phase 45)

1. **Phase 45:** Technical audit & baseline (codebase, routes, privacy, SEO, baseline PageSpeed).
2. **Phase 46:** Centralized analytics layer + GTM/GA4 integration + env config.
3. **Phase 47:** LGPD privacy policy update, Consent Mode v2 Basic banner/preferences, internal/admin traffic exclusion.
4. **Phase 48:** Public job board behavioral events (`job_view`, `job_search`, `filter_applied`, `job_apply_click`, `whatsapp_click`, `email_click`, `job_share`, `search_no_results`).
5. **Phase 49:** Public chatbot instrumentation & UTM campaign attribution/documentation.
6. **Phase 50:** Technical SEO (`sitemap.xml`, `robots.txt`, canonicals, Open Graph, `/vagas/[id]` + `Schema.org JobPosting`, Search Console docs).
7. **Phase 51:** Performance comparison (LCP/INP/CLS) & comprehensive Vitest suite (consent, dedupe, exclusion, PII, ad-blocker, no regressions).
8. **Phase 52:** Documentation (`docs/analytics-setup.md`), importable GTM container template, Looker Studio spec, and final validation checklist.
