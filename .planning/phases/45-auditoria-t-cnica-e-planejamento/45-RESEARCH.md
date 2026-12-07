# Phase 45: Auditoria Técnica e Planejamento — Research

**Researched:** 2026-12-07
**Domain:** Technical architecture audit & Core Web Vitals baseline (Next.js 16 App Router + FastAPI + PageSpeed Insights)
**Confidence:** HIGH (all codebase paths, contracts, and PSI API behavior verified directly)

## User Constraints

> Copied verbatim from `45-CONTEXT.md`.

### Implementation Decisions

#### Destino e formato da auditoria
- **D-01:** O documento final da auditoria técnica e do baseline de performance será salvo em `docs/` no repositório (ex: `docs/auditoria-v1.8.md`), versionado junto aos demais documentos (`docs/DEPLOY.md`, `docs/TESTING-DB.md`).
- **D-02:** Auditoria técnica e baseline de Core Web Vitals serão consolidados em um único documento (`docs/auditoria-v1.8.md`) para consulta rápida nas Fases 46–52.
- **D-03:** O inventário técnico terá nível completo com o papel de cada item: listará todas as rotas públicas e `/admin/*`, componentes do board e dos chatbots, libs/serviços, variáveis de ambiente e pontos exatos de injeção para as Fases 46–50.

#### Baseline de Core Web Vitals
- **D-04:** O baseline de Core Web Vitals (LCP, INP, CLS, FCP, TTFB) será coletado no ambiente de **produção** (URL pública na Vercel via PageSpeed Insights), garantindo comparativo justo na Fase 51.
- **D-05:** O baseline cobrirá a rota **Home (`/`)** em **Mobile e Desktop**.
- **D-06:** A coleta será feita via API do PageSpeed Insights (ou coleta manual assistida); caso não haja volume suficiente para dados de campo (CrUX), o documento deve registrar explicitamente "dados de campo indisponíveis (CrUX)" junto aos dados de laboratório, com data e metodologia.

#### Decisão `/vagas/[id]` vs modal
- **D-07:** A auditoria recomendará a criação de páginas individuais de vagas coexistindo com o modal atual (`JobDetailDialog.tsx`) na Home (`/`): o clique no card na listagem continua abrindo o modal para manter a fluidez do board, enquanto a rota dedicada habilita URLs indexáveis com `Schema.org JobPosting` e retorno 404/410 para vagas expiradas na Fase 50 (`SEOO-02`).
- **D-08:** O formato de URL a documentar como referência para a Fase 50 é o padrão exato `/vagas/[id]` (sem slug), alinhado literalmente ao `SEOO-02` e imune a alterações no título da vaga.

#### Profundidade no backend e features futuras
- **D-09:** A auditoria do backend FastAPI será focada em contratos e SEO: mapear endpoints públicos de vagas, campos do modelo/schema `Job` relevantes para `JobPosting` e parâmetros estruturados do GA4, comportamento atual para vagas expiradas/inexistentes (404/410) e endpoints dos chatbots público e administrativo.
- **D-10:** Funcionalidades citadas nos requisitos como `job_share` e `job_favorite` devem ser verificadas diretamente no código atual (`JobCard.tsx`, `JobDetailDialog.tsx`); caso não existam hoje, devem ser registradas como **N/A (não implementadas)** para a Fase 48 (sem criar UI nova apenas para gerar eventos).

### Claude's Discretion
- Organização interna das seções e tabelas dentro de `docs/auditoria-v1.8.md` (desde que cubra todos os itens de `AUDT-01` e `AUDT-02`).
- Estratégia de coleta automatizada via API do PageSpeed Insights vs checkpoint manual assistido caso a URL de produção ou cota da API exija intervenção do usuário.

### Deferred Ideas
None — discussion stayed within phase scope.

---

## Project Constraints (from AGENTS.md)

