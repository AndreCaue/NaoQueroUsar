# Architecture Research: v1.6 Ajustes Admin, Cidades e Social

**Domain:** Subsequent milestone integration (admin UX polish, city whitelist, social draft prefill, salary default)
**Researched:** 2026-11-29
**Confidence:** HIGH (based on direct codebase inspection)

## Scope

This document covers only the four v1.6 changes and how they integrate with the existing FastAPI + Next.js + SQLAlchemy/Postgres + Groq + social pipeline architecture:

1. Botão “Voltar para Painel admin” (`/admin`) nas telas admin: Colar vagas, Revisar vagas, Publicações no Facebook e Integrações.
2. Whitelist de cidades restrita a Santa Bárbara d'Oeste, Americana, Sumaré e Nova Odessa; vagas existentes fora da nova whitelist removidas pela opção mais simples.
3. Preenchimento automático de rascunhos de postagem Facebook e Instagram ao extrair/criar vaga revisada, respeitando prontidão de cada plataforma (rascunho mantido; desabilitado com tag/indicador quando não pronto).
4. Salário ausente preenchido com “A combinar” na extração de novas vagas e ao editar/salvar/revisar (sem backfill em vagas existentes).

## Standard Architecture (Existing, Relevant Slices)

### System Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js App Router)                 │
├──────────────────────────────────────────────────────────────────────┤
│  Public board          Admin pages (/admin/*)                        │
│  - filters/cities      - paste/extract                               │
│  - job cards/modal     - review queue + EditJobDialog                │
│                        - social-posts list                           │
│                        - integracoes                                 │
├──────────────────────────────────────────────────────────────────────┤
│                     FastAPI API (v1)                                 │
├──────────────────────────────────────────────────────────────────────┤
│  Public routes         Admin routes            Social services        │
│  - /public/jobs        - /admin/extract        - post_generation     │
│  - /public/chat-search - /admin/jobs*          - instagram_readiness  │
│  - /public/ig-media    - /admin/social-posts   - image_media         │
│                        - /admin/integrations   - publish_pipeline    │
├──────────────────────────────────────────────────────────────────────┤
│                     Persistence / External                           │
│  Postgres (Neon)       Groq (extraction/FB draft)  Meta Graph APIs   │
│  jobs, social_posts,   APScheduler/worker          Turnstile         │
│  social_accounts...                                                   │
└──────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities (Integration-Relevant)

| Component | Responsibility | v1.6 Impact |
|-----------|----------------|-------------|
| `backend/app/services/cities.py` | Canonical city whitelist/alias/slug resolution for public/admin/CRUD filters | **MODIFY**: replace whitelist with 4 new cities |
| `backend/app/services/extraction/extractor.py` | LLM output grounding, city normalization, salary clipping, candidate classification | **MODIFY**: align city table to new whitelist; default missing salary to `A combinar` |
| `backend/app/api/v1/extract.py` | Sync extraction endpoint, bulk create pending/needs_review, summary alerts | **MODIFY**: capture created jobs; trigger best-effort FB/IG draft prefill after commit |
| `backend/app/api/v1/admin.py` | Admin job CRUD/review/approve, social draft endpoints, status/logs/retry | **MODIFY**: salary default on edit/save/review write paths as needed; possibly shared draft prefill helper usage |
| `backend/app/crud/jobs.py` | Job queries/writes, `bulk_create_pending`, active cities, delete expired | **MODIFY**: `bulk_create_pending` already returns jobs (usable); possible helper for city cleanup not needed if migration-only |
| `backend/app/crud/social_posts.py` | Draft upsert/status/logs/retry-state computation | **MODIFY/USE**: reuse `upsert_draft`/`get_by_job_provider` for prefill; no schema change expected |
| `backend/app/services/social/post_generation.py` | FB draft generation (LLM+fallback) and IG deterministic template | **USE**: call existing generators for auto-prefill; IG template already deterministic |
| `backend/app/services/social/meta_oauth.py` / `instagram_readiness.py` | FB connection status and IG readiness resolution/persistence | **USE**: read readiness to decide `publish_enabled`/tag state for prefilled drafts |
| `backend/app/schemas/job.py` | Job public/admin/update schemas and validation | **MODIFY**: `JobUpdate` salary normalization/default behavior; city validation already delegates to `resolve_city` |
| `frontend/lib/cities.ts` | Frontend city options/slug resolution/labeling | **MODIFY**: replace 4-city list and aliases |
| `frontend/app/admin/*/page.tsx` | Admin screen shells | **MODIFY**: add back-to-panel button on 4 target screens |
| `frontend/app/admin/review/EditJobDialog.tsx` | Edit/save/review UI, FB/IG draft controls, IG readiness/publish toggle | **MODIFY**: salary default UX/submit behavior; show disabled/tag indicator for not-ready prefilled drafts |
| `backend/app/api/v1/public.py` | Public jobs/chat/search guidance copy | **MODIFY**: remove hardcoded old city names in chat guidance text |
| `backend/app/services/intent/*` | NL intent extraction/mapping for chat-search | **MODIFY/VERIFY**: ensure city whitelist and guidance align with new 4 cities; avoid stale SP/RJ/BH/Remoto assumptions |

## Recommended Project Structure (Changes Only)

```
.planning/research/
└── ARCHITECTURE.md                # this file

backend/
├── app/
│   ├── api/v1/
│   │   ├── admin.py               # MOD: salary normalization hooks / draft prefill integration point
│   │   ├── extract.py             # MOD: capture created jobs, best-effort draft prefill
│   │   └── public.py              # MOD: chat guidance text city list
│   ├── crud/
│   │   ├── jobs.py                # USE: bulk_create_pending returns jobs
│   │   └── social_posts.py        # USE/MOD?: prefill helper may live here or service
│   ├── schemas/
│   │   └── job.py                 # MOD: JobUpdate salary default/coercion
│   ├── services/
│   │   ├── cities.py              # MOD: canonical whitelist replacement
│   │   ├── extraction/
│   │   │   └── extractor.py       # MOD: city table alignment + salary default
│   │   └── social/
│   │       ├── post_generation.py # USE: existing generators
│   │       └── ...                # USE: readiness checks
│   └── ...
├── alembic/versions/
│   └── <new>_cleanup_jobs_outside_city_whitelist.py  # NEW: simplest data cleanup migration
└── tests/                         # MOD: update hardcoded cities/salary expectations

frontend/
├── app/admin/
│   ├── paste/page.tsx             # MOD: add back button
│   ├── review/page.tsx            # MOD: add back button
│   ├── social-posts/page.tsx      # MOD: add back button
│   ├── integracoes/page.tsx       # MOD: add back button
│   └── review/EditJobDialog.tsx   # MOD: salary default, draft readiness tag/disabled UX
├── components/admin/
│   └── AdminBackToPanelLink.tsx   # NEW (recommended): shared back button/link
├── lib/
│   └── cities.ts                  # MOD: new whitelist/options/aliases
└── tests/                         # MOD: update city fixtures/expectations
```

### Structure Rationale

- **`services/cities.py` as canonical backend whitelist:** it already centralizes aliases/slugs/canonical resolution used by public and admin routes. Keep it authoritative to avoid drift.
- **Extraction keeps its own normalization but must not diverge:** `extractor.py` currently has a separate `ALLOWED_CITIES/CITY_MAP`. v1.6 should either derive from `services.cities` or duplicate with a clear single-source test; duplication is acceptable only if guarded by tests because this module already owns extraction-specific normalization behavior.
- **Draft prefill as best-effort service/helper:** extraction/creation should not fail because social draft prefill failed. A small service function (e.g. `prefill_social_drafts_for_job`) keeps `extract.py` and admin flows thin.
- **Alembic data migration for cleanup:** “simplest” and reproducible across environments; avoids manual SQL and keeps deploy/order explicit.

## Architectural Patterns

### Pattern 1: Canonical Domain Whitelist with Adapter Edges

**What:** One canonical city definition drives validation/normalization; UI labels, extraction aliases, and NL intent mapping adapt to it.
**When to use:** When the same domain concept is used by extraction, persistence, filters, and LLM intent mapping.
**Trade-offs:** Small upfront refactor, but prevents silent drift. Leaving duplicated tables is faster now but high regression risk.

**Example:**
```python
# backend/app/services/cities.py (target shape)
CITY_OPTIONS = (
    {"slug": "santa-barbara-doeste", "canonical": "Santa Bárbara d'Oeste"},
    {"slug": "americana", "canonical": "Americana"},
    {"slug": "sumare", "canonical": "Sumaré"},
    {"slug": "nova-odessa", "canonical": "Nova Odessa"},
)
```

### Pattern 2: Best-Effort Side Effects After Primary Commit

**What:** Persist the primary job-extraction transaction first, then attempt social draft prefill in isolated try/except blocks; log warnings, do not roll back jobs.
**When to use:** Side effect is valuable but non-authoritative (social drafts) and primary action (extract/review) must succeed.
**Trade-offs:** Possible missing drafts on transient failures; acceptable because drafts are recoverable via existing generate endpoints/UI.

**Example:**
```python
jobs = await bulk_create_pending(session, rows)
await session.commit()
try:
    await prefill_social_drafts_for_jobs(session, jobs, settings)
    await session.commit()
except Exception:
    await session.rollback()
    logger.warning("social_draft_prefill_failed", exc_info=True)
```

### Pattern 3: Readiness-Gated Draft Enablement

**What:** Always create/prefill draft content when possible, but set `publish_enabled`/UI state based on platform readiness.
**When to use:** Platform may be disconnected/unready, but admin should still see prepared content.
**Trade-offs:** More state to explain in UI; better than hiding drafts or pretending publish is possible.

**Example:**
```python
fb_ready = account.status == SocialAccountStatus.connected
ig_ready = account.ig_readiness_state == "ready"
await upsert_draft(..., provider="facebook", publish_enabled=fb_ready)
await upsert_draft(..., provider="instagram", publish_enabled=ig_ready)
```

## Data Flow Changes

### 1) Admin “Voltar para Painel admin” (Frontend-only)

```
Admin user on /admin/paste|review|social-posts|integracoes
    ↓
Clicks "Voltar para Painel admin"
    ↓
Next.js Link href="/admin"
    ↓
Admin dashboard (/admin/page.tsx)
```

**Integration points:**
- Add shared `components/admin/AdminBackToPanelLink.tsx` (recommended) or inline `Link` in each page.
- Modify 4 page shells: `frontend/app/admin/paste/page.tsx`, `frontend/app/admin/review/page.tsx`, `frontend/app/admin/social-posts/page.tsx`, `frontend/app/admin/integracoes/page.tsx`.
- Do **not** add to `frontend/app/admin/page.tsx` (dashboard) and avoid global insertion in `AdminLayout` unless conditional by pathname.

**New vs modified:** NEW shared component (optional) + 4 MODIFIED pages.

### 2) City Whitelist Replacement + Cleanup

```
                ┌──────────────────────────────┐
                │ Canonical whitelist (new 4)  │
                │ services/cities.py           │
                └──────────────┬───────────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        ▼                      ▼                      ▼
 Extraction normalize      Admin/public filters    Frontend options
 extractor.py              resolve_city()/CRUD     lib/cities.ts
        │                      │                      │
        └──────────────┬───────┴──────────────┬───────┘
                       ▼                      ▼
                jobs.city canonical        UI labels/slugs
                       │
                       ▼
           Alembic data migration deletes rows outside whitelist
```

**Integration points (MODIFIED):**
- `backend/app/services/cities.py`: replace `CITY_ALIASES`, `CANONICAL_TO_SLUG`, `ACTIVE_CITY_SLUG_ORDER`; keep `resolve_city`/`canonical_to_slug` signatures.
- `backend/app/services/extraction/extractor.py`: replace `ALLOWED_CITIES`, `CITY_MAP`, and ensure normalization maps old variants only if still useful; reject/needs_review outside new whitelist.
- `frontend/lib/cities.ts`: replace `CITY_OPTIONS`, `CitySlug` union, aliases in `CITY_TEXT_TO_SLUG`.
- `backend/app/api/v1/public.py`: update hardcoded guidance string listing supported cities.
- `backend/app/services/intent/schema.py` / `intent/mapper.py` / `intent/client.py` / tests: verify no hardcoded SP/RJ/BH/Remoto assumptions remain; chat intent must map/limit to new 4 cities.
- `backend/app/schemas/job.py`: no structural change needed, but behavior changes because it calls `resolve_city`.

**Data cleanup (NEW):**
- Add Alembic data migration in `backend/alembic/versions/` that deletes jobs whose `city` not in `('Santa Bárbara d\'Oeste', 'Americana', 'Sumaré', 'Nova Odessa')`.
- Deletion is simplest and safe because `social_posts.job_id` has `ondelete="CASCADE"` (`backend/app/models/social_post.py`); `social_post_logs` cascade from `social_posts`. Verify any other `jobs.id` FK before migration (search models/migrations for `ForeignKey("jobs.id")`).
- Migration should be deterministic and idempotent enough for deploys; document that it is destructive by product decision.

**Risks/notes:**
- This removes `Remoto` and the old capitals; public filters, chat examples, extraction behavior, and many tests will change.
- `list_active_cities()` will naturally return only active cities from the new whitelist because `ACTIVE_CITY_SLUG_ORDER` is filtered by canonical mapping.

### 3) Auto-Fill Social Drafts on Extraction/Create Reviewed Job

```
Admin paste/extract
    ↓
POST /api/v1/admin/extract (extract.py)
    ↓
extract_jobs() -> candidates (pending/needs_review)
    ↓
bulk_create_pending(session, rows) -> created Job rows
    ↓
COMMIT jobs (primary success boundary)
    ↓
Best-effort prefill_social_drafts_for_jobs(created_jobs)
    ├─ load FB account/status (connected?)
    ├─ load IG readiness (ready?)
    ├─ for each job:
    │   ├─ FB draft: generate_draft_for_job() or template fallback
    │   │   upsert_draft(provider='facebook', publish_enabled=fb_ready)
    │   └─ IG draft: generate_instagram_draft_for_job()
    │       upsert_draft(provider='instagram', publish_enabled=ig_ready)
    ↓
COMMIT drafts (separate) / rollback draft-only on failure
    ↓
Return extraction summary unchanged (or with non-blocking warning only if desired)
```

**Integration points:**
- `backend/app/api/v1/extract.py`: **MODIFY**. Capture `created_jobs = await bulk_create_pending(...)`; after primary commit, call prefill helper in try/except. Do not fail extraction if prefill fails.
- `backend/app/crud/jobs.py`: **USE**. `bulk_create_pending` already returns `list[Job]`.
- `backend/app/crud/social_posts.py`: **USE**. `upsert_draft` supports `provider` and `publish_enabled`.
- `backend/app/services/social/post_generation.py`: **USE**. `generate_draft_for_job` and `generate_instagram_draft_for_job`.
- `backend/app/crud/social_accounts.py` / `models/social_account.py`: **USE**. Determine FB connected and IG readiness.
- `backend/app/services/social/meta_oauth.py` or a new small readiness helper: **USE/NEW**. Need a simple “current readiness snapshot” for prefill. Avoid calling Meta Graph during extraction; use persisted account/readiness fields.
- `frontend/app/admin/review/EditJobDialog.tsx`: **MODIFY**. When draft exists with `publish_enabled=false` because platform not ready, show disabled state and a tag/indicator (e.g., “Plataforma não pronta” / “Desabilitado por prontidão”) while keeping draft text visible/editable as allowed. Current IG UI already has toggle + readiness; FB UI needs equivalent readiness-aware indicator if auto-prefilled.
- `frontend/app/admin/review/ReviewQueue.tsx` / `social-posts` views: **VERIFY**. Draft prefill may change status counts/visibility; ensure UI handles pre-created drafts cleanly.

**Readiness rule (recommendation, to make explicit in plan):**
- **Facebook ready:** `SocialAccount.provider=='facebook' AND status=='connected'` (active connected account exists). If not connected, prefill draft with `publish_enabled=False`.
- **Instagram ready:** connected FB account exists and `ig_readiness_state=='ready'` (and `ig_user_id` present). If missing/not ready, prefill draft with `publish_enabled=False`.
- **Draft kept:** always create draft text if generation succeeds; never delete draft because platform is not ready. If generation fails for one platform, log and continue other platform.

**“Criar vaga revisada” ambiguity:** codebase currently creates jobs only through extraction (`/admin/extract`) into `pending`/`needs_review`. There is no admin “create job” endpoint. The safest integration is to hook extraction creation; if product also means another creation/review path, add the same helper to that path once identified. I recommend confirming this term during planning, but architecturally centralize prefill in one helper so any create/review entrypoint can call it.

### 4) Salary Default “A combinar”

```
New extraction candidate
    ↓
extractor._process_row / normalization
    salary empty/null -> "A combinar"
    ↓
bulk_create_pending -> Job.salary persisted

Admin edit/save/review (PUT /admin/jobs/{id})
    ↓
JobUpdate validation/coercion
    salary missing/blank -> "A combinar" (or reject blank then coerce; choose one consistent rule)
    ↓
update_job -> commit

Frontend EditJobDialog
    ↓
form submit maps blank salary -> "A combinar" (UI consistency)
    ↓
PUT payload
```

**Integration points:**
- `backend/app/services/extraction/extractor.py`: **MODIFY**. In minor field handling, after grounding/clipping, if `salary` is `None` or blank, set `"A combinar"`. This covers new extraction only.
- `backend/app/api/v1/extract.py`: **USE/MODIFY**. If normalization happens only in extractor, no change; otherwise ensure row payload gets default.
- `backend/app/schemas/job.py`: **MODIFY**. `JobUpdate.salary` currently accepts `None`; requirement says absent/missing filled on edit/save/review. Add validator/coercion: blank/None -> `"A combinar"` for updates where salary field is present? Need product-consistent behavior for omitted field (`exclude_unset`). Recommendation: if `salary` is provided as empty/null, coerce to `"A combinar"`; if omitted, leave unchanged. This avoids surprising overwrites.
- `frontend/app/admin/review/EditJobDialog.tsx`: **MODIFY**. Initial form and submit: `salary: job?.salary ?? "A combinar"` or keep empty but submit `"A combinar"` when blank. Also placeholder already says “A combinar”; make behavior explicit.
- `backend/app/models/job.py` / DB: **NO MIGRATION**. Column is nullable `String(80)`; storing `"A combinar"` fits. No backfill.
- `frontend` display components (`JobCard.tsx`, `JobDetailDialog.tsx`): **VERIFY/NO CHANGE**. They already handle salary text; “A combinar” will display naturally.

**Edge cases:**
- Salary over 80 chars is already clipped by extractor; `"A combinar"` is safe.
- Do not backfill existing jobs. Admin reads should show existing null/empty as-is unless touched by edit/save path? Requirement states no backfill; editing a job without changing salary should not silently rewrite unless save payload includes salary - be careful with `exclude_unset`.

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 0-1k users | Current monolith + single admin is fine. Draft prefill on extraction is synchronous best-effort; acceptable at 100-500 jobs/month. |
| 1k-100k users | If extraction volume grows, move draft prefill to background task/queue; keep extraction response fast. |
| 100k+ users | Not relevant for this product shape; social publishing already has worker pipeline. |

### Scaling Priorities

1. **First bottleneck:** Synchronous draft generation during extraction (LLM call for FB). Mitigation: generate IG template locally, use FB template fallback or background job; never block primary job save.
2. **Second bottleneck:** City whitelist duplication causing regressions. Mitigation: single canonical table + tests covering extraction/public/admin/intent/frontend.

## Anti-Patterns

### Anti-Pattern 1: Updating City Whitelist in Only One Layer

**What people do:** Change `frontend/lib/cities.ts` or `services/cities.py` but forget `extractor.py`, intent mapper, or public guidance strings.
**Why it's wrong:** Jobs get extracted as `needs_review`/discarded unexpectedly, chat-search signals wrong limitations, UI shows stale options, tests become inconsistent.
**Do this instead:** Update all whitelist adapters in one change, add/adjust tests for extraction normalization, public filter, admin filter, frontend options, and intent mapping.

### Anti-Pattern 2: Making Draft Prefill Authoritative

**What people do:** Create social drafts inside the same transaction as extraction and let draft errors abort job creation.
**Why it's wrong:** A transient Groq/DB/readiness issue would block the core admin workflow (extract/review jobs).
**Do this instead:** Commit jobs first, prefill drafts best-effort in isolated transaction/error handling.

### Anti-Pattern 3: Backfilling Salary or Overwriting Untouched Fields

**What people do:** Mass update existing jobs to “A combinar”, or force salary default on every update regardless of whether the field was submitted.
**Why it's wrong:** Violates explicit “sem backfill em vagas existentes”; can corrupt historical/admin intent on partial updates.
**Do this instead:** Apply default only on new extraction and on explicit edit/save/review write paths where salary is missing/blank in submitted data.

### Anti-Pattern 4: Deleting Jobs by Ad-Hoc Script Without FK Awareness

**What people do:** Manually delete rows in production DB without checking cascades/related records.
**Why it's wrong:** Can leave orphans or fail on FK constraints depending on schema.
**Do this instead:** Use Alembic data migration; rely on existing `ON DELETE CASCADE` from `social_posts.job_id`; verify other FKs to `jobs.id` before shipping.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| Groq LLM | Existing async client via `generate_draft_for_job` / extraction | Prefill should tolerate failure and use FB template fallback; IG draft is deterministic, no Groq call. |
| Meta Graph | Existing readiness verification | Do not call Graph during extraction prefill; use persisted `SocialAccount.ig_readiness_state` / connection status. |
| Neon Postgres | SQLAlchemy async + Alembic | City cleanup is a data migration; be mindful of transaction size (small at 100-500 jobs/month). |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| `extract.py` ↔ `crud/jobs.py` | Direct call | `bulk_create_pending` returns jobs; capture return value. |
| `extract.py` ↔ `social draft prefill` | Direct service call after commit | Best-effort, isolated error handling. |
| `cities.py` ↔ `extractor.py` | Shared domain rule | Avoid drift; add tests that assert same canonical set. |
| `cities.py` ↔ `frontend/lib/cities.ts` | Contract by convention | No shared runtime type; cover with tests/fixtures and keep names/slugs aligned. |
| `EditJobDialog.tsx` ↔ admin social endpoints | Existing REST (`/admin/jobs/{id}/.../social-post*`) | Prefilled drafts should appear as existing drafts; UI must respect `publish_enabled` and readiness messaging. |
| `JobUpdate schema` ↔ admin PUT | Pydantic validation | Salary default must align with DB constraints and frontend payload shape. |

## Suggested Build Order (Dependencies First)

1. **City canonical source + adapters (backend)**
   - Modify `backend/app/services/cities.py`.
   - Update `backend/app/services/extraction/extractor.py` to align with new whitelist.
   - Update `backend/app/api/v1/public.py` chat guidance and any intent whitelist constants.
   - Update/extend tests for city normalization and rejection.
   - *Why first:* city rules affect extraction, review, public filters, and cleanup target set.

2. **Data cleanup migration**
   - Add Alembic data migration deleting jobs outside the new whitelist.
   - Verify FK cascades (`social_posts`, logs, media assets) before finalizing.
   - *Depends on:* agreed canonical city values from step 1.

3. **Salary default on write paths**
   - Modify extractor to default missing salary to `"A combinar"` on new extraction.
   - Modify `JobUpdate`/admin edit-save path to coerce blank/null salary on explicit submit.
   - Adjust frontend `EditJobDialog` submit/default display.
   - *Depends on:* none strongly, but easy to land before draft prefill because extraction is touched in step 5.

4. **Admin back-to-panel button (frontend)**
   - Add shared `AdminBackToPanelLink` component.
   - Insert into 4 admin pages.
   - *Depends on:* none; isolated UI change.

5. **Social draft prefill on extraction/job review creation**
   - Add best-effort prefill helper/service using existing generators and readiness snapshot.
   - Hook into `extract.py` after primary commit.
   - Confirm/implement “criar vaga revisada” trigger if it maps to another concrete path; centralize helper.
   - *Depends on:* step 3 not strictly required, but better to prefill with normalized salary/city already settled.

6. **Readiness-aware disabled/tag UX for prefilled drafts**
   - Update `EditJobDialog.tsx` (and possibly social posts/admin status views) to show “desabilitado por prontidão / plataforma não pronta” tag when draft exists but `publish_enabled` is false due readiness.
   - Ensure toggle/save behavior does not silently enable unready platforms without validation.
   - *Depends on:* step 5 draft creation semantics.

7. **Test sweep and fixture updates**
   - Update backend/frontend tests that hardcode old cities (`São Paulo`, `Rio de Janeiro`, `Belo Horizonte`, `Remoto`).
   - Add tests for: extraction salary default, edit/save salary default, draft prefill on extraction, prefill disabled when platform not ready, city cleanup migration behavior (where feasible).

## Modified vs New Summary

| Type | Path | Purpose |
|------|------|---------|
| NEW | `frontend/components/admin/AdminBackToPanelLink.tsx` (recommended) | Shared admin back button |
| NEW | `backend/alembic/versions/*_cleanup_jobs_outside_city_whitelist.py` | Delete existing jobs outside new whitelist |
| NEW | `backend/app/services/social/draft_prefill.py` (recommended name) | Best-effort FB/IG draft prefill helper |
| MOD | `frontend/app/admin/paste/page.tsx` | Back button |
| MOD | `frontend/app/admin/review/page.tsx` | Back button |
| MOD | `frontend/app/admin/social-posts/page.tsx` | Back button |
| MOD | `frontend/app/admin/integracoes/page.tsx` | Back button |
| MOD | `backend/app/services/cities.py` | New 4-city whitelist |
| MOD | `backend/app/services/extraction/extractor.py` | City whitelist alignment + salary default |
| MOD | `backend/app/api/v1/extract.py` | Draft prefill hook after commit |
| MOD | `backend/app/api/v1/admin.py` | Write-path salary normalization / readiness-aware draft behavior as needed |
| MOD | `backend/app/schemas/job.py` | Salary default/coercion on edit/save |
| MOD | `frontend/app/admin/review/EditJobDialog.tsx` | Salary default + readiness-disabled tag/UX |
| MOD | `frontend/lib/cities.ts` | Frontend whitelist/options/aliases |
| MOD | `backend/app/api/v1/public.py` | Chat guidance city names |
| MOD | `backend/app/services/intent/*` and many tests | Remove old city assumptions |
| VERIFY | `backend/app/models/social_post.py`, `crud/social_posts.py` | `publish_enabled` already supports disabled draft; no schema change expected |
| VERIFY | `backend/app/models/job.py` | No salary backfill/schema change; `String(80)` already fits `A combinar` |

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Admin back button integration | HIGH | Inspected all 4 target admin pages and layout; no existing back-to-panel link. |
| City whitelist touch points | HIGH | Confirmed canonical backend module, extractor duplicate table, frontend city module, public guidance, and widespread tests. |
| Cleanup via Alembic migration | HIGH | `social_posts.job_id` cascades on delete; migration is simplest reproducible path. Still verify other FKs before implementation. |
| Draft prefill hook point | MEDIUM-HIGH | Extraction hook is clear (`extract.py` + `bulk_create_pending` return value). “Criar vaga revisada” trigger needs product confirmation because no separate job-create endpoint exists. |
| Readiness-aware disabling | HIGH | `SocialPost.publish_enabled` and IG/FB readiness models already exist; UI has IG readiness patterns in review/integrations. |
| Salary defaulting | HIGH | Extraction and edit/save paths identified; no schema migration needed. |

## Gaps / Open Questions for Planning

1. **“Criar vaga revisada” exact trigger:** extraction is clear; confirm whether any other job-creation/review transition must prefill drafts.
2. **FB not-ready indicator location:** IG has a dedicated section in review dialog; FB section may need an explicit “não pronto/desabilitado” tag to satisfy “tag/indicador quando não pronto” for both platforms.
3. **Prefill on extraction uses LLM for FB draft?** `generate_draft_for_job` may call Groq; for bulk extraction this adds latency/cost. Prefer template fallback or background prefill if latency matters; requirement states prefill, not LLM quality.
4. **City cleanup scope beyond `jobs`:** confirm whether `city` appears in other persisted artifacts needing cleanup/mapping (e.g. logs, snapshots) — jobs table is the primary source.

## Sources

- Project context: `.planning/PROJECT.md`, `.planning/STATE.md`
- Template: `C:/Users/AndreC/.claude/get-shit-done/templates/research-project/ARCHITECTURE.md`
- Backend: `backend/app/services/cities.py`, `backend/app/services/extraction/extractor.py`, `backend/app/api/v1/extract.py`, `backend/app/api/v1/admin.py`, `backend/app/api/v1/public.py`, `backend/app/crud/jobs.py`, `backend/app/crud/social_posts.py`, `backend/app/schemas/job.py`, `backend/app/models/job.py`, `backend/app/models/social_post.py`, `backend/app/services/social/post_generation.py`, `backend/app/services/social/instagram_readiness.py`, `backend/app/schemas/social_integrations.py`
- Frontend: `frontend/app/admin/page.tsx`, `frontend/app/admin/paste/page.tsx`, `frontend/app/admin/review/page.tsx`, `frontend/app/admin/social-posts/page.tsx`, `frontend/app/admin/integracoes/page.tsx`, `frontend/app/admin/layout.tsx`, `frontend/app/admin/review/EditJobDialog.tsx`, `frontend/lib/cities.ts`
