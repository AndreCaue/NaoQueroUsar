# Phase 34: City Contract, Cleanup, and Compatibility - Research

**Researched:** 2026-11-29
**Domain:** Brownfield contract migration (city whitelist), deterministic data cleanup, cross-stack validation/intent compatibility
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Cleanup e evidência
- **D-01:** Executar a limpeza via **migração Alembic de dados** em `backend/alembic/versions` usando `op.execute` determinístico. A migration é versionada em git e roda no fluxo normal de deploy.
- **D-02:** Registrar evidência auditável em dois lugares: (1) artefato versionado `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md` com contagens pré/pós por cidade, por status e impacto social; (2) saída/log no `upgrade` da migration com as mesmas contagens/resumo.
- **D-03:** Aceitar cascata FK como caminho mais simples e documentar. Antes do delete, inventariar impacto em `social_posts` e `social_media_assets` (e logs dependentes por cascata de `social_posts`). Não preservar histórico social das vagas removidas; registrar o impacto na evidência.
- **D-04:** Remover vagas fora da whitelist em **todos os status** (`published`, `pending`, `needs_review`, `invalid`). A base inteira deve ficar consistente com o contrato de cidades.

#### Remoto e semântica
- **D-05:** Na extração, entradas `Remoto/home office/trabalho remoto` (ou equivalentes óbvios) **não são mapeadas** para cidade válida. Quando a vaga tiver título+contato, marcar como `needs_review` com motivo pt-BR **específico** indicando que Remoto está fora da whitelist regional; sem coerção silenciosa.
- **D-06:** No intent/chat, pedidos de vaga remota **não** aplicam filtro de cidade. Tratar `remoto/home office/trabalho remoto` como aproximação textual em `q` quando útil, com status/limitação claros (não aplicado como cidade, fora da whitelist suportada).
- **D-07:** Copy de guidance/limitações do chat e mensagens de UI relacionadas ao contrato de cidade devem listar **apenas** as 4 cidades suportadas e explicitar que Remoto não está na cobertura regional atual.
- **D-08:** Jobs existentes com `city='Remoto'` estão fora da whitelist e entram no cleanup CITY-02. Inventariar contagem de `Remoto` separadamente na evidência pré/pós.

#### Normalização e aliases
- **D-09:** Normalização permissiva apenas para variantes **óbvias e seguras** das 4 cidades canônicas: sem acento, caixa diferente, apóstrofo ASCII/Unicode, `d Oeste/doeste/d'oeste`, e espaços extras. Não aceitar abreviações ambíguas por padrão.
- **D-10:** Para `Santa Bárbara d'Oeste`, usar lista explícita segura de variantes; **não incluir `SBO` por padrão**. A tabela de aliases deve ser explícita, testada e documentada no código/testes.
- **D-11:** Evitar drift de contrato com fonte canônica + adapters testados: `backend/app/services/cities.py` como autoridade backend; `extractor`, frontend, intent/chat e schemas alinhados por adapters/tabelas com testes de paridade. Duplicação pequena é aceitável apenas com teste guardando.
- **D-12:** Input quase correspondente, ambíguo ou fora da whitelist **nunca** é mapeado automaticamente. Extração: `needs_review` com motivo claro. Admin/schema: erro de validação pt-BR claro. Intent/chat: ignorado/não aplicado com status claro. Preserva CITY-03.

#### Filtro e compatibilidade
- **D-13:** Filtro público de cidades (home) mostra **sempre as 4 cidades** da whitelist, em ordem fixa, independentemente de haver vagas ativas no momento.
- **D-14:** URLs antigas com `city=sao-paulo|rio-de-janeiro|belo-horizonte|remoto` (ou equivalentes desconhecidos) são tratadas como cidade desconhecida: **ignorar filtro, responder 200, sem 400**. Não aplicar filtro.
- **D-15:** Ordem de exibição das 4 cidades em UI/filtros: **alfabética pt-BR** — `Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré`. Aplicar de forma consistente em público e admin.
- **D-16:** Filtro de cidade no admin (revisão/fila/listagens relevantes) segue o **mesmo contrato, fonte canônica e ordem** do público.

### OpenCode's Discretion
- Redação exata das mensagens pt-BR (desde que claras, acionáveis e sem coerção).
- Formato interno do inventário na migration (SQL/estrutura), desde que gere evidência pré/pós auditável.
- Forma de estruturar testes de paridade (unit/integration) e organização de fixtures, desde que cubram as 4 cidades e rejeição/ausência das antigas.
- Detalhes de implementação do adapter entre `cities.py` e `extractor.py` (import direto, tabela derivada ou duplicação guardada por teste).