- **Frontend stack:** Next.js 16 (App Router, `16.4.6` in `frontend/package.json`) + Tailwind CSS (`4.3.3`) + dark mode (`class="dark"` on `<html>`, `themeColor: "#0f0a1a"`). `[VERIFIED: frontend/package.json, frontend/app/layout.tsx]`
- **Backend stack:** FastAPI (Python) + Neon (Postgres) + Groq (`openai/gpt-oss-20b` / `openai/gpt-oss-120b`) + Cloudflare Turnstile. `[CITED: AGENTS.md]`
- **Deploy:** Vercel (frontend, canonical `https://empreganoix.com.br`) + Render (backend, canonical `https://empreganoix.onrender.com`). `[VERIFIED: docs/DEPLOY.md]`
- **Locale & Design:** Português (Brasil) (`lang="pt-BR"`), dark mode minimalista, roxo principal (`#8b5cf6` / `#a78bfa`), fundos escuros (`#0f0a1a` / `#1a1025`), botão Doações amarelo (`#facc15`). `[CITED: AGENTS.md]`
- **Operação:** Admin único (master); sem multiusuário. `[CITED: AGENTS.md]`
- **GSD Workflow:** Phase 45 is **audit-only + baseline** — no implementation of analytics, consent banner, SEO routes, or UI changes belongs in Phase 45 (reserved for Phases 46–52). `[CITED: 45-CONTEXT.md]`

---

## Summary

Phase 45 produces a single consolidated markdown artifact: `docs/auditoria-v1.8.md`, covering **AUDT-01** (complete technical audit of routes, components, libs, env vars, privacy policy, SEO state, chatbots, backend contracts, gaps/dependencies, and exact injection points for Phases 46–50) and **AUDT-02** (Core Web Vitals baseline on production `https://empreganoix.com.br` `/` for Mobile and Desktop).

Key empirical findings from codebase & environment inspection:
1. **Zero existing analytics/SEO infrastructure:** No `gtag`, `dataLayer`, `gtm`, `analytics`, `sitemap.ts`, `robots.ts`, `vagas/[id]`, or `application/ld+json` exists anywhere in `frontend/`. `[VERIFIED: grep across frontend/app, frontend/components, frontend/lib]`
2. **`job_share` and `job_favorite` do not exist:** Neither `JobCard.tsx` nor `JobDetailDialog.tsx` implements share or favorite buttons. Per D-10, both must be documented as **N/A (não implementadas)** for Phase 48. `[VERIFIED: frontend/components/board/JobCard.tsx, frontend/components/board/JobDetailDialog.tsx]`
3. **Production URL is live (`HTTP 200`), but unauthenticated PSI API v5 hits `429 Too Many Requests`:** `https://empreganoix.com.br` responded `200` to `HEAD`, while `https://www.googleapis.com/pagespeedonline/v5/runPagespeed` without an API key returned `429`. Planning must include an optional `PAGESPEED_API_KEY` attempt **with a `checkpoint:human-action` fallback** for manual collection at `https://pagespeed.web.dev/`. `[VERIFIED: Invoke-WebRequest / Invoke-RestMethod 2026-12-07]`
4. **`JobPublic` / `Schema.org JobPosting` / GA4 `JOBS-02` field gaps:** `JobPublic` has `id`, `title`, `company`, `activities`, `requirements`, `salary`, `benefits`, `city`, `status`, `created_at`, `expires_at` (no `job_category`, `employment_type`, `work_model`, or structured `salary_range`; all 4 supported cities are in `SP`). Phase 48 and Phase 50 must omit or derive safely without inventing data. `[VERIFIED: backend/app/schemas/job.py, backend/app/models/job.py]`

---

## Technical Inventory & Findings (AUDT-01)

### 1. Frontend Routes (`frontend/app/`)

