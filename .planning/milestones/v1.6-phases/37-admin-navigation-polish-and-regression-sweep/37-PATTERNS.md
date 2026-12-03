# Phase 37: Admin Navigation Polish and Regression Sweep - Pattern Map

**Mapped:** 2026-12-02
**Files analyzed:** 7
**Analogs found:** 6 / 7

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `frontend/app/admin/paste/page.tsx` | page/route (server) | render | self + `frontend/components/admin/AdminChrome.tsx` link pattern | exact |
| `frontend/app/admin/review/page.tsx` | page/route (client) | render | self + `frontend/components/admin/AdminChrome.tsx` link pattern | exact |
| `frontend/app/admin/social-posts/page.tsx` | page/route (client) | render | self + `frontend/components/admin/AdminChrome.tsx` link pattern | exact |
| `frontend/app/admin/integracoes/page.tsx` | page/route (server) | render | self + `frontend/components/admin/AdminChrome.tsx` link pattern | exact |
| `frontend/components/admin/AdminBackToPanelLink.tsx` | component | render | `frontend/components/admin/AdminChrome.tsx` | role-match |
| `frontend/lib/adminNavigation.contract.test.ts` | test (static contract) | file-read/assert | `frontend/lib/chatComposer.contract.test.ts` | exact |
| `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md` | doc/checklist | N/A | `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-VALIDATION.md` | partial |

## Pattern Assignments

### `frontend/app/admin/paste/page.tsx` (page/route server, render) — MODIFY

**Current state:** `frontend/app/admin/paste/page.tsx` lines 1-13

```tsx
import { Suspense } from "react";

export default async function Page() {
  const { default: ExtractForm } = await import("./ExtractForm");
  return (
    <main className="py-8">
      <h1 className="text-6xl font-bold tracking-tight mb-3">Admin — Colar vagas</h1>
      <Suspense fallback={<p className="text-fg-muted">Carregando...</p>}>
        <ExtractForm />
      </Suspense>
    </main>
  );
}
```

**Insertion point:** Add "Voltar para Painel admin" link above the `h1`, inside the existing page content wrapper.

**Critical pitfall (RESEARCH Pitfall 5):** This page currently returns `<main className="py-8">` while `AdminChrome` already provides `<main>` (`frontend/components/admin/AdminChrome.tsx` line 72-74). Do **not** introduce another `<main>`. When adding the back link, keep the change minimal; if restructuring, prefer a fragment/div wrapper — do not worsen nested-main semantics.

**Expected pattern (direct markup variant):**
```tsx
import Link from "next/link";
import { Suspense } from "react";

export default async function Page() {
  const { default: ExtractForm } = await import("./ExtractForm");
  return (
    <div className="py-8">
      <Link
        href="/admin"
        className="mb-3 inline-flex min-h-11 items-center text-sm text-fg-muted transition-colors hover:text-fg focus-visible:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60"
      >
        ← Voltar para Painel admin
      </Link>
      <h1 className="text-6xl font-bold tracking-tight mb-3">Admin — Colar vagas</h1>
      <Suspense fallback={<p className="text-fg-muted">Carregando...</p>}>
        <ExtractForm />
      </Suspense>
    </div>
  );
}
```

**Or shared-component variant (preferred for consistency, D-31):**
```tsx
import { Suspense } from "react";
import { AdminBackToPanelLink } from "@/components/admin/AdminBackToPanelLink";

export default async function Page() {
  const { default: ExtractForm } = await import("./ExtractForm");
  return (
    <div className="py-8">
      <AdminBackToPanelLink />
      <h1 className="text-6xl font-bold tracking-tight mb-3">Admin — Colar vagas</h1>
      <Suspense fallback={<p className="text-fg-muted">Carregando...</p>}>
        <ExtractForm />
      </Suspense>
    </div>
  );
}
```

**NAV-01 constraints:** exact label `Voltar para Painel admin`, explicit `href="/admin"`, no `router.back()` / `history.back()` / referrer logic.