### Deferred Ideas (OUT OF SCOPE)
- **ADM2-01 / CITY2-01:** whitelist de cidades configurável por admin e remapeamento/migração assistida de cidades antigas — v2 por escopo/risco (já fora de escopo em REQUIREMENTS.md).
- **Salary normalization (`"A combinar"`)** — Phase 35 (SALR-01/SALR-02).
- **Social draft auto-prefill/readiness UX** — Phase 36 (SOCL-01/02/03).
- **Admin back-to-panel navigation polish** — Phase 37 (NAV-01).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| CITY-01 | Whitelist de cidades restrita a `Santa Bárbara d'Oeste`, `Americana`, `Sumaré`, `Nova Odessa` em toda a stack (canônico backend, extração/normalização, validação admin/schemas, opções/filtros frontend, intent/chat e testes/fixtures afetados). | Canonical contract in `backend/app/services/cities.py` + frontend `frontend/lib/cities.ts`; extractor/intent/schema/public/admin adapters; parity tests and fixture sweep; D-09/D-10/D-11/D-15/D-16. |
| CITY-02 | Vagas existentes fora da nova whitelist são removidas pelo caminho mais simples e seguro (operação determinística, com awareness de FKs/cascatas), com evidência auditável de contagem/critério. | Alembic data migration with deterministic `op.execute`, pre/post counts by city/status, social impact inventory (`social_posts`, `social_media_assets`, cascaded `social_post_logs`), and versioned `34-CLEANUP-EVIDENCE.md`; D-01/D-02/D-03/D-04/D-08. |
| CITY-03 | Cidade fora da whitelist não é coercida silenciosamente; extração/admin retorna estado de revisão/erro de validação claro em pt-BR conforme o fluxo. | Extractor `needs_review` with specific Remoto/out-of-whitelist reason; `JobUpdate`/admin filter 422 with clear pt-BR message; intent/chat ignores non-whitelisted city with explicit status; public old-city URL ignored (200, no filter); D-05/D-06/D-07/D-12/D-14. |
</phase_requirements>

## Summary

Phase 34 is a brownfield contract migration, not a greenfield feature. The codebase already has a centralized city contract pattern (`backend/app/services/cities.py`, `frontend/lib/cities.ts`) but also has intentional/legacy duplication in extraction and intent (`backend/app/services/extraction/extractor.py`, `backend/app/services/intent/mapper.py`) and many old-city fixtures/tests. The phase must replace the old 4-city set (`São Paulo`, `Rio de Janeiro`, `Belo Horizonte`, `Remoto`) with the new 4-city regional set (`Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré`) across all read/write/intent surfaces, while preserving the no-silent-coercion invariant.

The highest-risk work is the destructive cleanup (CITY-02). Current schema has `social_posts.job_id -> jobs.id ON DELETE CASCADE` and `social_media_assets.job_id -> jobs.id ON DELETE CASCADE`; `social_post_logs` cascades from `social_posts`. D-03 accepts cascades and requires auditable pre/post evidence and impact inventory. The cleanup must run as a deterministic Alembic data migration (D-01), remove out-of-whitelist jobs in all statuses (D-04), and record evidence in both migration output and `34-CLEANUP-EVIDENCE.md` (D-02).

The second major risk is behavioral drift around `Remoto`. Remoto was previously a valid canonical city and is now outside regional coverage. D-05/D-06/D-07/D-08 require explicit, user-visible handling: extraction keeps jobs with title+contact as `needs_review` with a specific pt-BR reason, chat/intent does not apply Remoto as a city filter and only uses it as textual approximation when useful, copy lists only the 4 supported cities and explicitly states Remoto is outside coverage, and existing `Remoto` jobs are inventoried and deleted by CITY-02.

**Primary recommendation:** Implement as a contract-first change: define canonical 4-city table/adapters and pt-BR reason strings, update all write/read/intent surfaces and tests, then add a deterministic Alembic cleanup migration with pre/post counts and FK impact evidence; do not add new dependencies.

## Project Constraints (from AGENTS.md)