| Route | File | Type | Purpose / Current SEO & Metadata | Future Injection (Phases 46–50) |
|-------|------|------|----------------------------------|---------------------------------|
| Root layout | `frontend/app/layout.tsx` | Server | `<html lang="pt-BR" className="dark">`, `viewport` (`#0f0a1a`, `colorScheme: "dark"`), imports `globals.css` | **Phase 46/47:** `AnalyticsProvider` / Consent Mode v2 default script + GTM loader (must exclude `/admin/*`) |
| `/` | `frontend/app/(public)/page.tsx` | Server (SSR `no-store`) | Public job board; `searchParams` (`q`, `city`, `sort`, `page`, `vaga`); renders `AdSlot`, `BoardToolbar`, `JobGrid`, `Pagination`, `ChatWidget` | **Phase 48/49/50:** No `JobPosting` JSON-LD on listing; canonical/OG metadata |
| Public layout | `frontend/app/(public)/layout.tsx` | Server | Metadata (`title`, `description`, `metadataBase`, `openGraph`, `icon.svg`), header (logo + `Doações`), footer (`Privacidade`, `Termos de Uso`) | **Phase 47:** Consent banner + footer link to reopen/revoke cookie preferences |
| `/doacoes` | `frontend/app/(public)/doacoes/page.tsx` | Server | Static donation page (`title: "Doações — EmpregaNoix"`) | **Phase 50:** Canonical URL, description, `sitemap.xml` |
| `/privacidade` | `frontend/app/(public)/privacidade/page.tsx` | Server | LGPD + Meta/FB/IG Privacy Policy (updated 3 Dec 2026); conditional mention of GA ("caso o Google Analytics seja utilizado") | **Phase 47 (`PRIV-03`):** Update for GTM, GA4, Consent Mode v2, cookie management |
| `/termos-de-uso` | `frontend/app/(public)/termos-de-uso/page.tsx` | Server | Terms of Use (updated 3 Dec 2026) | **Phase 50:** Canonical URL, `sitemap.xml` |
| Public loading/error | `frontend/app/(public)/loading.tsx`, `error.tsx` | Server / Client | Board loading skeleton & cold-start error boundary | None |
| `/admin` | `frontend/app/admin/page.tsx` | Client/Guard | Admin dashboard | **Phase 47 (`PRIV-04`):** Excluded from all GTM/GA4 tracking |
| `/admin/login` | `frontend/app/admin/login/page.tsx` | Client | Master password + Turnstile login | **Phase 47 (`PRIV-04`):** Excluded |
| `/admin/paste` | `frontend/app/admin/paste/page.tsx` (+ `ExtractForm.tsx`) | Client | Admin LLM extraction ("chatbot/extractor administrativo") | **Phase 47/49:** Explicitly excluded from public chatbot/analytics tracking |
| `/admin/review` | `frontend/app/admin/review/page.tsx` (+ `ReviewQueue.tsx`, `EditJobDialog.tsx`, `DeleteConfirmDialog.tsx`) | Client | Job curation, edit, approve, delete | **Phase 47 (`PRIV-04`):** Excluded |
| `/admin/social-posts` | `frontend/app/admin/social-posts/page.tsx` (+ `SocialPostsClient.tsx`) | Client | FB/IG social post drafts & status | **Phase 47 (`PRIV-04`):** Excluded |
| `/admin/integracoes` | `frontend/app/admin/integracoes/page.tsx` (+ `IntegrationsClient.tsx`) | Client | Meta OAuth & readiness | **Phase 47 (`PRIV-04`):** Excluded |
| Admin layout | `frontend/app/admin/layout.tsx` | Server | `ToastProvider` + `AdminChrome`, `robots` not yet set | **Phase 47 (`PRIV-04`):** Enforce analytics exclusion; **Phase 50 (`SEOO-01`):** `robots.txt` disallow `/admin` + `noindex` |

`[VERIFIED: filesystem listing + read_file on layout.tsx, (public)/layout.tsx, (public)/page.tsx, privacidade/page.tsx, doacoes/page.tsx, termos-de-uso/page.tsx, admin/layout.tsx]`

### 2. Board & Chatbot Components (`frontend/components/board/`)

