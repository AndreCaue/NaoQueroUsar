# Features Research — v1.8 Analytics, Observabilidade, SEO e Inteligência Comportamental

**Project:** EmpregaNoix
**Date:** 2026-12-06

---

## 1. Google Consent Mode v2 (Basic) & LGPD

- **4 required signals:** `analytics_storage`, `ad_storage`, `ad_user_data`, `ad_personalization`.
- **Default state:** All 4 set to `'denied'` before GTM loads.
- **Basic Mode behavior:** Analytics tags in GTM are blocked from firing until the user explicitly grants `analytics_storage: 'granted'`. Advertising signals (`ad_storage`, `ad_user_data`, `ad_personalization`) remain `'denied'` (no remarketing/ad tracking in EmpregaNoix).
- **User controls:**
  - Responsive banner with equal prominence for "Aceitar" and "Rejeitar" (no dark patterns).
  - Persistent preference (e.g., `localStorage` + versioned consent key).
  - Footer/Privacy link ("Gerenciar cookies") to reopen preferences and revoke/update consent anytime (`gtag('consent', 'update', ...)`).
  - Essential site functionality (job browsing, search, contact reveal Turnstile, public chatbot) works identically regardless of consent choice.

## 2. GA4 Event Taxonomy & Limits

**GA4 Official Limits (Standard Property):**
- Max **25 parameters** per event; parameter name max **40 chars** (`[a-zA-Z][a-zA-Z0-9_]*`); parameter value max **100 chars**.
- Max **50 event-scoped custom dimensions** and **50 custom metrics** per property.
- Avoid high-cardinality dimensions (e.g., raw free-text search queries, full URLs with tokens, timestamps).

**Job Board Events (adapted to actual EmpregaNoix features):**
- `job_view` — fired once per unique job detail view per modal/page open (deduped against React re-renders/StrictMode).
- `job_search` — search execution with sanitized metadata (`results_count`, `has_query`, `filter_type`, `source_context`), **never** raw unsanitized PII/free-text queries.
- `filter_applied` — city/sort filter changes (`filter_type`, `job_city`, `source_context`).
- `job_apply_click` — **Key Event** in GA4; fired when user clicks an application/contact action (`application_method`, `job_id`, `job_city`, `work_model`, `source_context`). Never labeled as a confirmed hire/completed application.
- `whatsapp_click` / `email_click` — specific contact channel click (`job_id`, `job_city`, `source_context`), never sending phone numbers or emails.
- `job_share` — share button click (if present or added on job detail).
- `job_favorite` — only if favorite feature exists in UI (audit in Phase 1; do not invent unused UI unless planned).
- `search_no_results` — board search returns 0 results (`filter_type`, `job_city`, `results_count: 0`, `source_context`).

**Public Chatbot Events (zero message content, zero prompts, zero AI responses, zero PII):**
- `chatbot_open`
- `chatbot_message_sent` (metadata only: e.g. `turn_count`, `source_context`)
- `chatbot_results_returned` (`results_count`, `exact_count`, `approximate_count`, `latency_ms`)
- `chatbot_job_click` (`job_id`, `job_city`, `work_model`, `bucket_type`, `source_context`)
- `chatbot_no_results` (`latency_ms`)
- `chatbot_error` (`error_type`, `latency_ms`)

**Admin Chatbot:** Completely excluded from public analytics.

## 3. UTM Attribution & Campaigns

- Standard UTM params: `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term` for Instagram, Facebook, WhatsApp, Google, and shared links.
- **Critical rule:** Never append `utm_*` to internal navigation links (prevents session/source overwrite in GA4).
- GA4 preserves campaign attribution across SPA navigation automatically when `page_location` is not stripped of initial landing UTMs or when GTM/GA4 handles session attribution natively.

## 4. SEO & Google JobPosting Structured Data

- **Listing pages (`/`):** Must NOT have `JobPosting` schema (Google spam policy).
- **Individual job pages (`/vagas/[id]`):** Currently jobs open in `JobDetailDialog` modal on `/`. Phase 1 audit + Phase 6 SEO should evaluate/implement dedicated SSR `/vagas/[id]` pages with:
  - `Schema.org/JobPosting` JSON-LD using **only real data** (`title`, `description`, `datePosted`, `hiringOrganization` if known or honest aggregator policy check, `jobLocation` or `jobLocationType: "TELECOMMUTE"` for Remoto, `validThrough` = `expires_at`). Never invent salaries, companies, or dates.
  - Expired/non-existent jobs return HTTP `404` / `410` (or `noindex`) so Google does not index expired listings.
- **Technical SEO:** `sitemap.xml`, `robots.txt` (disallow `/admin`), canonical URLs, Open Graph, mobile-friendliness.

## 5. Looker Studio Specification

- Native free **GA4** + **Google Search Console** connectors.
- 5 dashboard sections: **Visão geral**, **Aquisição**, **Vagas**, **Inteligência artificial**, **SEO**.
- Document exact custom dimensions to register in GA4 and remember **Refresh fields** in Looker Studio after registering new dimensions.