- Stack fixed: Next.js 16 App Router + Tailwind, FastAPI, Neon Postgres, Groq, Cloudflare Turnstile, Vercel + Railway/Render. [VERIFIED: AGENTS.md]
- Python: SQLAlchemy 2.x async style, Pydantic v2, Alembic migrations. [VERIFIED: AGENTS.md]
- All user-facing text/copy is pt-BR. [VERIFIED: AGENTS.md]
- Admin is single master, JWT-protected admin routes. [VERIFIED: AGENTS.md]
- Public board has no auth/cadastro/login friction; do not add friction. [VERIFIED: AGENTS.md]
- GSD workflow enforcement: file-changing work should be done through GSD commands/workflows; this research output is the planning artifact. [VERIFIED: AGENTS.md]

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Canonical city whitelist, slug/label/alias resolution | Backend service/domain (`backend/app/services/cities.py`) | Frontend adapter (`frontend/lib/cities.ts`) | DB and API must agree on canonical value; frontend needs same slugs/labels/order for URL/UI. |
| Extraction city normalization and needs_review classification | Backend extraction service (`extractor.py`) | Schema/validation | LLM output is untrusted; normalization/classification is backend business rule before persistence. |
| Admin/public city validation and filter behavior | Backend API/schema (`schemas/job.py`, `admin.py`, `public.py`, `crud/jobs.py`) | Frontend filter components | Backend enforces contract; frontend renders options and sends slugs. |
| Chat intent city mapping and limitation messaging | Backend intent service (`services/intent/*`, `public.py`) | Frontend chat display | Intent contract is server-authoritative; frontend displays returned statuses/guidance. |
| Out-of-whitelist data cleanup | Database migration (Alembic/Postgres) | Ops evidence artifact (`34-CLEANUP-EVIDENCE.md`) | Destructive cleanup must be deterministic, transactional at migration level, and auditable. |
| Regression coverage | Test suites (pytest/vitest) | CI/local dev | Contract drift is the main failure mode; parity/behavior tests are the guardrail. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard | Confidence |
|---------|---------|---------|--------------|------------|
| Python / FastAPI | per repo (`fastapi` in backend deps) | Admin/public API, validation boundaries | Existing backend stack; all affected endpoints live here | HIGH |
| Pydantic v2 | per repo | Request/response schema validation | `JobUpdate`/intent schemas already enforce contracts | HIGH |
| SQLAlchemy 2.x async + Alembic | per repo | ORM queries and deterministic migrations | Existing DB layer; D-01 requires Alembic data migration | HIGH |
| Postgres / Neon | managed | Persistent jobs and social tables | Existing DB; cleanup/FK behavior must be correct here | HIGH |
| Next.js 16 App Router + React 19 + TypeScript | per repo | Public/admin UI and filters | Existing frontend stack; filter components/pages affected | HIGH |
| pytest / Vitest | per repo | Backend/frontend regression tests | Existing test runners; phase requires contract/fixture updates | HIGH |

### Supporting
| Library | Version | Purpose | When to Use | Confidence |
|---------|---------|---------|-------------|------------|
| `re` / `unicodedata` stdlib | stdlib | Accent/case/apostrophe normalization and safe pattern matching | City alias normalization, intent raw-text detection, explicit variant handling | HIGH |
| Alembic `op.execute` / SQL | Alembic | Deterministic data inventory and delete | CITY-02 cleanup/evidence capture in migration | HIGH |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Alembic data migration | Manual SQL in Neon console | Manual SQL is faster once but not reproducible/auditable in deploy flow; violates D-01. |
| Small duplicated city tables with parity tests | New shared generated artifact/package | Shared artifact reduces duplication but adds tooling complexity; D-11 allows small duplication guarded by tests. |
| Hard delete out-of-whitelist jobs | Remap to nearest/new city or keep hidden | Remap is unsafe and explicitly out of scope; hidden rows leave DB inconsistent with contract. |

**Installation:** No new packages required.

## Architecture Patterns

### Recommended Change Shape
```
backend/
├── app/services/cities.py                 # canonical whitelist/order/aliases/slug helpers
├── app/services/extraction/extractor.py   # extraction normalization + Remoto/out-of-whitelist needs_review
├── app/services/intent/mapper.py          # no city filter for Remoto; whitelist-only city apply; conflict/ignored statuses
├── app/schemas/job.py                     # JobUpdate city validation pt-BR
├── app/api/v1/admin.py                    # admin city filter 422 pt-BR, no silent unknown
├── app/api/v1/public.py                   # public city ignored on unknown; chat guidance updated
├── app/crud/jobs.py                       # active/list behavior; no silent coercion
└── alembic/versions/*_city_whitelist_cleanup.py  # D-01/D-02/D-03/D-04 evidence+delete

frontend/
├── lib/cities.ts                          # 4-city options/order/aliases/resolution
├── lib/filters.ts                         # URL slug parsing remains whitelist-based (D-14)
├── components/board/BoardToolbar.tsx      # always show 4 cities in fixed order (D-13/D-15)
├── components/admin/CityChips.tsx         # same contract/order (D-16)
└── app/(public)/page.tsx                  # unknown/old city behavior compatible with D-14
```

### Pattern 1: Canonical Contract + Tested Adapters
**What:** `backend/app/services/cities.py` defines canonical city names, slug mapping, fixed display order, and safe alias resolution. Frontend mirrors contract in `frontend/lib/cities.ts`. Extractor and intent may keep local tables only where needed for behavior, but parity tests must lock them to the same 4-city contract. [VERIFIED: codebase + D-11]
**When to use:** Any city string enters system (URL, admin input, extraction, intent raw text, fixtures).
**Example:**
```python
# Source: backend/app/services/cities.py (current pattern, to be replaced)
CITY_ALIASES = {
    "americana": "Americana",
    "nova odessa": "Nova Odessa",
    "nova-odessa": "Nova Odessa",
    "sumare": "Sumaré",
    "sumaré": "Sumaré",
    "santa barbara d oeste": "Santa Bárbara d'Oeste",
    "santa barbara d'oeste": "Santa Bárbara d'Oeste",
    "santa bárbara d'oeste": "Santa Bárbara d'Oeste",
    # explicit safe ASCII/Unicode apostrophe and d'oeste/doeste variants; no SBO
}

CANONICAL_TO_SLUG = {
    "Americana": "americana",
    "Nova Odessa": "nova-odessa",
    "Santa Bárbara d'Oeste": "santa-barbara-doeste",
    "Sumaré": "sumare",
}

ACTIVE_CITY_SLUG_ORDER = ("americana", "nova-odessa", "santa-barbara-doeste", "sumare")
```

