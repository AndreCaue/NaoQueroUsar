# Phase 37: Admin Navigation Polish and Regression Sweep - Research

**Researched:** 2026-12-02
**Domain:** Next.js App Router admin navigation polish + v1.6 regression guards
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** O controle "Voltar para Painel admin" fica no conteúdo de cada uma das 4 telas alvo, como link discreto acima do `h1` da página (não no `AdminChrome` compartilhado). Isso mantém o controle explícito no contexto da página e evita acoplar o chrome à lista de rotas.
- **D-02:** Tratamento visual: link textual pequeno e discreto com seta (ex.: `← Voltar para Painel admin`), cor muted com hover/foco visível, alinhado ao padrão já usado no admin (`text-fg-muted`/`hover:text-fg`/foco visível). Não usar estilo de botão secundário destacado que compita com ações principais.
- **D-03:** O rótulo exato exigido por NAV-01 permanece "Voltar para Painel admin" e o destino é `/admin` por link explícito (`next/link` ou âncora equivalente), sem `router.back()` ou comportamento dependente de histórico.
- **D-04:** Manter a navegação de topo do `AdminChrome` como está ("Publicações" e "Integrações"). O novo link "Voltar para Painel admin" no conteúdo complementa o topo; não adicionar item "Painel" no nav do header para evitar ruído, especialmente em mobile.
- **D-05:** O regression sweep da v1.6 é híbrido: testes automatizados focados para invariantes estáveis + checklist manual curto para smoke visual/browser em desktop/mobile onde a automação for frágil ou ausente.
- **D-06:** Divisão da cobertura: automatizar contratos/API/componentes onde já houver padrão (cidades/slugs, boundaries de salário, idempotência/não-sobrescrita/não-publicação/não-dispatch de drafts sociais, presença de `href="/admin"` e ausência de `router.back()` nas 4 telas). Checklist manual cobre smoke visual/browser desktop/mobile.
- **D-07:** O guard de cidades antigas/slugs inspeciona código/runtime, contratos, fixtures e testes ativos. Ignorar `.planning/milestones` e artefatos históricos de planejamento, exceto referências operacionais ativas. Objetivo: pegar vazamentos reais sem falsos positivos em histórico intencional.

### OpenCode's Discretion
- Espaçamento, classes Tailwind exatas e tipografia do link, desde que discreto, consistente, acessível por teclado e com foco visível.
- Extrair componente compartilhado pequeno (ex.: link de retorno admin) ou repetir markup nas 4 páginas, desde que o resultado seja consistente e fácil de manter.
- Localização/nome exato dos arquivos de teste adicionados ou estendidos, desde que cubram os invariantes do critério 4.
- Formato e localização do checklist manual curto (artefato de fase, seção de verificação ou equivalente), desde que cubra smoke desktop/mobile das 4 telas e invariantes não automatizados.
- Estratégia de asserção para "sem `router.back()`" (teste estático, lint-like test, ou inspeção de código direcionada), desde que confiável.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| NAV-01 | Admin vê botão/link “Voltar para Painel admin” apontando para `/admin` nas telas `/admin/paste`, `/admin/review`, `/admin/social-posts` e `/admin/integracoes`, com rótulo claro e acessibilidade de teclado/foco visível (sem `router.back()`). | Codebase inspection of the 4 target pages + AdminChrome confirms insertion points above each `h1`; existing AdminChrome link classes provide the visual/a11y pattern; Next.js `Link` is the explicit-navigation primitive; static source-contract tests can guard `href="/admin"`, exact label, and absence of history-dependent navigation. |
</phase_requirements>

## Project Constraints (from AGENTS.md)

- Follow GSD workflow enforcement from `AGENTS.md` (planning artifacts/execution context in sync). [VERIFIED: AGENTS.md]
- Preserve locked stack/constraints: Next.js 16 App Router, Tailwind CSS, dark mode, pt-BR, admin único, no cadastro/login para público. [VERIFIED: AGENTS.md, PROJECT.md]
- No project skills found in `.claude/skills/` or `.agents/skills/`. [VERIFIED: glob returned no SKILL.md files]