- **Board UI (`frontend/components/board/`):**
  - `BoardToolbar.tsx` — Search input (`DEBOUNCE_MS = 300`, Enter/Escape/Clear, auto-resolves city slugs), city filter chips (`Todas` + `CITY_OPTIONS`), total count, `SortDropdown.tsx`. Updates URL via `router.replace`. **Injection (Phase 48):** `job_search`, `filter_applied`, `search_no_results` (when `total === 0` with active filters).
  - `JobGrid.tsx` — Renders `JobCard` list + inline `AdSlot` every 6 items + single `JobDetailDialog`. Syncs `?vaga=<id>` via `window.history.replaceState`. **Injection (Phase 48):** `job_view` (deduplicated against React StrictMode / re-renders).
  - `JobCard.tsx` — Displays company, title, `Vaga revisada` badge, city, salary, expandable activities (`Ver mais`/`Ver menos`), `Publicada em`, and `Ver a vaga` button. **Verified:** NO `job_share` and NO `job_favorite` buttons exist (`N/A` per D-10).
  - `JobDetailDialog.tsx` — Native `<dialog>` (`showModal()`), renders `Atividades`, `Requisitos`, `Benefícios`, `Salário`, `Local`, dates, `RevealContact`, and `ReportJobDialog` (`Reportar vaga`). **Verified:** NO `job_share` and NO `job_favorite` buttons exist (`N/A` per D-10).
  - `RevealContact.tsx` — State machine `idle → verifying → revealed | error`. Mounts `next-turnstile` (`action="reveal"`), calls `revealContact(job.id, token)`, caches in memory (`lib/contact-cache.ts`), renders WhatsApp (`wa.me`) and `Enviar e-mail` (`mailto:`) links. **Injection (Phase 48):** `job_apply_click` (Key Event — intent on reveal/CTA), `whatsapp_click`, `email_click` (must NEVER send `contact_phone` or `contact_email`).
  - `Pagination.tsx`, `ReportJobDialog.tsx`, `SortDropdown.tsx`, `AdSlot.tsx`, `icons.tsx`.
- **Public Chatbot (`frontend/components/board/chat/`):**
  - `ChatWidget.tsx` — Orchestrates state (`isOpen`, `turns`, `activeCriteria`, `shownJobIds`), persists session via `lib/chatSession.ts`, calls `getChatSearchStatus()` and `chatSearch()`, handles `handleApplyToBoard` and `JobDetailDialog`. **Injection (Phase 49):** `chatbot_open`, `chatbot_message_sent`, `chatbot_results_returned`, `chatbot_job_click`, `chatbot_no_results`, `chatbot_error` (metrics/counts/latency only — zero message text, zero AI response, zero PII).
  - Subcomponents: `ChatLauncher.tsx`, `ChatPanel.tsx`, `ChatThread.tsx`, `ChatComposer.tsx`, `ChatResultsList.tsx`, `ChatResultItem.tsx`, `ChatInterpretation.tsx`.
- **Admin Components (`frontend/components/admin/`):**
  - `AdminChrome.tsx`, `AdminGuard.tsx`, `AdminLoginForm.tsx`, `AdminBackToPanelLink.tsx`, `CityChips.tsx`, `LogoutButton.tsx`, `ReviewRow.tsx`, `ToastProvider.tsx`, `icons.tsx`. All excluded from public analytics (`PRIV-04`).

`[VERIFIED: read_file on JobCard.tsx, JobDetailDialog.tsx, RevealContact.tsx, BoardToolbar.tsx, JobGrid.tsx, ChatWidget.tsx; filesystem listing]`

### 3. Frontend Libs & Environment Variables

- **`frontend/lib/`:** `api.ts` (typed REST client for public, auth, extract, admin, social, chatSearch), `auth.ts`, `blocklist.ts`, `chatApply.ts`, `chatFocus.ts`, `chatSession.ts`, `cities.ts`, `contact-cache.ts`, `contacts.ts`, `filters.ts`, `format.ts`, `jobs.ts` (SSR `fetchBoard`/`fetchJob` with `cache: "no-store"`, 15s timeout), `publicEnv.ts` (`isAdsEnabled`, `getDonationUrl`).
- **Existing Frontend Env Vars (`frontend/.env.example`):**
  - `NEXT_PUBLIC_API_URL`, `BACKEND_API_URL` (server runtime), `NEXT_PUBLIC_SITE_URL` (`https://empreganoix.com.br`), `NEXT_PUBLIC_TURNSTILE_SITE_KEY`, `NEXT_PUBLIC_ADS_ENABLED`, `NEXT_PUBLIC_DONATION_URL`.
  - **Missing (to add in Phase 46):** `NEXT_PUBLIC_GTM_ID`, `NEXT_PUBLIC_ANALYTICS_ENABLED`. `[VERIFIED: frontend/.env.example]`