---

### `frontend/app/admin/review/page.tsx` (page/route client, render) — MODIFY

**Current state:** `frontend/app/admin/review/page.tsx` lines 1-21

```tsx
"use client";

import { Suspense } from "react";

import { ReviewQueue } from "@/app/admin/review/ReviewQueue";

export default function Page() {
  return (
    <div>
      <h1 className="text-[20px] font-semibold leading-tight [overflow-wrap:anywhere] [text-wrap:balance]">
        Revisão de vagas
      </h1>
      <p className="mt-1 text-[14px] text-fg-muted">
        Confira o texto-fonte ao lado e aprove para publicar.
      </p>
      <Suspense fallback={<p className="text-fg-muted">Carregando...</p>}>
        <ReviewQueue />
      </Suspense>
    </div>
  );
}
```

**Insertion point:** Add back link as first child inside the outer `<div>`, immediately above `<h1>`.

**Expected pattern (shared component):**
```tsx
"use client";

import { Suspense } from "react";

import { ReviewQueue } from "@/app/admin/review/ReviewQueue";
import { AdminBackToPanelLink } from "@/components/admin/AdminBackToPanelLink";

export default function Page() {
  return (
    <div>
      <AdminBackToPanelLink />
      <h1 className="text-[20px] font-semibold leading-tight [overflow-wrap:anywhere] [text-wrap:balance]">
        Revisão de vagas
      </h1>
      <p className="mt-1 text-[14px] text-fg-muted">
        Confira o texto-fonte ao lado e aprove para publicar.
      </p>
      <Suspense fallback={<p className="text-fg-muted">Carregando...</p>}>
        <ReviewQueue />
      </Suspense>
    </div>
  );
}
```

**Notes:** Client component is fine; `next/link` works in client components. No `router.back()` needed/imported.

---

### `frontend/app/admin/social-posts/page.tsx` (page/route client, render) — MODIFY

**Current state:** `frontend/app/admin/social-posts/page.tsx` lines 1-21

```tsx
"use client";

import { Suspense } from "react";

import { SocialPostsClient } from "@/app/admin/social-posts/SocialPostsClient";

export default function Page() {
  return (
    <div>
      <h1 className="text-3xl font-semibold leading-tight tracking-tight">
        Publicações no Facebook
      </h1>
      <p className="mt-2 text-fg-muted">
        Acompanhe o status, erros e links das publicações sociais das vagas.
      </p>
      <Suspense fallback={<p className="text-fg-muted">Carregando...</p>}>
        <SocialPostsClient />
      </Suspense>
    </div>
  );
}
```

**Insertion point:** First child inside outer `<div>`, above `<h1>`. Same pattern as review.

**Expected pattern:**
```tsx
"use client";

import { Suspense } from "react";

import { SocialPostsClient } from "@/app/admin/social-posts/SocialPostsClient";
import { AdminBackToPanelLink } from "@/components/admin/AdminBackToPanelLink";

export default function Page() {
  return (
    <div>
      <AdminBackToPanelLink />
      <h1 className="text-3xl font-semibold leading-tight tracking-tight">
        Publicações no Facebook
      </h1>
      <p className="mt-2 text-fg-muted">
        Acompanhe o status, erros e links das publicações sociais das vagas.
      </p>
      <Suspense fallback={<p className="text-fg-muted">Carregando...</p>}>
        <SocialPostsClient />
      </Suspense>
    </div>
  );
}
```

---

### `frontend/app/admin/integracoes/page.tsx` (page/route server, render) — MODIFY

**Current state:** `frontend/app/admin/integracoes/page.tsx` lines 1-24