## Summary

Phase 37 is a small, high-confidence brownfield polish phase. The navigation work is straightforward: add an explicit `next/link` to `/admin` above the `h1` in the four named admin pages, using the exact NAV-01 label and a muted, keyboard-visible style consistent with existing admin chrome. No data model, API, auth, or routing changes are needed. The main implementation risk is inconsistency (markup/styling/accessibility drifting across four pages) and accidental history-dependent navigation; both are easy to prevent with a tiny shared component and a static contract test.

The regression sweep is also well-bounded because Phases 34-36 already left strong automated invariants in place. City contract coverage exists in `backend/tests/test_city_contract_phase34.py`, `frontend/lib/cities.test.ts`, and `frontend/lib/chatComposer.contract.test.ts`. Salary boundary coverage exists in `backend/tests/test_admin_jobs.py`, `backend/tests/test_extractor.py`, and `backend/tests/test_extract_api.py`. Social draft prefill/idempotency/no-overwrite/failure-isolation coverage exists in `backend/tests/test_social_draft_prefill.py`, with publish/dispatch safety covered by social publish pipeline tests. The plan should reuse/extend these patterns and add only focused guards for the gaps named by D-06/D-07, plus a short manual smoke checklist for desktop/mobile browser behavior.

**Primary recommendation:** Add a small shared `AdminBackToPanelLink` component rendered above the `h1` in the four target pages, and cover NAV-01 + v1.6 invariants with focused contract/guard tests plus a short manual desktop/mobile checklist.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Explicit admin back navigation | Frontend UI (Next.js admin pages/components) | — | NAV-01 is a render/navigation affordance in admin screens; no backend behavior. |
| NAV-01 regression guard (href/label/no router.back) | Frontend test/tooling | — | Static source-contract tests are stable and match existing frontend test setup. |
| City/salary/social v1.6 invariants | Backend + Frontend contract tests (existing) | — | Invariants span API/schema/extraction and frontend contract surfaces; tests already live in both tiers. |
| Manual desktop/mobile smoke | QA verification artifact/process | — | Visual layout/obscured-actions/focus feel are browser concerns; automate only stable checks. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard | Confidence |
|---------|---------|---------|--------------|------------|
| Next.js (App Router) | 16.4.6 (package.json) | Admin routes/pages/layout | Existing app router; `next/link` provides explicit client/server-compatible navigation. | HIGH [VERIFIED: frontend/package.json, target page files] |
| React | 19.1.1 (package.json) | UI components | Already used by admin pages/components. | HIGH [VERIFIED: frontend/package.json] |
| Tailwind CSS | 4.3.3 (package.json) | Styling/focus/spacing | Existing admin styling uses Tailwind utility classes and tokens like `text-fg-muted`, `hover:text-fg`, `focus-visible:*`. | HIGH [VERIFIED: frontend/package.json, AdminChrome.tsx] |
| Vitest | ^2.1.9 (package.json) | Frontend unit/contract tests | Already configured for `lib/**/*.test.ts`; contract tests read source files via `node:fs`. | HIGH [VERIFIED: frontend/package.json, frontend/vitest.config.ts, frontend/lib/chatComposer.contract.test.ts] |
| pytest | 9.1.1 (pyproject.toml) | Backend regression tests | Existing backend suite covers city/salary/social invariants. | HIGH [VERIFIED: backend/pyproject.toml, backend/tests/*] |

### Supporting
| Library | Version | Purpose | When to Use | Confidence |
|---------|---------|---------|-------------|------------|
| node:fs/path (Node built-in) | Node runtime | Source-contract assertions | For NAV-01 static guard tests (label/href/no `router.back`/no history.back). | HIGH [VERIFIED: frontend/lib/chatComposer.contract.test.ts pattern] |
| pytest + Path/read_text (Python stdlib) | Python 3.11+ | Backend guard tests | If adding/extending static or data-contract guards; existing backend tests already use normal pytest patterns. | HIGH [VERIFIED: backend/pyproject.toml, backend tests] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Shared `AdminBackToPanelLink` component | Duplicate markup in 4 pages | Duplication is small now, but shared component reduces drift in label/classes/a11y. Either satisfies D-01/D-31; shared preferred. |
| Static source-contract test for NAV-01 | Playwright/E2E nav test | E2E would cover real clicks but adds setup/fragility; repo has no Playwright config/package. Static contract + manual smoke matches D-05/D-06. |
| `next/link` href="/admin" | `router.push('/admin')` onClick | `router.push` is explicit but unnecessary; link is simpler, semantic, accessible by default. `router.back()` is forbidden. |

**Installation:**
```bash
# No new packages required.
```

**Version verification:** Versions above are taken from local manifests, not external registries. [VERIFIED: frontend/package.json, backend/pyproject.toml]

## Architecture Patterns

### System Architecture Diagram

```text
Admin user on /admin/{paste|review|social-posts|integracoes}
        │
        │ sees page content
        ▼
[AdminBackToPanelLink]  (above h1, explicit Link href="/admin")
        │
        │ click / keyboard Enter
        ▼
[/admin Painel admin]
        │
        └─ no router.back(), no history dependency

Regression sweep (phase verification)
        │
        ├─ Automated: pytest/vitest contract & invariant tests
        │    ├─ NAV-01 static guard (label/href/no back)
        │    ├─ city contract guards (Phase 34 invariants)
        │    ├─ salary boundary guards (Phase 35 invariants)
        │    └─ social draft invariants (Phase 36 invariants)
        │
        └─ Manual: desktop/mobile smoke checklist
             ├─ link visible, not obscuring actions
             ├─ keyboard focus visible
             └─ target goes to /admin
```

### Recommended Project Structure
```text
frontend/
├── app/admin/paste/page.tsx              # add back link above h1
├── app/admin/review/page.tsx             # add back link above h1
├── app/admin/social-posts/page.tsx       # add back link above h1
├── app/admin/integracoes/page.tsx        # add back link above h1
├── components/admin/
│   ├── AdminChrome.tsx                   # unchanged per D-04
│   └── AdminBackToPanelLink.tsx          # optional small shared component
└── lib/
    └── adminNavigation.contract.test.ts  # NAV-01 static guard (name discretionary)

backend/tests/
├── test_city_contract_phase34.py         # existing city invariant coverage
├── test_admin_jobs.py                    # existing salary boundary coverage
├── test_extractor.py                     # existing salary extraction coverage
├── test_extract_api.py                   # existing extraction API salary coverage
└── test_social_draft_prefill.py          # existing social prefill invariants

.planning/phases/37-admin-navigation-polish-and-regression-sweep/
└── 37-MANUAL-SMOKE.md (or equivalent)    # discretionary checklist artifact
```

### Pattern 1: Explicit Back Link in Page Content
**What:** Render a small `Link href="/admin"` above the page `h1` in each target page; keep AdminChrome unchanged.
**When to use:** NAV-01 target screens where predictable return to panel is required.
**Example:**
```tsx
// Source: frontend/components/admin/AdminChrome.tsx style pattern [VERIFIED]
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

### Pattern 2: Static Source Contract Guard (Frontend)
**What:** Vitest test reads source files and asserts required tokens/absence of forbidden tokens.
**When to use:** Stable UI invariants where no component-render harness exists.
**Example:**
```ts
// Source: frontend/lib/chatComposer.contract.test.ts [VERIFIED]
import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function read(...segments: string[]) {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}

it("has explicit /admin back link and no history back", () => {
  const source = read("app", "admin", "paste", "page.tsx");
  expect(source).toContain('href="/admin"');
  expect(source).toContain("Voltar para Painel admin");
  expect(source).not.toMatch(/router\.back\(|history\.back\(/);
});
```

### Pattern 3: Regression Sweep = Reuse Existing Invariant Suites + Focused Gaps
**What:** Do not create broad new E2E. Extend/reuse existing pytest/vitest invariants and add only missing guards named by phase criteria.
**When to use:** Milestone hardening/polish phases with stable contracts already covered by prior phases.
**Example:**
```text
Reuse:
- cities: backend/tests/test_city_contract_phase34.py, frontend/lib/cities.test.ts
- salary: backend/tests/test_admin_jobs.py, backend/tests/test_extractor.py, backend/tests/test_extract_api.py
- social drafts: backend/tests/test_social_draft_prefill.py

Add/focus:
- NAV-01 static guard for 4 pages
- optional old-city slug/string guard scoped to active code/tests/runtime fixtures (exclude .planning/milestones)
- manual desktop/mobile smoke checklist
```
[VERIFIED: listed test files exist and cover named invariants]

### Anti-Patterns to Avoid
- **`router.back()` / `history.back()` for NAV-01:** violates D-03/NAV-01; unpredictable history dependency.
- **Putting link in AdminChrome:** violates D-01 and couples chrome to route-specific behavior; D-04 keeps chrome nav unchanged.
- **Button-styled prominent CTA:** violates D-02; back control must be discreet and not compete with primary actions.
- **Broad repo-wide string scan including `.planning/milestones`:** violates D-07 intent; causes false positives on historical docs.
- **Duplicating existing v1.6 invariant tests without gap analysis:** adds noise/maintenance; extend only where criteria are not already covered.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Page navigation | Custom onClick history logic | `next/link` with `href="/admin"` | Semantic, accessible, works without history stack assumptions. [VERIFIED: Next.js usage in codebase] |
| Test runner/UI harness | New E2E framework setup | Vitest static contract tests + existing pytest suites + manual smoke checklist | Matches D-05/D-06 and current repo tooling; no Playwright dependency present. [VERIFIED: frontend/package.json, vitest.config.ts] |
| Regression evidence format | Ad-hoc chat-only notes | Short markdown checklist/artifact in phase dir or verification output | Auditable and repeatable for phase verification. [ASSUMED: standard GSD practice; exact location discretionary] |

**Key insight:** This phase is about predictable affordance and regression confidence, not new infrastructure. Reuse existing patterns and test styles.

## Common Pitfalls

### Pitfall 1: Inconsistent placement/styling across 4 pages
**What goes wrong:** Link appears in different spots, different spacing, or different visual weight; one page obscures actions on mobile.
**Why it happens:** Four separate files, different h1 scales and wrappers (`paste` has large `text-6xl`, `review` has compact `text-[20px]`).
**How to avoid:** Use a shared component or identical markup/classes; place immediately above h1 in the page content container; keep it `text-sm`, muted, with `min-h-11` tap target.
**Warning signs:** Manual smoke shows link crowding header/actions, or snapshots/tests have divergent markup.

### Pitfall 2: History-dependent "back"
**What goes wrong:** Implementation uses `router.back()`, `window.history.back()`, or conditional logic based on referrer.
**Why it happens:** Developer reaches for familiar back behavior.
**How to avoid:** Use `Link href="/admin"` only; add static test rejecting `router.back(` and `history.back(` in target surfaces.
**Warning signs:** Grep/contract test finds forbidden calls.

### Pitfall 3: Regression guard false positives from historical artifacts
**What goes wrong:** Old-city guard flags `.planning/milestones`, old research, or archived docs, creating noisy failures.
**Why it happens:** Naive repo-wide scan.
**How to avoid:** Scope guard to active runtime/code/test paths and explicitly ignore `.planning/milestones` and historical planning artifacts unless operational. [VERIFIED: D-07]
**Warning signs:** Guard fails on archive files not used by runtime.

### Pitfall 4: Treating "no new test failures" as full regression coverage
**What goes wrong:** Existing suites pass but NAV-01-specific absence/presence or mobile layout smoke isn't checked.
**Why it happens:** Over-reliance on existing tests.
**How to avoid:** Add NAV-01 static contract test and a short manual desktop/mobile checklist covering the 4 screens. [VERIFIED: D-05/D-06]
**Warning signs:** No test mentions "Voltar para Painel admin" and no checklist artifact exists.

### Pitfall 5: Nested main / layout quirks in paste page
**What goes wrong:** Adding markup may worsen existing semantics/layout inconsistencies.
**Why it happens:** `paste/page.tsx` currently returns `<main className="py-8">` while `AdminChrome` already provides `<main>`. [VERIFIED: frontend/app/admin/paste/page.tsx, AdminChrome.tsx]
**How to avoid:** Keep change minimal; do not introduce another `<main>`. If touching structure, prefer a fragment/div wrapper inside existing page content. Avoid expanding into unrelated layout refactor.
**Warning signs:** HTML has nested mains or spacing shifts unexpectedly.

## Code Examples

### Existing admin link style pattern
```tsx
// Source: frontend/components/admin/AdminChrome.tsx [VERIFIED]
<Link
  href="/admin/social-posts"
  className="inline-flex min-h-11 items-center text-sm text-fg-muted transition-colors hover:text-fg focus-visible:text-fg"
>
  Publicações
</Link>
```

### Existing static contract test pattern
```ts
// Source: frontend/lib/chatComposer.contract.test.ts [VERIFIED]
import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}
```

### Existing social draft no-overwrite/idempotency invariant
```py
# Source: backend/tests/test_social_draft_prefill.py [VERIFIED]
# - manual save wins over prefill
# - concurrent prefill preserves existing post status/text
# - provider failure isolated; no publish_enabled forced on draft
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Rely on browser/history back or implicit navigation | Explicit in-content link to canonical route | Already required by NAV-01/Phase 37 context | Predictable navigation; testable contract. [VERIFIED: CONTEXT.md, REQUIREMENTS.md] |
| Old 4-city set / remote-capital contract | v1.6 regional 4-city contract with no silent coercion | Phase 34 | Regression sweep must protect new contract, not old one. [VERIFIED: Phase 34 tests/context] |
| Salary may be absent/blank on touched flows | Normalize missing/blank/whitespace to "A combinar" on scoped write boundaries | Phase 35 | Regression sweep should confirm no reintroduction. [VERIFIED: Phase 35 tests] |
| Manual draft handling only | Best-effort idempotent draft prefill, no auto-publish/dispatch, no overwrite | Phase 36 | Regression sweep should confirm safety invariants remain. [VERIFIED: Phase 36 tests] |

**Deprecated/outdated:**
- `router.back()` for admin return: forbidden for NAV-01. [VERIFIED]
- Old city names/slugs as supported contract: obsolete for v1.6. [VERIFIED]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | A small shared `AdminBackToPanelLink` component is preferable to duplication, but either is acceptable. | Architecture Patterns / Discretion | Low - purely maintainability; planner can choose duplication if simpler. |
| A2 | A phase-local manual smoke checklist artifact (e.g., `37-MANUAL-SMOKE.md` or verification-section checklist) is sufficient for D-05 manual coverage. | Validation Architecture / Planning implications | Low - location/format discretionary; verification may prefer different artifact name. |
| A3 | Static source-contract tests are sufficient for "sem `router.back()` ou comportamento dependente de histórico" when they also reject `history.back()`. | Validation Architecture | Low-medium - static checks won't catch runtime-only history manipulation, but codebase has no such pattern and change is simple. |

**If no unverified critical claims remain:** Core NAV-01 implementation claims are verified by code inspection. Remaining assumptions are discretionary implementation choices.

## Open Questions

1. **Where should the manual smoke checklist live?**
   - What we know: D-05/D-33 allow phase artifact, verification section, or equivalent. [VERIFIED: CONTEXT.md]
   - What's unclear: Team preference for file name/location.
   - Recommendation: Put a short checklist in `37-VERIFICATION.md` during execution/verification or as `37-MANUAL-SMOKE.md` in phase dir; planner should pick one and keep it auditable.

2. **Should the NAV-01 static guard live as `frontend/lib/*.contract.test.ts` or another lib test name?**
   - What we know: Vitest includes `lib/**/*.test.ts`; existing contract pattern uses `*.contract.test.ts`. [VERIFIED: vitest.config.ts, chatComposer.contract.test.ts]
   - What's unclear: Preferred naming.
   - Recommendation: Use `frontend/lib/adminNavigation.contract.test.ts` (or similar) to match existing contract-test convention.

3. **Is a new old-city string/slug guard test needed, or do existing Phase 34 guards suffice?**
   - What we know: D-07 requires guard scope awareness; existing city contract tests already cover canonical contracts and some stale strings. [VERIFIED: cities tests, chatComposer contract, test_city_contract_phase34.py]
   - What's unclear: Whether there are active runtime/test fixtures outside those scopes with old city/slugs.
   - Recommendation: Planner should include a small scoped guard (active code/tests, exclude `.planning/milestones`) only if quick scan finds gaps; otherwise cite existing guards as coverage and avoid redundant test.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Node.js / npm | Frontend tests/build | ✓ | Node present in env; npm project manifests present | — |
| Vitest | Frontend contract tests | ✓ | ^2.1.9 in `frontend/package.json` | — |
| Python / pytest | Backend regression tests | ✓ | pytest 9.1.1 in `backend/pyproject.toml`; test suite present | — |
| Playwright/browser E2E | Optional automated browser smoke | ✗ (not installed in frontend package.json) | — | Manual desktop/mobile checklist per D-05 |

**Missing dependencies with no fallback:**
- None blocking. NAV-01 and required regression guards can be covered with existing tooling.

**Missing dependencies with fallback:**
- Playwright/browser E2E: use static contract tests + manual smoke checklist. [VERIFIED: package.json has no @playwright/test; D-05 allows manual smoke]

## Validation Architecture

> nyquist_validation is enabled in `.planning/config.json` (key present and true). Include this section.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Frontend: Vitest 2.1.9; Backend: pytest 9.1.1 + pytest-asyncio |
| Config file | Frontend: `frontend/vitest.config.ts`; Backend: `backend/pyproject.toml` (`[tool.pytest.ini_options]`) |
| Quick run command | `cd frontend && npm test -- lib/adminNavigation.contract.test.ts` (once added) / targeted pytest file |
| Full suite command | `cd frontend && npm test` and `cd backend && pytest` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| NAV-01 | 4 admin pages show exact "Voltar para Painel admin" link to `/admin` above h1; no `router.back()`/history-dependent nav; keyboard/focus-visible classes present | static contract (Vitest, node) | `cd frontend && npm test -- lib/adminNavigation.contract.test.ts` | ❌ Wave 0 |
| NAV-01 | Manual desktop/mobile smoke: link visible, not obscuring actions, focus visible, navigates to `/admin` | manual browser smoke | Manual checklist (desktop + mobile viewport) | ❌ Wave 0 |
| CITY-01/03 guard (regression) | Active city contract has only 4 supported cities; no silent coercion; old slugs not supported | unit/contract (pytest + vitest) | `cd backend && pytest tests/test_city_contract_phase34.py -q` ; `cd frontend && npm test -- lib/cities.test.ts lib/chatComposer.contract.test.ts` | ✅ |
| SALR-01/02 guard (regression) | Salary missing/blank/whitespace normalizes to "A combinar" on scoped write boundaries; explicit preserved; omitted not mutated | unit/API/integration (pytest) | `cd backend && pytest tests/test_admin_jobs.py tests/test_extractor.py tests/test_extract_api.py -q` | ✅ |
| SOCL-01/02/03 guard (regression) | Draft prefill idempotent, no overwrite edited/frozen/published, no auto-publish/dispatch, provider failures isolated | integration (pytest) | `cd backend && pytest tests/test_social_draft_prefill.py tests/test_social_publish_pipeline.py -q` | ✅ |

### Sampling Rate
- **Per task commit:** Run the narrowest affected command (new NAV-01 contract test, or targeted existing pytest/vitest file).
- **Per wave merge:** Run frontend contract tests relevant to touched pages + targeted backend regression files for touched invariants.
- **Phase gate:** Targeted frontend+backend regression commands green; manual desktop/mobile smoke checklist completed before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `frontend/lib/adminNavigation.contract.test.ts` — covers NAV-01 static assertions (4 pages, exact label, href `/admin`, no `router.back`/`history.back`)
- [ ] ` .planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md` (or verification checklist equivalent) — desktop/mobile smoke for 4 screens
- [ ] Optional: scoped old-city slug/string guard test if gap found outside existing Phase 34 tests (must exclude `.planning/milestones`)

*(Framework install gaps: none — Vitest and pytest already configured.)*

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth changes; admin guard already protects pages. |
| V3 Session Management | no | No session/token changes. |
| V4 Access Control | no (existing control preserved) | Keep pages under admin layout/guard; link target stays inside `/admin`. |
| V5 Input Validation | no | No new untrusted input; static navigation link only. |
| V6 Cryptography | no | No crypto/secrets changes. |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Open redirect / unsafe return target | Tampering | Use fixed internal href `"/admin"`, not user-controlled next param or `router.back()`. [VERIFIED: NAV-01, D-03] |
| UI spoofing / confusing navigation | Spoofing | Exact label "Voltar para Painel admin" and predictable destination `/admin`. [VERIFIED: NAV-01] |

## Sources

### Primary (HIGH confidence)
- `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-CONTEXT.md` - locked decisions D-01..D-07, discretion, scope. [VERIFIED]
- `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-DISCUSSION-LOG.md` - decision audit trail. [VERIFIED]
- `.planning/REQUIREMENTS.md` - NAV-01 requirement text/status. [VERIFIED]
- `.planning/ROADMAP.md` - Phase 37 goal/success criteria/research flags. [VERIFIED]
- `.planning/STATE.md` - current project position and v1.6 concerns. [VERIFIED]
- `frontend/components/admin/AdminChrome.tsx` - existing admin nav/focus style patterns. [VERIFIED]
- `frontend/app/admin/{paste,review,social-posts,integracoes}/page.tsx` - exact insertion targets and current h1/layout. [VERIFIED]
- `frontend/vitest.config.ts`, `frontend/package.json` - frontend test tooling and include pattern. [VERIFIED]
- `frontend/lib/chatComposer.contract.test.ts` - existing static contract test pattern. [VERIFIED]
- `backend/pyproject.toml` - pytest config/version. [VERIFIED]
- `backend/tests/test_city_contract_phase34.py`, `frontend/lib/cities.test.ts` - city invariants. [VERIFIED]
- `backend/tests/test_admin_jobs.py`, `backend/tests/test_extractor.py`, `backend/tests/test_extract_api.py` - salary invariants. [VERIFIED]
- `backend/tests/test_social_draft_prefill.py` - social draft prefill invariants. [VERIFIED]

### Secondary (MEDIUM confidence)
- `.planning/research/SUMMARY.md`, `STACK.md`, `FEATURES.md`, `PITFALLS.md`, `ARCHITECTURE.md` - prior milestone research context; useful for consistency, not phase-specific decisions. [VERIFIED files exist; some details may be stale vs current package manifests]

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - verified from local manifests and codebase patterns.
- Architecture: HIGH - small UI change with clear insertion points and existing patterns.
- Pitfalls: HIGH - directly derived from phase decisions, code inspection, and prior research pitfalls.

**Research date:** 2026-12-02
**Valid until:** 2026-12-16 (stable internal UI/test patterns; recheck if admin layout/test tooling changes)