### 4. Privacy Policy & SEO Gaps

- **Privacy Policy (`frontend/app/(public)/privacidade/page.tsx`):**
  - Last updated: `3 de dezembro de 2026` (quick task `261203-igy` for Meta/FB/IG).
  - Sections 2, 4, and 8 mention Google Analytics only conditionally ("caso o Google Analytics seja utilizado" / "gerenciar suas preferências de cookies por meio das configurações do seu navegador").
  - **Gaps for Phase 47 (`PRIV-03`):** Does not yet describe GTM, Consent Mode v2 (default `denied` for `analytics_storage` and ad signals), in-app consent banner/revocation link, or explicit guarantee that core features work without consent. `[VERIFIED: frontend/app/(public)/privacidade/page.tsx]`
- **SEO (`frontend/app/`):**
  - **Missing:** `frontend/app/sitemap.ts`, `frontend/app/robots.ts`, `frontend/app/(public)/vagas/[id]/page.tsx`, canonical `<link rel="canonical">` / `alternates.canonical` per route, `Schema.org JobPosting` JSON-LD. `[VERIFIED: filesystem listing + grep]`

### 5. Backend Contracts Relevant to Analytics & SEO (`backend/app/`)

- **Public Job Endpoints (`backend/app/api/v1/public.py`):**
  - `GET /api/v1/public/jobs` → `JobListResponse` (`items: JobPublic[]`, `page`, `limit`, `total`, `available_cities`).
  - `GET /api/v1/public/jobs/{job_id}` → `JobPublic` if published & non-expired; **`404 {"detail": "Vaga não encontrada"}`** if expired or non-existent (`D-17`). Note for Phase 50 (`SEOO-02`): `/vagas/[id]` SSR can return Next.js `notFound()` (404) or 410 when `fetchJob(id)` returns `null`.
  - `POST /api/v1/public/jobs/{job_id}/reveal-contact` → `ContactRevealResponse` (`job_id`, `contact_email`, `contact_phone`) gated by Turnstile + rate limit (`10/minute`).
  - `POST /api/v1/public/jobs/{job_id}/report` → anonymous log-only report.
  - `GET /api/v1/public/chat-search/status` & `POST /api/v1/public/chat-search` → public conversational search (`20/minute`, `CHAT_SEARCH_ENABLED`).
- **Admin Extraction / Chatbot Endpoints (`backend/app/api/v1/extract.py`):**
  - `POST /api/v1/extractions`, `POST /api/v1/extract`, `GET /api/v1/extractions/{job_id}`, `POST /api/v1/extractions/{job_id}/cancel`, `POST /api/v1/extractions/{job_id}/batches/{batch_id}/retry` — admin-only, excluded from public tracking.
- **`Job` Model & `JobPublic` Schema (`backend/app/models/job.py`, `backend/app/schemas/job.py`):**
  - `JobPublic` exposes: `id` (UUID), `title`, `company` (nullable), `activities` (nullable), `requirements` (nullable), `salary` (nullable free-text), `benefits` (nullable), `city` (non-null, 4 regional SP cities), `status` (`published`), `created_at`, `expires_at` (`created_at + 14 days`). Contact fields are structurally excluded.
  - **Contract gaps for `JOBS-02` & `SEOO-02`:** `JobPublic` has no `job_category`, `employment_type`, `work_model`, `job_state` (all 4 cities are in `SP`), or structured numeric `salary_range`. Phase 48 must omit unavailable parameters (never invent); Phase 50 `JobPosting` must map only real fields (`title`, `description`, `datePosted`, `validThrough`, `jobLocation`, optional `hiringOrganization`, optional `baseSalary` only if safely parseable).

