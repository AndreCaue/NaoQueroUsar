# Phase 50: SEO Técnico, Search Console e Dados Estruturados - Pattern Map

**Mapped:** 2026-12-14
**Files analyzed:** 26 (15 new, 11 modified)
**Analogs found:** 24 / 26

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `frontend/lib/seo/siteUrl.ts` | utility | config | `frontend/lib/publicEnv.ts` | exact |
| `frontend/lib/seo/salaryParser.ts` | utility | transform | `frontend/lib/cities.ts` | role-match |
| `frontend/lib/seo/jobPosting.ts` | utility | transform | `frontend/lib/format.ts` | role-match |
| `frontend/lib/seo/sitemapJobs.ts` | service | request-response | `frontend/lib/jobs.ts` | exact |
| `frontend/app/robots.ts` | route | config | — (Next.js `MetadataRoute.Robots`) | no-analog |
| `frontend/app/sitemap.ts` | route | request-response | — (Next.js `MetadataRoute.Sitemap`) | no-analog |
| `frontend/app/(public)/vagas/[id]/page.tsx` | route | request-response | `frontend/app/(public)/page.tsx` | exact |
| `frontend/app/(public)/vagas/[id]/not-found.tsx` | component | request-response | `frontend/app/(public)/error.tsx` | role-match |
| `frontend/components/board/JobDetailView.tsx` | component | event-driven | `frontend/components/board/JobDetailDialog.tsx` | exact |
| `frontend/lib/seo/salaryParser.test.ts` | test | transform | `frontend/lib/publicEnv.test.ts` | exact |
| `frontend/lib/seo/jobPosting.test.ts` | test | transform | `frontend/lib/publicEnv.test.ts` | exact |
| `frontend/lib/seo/sitemapJobs.test.ts` | test | request-response | `frontend/lib/publicEnv.test.ts` | role-match |
| `frontend/lib/seo/seoRoutes.test.ts` | test | request-response | `frontend/lib/analytics/contract.test.ts` | role-match |
| `frontend/lib/seo/metadataContract.test.ts` | test | config | `frontend/lib/analytics/contract.test.ts` | exact |
| `frontend/lib/seo/jobPageContract.test.ts` | test | request-response | `frontend/lib/analytics/contract.test.ts` | exact |
| `frontend/app/(public)/layout.tsx` | layout | config | `frontend/app/(public)/layout.tsx` (in-place) | exact |
| `frontend/app/(public)/page.tsx` | route | request-response | `frontend/app/(public)/page.tsx` (in-place) | exact |
| `frontend/app/(public)/doacoes/page.tsx` | route | request-response | `frontend/app/(public)/privacidade/page.tsx` | exact |
| `frontend/app/(public)/privacidade/page.tsx` | route | request-response | `frontend/app/(public)/privacidade/page.tsx` (in-place) | exact |
| `frontend/app/(public)/termos-de-uso/page.tsx` | route | request-response | `frontend/app/(public)/termos-de-uso/page.tsx` (in-place) | exact |
| `frontend/app/admin/layout.tsx` | layout | config | `frontend/app/admin/layout.tsx` (in-place) | exact |
| `frontend/components/board/JobDetailDialog.tsx` | component | event-driven | `frontend/components/board/JobDetailDialog.tsx` (in-place) | exact |
| `frontend/lib/analytics/types.ts` | utility | config | `frontend/lib/analytics/types.ts` (in-place) | exact |
| `frontend/lib/analytics/viewDeduplication.ts` | utility | event-driven | `frontend/lib/analytics/viewDeduplication.ts` (in-place) | exact |
| `frontend/.env.example` | config | config | `frontend/.env.example` (in-place) | exact |
| `docs/analytics-setup.md` | docs | config | `docs/analytics-setup.md` (in-place) | exact |

---

## Pattern Assignments

### `frontend/lib/seo/siteUrl.ts` (utility, config)

**Analog:** `frontend/lib/publicEnv.ts` (and `SITE_URL` in `frontend/app/(public)/layout.tsx` lines 15-17)