### Pattern 2: No Silent Coercion at Every Boundary
**What:** Unknown/ambiguous/out-of-whitelist cities never become a valid city. Each boundary responds appropriately: extraction -> `needs_review` with clear pt-BR reason; admin/schema -> pt-BR validation error; intent/chat -> ignored/not applied with status/reason; public old URL city -> ignored, 200, no filter. [VERIFIED: D-05/D-06/D-07/D-12/D-14; codebase patterns in extractor/intent/schema/public]
**When to use:** Any non-canonical city input.
**Example:**
```python
# Extraction (D-05/D-12) - illustrative
if is_remote_variant(raw_city):
    needs_review_reasons.append(
        "cidade 'Remoto' fora da cobertura regional atual (cidades suportadas: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré)"
    )
elif city not in ALLOWED_CITIES:
    needs_review_reasons.append(
        "cidade fora da whitelist regional (cidades suportadas: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré)"
    )
```

### Pattern 3: Deterministic Cleanup Migration with Evidence
**What:** Alembic data migration captures pre-delete inventory by city and status, inventories social impact (`social_posts`, `social_media_assets`, dependent `social_post_logs` via cascade), deletes jobs outside the 4-city whitelist across all statuses, then captures post-delete counts. Same summary is written as migration output and mirrored to `34-CLEANUP-EVIDENCE.md`. [VERIFIED: D-01/D-02/D-03/D-04/D-08; migrations 0001/0004/0006]
**When to use:** CITY-02 only; no manual DB console cleanup.
**Example:**
```python
# Alembic data migration shape (illustrative)
from alembic import op
import sqlalchemy as sa

WHITELIST = (
    "Americana",
    "Nova Odessa",
    "Santa Bárbara d'Oeste",
    "Sumaré",
)

def upgrade() -> None:
    bind = op.get_bind()
    pre = bind.execute(sa.text("""
        SELECT city, status, COUNT(*)::int AS n
        FROM jobs
        WHERE city NOT IN :wl
        GROUP BY city, status
        ORDER BY city, status
    """), {"wl": WHITELIST}).mappings().all()

    social_posts = bind.execute(sa.text("""
        SELECT COUNT(*)::int FROM social_posts sp
        JOIN jobs j ON j.id = sp.job_id
        WHERE j.city NOT IN :wl
    """), {"wl": WHITELIST}).scalar_one()

    # log/emit pre counts + impact; then deterministic delete
    op.execute(sa.text("""
        DELETE FROM jobs
        WHERE city NOT IN ('Americana', 'Nova Odessa', 'Santa Bárbara d''Oeste', 'Sumaré')
    """))

    post = bind.execute(sa.text("""
        SELECT COUNT(*)::int FROM jobs WHERE city NOT IN :wl
    """), {"wl": WHITELIST}).scalar_one()
    # log/emit post summary; assert/expect post == 0
```

### Anti-Patterns to Avoid
- **Updating only frontend constants:** Causes extractor/schema/intent drift and false `needs_review`/invalid filters. [VERIFIED: PITFALLS.md]
- **Silent Remoto mapping:** `Remoto`/`home office` must not resolve to a supported city; D-05/D-06/D-12 forbid coercion. [VERIFIED: CONTEXT.md]
- **Manual prod SQL cleanup:** Non-reproducible and easy to miss evidence/FK impact; D-01 requires Alembic migration. [VERIFIED: CONTEXT.md]
- **Filtering public cities by `available_cities` with 4 fixed options:** D-13 requires always showing 4 cities. Current `BoardToolbar` hides cities without active jobs; that behavior must change. [VERIFIED: frontend/app/(public)/page.tsx, BoardToolbar.tsx, D-13]
- **Using `router.back()` or out-of-scope UI changes:** not part of Phase 34; NAV-01 is Phase 37.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Data cleanup audit trail | Ad-hoc console commands | Alembic data migration + versioned evidence markdown | Deterministic, reviewable, deploy-flow compatible; D-01/D-02. |
| City slug/alias normalization | Scattered regexes per endpoint | Central `cities.py` helpers + small tested adapters | Drift is the main regression; D-11. |
| URL parsing for old city params | Custom redirect/error behavior | Existing whitelist-based `normalizeFilters` + backend `resolve_city` returning None | D-14 requires ignore/200/no 400; whitelist parse naturally ignores unknown slugs. |
| FK dependency analysis | Guessing from ORM only | Schema/migration FK inspection + pre-delete SQL inventory | Cascades are defined in migrations; evidence must include impact. |