```tsx
import { Suspense } from "react";
import { IntegrationsClient } from "@/app/admin/integracoes/IntegrationsClient";

export default function Page() {
  return (
    <div>
      <h1 className="text-3xl font-semibold leading-tight tracking-tight">
        Integrações
      </h1>
      <p className="mt-2 text-fg-muted">
        Conecte sua Página do Facebook para gerenciar a integração e acompanhar
        a prontidão do Instagram.
      </p>

      <Suspense
        fallback={
          <p className="mt-6 text-fg-muted">Carregando integrações...</p>
        }
      >
        <IntegrationsClient />
      </Suspense>
    </div>
  );
}
```

**Insertion point:** First child inside outer `<div>`, above `<h1>`.

**Expected pattern:**
```tsx
import { Suspense } from "react";
import { IntegrationsClient } from "@/app/admin/integracoes/IntegrationsClient";
import { AdminBackToPanelLink } from "@/components/admin/AdminBackToPanelLink";

export default function Page() {
  return (
    <div>
      <AdminBackToPanelLink />
      <h1 className="text-3xl font-semibold leading-tight tracking-tight">
        Integrações
      </h1>
      <p className="mt-2 text-fg-muted">
        Conecte sua Página do Facebook para gerenciar a integração e acompanhar
        a prontidão do Instagram.
      </p>

      <Suspense
        fallback={
          <p className="mt-6 text-fg-muted">Carregando integrações...</p>
        }
      >
        <IntegrationsClient />
      </Suspense>
    </div>
  );
}
```

---

### `frontend/components/admin/AdminBackToPanelLink.tsx` (component, render) — CREATE (discretionary, recommended by D-31/RESEARCH)

**Closest analog:** `frontend/components/admin/AdminChrome.tsx` lines 55-66 (admin nav link style pattern)

**Style analog (AdminChrome, lines 55-66):**
```tsx
<Link
  href="/admin/social-posts"
  className="inline-flex min-h-11 items-center text-sm text-fg-muted transition-colors hover:text-fg focus-visible:text-fg"
>
  Publicações
</Link>
```

**Analog imports (AdminChrome, lines 1-7):**
```tsx
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { LogoutButton } from "@/components/admin/LogoutButton";
```

**Recommended implementation:** Server-compatible component (no `"use client"` needed, no hooks). Use `next/link` only. Adapt AdminChrome link style to D-02: discreet, muted, focus-visible ring for clear keyboard focus, `mb-3` spacing above h1. D-03 requires exact label and no `router.back()`.

```tsx
import Link from "next/link";

export function AdminBackToPanelLink() {
  return (
    <Link
      href="/admin"
      className="mb-3 inline-flex min-h-11 items-center text-sm text-fg-muted transition-colors hover:text-fg focus-visible:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60"
    >
      ← Voltar para Painel admin
    </Link>
  );
}
```

**Design constraints to preserve:**
- Exact visible label: `← Voltar para Painel admin` (D-02/D-03/NAV-01)
- Destination: `href="/admin"` only (D-03)
- No `router.back()`, `history.back()`, `useRouter().back()`, or referrer-based behavior (D-03/NAV-01)
- Discreet: `text-sm text-fg-muted`, not button-styled (D-02)
- Keyboard/focus visible: `focus-visible:*` and `min-h-11` tap target (NAV-01, D-02, Pitfall 1)
- Rendered in page content, above h1, not in `AdminChrome` (D-01/D-04)

**Alternative (discretionary):** Duplicate the markup in all 4 pages instead of creating this component. Acceptable per D-31, but shared component reduces drift.

---

### `frontend/lib/adminNavigation.contract.test.ts` (test, file-read/assert) — CREATE (Wave 0, D-06)

**Closest analog:** `frontend/lib/chatComposer.contract.test.ts` (exact match — static source-contract test, reads frontend files with `node:fs/path`, Vitest node environment).

**Analog imports/helper (chatComposer.contract.test.ts, lines 1-7):**
```ts
import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}
```

