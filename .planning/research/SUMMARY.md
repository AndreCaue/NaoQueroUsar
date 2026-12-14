# Research Summary — v1.8 Analytics, Observabilidade, SEO e Inteligência Comportamental

**Project:** EmpregaNoix
**Date:** 2026-12-06
**Synthesized from:** `STACK.md`, `FEATURES.md`, `ARCHITECTURE.md`, `PITFALLS.md`

---

## Key Decisions & Findings

1. **Zero New Paid Tools or Heavy Packages:**
   - Native `next/script` + inline Consent Mode v2 default script in `frontend/app/layout.tsx` avoids unnecessary third-party wrapper dependencies and guarantees script ordering (`default denied` before GTM).
   - Native Next.js 16 App Router APIs (`app/sitemap.ts`, `app/robots.ts`, `Metadata`, JSON-LD `<script>`) cover technical SEO without extra packages.
   - Existing `Vitest 2.1.9` covers unit/contract tests for analytics, consent, sanitization, and SEO builders.

2. **Centralized Analytics Layer (`frontend/lib/analytics/`):**
   - `AnalyticsProvider`, `AnalyticsService`, `AnalyticsEventMap`, `AnalyticsConsent`, `trackEvent`, `trackPageView`.
   - Single point of `dataLayer` integration; GTM orchestrates GA4 (no duplicate `gtag.js`).
   - SSR-safe, ad-blocker-safe, disabled in dev/test and on `/admin/*` routes or authenticated admin sessions.

3. **LGPD & Google Consent Mode v2 (Basic):**
   - All 4 Consent Mode v2 signals default to `'denied'` before GTM loads.
   - Responsive dark/light-compatible banner with equal "Aceitar" / "Rejeitar" options, persistent storage, and footer/privacy link to change/revoke preferences later.
   - Advertising/remarketing signals stay `'denied'`; zero PII, zero search free-text, zero chatbot message/prompt content sent to GA4.

4. **SEO & `JobPosting` Gap Identified:**
   - Currently, jobs only open in a modal (`JobDetailDialog`) on `/`. To support `Schema.org/JobPosting`, shareable canonical job URLs, and Google Search Console indexing without violating Google's "no JobPosting on listing pages" rule, Phase 45 audit & Phase 50 SEO should evaluate/implement dedicated `/vagas/[id]` SSR pages (returning 404/410 for expired jobs).

5. **Watch Out For:**
   - Duplicate `page_view` (disable GA4 Enhanced Measurement history change if pushing manual SPA `page_view`, or vice versa).
   - React 19 StrictMode double-firing `job_view` (guard with ref per modal open).
   - Looker Studio requiring **Refresh fields** after registering GA4 custom dimensions.
   - `ConsentBanner` must be `position: fixed` to avoid CLS (`<= 0.1`).