**Pure parser + static `process.env.NEXT_PUBLIC_*` wrapper pattern** (`frontend/lib/publicEnv.ts`, lines 40-55):
```typescript
export function parseDonationUrl(value: string | undefined): string | null {
  const normalized = value?.trim();
  if (!normalized) return null;
  try {
    const parsed = new URL(normalized);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return null;
    return parsed.toString();
  } catch {
    return null;
  }
}

export function getDonationUrl(): string | null {
  // Static property access required for Next.js NEXT_PUBLIC inlining in client bundles.
  return parseDonationUrl(process.env.NEXT_PUBLIC_DONATION_URL);
}
```

**Existing `SITE_URL` normalization** (`frontend/app/(public)/layout.tsx`, lines 15-17):
```typescript
const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL?.trim().replace(/\/+$/, "") ||
  "https://empreganoix.com.br";
```

Apply this split (`parseSiteUrl(value)` + `getSiteUrl()`, and `parseGoogleSiteVerification(value)` + `getGoogleSiteVerification()`) so unit tests can test pure functions without mutating `process.env`, while Next.js inlines `process.env.NEXT_PUBLIC_*` via static property access.

---

### `frontend/lib/seo/salaryParser.ts` (utility, transform)

**Analog:** `frontend/lib/cities.ts` (pure normalization/parsing helpers with `null` fallback on ambiguous input)

**Pure parser with conservative `null` return** (`frontend/lib/cities.ts`, lines 105-116):
```typescript
export function resolveCitySlugFromText(
  value: string | null | undefined,
): CitySlug | null {
  if (typeof value !== "string") {
    return null;
  }
  const key = fold(value);
  if (!key) {
    return null;
  }
  return CITY_TEXT_TO_SLUG.get(key) ?? null;
}
```

Apply the same strict `null`-on-ambiguity contract for `parseSalaryForJobPosting(salary: string | null | undefined)`: return `null` whenever `salary` is empty, `"A combinar"`, non-BRL, or contains ambiguous qualifiers (`hora`, `dia`, `semana`, `comissão`, `%`, etc.), returning structured `{ value }` or `{ minValue, maxValue }` with `currency: "BRL"` only for clear BRL numeric values/ranges.

---

### `frontend/lib/seo/jobPosting.ts` (utility, transform)

**Analog:** `frontend/lib/format.ts` and `frontend/lib/cities.ts`

**Input contract (`JobPublic`)** (`frontend/lib/api.ts`, lines 12-24):
```typescript
export interface JobPublic {
  id: string;
  title: string;
  company: string | null;
  activities: string | null;
  requirements: string | null;
  salary: string | null;
  benefits: string | null;
  city: string;
  status: JobStatus;
  created_at: string; // ISO 8601
  expires_at: string; // ISO 8601
}
```

**City label helper** (`frontend/lib/cities.ts`, lines 74-86):
```typescript
export function cityLabel(canonical: string): string {
  if (!canonical) {
    return "";
  }
  const key = fold(canonical);
  const found = CITY_OPTIONS.find(
    (option) =>
      fold(option.canonical) === key ||
      fold(option.label) === key ||
      fold(option.slug) === key,
  );
  return found ? found.label : canonical;
}
```

Use `cityLabel(job.city)` for `jobLocation.address.addressLocality`, compose `description` strictly from non-empty `activities`, `requirements`, `benefits`, and `salary` (falling back to `job.title` + city), omit `hiringOrganization` when `!job.company?.trim()`, and omit `baseSalary` when `parseSalaryForJobPosting(job.salary)` returns `null`.

---

### `frontend/lib/seo/sitemapJobs.ts` (service, request-response)

**Analog:** `frontend/lib/jobs.ts`

**Env resolution, timeout, `cache: "no-store"`, and error handling** (`frontend/lib/jobs.ts`, lines 16-21, 41-75):
```typescript
const API =
  process.env.BACKEND_API_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://localhost:8000";

const TIMEOUT_MS = 15_000;
// ...
async function request(path: string): Promise<Response> {
  try {
    return await fetch(`${API}${path}`, {
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch (error) {
    if (
      error instanceof Error &&
      (error.name === "TimeoutError" || error.name === "AbortError")
    ) {
      throw new BoardError("timeout");
    }
    throw new BoardError("network");
  }
}
```