**Analog test structure (chatComposer.contract.test.ts, lines 9-30):**
```ts
describe("Phase 34 ChatComposer city-contract guard (CITY-01)", () => {
  it("contains only the 4 supported city example strings and a generic placeholder", () => {
    const source = readFrontendFile("components", "board", "chat", "ChatComposer.tsx");

    expect(source).toContain("Dev pleno em Americana");
    // ...
  });

  it("does not contain unsupported/stale city or modality examples", () => {
    const source = readFrontendFile("components", "board", "chat", "ChatComposer.tsx");

    expect(source).not.toMatch(/s[aAã]o paulo/i);
    // ...
  });
});
```

**Second analog (publicEnv.contract.test.ts, lines 1-8, 9-26):** same helper pattern; confirms convention of `describe("Phase ... contract", ...)` and `readFrontendFile(...)`.

**Recommended implementation skeleton:**
```ts
import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}

const TARGET_PAGES = [
  ["app", "admin", "paste", "page.tsx"],
  ["app", "admin", "review", "page.tsx"],
  ["app", "admin", "social-posts", "page.tsx"],
  ["app", "admin", "integracoes", "page.tsx"],
] as const;

describe("Phase 37 Admin navigation contract (NAV-01)", () => {
  it.each(TARGET_PAGES)("has explicit Voltar para Painel admin link to /admin (%s)", (...segments) => {
    const source = readFrontendFile(...segments);
    expect(source).toContain('href="/admin"');
    expect(source).toContain("Voltar para Painel admin");
  });

  it.each(TARGET_PAGES)("has no history-dependent back navigation (%s)", (...segments) => {
    const source = readFrontendFile(...segments);
    expect(source).not.toMatch(/router\.back\(|history\.back\(/);
  });

  // Optional but useful: assert focus-visible/muted style tokens appear in page or shared component
  it("shared back-link component uses muted/focus-visible pattern when present", () => {
    // if using shared component, read it; otherwise assert tokens in pages
  });
});
```

**Test constraints:**
- Lives under `frontend/lib/` so Vitest picks it up (`frontend/vitest.config.ts` includes `lib/**/*.test.ts`).
- Use `node:fs`/`node:path` and `process.cwd()` like existing contract tests (Vitest env is `node`).
- Assert exact label `Voltar para Painel admin` and `href="/admin"` (D-03/NAV-01).
- Assert absence of `router.back(` and `history.back(` (D-03/NAV-01). Consider also `useRouter`+`.back` if being strict, but avoid false positives.
- If shared component is extracted, the test may check either the page includes the component or the component contains the contract; be explicit so the guard is meaningful.
- Keep it static/fast; no render harness needed (D-05/D-06).

---

### `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md` (doc/checklist, N/A) — CREATE (discretionary, D-05/D-33)

**Closest analog:** `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-VALIDATION.md` lines 60-66 (manual-only verification table). No existing `*MANUAL-SMOKE*.md` files found in `.planning/phases/`.

**Analog content (37-VALIDATION.md, lines 60-66):**
```md
## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Back link visible and non-obstructive on desktop/mobile in 4 admin screens | NAV-01 | Visual layout/obstruction is fragile in static tests; Playwright not installed | Open `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes` on desktop and ~390px mobile viewport; confirm "Voltar para Painel admin" appears above h1, does not obscure primary actions, has visible keyboard focus, and navigates to `/admin`. |
```

**Recommended structure:**
```md
# Phase 37 Manual Smoke Checklist

**Phase:** 37 - Admin Navigation Polish and Regression Sweep
**Requirements:** NAV-01 (+ v1.6 regression smoke)
**Date:** YYYY-MM-DD

## Desktop Smoke (~1280px)

- [ ] `/admin/paste` — "← Voltar para Painel admin" visible above h1, does not obscure actions, keyboard focus visible, click goes to `/admin`
- [ ] `/admin/review` — same checks
- [ ] `/admin/social-posts` — same checks
- [ ] `/admin/integracoes` — same checks

## Mobile Smoke (~390px viewport)

- [ ] `/admin/paste` — link visible above h1, no overlap with primary actions, tap target comfortable, focus visible via keyboard, navigates to `/admin`
- [ ] `/admin/review` — same checks
- [ ] `/admin/social-posts` — same checks
- [ ] `/admin/integracoes` — same checks

## Regression Spot Checks (if not covered by automated run in this session)

- [ ] City contract: no old city/slugs in active UI flows touched by phase
- [ ] Salary: touched flows still normalize missing/blank to "A combinar" (spot check only; automated suite authoritative)
- [ ] Social drafts: no auto-publish/dispatch behavior observed; draft states unchanged by nav change

## Result

- **Status:** pending / pass / fail
- **Notes:**
```