**Key insight:** In this phase, correctness comes from contract consistency and auditable data mutation, not new abstractions.

## Runtime State Inventory

> Phase 34 includes a data migration (cleanup), not runtime identifier rename. Inventory focuses on persisted/runtime data touched by cleanup.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | `jobs` rows outside whitelist across all statuses; `social_posts.job_id` FK `ON DELETE CASCADE`; `social_media_assets.job_id` FK `ON DELETE CASCADE`; `social_post_logs` cascade via `social_posts` | Data migration must inventory pre/post counts and impact; delete jobs deterministically (D-01..D-04). [VERIFIED: models/migrations] |
| Live service config | None identified in repo (no city whitelist in env/UI config; code constants/tables only) | Code/test updates only. [VERIFIED: codebase scan] |
| OS-registered state | None | None. |
| Secrets/env vars | None | None. |
| Build artifacts | None specific to city contract beyond normal frontend/backend build artifacts | No special migration. |

## Common Pitfalls

### Pitfall 1: Partial whitelist update causes cross-stack drift
**What goes wrong:** Frontend accepts new city, extractor marks it needs_review, or intent/public copy still mentions old cities. [VERIFIED: PITFALLS.md, codebase]
**Why it happens:** City contract is duplicated across backend/frontend/extraction/intent/tests. [VERIFIED: cities.py, extractor.py, frontend/lib/cities.ts, mapper.py]
**How to avoid:** Use D-11 checklist: update canonical backend, frontend, extractor, schemas, admin/public routes, intent mapper/schema/copy, fixtures/tests. Add parity tests for all 4 new cities and explicit absence/rejection of old ones. [VERIFIED: D-11]
**Warning signs:** Tests pass after only patching `cities.ts`; `SP/RJ/BH/Remoto/sao-paulo` still appear in code/tests outside historical planning docs.

### Pitfall 2: Remoto accidentally remains valid or is silently remapped
**What goes wrong:** Old Remoto behavior leaks through aliases, intent mapping, or chat copy; or Remoto is coerced to a valid city. [VERIFIED: CONTEXT.md D-05..D-08]
**Why it happens:** Remoto was previously canonical (`cities.py`, `extractor.py`, intent patterns). [VERIFIED: codebase]
**How to avoid:** Remove Remoto from canonical/alias tables. In extractor, detect remote variants and return `needs_review` with specific pt-BR reason when title+contact present. In intent, never set `applied_params.city` to Remoto; if useful, keep textual approximation in `q` with clear status/limitations; update chat guidance to list only 4 cities and say Remoto is outside regional coverage. [VERIFIED: D-05/D-06/D-07]
**Warning signs:** Any test expecting `Remoto` as applied city; chat copy still lists Remoto as supported.

### Pitfall 3: Cleanup deletes data without auditable evidence or FK awareness
**What goes wrong:** Jobs removed but no pre/post counts, or team misses social cascade impact. [VERIFIED: PITFALLS.md, D-02/D-03]
**Why it happens:** `DELETE FROM jobs ...` looks simple; cascades are in migrations. [VERIFIED: 0004/0006 migrations]
**How to avoid:** Pre-inventory by city/status and count impacted `social_posts`/`social_media_assets` (and note `social_post_logs` cascade through posts). Emit summary in migration output and write same summary to `34-CLEANUP-EVIDENCE.md`. [VERIFIED: D-01/D-02/D-03]
**Warning signs:** Migration has delete but no counts; evidence file missing; no mention of social cascade.

### Pitfall 4: Public/admin filter behavior regresses on old URLs or empty-active cities
**What goes wrong:** Old bookmarked `city=sao-paulo` causes 400/redirect oddity, or UI hides all cities when no active jobs. [VERIFIED: D-13/D-14, page.tsx/BoardToolbar.tsx]
**Why it happens:** Current public board derives visible chips from `available_cities` and redirects selected city when not present. [VERIFIED: frontend/app/(public)/page.tsx, BoardToolbar.tsx]
**How to avoid:** For D-13, render fixed 4-city list always. For D-14, unknown city slug must be ignored (no filter, 200). Ensure selected old slug is cleared/ignored without 400; avoid redirect loops. [VERIFIED: D-13/D-14]
**Warning signs:** `/ ?city=sao-paulo` errors, or board shows only "Todas" when no jobs exist.