**Backend response shape** (`frontend/lib/api.ts`, lines 113-119):
```typescript
export interface JobListResponse {
  items: JobPublic[];
  page: number;
  limit: number;
  total: number;
  available_cities: string[];
}
```

Crucial differences for `sitemapJobs.ts`:
- Paginate with `limit=50` (backend `/api/v1/public/jobs` enforces `le=50`; `PAGE_SIZE = 24` in `filters.ts` is for UI).
- Use a shorter timeout (e.g., `5_000`–`8_000` ms) and wrap the entire pagination loop in `try/catch`, returning `[]` (or collected items / empty array) on any error/timeout so `app/sitemap.ts` degrades safely to static routes (D-10).

---

### `frontend/app/(public)/vagas/[id]/page.tsx` (route, request-response)

**Analog:** `frontend/app/(public)/page.tsx`

**Imports and `fetchJob` / `isUuid` pattern** (`frontend/app/(public)/page.tsx`, lines 1-17, 44-52):
```typescript
import Link from "next/link";
import { isUuid } from "@/lib/filters";
import { fetchJob } from "@/lib/jobs";
```
```typescript
  const rawVaga = filters.vaga?.trim() || null;
  const vaga = rawVaga && isUuid(rawVaga) ? rawVaga : null;
  const malformedVaga = Boolean(rawVaga && !vaga);
```

In `vagas/[id]/page.tsx`:
- `params` in Next.js 16 is `Promise<{ id: string }>` and must be `await`ed.
- Wrap `fetchJob` in `import { cache } from "react"` (`const getCachedJob = cache(fetchJob)`) so `generateMetadata` and `Page` share one `no-store` backend fetch per request.
- If `!isUuid(id)`, call `notFound()` from `next/navigation` before calling the backend.
- If `await getCachedJob(id)` returns `null`, call `notFound()`.
- Do **not** catch `BoardError`: let it propagate to `frontend/app/(public)/error.tsx` (D-04).
- Emit `<script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jobPosting).replace(/</g, "\\u003c") }} />` only on this page (D-05).

---

### `frontend/app/(public)/vagas/[id]/not-found.tsx` (component, request-response)

**Analog:** `frontend/app/(public)/error.tsx` (and the not-found panel in `frontend/app/(public)/page.tsx`, lines 101-116)

**Styling and CTA button tokens** (`frontend/app/(public)/page.tsx`, lines 22-23, 102-115):
```tsx
const SECONDARY_BUTTON =
  "inline-flex h-11 items-center justify-center rounded-lg border border-line-strong px-4 text-sm font-semibold text-fg transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft";
```
```tsx
<section
  role="status"
  className="mt-4 rounded-[16px] border border-line bg-surface p-6 text-center"
>
  <h2 className="text-xl font-semibold text-fg">
    Vaga não encontrada
  </h2>
  <p className="mt-2 text-base text-fg-muted">
    Esta vaga não está mais disponível ou o link está incorreto.
  </p>
  <Link href="/" className={`mt-6 ${SECONDARY_BUTTON}`}>
    Limpar filtros
  </Link>
</section>
```

Adapt copy in pt-BR with `<Link href="/">Ver todas as vagas</Link>` (D-01, D-04).

---

### `frontend/components/board/JobDetailView.tsx` (component, event-driven)

**Analog:** `frontend/components/board/JobDetailDialog.tsx`

**Imports & helpers** (`frontend/components/board/JobDetailDialog.tsx`, lines 1-37):
```tsx
"use client";

import { useEffect, useState } from "react";

import {
  trackJobViewOnce,
  type JobViewSourceType,
} from "@/lib/analytics/viewDeduplication";
import type { JobPublic } from "@/lib/api";
import { cityLabel } from "@/lib/cities";
import { formatDateBR } from "@/lib/format";

import { RevealContact } from "./RevealContact";
import { ReportJobDialog } from "./ReportJobDialog";
```

**Analytics view tracking** (`frontend/components/board/JobDetailDialog.tsx`, lines 87-91):
```tsx
  useEffect(() => {
    if (open && job) {
      trackJobViewOnce(job, sourceType);
    }
  }, [open, job, sourceType]);
```

