# Technology Stack Research — v1.8 Analytics, Observabilidade, SEO e Inteligência Comportamental

**Project:** EmpregaNoix (`frontend/` Next.js 16.4.6 App Router, React 19.1.1, TypeScript 5.9.2, Tailwind 4.3.3, Vitest 2.1.9)
**Date:** 2026-12-06
**Constraint:** Zero paid services; zero unnecessary dependencies; GTM as single tag orchestrator.

---

## 1. GTM + GA4 + Consent Mode v2 (Frontend)

| Need | Recommended Approach | Why / Notes |
|------|----------------------|-------------|
| GTM Container Loader | Native `next/script` (`afterInteractive`) or inline `<head>` script in `RootLayout` (only when `NEXT_PUBLIC_ANALYTICS_ENABLED === "true"` and `NEXT_PUBLIC_GTM_ID` is valid `GTM-*`) | No extra npm package needed (avoids `@next/third-parties` version coupling with Next 16.4.6 and gives full control over Consent Mode v2 script ordering & admin/dev exclusion). |
| Consent Mode v2 (Basic) | Inline `<script id="google-consent-mode">` **before** GTM script in `frontend/app/layout.tsx`, initializing `window.dataLayer` and `gtag('consent', 'default', { ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'denied', wait_for_update: 500 })` | Guarantees `default denied` is registered before GTM initializes. In Basic Consent Mode, GTM tags are blocked by consent settings until `gtag('consent', 'update', { analytics_storage: 'granted', ... })`. |
| GA4 | Configured **inside GTM** (Google Tag with Measurement ID `G-XXXXXXX`), NOT via a separate `gtag/js` script in Next.js | Prevents duplicate `page_view` and double-counting. |
| Typed Analytics Layer | Pure TypeScript modules in `frontend/lib/analytics/` (`AnalyticsEventMap`, `AnalyticsConsent`, `AnalyticsService`, `trackEvent`, `trackPageView`) + React `AnalyticsProvider` | Zero runtime dependencies, 100% unit-testable in Vitest, SSR-safe (`typeof window !== 'undefined'`), ad-blocker-safe. |

## 2. Environment Variables (`.env.example`)

- `NEXT_PUBLIC_GTM_ID=""` (e.g. `GTM-XXXXXXX`, public container ID)
- `NEXT_PUBLIC_ANALYTICS_ENABLED="false"` (explicit global kill-switch; disabled in dev/test by default)
- `NEXT_PUBLIC_SITE_URL="https://empreganoix.com.br"` (already used in `frontend/app/(public)/layout.tsx`; used for canonicals, `sitemap.xml`, `robots.txt`, Open Graph)

No private keys, service accounts, or GA4 Measurement Protocol secrets are exposed in the frontend.

## 3. SEO & Structured Data (Next.js 16 App Router Built-ins)

| Feature | Native Next.js 16 API | Notes |
|---------|-----------------------|-------|
| `sitemap.xml` | `frontend/app/sitemap.ts` (`MetadataRoute.Sitemap`) | Dynamically lists public static routes (`/`, `/privacidade`, `/termos-de-uso`, `/doacoes`) and active published job URLs (if `/vagas/[id]` is added). Excludes `/admin/*`. |
| `robots.txt` | `frontend/app/robots.ts` (`MetadataRoute.Robots`) | Allows `/`, disallows `/admin/` and `/api/` (note: `robots.txt` is crawler guidance only, never a security boundary). Points to `${SITE_URL}/sitemap.xml`. |
| Metadata & Open Graph | `Metadata` / `generateMetadata()` in App Router pages | Dynamic canonical URLs (`alternates.canonical`), Open Graph, Twitter cards. |
| `Schema.org JobPosting` | Native `<script type="application/ld+json">` in individual job page | Zero dependencies. Only emitted on individual job detail pages for active jobs with required fields (`title`, `description`, `datePosted`, `hiringOrganization`, `jobLocation`/`jobLocationType`). |

## 4. External Free Google Tools (No Code Packages)

- **Google Tag Manager (Web container)** — Tag & trigger orchestration, Consent Overview enabled.
- **Google Analytics 4 (Web data stream)** — Behavioral analytics, Enhanced Measurement (disable duplicate History change if SPA `trackPageView` is pushed manually), Key Events (`job_apply_click`), Custom Dimensions.
- **Google Search Console** — Domain/URL-prefix verification, sitemap submission, indexing & Core Web Vitals field monitoring.
- **Google Looker Studio** — Official free GA4 + Search Console connectors consuming registered metrics/dimensions.
- **Google PageSpeed Insights** — Before/after lab & field Core Web Vitals (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`).

## 5. Testing

- Existing **Vitest `2.1.9`** (`frontend/package.json`) — test `AnalyticsService`, `AnalyticsConsent`, `AnalyticsEventMap`, PII/query sanitization, admin/dev exclusion, ad-blocker resilience, `sitemap.ts`/`robots.ts`, and `JobPosting` JSON-LD builder.