### Pitfall 5: Alias normalization becomes too permissive
**What goes wrong:** Ambiguous abbreviations or fuzzy matches coerce to wrong city. [VERIFIED: D-09/D-10/D-12]
**Why it happens:** Developers over-normalize to reduce `needs_review`. 
**How to avoid:** Keep explicit alias table. Accept only safe obvious variants listed in D-09/D-10; reject/flag everything else. No `SBO`. Add negative tests for ambiguous/near-miss inputs. [VERIFIED: D-09/D-10/D-12]
**Warning signs:** `SBO`, `Sta`, or arbitrary edit-distance matching accepted.

## Code Examples

Verified patterns from current codebase to adapt:

### Current canonical backend table (replace)
```python
# Source: backend/app/services/cities.py
CITY_ALIASES = {
    "sao-paulo": "São Paulo",
    "sao paulo": "São Paulo",
    "são paulo": "São Paulo",
    "rio-de-janeiro": "Rio de Janeiro",
    "rio de janeiro": "Rio de Janeiro",
    "belo-horizonte": "Belo Horizonte",
    "belo horizonte": "Belo Horizonte",
    "remoto": "Remoto",
}
```

### Current extractor normalization/classification (adapt)
```python
# Source: backend/app/services/extraction/extractor.py
raw_city = (row.city or "").strip()
city = _clip(normalize_city(raw_city), CITY_MAX, "city", needs_review_reasons) or ""
...
if not raw_city:
    needs_review_reasons.append("cidade ausente ou vazia no texto-fonte")
elif city not in ALLOWED_CITIES:
    needs_review_reasons.append("cidade fora do conjunto permitido (D-06)")
```
Phase 34 must change this to specific Remoto/out-of-whitelist pt-BR reasons per D-05/D-12, while preserving no-silent-coercion. [VERIFIED: extractor.py, D-05, D-12]

### Current intent whitelist resolution (replace behavior)
```python
# Source: backend/app/services/intent/mapper.py
if normalized in {"home office", "home-office", "trabalho remoto", "remoto"}:
    return "Remoto", "normalized"
...
resolved = resolve_city(raw_city)
if resolved:
    return resolved, "normalized"
return None, "not_in_whitelist"
```
Phase 34 must NOT apply Remoto as city. It may be treated as textual approximation in `q` when useful, with clear ignored/not-applied-as-city status and D-07 copy. [VERIFIED: mapper.py, D-06, D-07]

### Current admin filter strictness (keep, update copy/contract)
```python
# Source: backend/app/api/v1/admin.py
resolved_city = resolve_city(city)
if resolved_city is None:
    raise HTTPException(status_code=422, detail="Cidade inválida")
```
Keep 422 behavior; message can be made more explicit/actionable pt-BR per discretion. [VERIFIED: admin.py, D-12]

### Current public filter leniency (keep)
```python
# Source: backend/app/api/v1/public.py
items, total = await list_published(
    ..., city=resolve_city(city), sort=resolve_sort(sort)
)
```
Unknown city resolves to `None` and is ignored; response remains 200. This aligns with D-14. [VERIFIED: public.py, D-14]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| 4-city contract including capitals + `Remoto` | 4-city regional contract: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré | Phase 34 | All validators, filters, intent, fixtures, and cleanup must align. |
| Remoto is valid canonical city | Remoto is outside regional coverage; never applied as supported city | Phase 34 | Extraction becomes needs_review for remote-only city cases; intent/chat treats as textual signal/limitation, not city filter. |
| Public chips show active available cities | Public chips always show 4 fixed cities in pt-BR alpha order | Phase 34 | UI contract is stable; no empty-chip state due to no active jobs. |

**Deprecated/outdated after Phase 34:**
- `sao-paulo`, `rio-de-janeiro`, `belo-horizonte`, `remoto` as supported slugs/canonical cities. [VERIFIED: D-14, D-08, CONTEXT]
- Any copy naming SP/RJ/BH/Remoto as supported city whitelist. [VERIFIED: D-07]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Public fixed 4-city filter (D-13) means `BoardToolbar` should no longer hide cities based on `available_cities`; `available_cities` can remain informational or be simplified. | Architecture Patterns / Pitfall 4 | Minor UI/API mismatch; planner may choose different compatible implementation. |
| A2 | Migration evidence "output/log in upgrade" can be satisfied by Alembic-visible `print()`/structured log lines during migration, plus the versioned markdown artifact. | Pattern 3 | Evidence may be less visible in some deploy runners; planner should pick the most visible mechanism available in project ops. |
| A3 | No other DB tables have direct FK to `jobs.id` besides `social_posts` and `social_media_assets`. | Runtime State Inventory | Cleanup could fail or miss impact; migration must verify FKs before delete. |

## Open Questions (RESOLVED)