**Detail sections & footer** (`frontend/components/board/JobDetailDialog.tsx`, lines 150-191):
- Render `Atividades`, `Requisitos`, `Benefícios`, `Salário`, `Local` (`cityLabel(job.city)`), `Publicada em {formatDateBR(job.created_at)}`, `Encerra em {formatDateBR(job.expires_at)}` as JSX text nodes only.
- Mount `<RevealContact job={job} />` (note: check whether `onClose` is optional in `RevealContact` or pass a no-op/handle 404 via `router.refresh()`).
- Mount `<ReportJobDialog jobId={job.id} open={reportOpen} onClose={() => setReportOpen(false)} />`.
- Fire `trackJobViewOnce(job, "job_page")` in `useEffect` on mount (D-03).
- Include explicit `<Link href="/">Ver todas as vagas</Link>` (D-01).

---

### `frontend/components/board/JobDetailDialog.tsx` (component, event-driven)

**Analog:** In-place edit of `frontend/components/board/JobDetailDialog.tsx`

**Footer action area** (`frontend/components/board/JobDetailDialog.tsx`, lines 171-184):
```tsx
      <footer className="shrink-0 border-t border-line p-4">
        <RevealContact job={job} onClose={close} />
        {/* Secondary action, visually subordinate to the reveal CTA
            (UI-SPEC §B) — never interferes with the reveal flow. */}
        <div className="mt-3 flex justify-center">
          <button
            type="button"
            onClick={() => setReportOpen(true)}
            className="inline-flex h-11 items-center justify-center rounded-lg border border-line-strong px-4 text-sm font-semibold text-fg-muted transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
          >
            Reportar vaga
          </button>
        </div>
      </footer>
```

Add `<Link href={`/vagas/${job.id}`}>Abrir página da vaga</Link>` discreetly alongside `"Reportar vaga"` (using `gap-3 flex-wrap items-center justify-center`) so both users and crawlers discover `/vagas/[id]` (D-02).

---

### `frontend/app/(public)/layout.tsx`, `page.tsx`, `doacoes/page.tsx`, `privacidade/page.tsx`, `termos-de-uso/page.tsx`, `admin/layout.tsx` (metadata & layouts)

**Analog:** `frontend/app/(public)/layout.tsx` (lines 15-33) and `frontend/app/(public)/privacidade/page.tsx` (lines 1-9)

**Current public layout metadata** (`frontend/app/(public)/layout.tsx`, lines 15-33):
```typescript
const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL?.trim().replace(/\/+$/, "") ||
  "https://empreganoix.com.br";

export const metadata: Metadata = {
  title: "EmpregaNoix — Vagas sem cadastro",
  description:
    "Encontre vagas e o contato para se candidatar em segundos. Sem conta, sem login e sem burocracia.",
  metadataBase: new URL(SITE_URL),
  icons: {
    icon: "/icon.svg",
  },
  openGraph: {
    title: "EmpregaNoix — Vagas sem cadastro",
    description:
      "Encontre vagas e o contato para se candidatar em segundos. Sem conta, sem login e sem burocracia.",
    url: SITE_URL,
  },
};
```

Updates per decision:
- **`(public)/layout.tsx`**: Use `getSiteUrl()` and add `verification: googleVerification ? { google: googleVerification } : undefined` (D-13).
- **`(public)/page.tsx`**: Export `generateMetadata({ searchParams })` (awaiting `searchParams`), setting `alternates: { canonical: "/" }`, full `openGraph`, and `robots: { index: false, follow: true }` when `q` or `vaga` is non-empty (D-11, D-12).
- **`doacoes/page.tsx`**, **`privacidade/page.tsx`**, **`termos-de-uso/page.tsx`**: Ensure `title`, `description`, `alternates: { canonical: "/doacoes" | "/privacidade" | "/termos-de-uso" }`, and `openGraph` (D-12).
- **`admin/layout.tsx`** (lines 7-10): Add `robots: { index: false, follow: false }` to `metadata`.

---

### `frontend/lib/analytics/viewDeduplication.ts` & `types.ts` (utility, event-driven)

