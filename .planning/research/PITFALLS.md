# Pitfalls Research — v1.8 Analytics, Observabilidade, SEO e Inteligência Comportamental

**Project:** EmpregaNoix
**Date:** 2026-12-06

---

## 1. Duplicate `page_view` Events
- **Cause:** Installing GA4 `gtag.js` directly AND GTM GA4 tag, OR enabling GA4 Enhanced Measurement "Page changes based on browser history events" alongside manual `trackPageView()` on Next.js `usePathname()`.
- **Prevention:** Use **only** GTM to load GA4; push a single normalized `page_view` event from `AnalyticsProvider` on route changes (or configure GTM History Change trigger exclusively, not both). Test in GTM Preview + Vitest.

## 2. Consent Mode v2 Race Condition
- **Cause:** Loading GTM before `gtag('consent', 'default', { ... 'denied' })` runs, causing initial tags/cookies to fire before consent is evaluated.
- **Prevention:** Inject `ConsentModeDefaults` inline `<script>` in `<head>` **strictly before** GTM script. In Basic Consent Mode, also ensure GTM tags have consent checks enabled and `AnalyticsService` respects `AnalyticsConsent.isGranted()`.

## 3. React 19 StrictMode & Re-render Double Counting (`job_view`)
- **Cause:** Calling `trackEvent('job_view', ...)` inside a `useEffect` without an instance/open-state guard fires twice in StrictMode or on unrelated parent re-renders.
- **Prevention:** Track the last viewed `job_id` + open transition in a `useRef` (reset on modal close) so `job_view` fires strictly once per modal open / page visit.

## 4. PII & Free-Text Leakage to GA4
- **Cause:** Sending raw search queries (`q`), full URLs with email/phone fragments, recruiter contacts, or chatbot message text/prompts to `dataLayer`.
- **Prevention:** Explicit allowlist per event in `AnalyticsEventMap`; `sanitize.ts` strips emails, phone patterns, query params containing sensitive keys, and truncates strings to `<= 100` chars. Chatbot events **never** include user text, prompts, or AI replies.

## 5. Admin / Dev / Preview / Test Traffic Pollution
- **Cause:** Running GTM in `next dev`, Vercel preview deployments, Playwright/Vitest runs, or while the master admin is logged in / browsing `/admin/*`.
- **Prevention:** Gate GTM + `AnalyticsService` on `NEXT_PUBLIC_ANALYTICS_ENABLED === "true"`, exclude `NODE_ENV !== "production"` (unless explicitly enabled for staging), block all `/admin*` routes, and suppress tracking when admin auth state is present. Document GA4 Internal Traffic filter as an additional layer.

## 6. Google `JobPosting` Policy Violations
- **Cause:** Adding `JobPosting` JSON-LD to listing pages (`/`), inventing `baseSalary` or `hiringOrganization` when unknown, or keeping expired jobs indexable.
- **Prevention:** Only emit `JobPosting` on individual job detail pages (`/vagas/[id]`), map **only** verified fields from the job record, omit `baseSalary` when `"A combinar"`/missing, set `validThrough` to `expires_at`, and return 404/410 for expired/deleted jobs.

## 7. Core Web Vitals Degradation (LCP / INP / CLS)
- **Cause:** Synchronous third-party scripts blocking render or ConsentBanner causing layout shift (`CLS > 0.1`) at the top of the page.
- **Prevention:** Load GTM asynchronously (`afterInteractive`), render `ConsentBanner` as a fixed/floating bottom overlay (`position: fixed`) with reserved dimensions so it never shifts page content (`CLS = 0`), and run PageSpeed Insights before and after.