1. **How should `available_cities` behave once public filters always show 4 cities (D-13)?** (RESOLVED)
   - Decision (B1-a): Under D-13 and fixed 4-city UI, `available_cities` MUST return only the 4 canonical cities in pt-BR alphabetical order: `["americana","nova-odessa","santa-barbara-doeste","sumare"]` (slugs). No `SBO`, no `remoto`, no legacy city slugs. The public UI ignores `available_cities` for chip visibility (always shows the 4), but the API contract is normalized to the same 4-city list in fixed order for consistency and to prevent drift. Tests must assert the 4-city fixed order.
   - Rationale: Prevents accidental leakage of old cities and keeps API/UI aligned to the single regional contract.

2. **Where should Remoto textual approximation be added in intent `q` without polluting search?** (RESOLVED)
   - Decision (B1-b): Remoto textual approximation in intent `q` is **out of scope for Phase 34** and MUST NOT be mapped/applied to any of the 4 supported cities. If user text indicates remoto/home-office/trabalho remoto, intent must treat it as outside regional coverage: do not apply a city filter (city ignored), return clear status/limitation per D-06/D-07, and do **not** inject remoto/home-office tokens into `q` as a city workaround in this phase. This preserves D-12 (no silent coercion). If a future phase wants textual approximation, it must be explicitly planned.
   - Rationale: Avoids ambiguous search behavior and keeps Phase 34 contract strict (4 cities only, Remoto outside coverage).

3. **Should migration also clean up orphaned `social_media_assets` not tied to deleted jobs?** (RESOLVED)
   - Decision: No. Cleanup is limited to jobs outside the 4-city whitelist (all statuses). Evidence/reporting must include impact counts for `social_posts` and `social_media_assets` tied to those deleted jobs (and note `social_post_logs` cascade via `social_posts`). Do not broaden scope to global orphan cleanup in Phase 34.

4. **Migration logging and evidence visibility details** (RESOLVED, B1-c)
   - Decision: Keep audit trail in Alembic migration logs (stdout/upgrade output). The migration must emit clear blocks labeled `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]` containing pre counts by `(city,status)` for out-of-whitelist rows, Remoto count separately, total outside whitelist, social impact (`social_posts`, `social_media_assets` tied to affected jobs, note `social_post_logs` cascade), and post summary (remaining outside whitelist expected 0). The committed evidence artifact is `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md`; operators copy/summarize the migration log output into that file (with timestamp/environment) after running in target env. This file is the auditable, versioned record; logs are the execution source-of-truth captured at run time.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | backend tests/migration tooling | ✓ | 3.14.3 (`python --version`) | — |
| Node.js | frontend tests/build | ✓ | v24.14.1 (`node --version`) | — |
| npm | frontend tests | ✓ | 11.12.1 (`npm --version`) | — |
| Postgres/Neon connection | actual migration execution/evidence capture | Unknown in local shell context | — | Run migration in normal deploy/dev DB environment; tests use project test DB fixtures |

**Missing dependencies with no fallback:**
- None identified for planning/research.

**Missing dependencies with fallback:**
- Live DB credentials/connection for real pre/post cleanup evidence generation during implementation — use dev/staging/Neon env per project deploy flow.

## Validation Architecture

> `workflow.nyquist_validation` is enabled in `.planning/config.json`.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Backend: pytest (+ pytest-asyncio); Frontend: Vitest |
| Config file | `backend/pyproject.toml` (`[tool.pytest.ini_options]`), `frontend/package.json` scripts |
| Quick run command | `cd backend && pytest tests/test_extractor.py tests/test_intent_mapper.py tests/test_public_search.py tests/test_admin_jobs.py -q` |
| Full suite command | `cd backend && pytest -q` and `cd frontend && npm test` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CITY-01 | Backend canonical/alias/slug/order resolves only 4 new cities; old slugs/canonicals rejected/ignored | unit | `cd backend && pytest tests/test_extractor.py tests/test_intent_mapper.py -q` | ✅ (needs update) |
| CITY-01 | Frontend city options/order/aliases and filter URL parsing accept only 4 new cities | unit | `cd frontend && npm test -- lib/cities.test.ts` | ✅ (needs update) |
| CITY-01 | Admin/public filters and schemas enforce same 4-city contract | integration/unit | `cd backend && pytest tests/test_admin_jobs.py tests/test_public_search.py -q` | ✅ (needs update) |
| CITY-02 | Migration/evidence logic covers out-of-whitelist all statuses and social impact inventory | integration (migration/scripted test or targeted DB test) | `cd backend && pytest tests/test_admin_expire.py -q` (pattern reference only) / add phase-specific migration test | ❌ Wave 0 |
| CITY-03 | Extractor marks Remoto/out-of-whitelist as needs_review with specific pt-BR reason; no coercion | unit | `cd backend && pytest tests/test_extractor.py tests/test_extraction_core.py -q` | ✅ (needs update) |
| CITY-03 | Intent/chat never applies Remoto as city; returns clear status/limitation; old city URL ignored with 200 | integration/unit | `cd backend && pytest tests/test_intent_mapper.py tests/test_public_api.py tests/test_public_search.py -q` | ✅ (needs update/add cases) |

