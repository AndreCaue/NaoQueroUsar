# Phase 50: SEO Técnico, Search Console e Dados Estruturados - Research

**Researched:** 2026-12-14
**Domain:** Next.js 16 App Router Technical SEO (`sitemap.ts`, `robots.ts`, Metadata API, `Schema.org JobPosting` JSON-LD, 404 handling, Google Search Console)
**Confidence:** HIGH

## User Constraints

> Copied verbatim from [50-CONTEXT.md](file:///c:/Users/AndreC/Desktop/Teste/NaoQueroUsar/.planning/phases/50-seo-t-cnico-search-console-e-dados-estruturados/50-CONTEXT.md). Planner MUST honor all locked decisions.

### Implementation Decisions

#### Página `/vagas/[id]` e Fluxo de Entrada (`SEOO-02`)
- **D-01:** A rota `/vagas/[id]` (UUID exato, sem slug, conforme `D-07` e `D-08` da Fase 45) terá um **layout focado espelhando o modal `JobDetailDialog`** — exibindo título, empresa (quando presente), cidade, datas, seções de atividades/requisitos/benefícios/salário, `RevealContact`, `ReportJobDialog` e um link explícito de retorno `"Ver todas as vagas"` para `/`.
- **D-02:** Na Home (`/`), o clique em um `JobCard` continua abrindo o modal `JobDetailDialog` para preservar a fluidez do board, mas o `JobDetailDialog` passará a incluir um **link discreto `"Abrir página da vaga"`** apontando para `/vagas/[id]`, facilitando tanto o compartilhamento pelo usuário quanto a descoberta por crawlers internos.
- **D-03:** A página `/vagas/[id]` disparará o evento `job_view` da camada de analytics (reaproveitando `trackJobViewOnce` da Fase 48) com `source_type: "job_page"`.

#### Vagas Expiradas e Inexistentes (`SEOO-02`)
- **D-04:** Quando `id` não for um UUID válido ou `fetchJob(id)` retornar `null` (HTTP 404 do backend para vaga expirada/removida ou inexistente), `/vagas/[id]` responderá com **HTTP 404 nativo do Next.js via `notFound()`** acompanhado de `not-found.tsx` em pt-BR com link de retorno para `/`. Erros transitórios de backend (`BoardError`) devem propagar para `error.tsx` (500) em vez de retornar 404 falso.

#### `Schema.org JobPosting` Conservador (`SEOO-02`)
- **D-05:** O JSON-LD `Schema.org JobPosting` (`<script type="application/ld+json">`) será emitido **apenas em `/vagas/[id]`**; listagens genéricas (`/`) não devem conter `JobPosting`.
- **D-06:** Quando `company` for nulo ou vazio em `JobPublic`, a propriedade **`hiringOrganization` será omitida** do JSON-LD (100% fiel aos dados reais, sem fabricar `"Empresa confidencial"` ou placeholders).
- **D-07:** Quando `salary` (texto livre) contiver um valor numérico em BRL claramente identificável (ex.: `"R$ 2.500"`), extrair `baseSalary` (`MonetaryAmount` / `BRL`) de forma conservadora; para `"A combinar"` ou formatos ambíguos, **omitir `baseSalary`**. Em todos os casos, incluir o texto original de `salary` (quando existir) na `description` composta junto com atividades, requisitos e benefícios.
- **D-08:** Os demais campos de `JobPosting` usarão estritamente dados reais: `title`, `description`, `datePosted` (`created_at`), `validThrough` (`expires_at`), `jobLocation` (`Place` -> `PostalAddress` com `addressLocality` da cidade, `addressRegion: "SP"`, `addressCountry: "BR"`). Campos inexistentes em `JobPublic` (`employmentType`, `jobLocationType` inventado, etc.) não serão fabricados.

#### `sitemap.xml`, `robots.txt`, Canonicals e Google Search Console (`SEOO-01`)
- **D-09:** `frontend/app/robots.ts` liberará rotas públicas (`/`, `/vagas/*`, `/doacoes`, `/privacidade`, `/termos-de-uso`) e bloqueará `/admin` e `/admin/*`, referenciando a URL absoluta de `sitemap.xml`.
- **D-10:** `frontend/app/sitemap.ts` listará as rotas públicas estáticas (`/`, `/doacoes`, `/privacidade`, `/termos-de-uso`) e todas as vagas publicadas não expiradas (`/vagas/[id]`), com `lastModified` baseado em `created_at`. Se o backend estiver indisponível/timeout durante a geração do sitemap, o gerador deverá degradar com segurança retornando as rotas estáticas em vez de falhar com HTTP 500.
- **D-11:** Na Home (`/`), `alternates.canonical` apontará sempre para `/` (URL raiz limpa, sem query strings). Quando a URL da Home contiver parâmetros de busca ou modal (`?q=` ou `?vaga=`), os metadados incluirão `robots: { index: false, follow: true }` para evitar indexação duplicada de buscas e deep links de modal.
- **D-12:** Todas as páginas públicas (`/`, `/doacoes`, `/privacidade`, `/termos-de-uso`, `/vagas/[id]`) terão `title`, `description`, `alternates.canonical` e `openGraph` completos e consistentes em pt-BR.
- **D-13:** O layout raiz/público suportará a variável de ambiente opcional `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` em `metadata.verification.google`, e a verificação no Google Search Console (via Meta Tag e via registro DNS TXT) será documentada para o operador.

### the agent's Discretion
- Organização dos helpers de geração de JSON-LD (`JobPosting`), parser conservador de salário (`baseSalary`) e paginação do `sitemap.ts` junto ao endpoint `/api/v1/public/jobs`.
- Detalhes visuais do breadcrumb/link de volta e formatação de metadados Open Graph dinâmicos em `/vagas/[id]`.
- Inclusão da seção de verificação do Search Console e envio do sitemap em `docs/analytics-setup.md` (ou doc dedicado referenciado na Fase 52).

### Deferred Ideas
None — discussion stayed within phase scope.

## Project Constraints (from AGENTS.md)

- **Frontend:** Next.js 16.4.6 (App Router) + Tailwind CSS v4.3.3 + dark mode (`#0f0a1a` / `#1a1025`, roxo `#8b5cf6` / `#a78bfa`, botão Doações `#facc15`).
- **Idioma/Locale:** Português (Brasil) — todas as cópias, metadados, títulos, descrições e páginas 404 em `pt-BR`.
- **Operação:** Admin único (master), sem login/cadastro para candidatos; **nunca** expor `contact_email` ou `contact_phone` no payload público (`JobPublic`) ou no HTML/JSON-LD antes do reveal via Turnstile.
- **Workflow:** Executar via comandos GSD (`/gsd-plan-phase`, `/gsd-execute-phase`).

## Summary

Phase 50 implements technical SEO and structured data (`SEOO-01`, `SEOO-02`) entirely within the existing Next.js 16.4.6 App Router frontend and documentation, requiring **zero new npm packages** and **zero backend changes**. Every building block—`MetadataRoute.Sitemap`, `MetadataRoute.Robots`, `Metadata` / `generateMetadata`, `notFound()`, and `<script type="application/ld+json">`—is natively supported by Next.js 16.4.6 `[VERIFIED: local Next.js 16.4.6 docs]`.

The existing codebase already provides strong foundations: `frontend/app/(public)/layout.tsx` defines `SITE_URL` (`NEXT_PUBLIC_SITE_URL` with `https://empreganoix.com.br` fallback) and `metadataBase`; `frontend/lib/jobs.ts` provides `fetchBoard` and `fetchJob` with `cache: "no-store"`, 15s timeout, `null` on HTTP 404, and `BoardError` on transient failures; `RevealContact` and `ReportJobDialog` are isolated `'use client'` components ready to reuse inside `/vagas/[id]`.

Two critical implementation constraints were discovered by inspecting the codebase and Next.js 16.4.6 docs:
1. **`sitemap.ts` caching:** Next.js caches `sitemap.ts` by default at build time unless `export const dynamic = "force-dynamic"` is exported `[VERIFIED: Next.js 16.4.6 sitemap.md]`. Without `force-dynamic`, `sitemap.xml` would freeze build-time data (or fail/be empty if backend isn't reachable during Vercel build).
2. **Backend pagination cap:** `GET /api/v1/public/jobs` in `backend/app/api/v1/public.py` enforces `limit: int = Query(20, ge=1, le=50)` `[VERIFIED: backend/app/api/v1/public.py]`. Requesting `limit > 50` returns HTTP 422. Therefore, `sitemap.ts` must paginate with `limit=50` across pages, degrading gracefully to static routes if any backend request fails or times out.

**Primary recommendation:** Build pure, unit-testable TypeScript helpers in `frontend/lib/seo/` (site URL resolution, conservative BRL salary parser, `JobPosting` JSON-LD builder, sitemap job fetcher with `limit=50` pagination and fallback) and wire them into `app/robots.ts`, `app/sitemap.ts`, `app/(public)/vagas/[id]/page.tsx`, and existing public/admin metadata.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| `sitemap.xml` & `robots.txt` generation | Frontend Server (SSR) | API / Backend | Next.js App Router `app/sitemap.ts` and `app/robots.ts` serve standard XML/TXT routes; backend provides paginated `JobPublic` list (`limit <= 50`). |
| `/vagas/[id]` SSR page & 404/500 handling | Frontend Server (SSR) | API / Backend | Server Component fetches `JobPublic` via `fetchJob(id)` (`no-store`), renders HTML + `JobPosting` JSON-LD, calls `notFound()` on `null`/invalid UUID, lets `BoardError` bubble to `error.tsx`. |
| `JobPosting` JSON-LD & conservative `baseSalary` | Frontend Server (SSR) | — | Derived strictly from `JobPublic` on the server; serialized into `<script type="application/ld+json">` with `<` escaped as `\u003c`. |
| Canonical URLs, OG, `noindex`, GSC Meta Tag | Frontend Server (SSR) | — | Configured via Next.js Metadata API (`metadata` / `generateMetadata`) in layouts and public pages. |
| Contact reveal & `job_view` analytics on `/vagas/[id]` | Browser / Client | API / Backend | Reuses `'use client'` `RevealContact`, `ReportJobDialog`, and `trackJobViewOnce(..., "job_page")` inside a thin client wrapper. |
| Google Search Console verification & guide | Documentation (`docs/`) | — | Operator instructions for Meta Tag (`NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION`) and DNS TXT verification + sitemap submission. |

## Standard Stack

No new packages are required. All capabilities use the existing installed stack:

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Next.js (App Router) | `16.4.6` | `sitemap.ts`, `robots.ts`, `Metadata` / `generateMetadata`, `notFound()`, SSR | Already installed; native Metadata & file-convention APIs `[VERIFIED: frontend/package.json]` |
| React | `19.1.1` | Server & Client Components for `/vagas/[id]` | Already installed `[VERIFIED: frontend/package.json]` |
| TypeScript | `5.9.2` | Type safety for `MetadataRoute`, `JobPublic`, JSON-LD objects | Already installed `[VERIFIED: frontend/package.json]` |

### Supporting (Testing)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Vitest | `2.1.9` | Unit & contract tests in `node` environment | Already installed; tests SEO helpers, salary parser, JSON-LD output, sitemap fallback, robots rules `[VERIFIED: frontend/vitest.config.ts]` |

## Architecture Patterns

### System Architecture Diagram

```
Crawler / Browser
   ├── GET /robots.txt ──────────────► app/robots.ts ──► Allow public, Disallow /admin*, Sitemap URL
   ├── GET /sitemap.xml ─────────────► app/sitemap.ts (force-dynamic)
   │                                      ├── Static routes (/, /doacoes, /privacidade, /termos-de-uso)
   │                                      └── Paginated fetch (limit=50) ─► Backend /api/v1/public/jobs
   │                                           └── On error/timeout ──────► Return static routes only
   ├── GET / (?q= / ?vaga=) ─────────► app/(public)/page.tsx (generateMetadata)
   │                                      ├── canonical: "/"
   │                                      └── if q or vaga present: robots { index: false, follow: true }
   └── GET /vagas/[id] ──────────────► app/(public)/vagas/[id]/page.tsx (SSR no-store)
                                          ├── !isUuid(id) ────────────────► notFound() (HTTP 404)
                                          ├── fetchJob(id) throws BoardError ► error.tsx (HTTP 500)
                                          ├── fetchJob(id) === null ──────► notFound() (HTTP 404)
                                          └── JobPublic ──────────────────► HTML + generateMetadata + JSON-LD JobPosting
                                                                               └── Client: JobPageViewTracker ("job_page") + RevealContact + ReportJobDialog
```

### Recommended Project Structure

```
frontend/
├── app/
│   ├── robots.ts                        # Dynamic robots.txt (D-09)
│   ├── sitemap.ts                       # Dynamic sitemap.xml with fallback (D-10)
│   ├── admin/
│   │   └── layout.tsx                   # Add robots: { index: false, follow: false } (auditoria §1.2)
│   └── (public)/
│       ├── layout.tsx                   # Add verification.google + shared siteUrl helper (D-12, D-13)
│       ├── page.tsx                     # Switch to generateMetadata for canonical "/" + noindex on ?q=/?vaga= (D-11, D-12)
│       ├── doacoes/page.tsx             # Complete canonical & openGraph (D-12)
│       ├── privacidade/page.tsx         # Complete canonical & openGraph (D-12)
│       ├── termos-de-uso/page.tsx       # Complete canonical & openGraph (D-12)
│       └── vagas/
│           └── [id]/
│               ├── page.tsx             # SSR job detail + generateMetadata + JobPosting JSON-LD (D-01, D-04..D-08)
│               └── not-found.tsx        # pt-BR 404 page with link back to "/" (D-04)
├── components/
│   └── board/
│       ├── JobDetailDialog.tsx          # Add discreet "Abrir página da vaga" link to /vagas/[id] (D-02)
│       └── JobDetailView.tsx            # (or client wrapper) JobPageAnalytics + RevealContact + ReportJobDialog (D-01, D-03)
└── lib/
    ├── seo/
    │   ├── siteUrl.ts                   # Canonical SITE_URL helper (used by layout, metadata, sitemap, robots, jsonLd)
    │   ├── salaryParser.ts              # Conservative BRL salary parser for JobPosting baseSalary (D-07)
    │   ├── jobPosting.ts                # Schema.org JobPosting builder from JobPublic (D-05..D-08)
    │   └── sitemapJobs.ts               # Paginated fetcher (limit=50) with safe degradation (D-10)
    └── analytics/
        ├── types.ts                     # Add/ensure "job_page" in JobViewSourceType (D-03)
        └── viewDeduplication.ts         # Ensure "job_page" in JobViewSourceType (D-03)
```

### Pattern 1: Dynamic `sitemap.ts` with `force-dynamic` and Graceful Degradation
**What:** Export `export const dynamic = "force-dynamic";` so Next.js 16 does not cache an empty or stale build-time sitemap. Fetch all published jobs using `limit=50` (matching FastAPI's `le=50` constraint), and wrap the backend fetch in `try/catch` so any network/timeout/HTTP error falls back to returning the 4 static public routes.
**When to use:** Always in `frontend/app/sitemap.ts`.

### Pattern 2: Dynamic `generateMetadata` on Home (`/`) for Canonical + Query-Param `noindex`
**What:** Replace static `export const metadata` (currently absent on `(public)/page.tsx`, inherited from `(public)/layout.tsx`) with `export async function generateMetadata({ searchParams })`. Always set `alternates: { canonical: "/" }`. Check `sp.q` and `sp.vaga` (non-empty trimmed strings) and set `robots: { index: false, follow: true }` when either is present (D-11).
**Note:** In Next.js 16, `searchParams` is a `Promise` and must be `await`ed `[VERIFIED: frontend/app/(public)/page.tsx, generate-metadata.md]`.

### Pattern 3: Conservative `JobPosting` JSON-LD on `/vagas/[id]`
**What:** Build `JobPosting` strictly from `JobPublic`:
- `@context: "https://schema.org"`, `@type: "JobPosting"`
- `title`: `job.title`
- `description`: composed plain text from non-empty sections (`Atividades`, `Requisitos`, `Benefícios`, `Salário` original text) — falling back to `job.title` + city if all optional sections are empty so `description` is never empty.
- `datePosted`: `job.created_at` (ISO 8601)
- `validThrough`: `job.expires_at` (ISO 8601)
- `jobLocation`: `{ "@type": "Place", address: { "@type": "PostalAddress", addressLocality: cityLabel(job.city), addressRegion: "SP", addressCountry: "BR" } }`
- `hiringOrganization`: included **only** when `job.company?.trim()` is non-empty (`{ "@type": "Organization", name: job.company.trim() }`). Omitted otherwise (D-06).
- `baseSalary`: included **only** when `salary` yields a clear BRL numeric value (e.g., `"R$ 2.500"`, `"R$ 2.500,00"`, `"R$ 2.000 a R$ 3.000"` -> `minValue`/`maxValue`, or single `value`). Ambiguous strings (`"A combinar"`, `"A partir de..."` with unclear unit, percentages, or non-BRL) omit `baseSalary` (D-07). Always include `currency: "BRL"`, `unitText: "MONTH"` (only if monthly or clear; or `QuantitativeValue` with `value`/`minValue`/`maxValue` and `unitText: "MONTH"` when standard monthly salary, or omit `unitText` if uncertain — see Pitfalls).
- Render via `<script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }} />` `[CITED: Next.js 16.4.6 json-ld.md]`.

### Pattern 4: UUID Guard + `notFound()` vs `BoardError` Propagation in `/vagas/[id]`
**What:**
1. Validate `isUuid(id)` first — if invalid, call `notFound()` immediately without hitting the backend.
2. Call `await fetchJob(id)`.
3. If `null` (backend returned 404 for expired/missing job), call `notFound()`.
4. If `fetchJob(id)` throws `BoardError` (timeout, 5xx, network error), do **not** catch it — let it propagate to `app/(public)/error.tsx` (HTTP 500 boundary) so transient backend cold-starts never produce false 404s (D-04).
5. Also use React `cache()` or rely on Next.js request memoization? Note: `lib/jobs.ts` uses `fetch(..., { cache: "no-store" })`. In Next.js App Router, `fetch` with `cache: "no-store"` is **not** deduped across `generateMetadata` and `Page` unless wrapped in React's `cache()`! Wrapping `fetchJob` in `React.cache` (e.g., `const getCachedJob = cache(fetchJob)`) inside `/vagas/[id]/page.tsx` avoids hitting the backend twice per page load `[CITED: Next.js 16.4.6 generate-metadata.md line 113]`.

### Anti-Patterns to Avoid
- **Never emit `JobPosting` on `/`:** Search engines penalize `JobPosting` on generic listing pages; keep it strictly on `/vagas/[id]` (D-05).
- **Never fabricate `hiringOrganization`:** Do not output `"Empresa confidencial"` or `"EmpregaNoix"` when `job.company` is null/empty (D-06).
- **Never use `next/script` for JSON-LD:** Next.js docs explicitly warn `next/script` is for executable JS; use a native `<script type="application/ld+json">` tag `[CITED: Next.js 16.4.6 json-ld.md]`.
- **Never expose contact fields:** `JobPublic` has no `contact_email` / `contact_phone`; `RevealContact` must remain behind Turnstile on `/vagas/[id]`.
- **Never pass `limit > 50` to `/api/v1/public/jobs`:** FastAPI rejects `limit > 50` with 422.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| XML Sitemap serialization | Custom XML string builder / Route Handler | `app/sitemap.ts` returning `MetadataRoute.Sitemap` | Native Next.js XML escaping, headers, and typing `[VERIFIED: Next.js 16.4.6 sitemap.md]` |
| `robots.txt` formatting | Static text or custom Route Handler | `app/robots.ts` returning `MetadataRoute.Robots` | Native Next.js rules formatting and dynamic `SITE_URL` support `[VERIFIED: Next.js 16.4.6 robots.md]` |
| `<head>` meta/OG/canonical/verification tags | Manual `<meta>` tags in JSX | Next.js `Metadata` / `generateMetadata` | Automatic deduplication, `metadataBase` resolution, `verification.google` `[VERIFIED: Next.js 16.4.6 generate-metadata.md]` |
| HTTP 404 response in App Router | Custom status response or redirect | `notFound()` from `next/navigation` + `not-found.tsx` | Native HTTP 404 status code (no soft-404) `[VERIFIED: Next.js 16.4.6]` |

## Common Pitfalls

### Pitfall 1: `sitemap.ts` Frozen at Build Time
**What goes wrong:** `app/sitemap.ts` is statically cached by Next.js by default, returning only build-time jobs (or empty if backend is unreachable during `next build`).
**Why it happens:** Next.js treats `sitemap.ts` as a static Route Handler unless a dynamic config or Request-time API is used `[VERIFIED: Next.js 16.4.6 sitemap.md]`.
**How to avoid:** Export `export const dynamic = "force-dynamic";` in `frontend/app/sitemap.ts`.

### Pitfall 2: Backend Pagination `limit <= 50` Causes Sitemap 422
**What goes wrong:** Fetching `/api/v1/public/jobs?limit=100` or `limit=1000` returns HTTP 422 Validation Error from FastAPI.
**Why it happens:** `backend/app/api/v1/public.py` declares `limit: int = Query(20, ge=1, le=50)`.
**How to avoid:** Paginate with `limit=50` starting at `page=1` until `items.length < 50` or `collected.length >= total` (with a safety max page cap). Catch errors and return static routes on failure (D-10).

### Pitfall 3: `fetchJob` Called Twice Without `React.cache`
**What goes wrong:** `generateMetadata` and `Page` in `/vagas/[id]/page.tsx` both call `fetchJob(id)` with `cache: "no-store"`, doubling backend latency and risking inconsistent 404/200 if a job expires mid-request.
**Why it happens:** Next.js only auto-memoizes `fetch` when not using `no-store` (or across identical `fetch` options, though `React.cache` guarantees per-request deduplication).
**How to avoid:** Wrap `fetchJob` in `import { cache } from "react"` inside `vagas/[id]/page.tsx` (or a shared server helper) so `generateMetadata` and `Page` share the exact same promise per request.

### Pitfall 4: Google Rich Results vs D-06 (`hiringOrganization`)
**What goes wrong:** A developer sees Google's Rich Results Test warn that `hiringOrganization` is missing on jobs where `company` is null, and adds `"Confidencial"` as a fallback.
**Why it happens:** Google for Jobs lists `hiringOrganization` as required for rich job cards `[CITED: developers.google.com]`, but EmpregaNoix's strict no-fabrication rule (D-06, `SEOO-02`) explicitly forbids inventing company names.
**How to avoid:** Omit `hiringOrganization` whenever `company` is null/empty. Jobs with `company` get full Google for Jobs eligibility; jobs without `company` emit valid Schema.org `JobPosting` without fabricated data.

### Pitfall 5: Conservative BRL `baseSalary` Parsing
**What goes wrong:** Regexes misparse `"Vale alimentação R$ 500"` or `"Comissão até 10%"` or `"R$ 15/hora"` as a monthly salary of R$ 500 or R$ 15.
**Why it happens:** `JobPublic.salary` is a free-text string (`max_length=80`).
**How to avoid:** Only extract `baseSalary` when the string is clearly a BRL salary amount/range (e.g., matches `R$\s*[\d.,]+` without ambiguous qualifiers like `"hora"`, `"dia"`, `"semana"`, `"comissão"`, `"bônus"`, `"até"` unless clearly a range `"R$ X a R$ Y"`). Handle Brazilian number formatting (`2.500,00` -> `2500`, `2.500` -> `2500`, `2500,50` -> `2500.5`). If `"hora"` / `"/h"` is explicitly present, either map `unitText: "HOUR"` or omit conservatively; for standard monthly/unqualified BRL amounts >= 100, use `unitText: "MONTH"`. When in doubt, omit `baseSalary` and rely on the original `salary` text in `description` (D-07).

### Pitfall 6: `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` Build-Time Inlining
**What goes wrong:** Operator sets `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` in Vercel without triggering a rebuild, expecting the `<meta name="google-site-verification">` tag to appear.
**Why it happens:** In Next.js, `NEXT_PUBLIC_*` env vars are inlined at build time (documented in `frontend/.env.example`).
**How to avoid:** Document clearly in `frontend/.env.example` and `docs/analytics-setup.md` that changing `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` requires a rebuild/redeploy, and also document the DNS TXT alternative which requires no rebuild.

### Pitfall 7: `JobDetailDialog` Direct Client Navigation & Analytics `source_type`
**What goes wrong:** `JobDetailDialog` opens on `/` with `sourceType = "modal_card"`, and clicking `"Abrir página da vaga"` navigates to `/vagas/[id]` in the same tab. Because `viewDeduplication.ts` deduplicates by `job.id` in memory per tab, `trackJobViewOnce` will naturally not double-fire on SPA navigation, while direct visits to `/vagas/[id]` will fire `job_view` with `source_type: "job_page"`.
**How to avoid:** Add `"job_page"` to `JobViewSourceType` in `frontend/lib/analytics/viewDeduplication.ts` (and keep `JobViewParams` compatible).

## Code Examples

### 1. `app/robots.ts` (Next.js 16.4.6)
```typescript
// Source: frontend/node_modules/next/dist/docs/01-app/03-api-reference/03-file-conventions/01-metadata/robots.md
import type { MetadataRoute } from "next";
import { getSiteUrl } from "@/lib/seo/siteUrl";

export default function robots(): MetadataRoute.Robots {
  const siteUrl = getSiteUrl();
  return {
    rules: {
      userAgent: "*",
      allow: ["/", "/vagas/", "/doacoes", "/privacidade", "/termos-de-uso"],
      disallow: ["/admin", "/admin/"],
    },
    sitemap: `${siteUrl}/sitemap.xml`,
  };
}
```

### 2. `app/sitemap.ts` (Next.js 16.4.6 + Safe Degradation)
```typescript
// Source: frontend/node_modules/next/dist/docs/01-app/03-api-reference/03-file-conventions/01-metadata/sitemap.md
import type { MetadataRoute } from "next";
import { getSiteUrl } from "@/lib/seo/siteUrl";
import { fetchSitemapJobs } from "@/lib/seo/sitemapJobs";

export const dynamic = "force-dynamic";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const siteUrl = getSiteUrl();
  const staticRoutes: MetadataRoute.Sitemap = [
    { url: `${siteUrl}/`, changeFrequency: "daily", priority: 1.0 },
    { url: `${siteUrl}/doacoes`, changeFrequency: "monthly", priority: 0.4 },
    { url: `${siteUrl}/privacidade`, changeFrequency: "monthly", priority: 0.3 },
    { url: `${siteUrl}/termos-de-uso`, changeFrequency: "monthly", priority: 0.3 },
  ];

  const jobs = await fetchSitemapJobs();
  const jobRoutes: MetadataRoute.Sitemap = jobs.map((job) => ({
    url: `${siteUrl}/vagas/${job.id}`,
    lastModified: new Date(job.created_at),
    changeFrequency: "daily",
    priority: 0.8,
  }));

  return [...staticRoutes, ...jobRoutes];
}
```

### 3. JSON-LD Script Tag in `/vagas/[id]/page.tsx`
```tsx
// Source: frontend/node_modules/next/dist/docs/01-app/02-guides/json-ld.md
<script
  type="application/ld+json"
  dangerouslySetInnerHTML={{
    __html: JSON.stringify(jobPosting).replace(/</g, "\\u003c"),
  }}
/>
```

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| — | All technical claims in this research were verified directly against the local Next.js 16.4.6 docs, repository source files, and Google Search Central documentation. | — | — |

## Environment Availability

Step 2.6: SKIPPED — Phase 50 is purely frontend Next.js code, metadata, and documentation changes with no new external CLI/runtime dependencies (Node.js and Vitest 2.1.9 are already available and verified).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Vitest `2.1.9` |
| Config file | [vitest.config.ts](file:///c:/Users/AndreC/Desktop/Teste/NaoQueroUsar/frontend/vitest.config.ts) |
| Quick run command | `cd frontend && npx vitest run lib/seo/` |
| Full suite command | `cd frontend && npm test` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SEOO-01 | `robots.ts` allows public routes, disallows `/admin` & `/admin/`, points to `sitemap.xml` | unit | `npx vitest run lib/seo/seoRoutes.test.ts` | ❌ Wave 0 |
| SEOO-01 | `sitemap.ts` includes static routes + paginated jobs (`limit=50`) and degrades to static routes on backend error/timeout | unit | `npx vitest run lib/seo/sitemapJobs.test.ts` | ❌ Wave 0 |
| SEOO-01 | Home `generateMetadata` always sets `canonical: "/"` and adds `robots: { index: false, follow: true }` when `?q=` or `?vaga=` present; public pages have canonical/OG; `/admin` has `noindex` | unit/contract | `npx vitest run lib/seo/metadataContract.test.ts` | ❌ Wave 0 |
| SEOO-01 | `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` wired into `metadata.verification.google` when set | unit | `npx vitest run lib/seo/metadataContract.test.ts` | ❌ Wave 0 |
| SEOO-02 | Conservative BRL `baseSalary` parser extracts clear BRL values/ranges and returns `null` for `"A combinar"` / ambiguous strings | unit | `npx vitest run lib/seo/salaryParser.test.ts` | ❌ Wave 0 |
| SEOO-02 | `buildJobPostingJsonLd` emits valid `JobPosting` only from `JobPublic`, omits `hiringOrganization` when `company` empty, omits `baseSalary` when ambiguous, never includes contacts | unit | `npx vitest run lib/seo/jobPosting.test.ts` | ❌ Wave 0 |
| SEOO-02 | `/vagas/[id]` calls `notFound()` on invalid UUID or `null`, lets `BoardError` propagate, emits `JobPosting`, uses `source_type: "job_page"`, and `JobDetailDialog` links to `/vagas/[id]` | unit/contract | `npx vitest run lib/seo/jobPageContract.test.ts` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `cd frontend && npx vitest run lib/seo/`
- **Per wave merge:** `cd frontend && npm test` (and `npm run build` / `npm run lint`)
- **Phase gate:** Full suite green + `next build` clean before `$gsd-verify-work`

### Wave 0 Gaps
- [ ] `frontend/lib/seo/salaryParser.test.ts` — covers `SEOO-02` conservative `baseSalary` extraction
- [ ] `frontend/lib/seo/jobPosting.test.ts` — covers `SEOO-02` `JobPosting` JSON-LD rules (`D-05`..`D-08`)
- [ ] `frontend/lib/seo/sitemapJobs.test.ts` — covers `SEOO-01` pagination (`limit=50`) and graceful degradation (`D-10`)
- [ ] `frontend/lib/seo/seoRoutes.test.ts` — covers `robots.ts` and `sitemap.ts` output (`D-09`, `D-10`)
- [ ] `frontend/lib/seo/metadataContract.test.ts` — covers canonicals, `noindex` on `?q=`/`?vaga=`, admin `noindex`, GSC verification (`D-11`..`D-13`)
- [ ] `frontend/lib/seo/jobPageContract.test.ts` — covers `/vagas/[id]` 404/error/JSON-LD/analytics & `JobDetailDialog` link (`D-01`..`D-04`)

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Public read-only SEO routes; no auth changes |
| V3 Session Management | no | No session changes |
| V4 Access Control | yes | `JobPublic` schema excludes `contact_email`/`contact_phone`; `RevealContact` remains Turnstile-gated on `/vagas/[id]`; `/admin/*` disallowed in `robots.ts` and `noindex` in `admin/layout.tsx` |
| V5 Input Validation | yes | Validate `id` with `isUuid(id)` before calling backend; sanitize JSON-LD with `.replace(/</g, "\\u003c")` |
| V6 Cryptography | no | Not applicable |

### Known Threat Patterns for Next.js SSR + JSON-LD

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| XSS via `dangerouslySetInnerHTML` in JSON-LD | Tampering | Escape `<` as `\u003c` after `JSON.stringify(jobPosting)` (`Next.js JSON-LD Guide`) |
| Contact / PII scraping via SSR HTML or JSON-LD | Information Disclosure | Use `JobPublic` only (no contact fields exist on type); keep `RevealContact` behind Turnstile |
| Backend enumeration / unnecessary calls on malformed `/vagas/[id]` | Denial of Service | Check `isUuid(id)` before calling `fetchJob(id)` |

## Sources

### Primary (HIGH confidence)
- Local Next.js `16.4.6` documentation (`frontend/node_modules/next/dist/docs/01-app/`): `sitemap.md`, `robots.md`, `json-ld.md`, `generate-metadata.md`
- Repository source files: `frontend/app/(public)/layout.tsx`, `frontend/app/(public)/page.tsx`, `frontend/lib/jobs.ts`, `frontend/lib/filters.ts`, `frontend/components/board/JobDetailDialog.tsx`, `backend/app/api/v1/public.py`, `backend/app/schemas/job.py`
- Google Search Central `JobPosting` structured data guidelines (`developers.google.com/search/docs/appearance/structured-data/job-posting`)

### Secondary (MEDIUM confidence)
- None needed.

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — verified against `frontend/package.json` and bundled Next.js `16.4.6` docs.
- Architecture: HIGH — all integration points, backend pagination limits (`le=50`), and error boundaries inspected directly in codebase.
- Pitfalls: HIGH — `sitemap.ts` caching behavior, FastAPI `limit=50` cap, and Google `hiringOrganization` vs `D-06` verified from primary sources.

**Research date:** 2026-12-14
**Valid until:** 2027-01-13 (30 days; Next.js 16 APIs and Google JobPosting spec are stable)