**Notes:** Location/name discretionary per D-33. Keep short and auditable. Automated invariants remain authoritative for city/salary/social; manual checklist covers visual/browser smoke only.

## Shared Patterns

### Explicit Admin Back Link (NAV-01)
**Source:** `frontend/components/admin/AdminChrome.tsx` lines 55-66 (style baseline), adapted by D-01/D-02/D-03.
**Apply to:** `frontend/app/admin/paste/page.tsx`, `frontend/app/admin/review/page.tsx`, `frontend/app/admin/social-posts/page.tsx`, `frontend/app/admin/integracoes/page.tsx` (or the shared `AdminBackToPanelLink.tsx` component they consume).

```tsx
import Link from "next/link";

<Link
  href="/admin"
  className="mb-3 inline-flex min-h-11 items-center text-sm text-fg-muted transition-colors hover:text-fg focus-visible:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60"
>
  ← Voltar para Painel admin
</Link>
```

**Rules:** fixed `/admin` target; exact label; no `router.back()`/`history.back()`; discreet muted style; keyboard/focus visible; `min-h-11` tap target.

### Static Frontend Contract Test (Vitest, node env)
**Source:** `frontend/lib/chatComposer.contract.test.ts` lines 1-7, 9-30; `frontend/lib/publicEnv.contract.test.ts` lines 1-8.
**Apply to:** `frontend/lib/adminNavigation.contract.test.ts` and any future small UI/source contract guards.

```ts
import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}

describe("...", () => {
  it("...", () => {
    const source = readFrontendFile("app", "admin", "paste", "page.tsx");
    expect(source).toContain("...");
    expect(source).not.toMatch(/.../);
  });
});
```

**Rules:** Use `readFrontendFile` with `process.cwd()`; tests live in `frontend/lib/**/*.test.ts` per `frontend/vitest.config.ts`; keep assertions stable and source-focused.

### Admin Page Content Wrapper (existing, preserve)
**Source:** all four target pages.
**Apply to:** modifications in all four pages.

```tsx
// Server page pattern (paste, integracoes): may be async/default export; paste currently has nested <main> - avoid adding another.
export default function Page() {
  return (
    <div>
      {/* back link here */}
      <h1 ...>...</h1>
      ...
    </div>
  );
}
```

**Rules:** Place back link above `h1` in page content (D-01). Do not move link into `AdminChrome` (D-04). Preserve existing Suspense/fallback behavior. In `paste/page.tsx`, avoid nested `<main>` (Pitfall 5).

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md` | doc/checklist | N/A | No `*MANUAL-SMOKE*.md` artifacts exist in `.planning/phases/`. Closest reference is the manual-verification table in `37-VALIDATION.md`; create a short, auditable checklist per D-05/D-33. |

## Metadata

**Analog search scope:** `frontend/app/admin/`, `frontend/components/admin/`, `frontend/lib/`, `.planning/phases/37-*`
**Files scanned:** ~18 (4 target pages, admin layout/page/chrome, 8 admin components, 2 contract tests, vitest config, phase validation/context/research)
**Pattern extraction date:** 2026-12-02
**Key constraints carried into patterns:** D-01 content placement, D-02 discreet muted/focus style, D-03 exact label + `href="/admin"` + no `router.back()`, D-04 AdminChrome unchanged, D-05/D-06 hybrid regression sweep, Pitfall 5 avoid nested `<main>` in paste page.