**Analog:** In-place edit of `frontend/lib/analytics/viewDeduplication.ts` (line 5)
```typescript
export type JobViewSourceType = "modal_card" | "deep_link" | "chatbot";
```
Extend to `"modal_card" | "deep_link" | "chatbot" | "job_page"` (D-03). `JobViewParams.source_type?: string` in `types.ts` already accepts `"job_page"`, or can be typed as `JobViewSourceType | string`.

---

### Wave 0 Unit & Contract Tests (`frontend/lib/seo/*.test.ts`)

**Analog 1 (pure helper unit tests):** `frontend/lib/publicEnv.test.ts` (lines 1-15)
```typescript
import { describe, expect, it } from "vitest";
import { parseAdsEnabled, ... } from "@/lib/publicEnv";

describe("parseAdsEnabled", () => {
  it("returns true when absent or empty (D-01 default visible)", () => {
    expect(parseAdsEnabled(undefined)).toBe(true);
  });
});
```
Apply to: `salaryParser.test.ts`, `jobPosting.test.ts`, `sitemapJobs.test.ts` (with `vi.stubGlobal("fetch", ...)`), `seoRoutes.test.ts`.

**Analog 2 (architectural/source contract tests):** `frontend/lib/analytics/contract.test.ts` (lines 1-8, 54-59)
```typescript
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}
```
Apply to: `metadataContract.test.ts`, `jobPageContract.test.ts`, `seoRoutes.test.ts`.

---

## Shared Patterns

### Canonical Site URL Resolution
**Source:** `frontend/lib/seo/siteUrl.ts` (extracted from `frontend/app/(public)/layout.tsx` lines 15-17)
**Apply to:** `app/(public)/layout.tsx`, `app/robots.ts`, `app/sitemap.ts`, `app/(public)/vagas/[id]/page.tsx`, `lib/seo/jobPosting.ts`.
- Always strip trailing slashes from `NEXT_PUBLIC_SITE_URL` and fall back to `"https://empreganoix.com.br"`.

### Public SSR Fetch & Error Boundary Propagation
**Source:** `frontend/lib/jobs.ts` (`fetchJob`, `BoardError`) + `frontend/app/(public)/error.tsx`
**Apply to:** `frontend/app/(public)/vagas/[id]/page.tsx`
- Validate UUID with `isUuid(id)` before calling `fetchJob(id)`.
- Return HTTP 404 via `notFound()` only on invalid UUID or `fetchJob(id) === null`.
- Never swallow `BoardError` on `/vagas/[id]`; let it bubble to `(public)/error.tsx`.
- Exception: `app/sitemap.ts` (`sitemapJobs.ts`) MUST catch all fetch/timeout/HTTP errors and degrade to static routes (D-10).

### Privacy & Contact Isolation
**Source:** `frontend/lib/api.ts` (`JobPublic`, lines 12-24) + `frontend/components/board/RevealContact.tsx`
**Apply to:** `frontend/lib/seo/jobPosting.ts`, `frontend/app/(public)/vagas/[id]/page.tsx`, `frontend/components/board/JobDetailView.tsx`
- `JobPublic` never contains `contact_email` or `contact_phone`.
- JSON-LD `JobPosting` and SSR HTML must never include or fabricate contact fields; contact reveal remains exclusively behind `RevealContact` (Turnstile).

---

## No Analog Found

Files using Next.js 16 file conventions not yet present in the repo (planner should use `RESEARCH.md` Code Examples 1 & 2 verified against `frontend/node_modules/next/dist/docs/01-app/03-api-reference/03-file-conventions/01-metadata/`):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `frontend/app/robots.ts` | route | config | First `MetadataRoute.Robots` file in repo; follow RESEARCH.md Code Example 1 |
| `frontend/app/sitemap.ts` | route | request-response | First `MetadataRoute.Sitemap` file in repo; must export `dynamic = "force-dynamic"` per RESEARCH.md Code Example 2 |

---

## Metadata

**Analog search scope:** `frontend/app/`, `frontend/lib/`, `frontend/components/board/`, `docs/`
**Files scanned:** 18 files read directly
**Pattern extraction date:** 2026-12-14