### Sampling Rate
- **Per task commit:** `cd backend && pytest tests/test_extractor.py tests/test_intent_mapper.py tests/test_public_search.py tests/test_admin_jobs.py -q`
- **Per wave merge:** `cd backend && pytest -q` and `cd frontend && npm test`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_city_contract_phase34.py` (or equivalent) — parity/contract assertions for backend canonical table, extractor/intent alignment, no SBO, Remoto not supported.
- [ ] `backend/tests/test_city_cleanup_migration_phase34.py` (or scripted integration test) — covers CITY-02 evidence/counts/FK impact behavior on test DB.
- [ ] `frontend/lib/filters.test.ts` or updates to existing frontend tests — covers D-14 old city URL ignored/no 400 behavior and D-13 fixed 4-city order.
- [ ] Test fixtures update pass — replace old hardcoded cities in `backend/tests/conftest.py`, `backend/scripts/seed*.py`, frontend tests, and any extraction fixtures.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth changes; admin endpoints already protected by JWT dependency. |
| V3 Session Management | no | No session/token behavior changes. |
| V4 Access Control | yes (existing) | Keep `require_admin`/`require_cron_secret` boundaries unchanged for admin mutation endpoints. |
| V5 Input Validation | yes | Strict whitelist validation (`resolve_city`), Pydantic field validators, deterministic SQL parameters in migration, no silent coercion. |
| V6 Cryptography | no | No crypto changes. |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Invalid city input causing filter bypass or inconsistent state | Tampering | Resolve through whitelist only; unknown -> 422 for strict admin/schema, ignored for lenient public URL per D-14. |
| Destructive migration mistakes/data loss beyond intended scope | Tampering / Denial of Service | Deterministic WHERE clause on whitelist complement, pre/post counts, FK impact inventory, no manual ad-hoc SQL. |
| Log/output evidence leaking sensitive data | Information Disclosure | Evidence should include aggregate counts only (city/status/impact), no job contact/PII. |

## Sources

### Primary (HIGH confidence)
- `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CONTEXT.md` - locked decisions D-01..D-16, scope, deferred ideas. [VERIFIED: file read]
- `.planning/REQUIREMENTS.md` - CITY-01/02/03 requirement text and traceability. [VERIFIED: file read]
- `.planning/STATE.md` - v1.6 state, roadmap flags, concerns. [VERIFIED: file read]
- `backend/app/services/cities.py` - current canonical backend contract. [VERIFIED: codebase]
- `backend/app/services/extraction/extractor.py` - current extraction city normalization and needs_review behavior. [VERIFIED: codebase]
- `backend/app/schemas/job.py` - JobUpdate city validation behavior. [VERIFIED: codebase]
- `backend/app/services/intent/mapper.py` - intent city detection/conflict/remote handling. [VERIFIED: codebase]
- `backend/app/api/v1/public.py` - public filter leniency and chat guidance/city copy. [VERIFIED: codebase]
- `backend/app/api/v1/admin.py` - admin strict city filter 422. [VERIFIED: codebase]
- `backend/app/crud/jobs.py` - published/admin filtering and active cities behavior. [VERIFIED: codebase]
- `backend/app/models/job.py`, `backend/app/models/social_post.py`, `backend/app/models/social_media_asset.py` - data model and FK cascades. [VERIFIED: codebase]
- `backend/alembic/versions/0001_initial_jobs.py`, `0004_social_foundation.py`, `0006_ig_readiness_media_foundation.py` - migration/FK patterns. [VERIFIED: codebase]
- `frontend/lib/cities.ts`, `frontend/lib/filters.ts`, `frontend/app/(public)/page.tsx`, `frontend/components/board/BoardToolbar.tsx`, `frontend/components/admin/CityChips.tsx` - frontend contract and current filter behavior. [VERIFIED: codebase]
- `backend/tests/test_extractor.py`, `backend/tests/test_intent_mapper.py`, `backend/tests/test_public_search.py`, `backend/tests/test_admin_jobs.py`, `frontend/lib/cities.test.ts` - existing test coverage/fixtures to update. [VERIFIED: codebase]

### Secondary (MEDIUM confidence)
- `.planning/research/SUMMARY.md`, `.planning/research/PITFALLS.md`, `.planning/research/ARCHITECTURE.md` - prior milestone research synthesis; useful for risk patterns, not authoritative over CONTEXT.md. [VERIFIED: files read]

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - existing repo stack, no new deps, versions/commands observed in codebase.
- Architecture: HIGH - integration points verified in code; some implementation details (available_cities behavior, migration logging mechanism) marked as discretion/open.
- Pitfalls: HIGH - grounded in CONTEXT decisions, prior research, and inspected code paths.

**Research date:** 2026-11-29
**Valid until:** 2026-12-29 (stable internal contract change; recheck if Phase 34 code starts landing before planning)