---

## Core Web Vitals Baseline Strategy (AUDT-02)

- **Target URL:** `https://empreganoix.com.br` (canonical production origin per `docs/DEPLOY.md`, verified live `HTTP 200`). `[VERIFIED: docs/DEPLOY.md, Invoke-WebRequest]`
- **Scope:** Home (`/`) in **Mobile** and **Desktop** (`D-05`).
- **Metrics required:** LCP, INP (field/CrUX) + TBT (lab proxy), CLS, FCP, TTFB, plus overall Performance Score, date, and explicit methodology (`lab` vs `field/CrUX`). `[CITED: D-04, D-06, AUDT-02]`
- **API Reality Check:** Calling `https://www.googleapis.com/pagespeedonline/v5/runPagespeed` without an API key returned **`429 Too Many Requests`** during research. `[VERIFIED: Invoke-RestMethod 2026-12-07]`
- **Execution Strategy for Plan 45-01:**
  1. Attempt automated PSI API v5 call (`$env:PAGESPEED_API_KEY` if set, or unauthenticated).
  2. If `429` or unavailable, pause cleanly at a `checkpoint:human-action` asking the user to run `https://pagespeed.web.dev/analysis?url=https%3A%2F%2Fempreganoix.com.br` for Mobile and Desktop (or supply `PAGESPEED_API_KEY`) and provide the observed numbers + CrUX status.
  3. Explicitly record `"dados de campo indisponíveis (CrUX)"` if CrUX has insufficient traffic, alongside Lighthouse lab metrics (noting TBT as the lab proxy for INP).

---

## Architecture Decisions & Handoffs for Downstream Phases

- **D-07 / D-08 (`/vagas/[id]` vs Modal):** Document the decision that `/vagas/[id]` (UUID, no slug) will be created in Phase 50 **coexisting** with `JobDetailDialog.tsx` on `/` (card click keeps opening the modal; `/vagas/[id]` serves indexable SSR HTML with `Schema.org JobPosting` and 404/410 for expired jobs).
- **D-10 (`job_share` / `job_favorite`):** Document as **N/A (não implementadas)** for Phase 48; no UI should be added solely to fire events.

---

## Validation Architecture

### Test & Verification Baseline
- **Existing Frontend Test Suite:** `cd frontend && npm test` runs `vitest run` (`vitest.config.ts`, `environment: "node"`, `include: ["lib/**/*.test.ts"]`). Currently **11 test files, 60 tests passing**. `[VERIFIED: frontend/vitest.config.ts, npm test]`
- **Phase 45 Deliverables:** Phase 45 is documentation & baseline only (`docs/auditoria-v1.8.md`). No application source code (`frontend/app`, `frontend/components`, `frontend/lib`, `backend/app`) is modified.

### Phase 45 Verification Strategy (Nyquist)
| Check | Method | Pass Criterion |
|-------|--------|----------------|
| `docs/auditoria-v1.8.md` exists | File existence & non-empty check | File present at `docs/auditoria-v1.8.md` |
| AUDT-01 completeness | Content checklist against codebase | Lists all public/admin routes, `board/` & `chat/` components, `lib/` services, env vars, `/privacidade` state, SEO gaps, backend `JobPublic`/404/chat contracts, `/vagas/[id]` decision, and `job_share`/`job_favorite` as `N/A` |
| AUDT-02 completeness | Content checklist | Records Mobile + Desktop PSI baseline for `https://empreganoix.com.br/` with date, methodology (`lab` vs `CrUX` field), Performance score, LCP, INP/TBT, CLS, FCP, TTFB (with explicit `"dados de campo indisponíveis (CrUX)"` if absent) |
| Zero code regression | `cd frontend && npm test` | 11/11 test files, 60/60 tests pass |

---

## RESEARCH COMPLETE

Summary ready for `gsd-planner`.
