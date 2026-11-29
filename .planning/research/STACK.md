# Stack Research

**Domain:** v1.6 subsequent milestone — admin nav polish, city whitelist replacement, social draft auto-fill, salary defaulting
**Researched:** 2026-11-29
**Confidence:** HIGH

## Milestone Scope

This is a **subsequent-milestone stack delta**, not a greenfield stack. Existing validated stack (Next.js 16.4.6 App Router, Tailwind CSS v4, FastAPI, SQLAlchemy 2.x async, Alembic, Neon/Postgres, Groq SDK, Cloudflare Turnstile, PyJWT, httpx) is **unchanged**. Research focuses only on stack/pattern implications of the four v1.6 changes.

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Existing project stack | as pinned in repo | All v1.6 work | No new runtime, framework, database, or external service is required. All four changes fit existing Next.js/FastAPI/SQLAlchemy/Groq/social patterns. |

**No new core technology additions.** Confidence: HIGH (based on code inspection of affected paths).

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| None required | — | — | v1.6 changes are implementation/pattern changes in existing code; no new dependency justified. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| `pytest` (existing) | Backend regression coverage | Extend existing suites for city whitelist, salary default, extraction draft creation, review/admin flows. Prefer extending existing test files near affected behavior. |
| `vitest` / frontend test setup (existing, if present) | UI/unit coverage | Only for small pure helpers if already established; do not add frontend test infra for this milestone. |
| `alembic` (existing) | Data cleanup migration | Use a normal Alembic migration for deleting jobs outside the new city whitelist; simplest traceable path. |

## Installation

```bash
# No new packages required for v1.6.

# Backend: no requirements.txt changes expected.
# Frontend: no package.json dependency changes expected.

# If a migration is added:
cd backend
uv run alembic revision -m "v1_6_city_whitelist_cleanup"
uv run alembic upgrade head
```

## Stack Patterns by Change

### 1) Admin "Voltar para Painel admin" button

**Scope:** `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes`.

**Recommendation:** Use existing Next.js `Link` + Tailwind classes; no new component library, icon library, or routing abstraction.

**Integration points:**
- `frontend/app/admin/paste/page.tsx` — currently renders title only; add back link above/beside heading.
- `frontend/app/admin/review/page.tsx` — client page; add `Link href="/admin"`.
- `frontend/app/admin/social-posts/page.tsx` — client page; add `Link href="/admin"`.
- `frontend/app/admin/integracoes/page.tsx` — server page; add `Link href="/admin"`.
- `frontend/components/admin/AdminChrome.tsx` — already provides shared admin shell; **do not hide the action only in chrome** unless it remains visible on all four target screens. A small repeated page-level link is acceptable and explicit.

**Pattern:**
```tsx
import Link from "next/link";

<Link
  href="/admin"
  className="inline-flex min-h-11 items-center text-sm text-fg-muted transition-colors hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent-soft)]"
>
  ← Voltar para Painel admin
</Link>
```

**Why:** Zero-dependency, consistent with App Router, accessible (real link, keyboard/focusable), easy to test by text/href. Confidence: HIGH.

### 2) City whitelist replacement

**New canonical whitelist:** `Santa Bárbara d'Oeste`, `Americana`, `Sumaré`, `Nova Odessa`.

**Important delta:** current whitelist is `São Paulo`, `Rio de Janeiro`, `Belo Horizonte`, `Remoto` (`backend/app/services/cities.py`, `frontend/lib/cities.ts`, `backend/app/services/extraction/extractor.py`). The replacement removes `Remoto` and all prior capitals; do not preserve old cities as aliases unless product explicitly asks.

**Recommendation:** Keep whitelist as explicit canonical data in existing shared modules; update every layer that resolves/validates/renders/communicates supported cities. No fuzzy geo library, no external city dataset.

**Backend integration points:**
- `backend/app/services/cities.py` — replace `CITY_ALIASES`, `CANONICAL_TO_SLUG`, `ACTIVE_CITY_SLUG_ORDER`; ensure slugs are URL-safe and stable (`santa-barbara-doeste` or agreed normalized slug; pick one and use everywhere).
- `backend/app/services/extraction/extractor.py` — replace `ALLOWED_CITIES`, `CITY_MAP`, `normalize_city()` behavior; keep D-06 style explicit mapping, not guessy matching.
- `backend/app/schemas/job.py` — `JobUpdate._resolve_city_field()` already delegates to `resolve_city()`; no schema redesign needed, but error messages/tests will change.
- `backend/app/api/v1/public.py` — update chat-search partial-support copy that currently names SP/RJ/BH/Remoto.
- `backend/app/services/intent/mapper.py` — **critical coupling point**. Update `_RAW_TEXT_CITY_PATTERNS`, abbreviation/alias maps, supported-city regex, conflict/supported segment detection, reason messages, and any tests assuming Remoto/SP/RJ/BH.
- `backend/app/services/intent/client.py` / intent schema/prompts — update any city whitelist text exposed to LLM contract.
- `backend/scripts/seed.py`, `backend/scripts/seed_public_demo.py` — update demo/seed cities.

**Frontend integration points:**
- `frontend/lib/cities.ts` — replace `CitySlug`, `CITY_OPTIONS`, aliases, fold/resolve behavior; keep fold accent-insensitive.
- `frontend/lib/filters.ts` — no structural change expected; it derives from `CITY_OPTIONS`.
- `frontend/components/admin/CityChips.tsx` — no structural change expected; consumes `CITY_OPTIONS`.
- `frontend/components/board/BoardToolbar.tsx`, `frontend/components/board/chat/*` (if any city examples) — update hardcoded examples/text.

**Data cleanup (existing jobs outside new whitelist):**
- **Recommended simplest path:** Alembic data migration using `op.execute(...)` with a deterministic `DELETE FROM jobs WHERE city NOT IN (...)` for the new canonical set (or by resolved canonical set). 
- **Why this is simplest:** uses existing migration infrastructure, runs in deploy pipeline, auditable in git, no new admin endpoint/script runtime dependency.
- **Caveat:** confirm FK behavior before final plan. `social_posts.job_id` has `ondelete="CASCADE"` (verified in `backend/app/models/social_post.py`); verify other job-linked tables (`social_media_assets`, logs, etc.) for cascade or explicit cleanup. If not cascaded, delete dependents first in the same migration.

**Pattern for data migration:**
```python
def upgrade() -> None:
    op.execute(
        """
        DELETE FROM jobs
        WHERE city NOT IN ('Santa Bárbara d''Oeste', 'Americana', 'Sumaré', 'Nova Odessa')
        """
    )
```

**Why not a runtime startup cleanup:** startup side effects are opaque, harder to test, and risky in multi-process deploys. Confidence: HIGH.

### 3) Auto-fill Facebook and Instagram social drafts on extraction/create reviewed job

**Requirement as given:** "Preenchimento automático de rascunhos de postagem Facebook e Instagram ao extrair/criar vaga revisada, respeitando prontidão de cada plataforma (rascunho mantido; desabilitado com tag/indicador quando platform not ready)".

**Interpretation caution:** "criar vaga revisada" is slightly ambiguous in current domain model (JobStatus has `pending/needs_review/published/invalid`, no `reviewed`). Stack recommendation covers concrete integration points and flags the ambiguity for planning.

**Recommendation:** Reuse existing social draft services/models; add an idempotent "ensure social drafts for job" application service. Do **not** add queue infrastructure, background worker framework, or new LLM provider.

**Existing primitives to reuse (verified):**
- FB draft generation: `generate_draft_for_job(job, settings, client=None)` in `backend/app/services/social/post_generation.py` (async, Groq-backed with deterministic template fallback; may raise `SocialPostLinkError` if `SITE_PUBLIC_URL` missing/invalid).
- IG draft generation: `generate_instagram_draft_for_job(job, settings=None)` / `generate_instagram_template(job)` in same module (deterministic, cheap, no external call).
- Draft persistence: `upsert_draft()` in `backend/app/crud/social_posts.py` (`publish_enabled` supported).
- Draft freeze semantics: `upsert_draft` raises `ValueError("frozen")` for non-draft posts — auto-fill must skip frozen/published/scheduled posts.
- Platform readiness signals:
  - Facebook: `social_accounts` row for provider `facebook`, `status == connected` (`backend/app/models/social_account.py`, `get_facebook_account`).
  - Instagram: additive readiness on same account (`ig_readiness_state`, `ig_user_id`, `ig_username`, checked-at/error fields). `resolve_instagram_readiness()` exists but performs live Graph calls; **do not call live readiness probe during extraction**.

**Recommended pattern:**
```py
async def ensure_social_drafts_for_job(session, job, *, settings) -> None:
    # Idempotent: only create missing draft rows (or fill empty draft text) for draft-eligible posts.
    # Do not overwrite user-edited/frozen/published posts.
    # FB/IG handled independently; one platform failure must not block other/site.
```

**Readiness rule (recommended):**
| Platform | Ready when | Not ready draft behavior |
|----------|------------|--------------------------|
| Facebook | connected Facebook account exists and has usable config/token state | Create draft text (template/LLM fallback), set `publish_enabled=False` (or equivalent disabled state) **only if product confirms this does not regress current FB approval flow**; always surface indicator in UI. |
| Instagram | stored IG readiness indicates ready (prefer `ig_readiness_state == "ready"` and/or `ig_user_id` present on connected account) | Create draft text with `publish_enabled=False`; show "não pronto/desabilitado" tag/indicator in review card/dialog. |

**Critical integration concerns:**
- **Extraction latency/cost:** FB auto-generation uses Groq and may take seconds per job; extraction already does Groq extraction. For batches, this can push request toward `EXTRACT_TIMEOUT_SECONDS`. Mitigation options: generate FB template fallback only during auto-fill (deterministic, no LLM) and keep on-demand "Gerar com IA" in review; or run auto-fill best-effort with tight budget. **Recommendation:** for auto-fill, use deterministic template generation for both FB and IG by default; keep existing FB LLM generate button for manual regeneration. This avoids timeout/cost spikes and keeps extraction deterministic.
- **SITE_PUBLIC_URL dependency:** FB template includes public job link via `build_public_job_link`; if missing, `SocialPostLinkError` can be raised. Auto-fill must catch and degrade safely (skip FB draft with warning/log, do not fail extraction/job creation).
- **Transaction boundaries:** extraction currently commits jobs once (D-03). Auto-fill drafts should be best-effort after jobs exist, or in a carefully scoped same request with no partial-job corruption. Do not make draft generation failure roll back saved jobs.
- **Idempotency:** safe to call on repeated extract/review saves; never duplicate `(job_id, provider)` rows (unique constraint exists).
- **Approval flow:** `approve` currently registers/schedules FB draft if present; IG blocked if enabled and invalid. Auto-created disabled drafts must not accidentally schedule/publish.

**UI integration points:**
- `frontend/app/admin/review/ReviewQueue.tsx` / review row/card — add tag/indicator when draft exists but platform not ready/disabled (e.g., "Instagram não pronto — rascunho desabilitado"). Exact copy should be pt-BR and non-blocking.
- `frontend/app/admin/review/EditJobDialog.tsx` — already has IG readiness/publish_enabled controls; ensure auto-filled disabled draft is visible and editable.
- `frontend/lib/api.ts` — reuse existing `SocialPostDraft.publish_enabled`; no new API shape required unless list endpoint needs readiness metadata.

**Confidence:** HIGH on reusing existing primitives; MEDIUM on exact trigger semantics for "criar vaga revisada" (needs planning clarification).

### 4) Salary missing defaults to "A combinar"

**Requirement:** "Salário ausente preenchido com 'A combinar' na extração de novas vagas e ao editar/salvar/revisar (sem backfill em vagas existentes)".

**Recommendation:** Normalize at backend boundaries; keep DB column nullable for backward compatibility but never persist empty salary for new/edited/reviewed saves. No migration, no backfill.

**Integration points:**
- `backend/app/services/extraction/extractor.py` — in `_process_row`, after minor-field grounding/clip, set `minor["salary"] = minor["salary"] or "A combinar"` (or normalize blank/None). Also consider source-text missing salary: final candidate salary should be `"A combinar"`.
- `backend/app/schemas/job.py` — `JobUpdate.salary` currently allows `None` and no blank-to-default normalization. Add validator: blank/None -> `"A combinar"` for save/edit/review path, preserving max_length 80. Be careful not to reject older clients unexpectedly; this is a tightening to a safe default.
- `backend/app/api/v1/admin.py` / review save paths — ensure any direct payload handling uses schema normalization; no ad-hoc salary handling.
- `backend/app/crud/jobs.py` — `bulk_create_pending` and `update_job` can remain dumb if schema/extractor normalize before call; alternatively centralize a small helper `normalize_salary(value)`.
- `frontend/app/admin/review/EditJobDialog.tsx` — currently sends `salary: form.salary.trim() || null`; can keep, but backend will normalize to `"A combinar"`. Optionally show `"A combinar"` placeholder/value when empty.
- `frontend/components/board/JobCard.tsx`, `JobDetailDialog.tsx`, review rows — already handle display; "A combinar" will render naturally.

**Pattern:**
```py
SALARY_DEFAULT = "A combinar"

def normalize_salary(value: str | None) -> str:
    text = (value or "").strip()
    return text or SALARY_DEFAULT
```

**Do not:** add enum, lookup table, or i18n framework. This is a fixed pt-BR product default. Confidence: HIGH.

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Alembic data migration for city cleanup | Manual SQL in prod console | Only for emergency hotfix outside release process; not preferred because it is less auditable. |
| Deterministic template auto-fill for drafts | Auto-call Groq LLM for FB draft on every extract/create | Use LLM auto-fill only if product accepts higher latency/cost and extraction timeout budget is increased; otherwise too risky for batch extraction. |
| Stored readiness (`ig_readiness_state`/`ig_user_id`) for draft gating | Live `resolve_instagram_readiness()` Graph probe during extract/review save | Use live probe only in explicit user-triggered readiness check; avoid on batch/create paths due latency, external dependency, and rate limits. |
| Centralized helper/module constants for city whitelist | Ad-hoc string updates in each file | Never; city whitelist is already cross-cutting and drift-prone. |
| Simple `Link` back button | New shared breadcrumb/nav framework | Only if admin navigation grows significantly; overkill for four screens. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| New geo/city library or external places API | New whitelist is fixed to four known cities; external dependency adds failure modes and no product value. | Explicit canonical whitelist in `cities.py` / `cities.ts`. |
| Background queue/Celery/Redis for draft auto-fill | Scope is small (single admin, 100-500 jobs/month), infra overhead unjustified. | In-process best-effort service using existing async FastAPI/SQLAlchemy patterns. |
| Live Meta Graph readiness checks in extraction/create path | Adds network latency/failure/rate-limit coupling to core admin flow. | Stored `SocialAccount` readiness fields; live check remains on explicit Integrations actions. |
| Backfilling old salaries to "A combinar" | Explicitly out of scope; may rewrite historical data unexpectedly. | Default only on new extraction and edit/save/review paths. |
| Silent fallback when platform not ready | Hides operational state and causes confusing publish behavior. | Create/keep draft disabled and show clear pt-BR tag/indicator. |
| Duplicating city whitelist strings across UI/backend tests ad-hoc | High drift risk; this milestone already touches many city references. | Single source of truth per layer + targeted tests for slug/canonical/alias resolution. |

## Stack Patterns by Variant

**If "criar vaga revisada" means jobs created by extraction that land in review (`pending`/`needs_review`):**
- Hook auto-fill after successful extraction persistence, best-effort per job.
- Because extraction is the only current bulk-create path and jobs are reviewable immediately.

**If "criar vaga revisada" also means any admin save creating/updating a reviewable job:**
- Hook auto-fill in review save/update flow (and any future admin create endpoint) via the same idempotent service.
- Because one shared service prevents drift and keeps FB/IG behavior consistent.

**If FB LLM draft generation makes extraction too slow:**
- Use deterministic FB template for auto-fill, keep LLM generation as explicit review action.
- Because it preserves speed/cost while still meeting "rascunho preenchido automaticamente".

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| Existing FastAPI + Pydantic v2 schemas | New salary normalization validators | Keep validator behavior explicit; blank/None -> `"A combinar"` should not break existing admin payloads. |
| Existing SQLAlchemy 2.x + Alembic | Data-delete migration | Use `op.execute` with simple SQL; verify cascades for job-linked tables before deleting jobs. |
| Existing Next.js 16 App Router pages | `next/link` back button | No compatibility risk; server/client pages both support `Link`. |
| Existing Groq extraction flow | Auto-fill drafts | If FB LLM draft generation is reused inline, watch `EXTRACT_TIMEOUT_SECONDS`; deterministic template avoids this risk. |

## Open Questions / Planning Flags

1. **"Criar vaga revisada" trigger scope:** clarify whether auto-fill runs only on extraction, or also on admin edit/save/review transitions. Current code has no `reviewed` status.
2. **FB not-ready behavior:** requirement says draft kept but disabled/tagged when platform not ready. For Facebook, confirm `publish_enabled=False` is acceptable for auto-created drafts (FB flow historically assumes draft can be registered/scheduled on approve).
3. **Deletion cascades:** confirm all job-dependent tables beyond `social_posts` cascade or are included in cleanup migration. This is a migration safety check, not a stack change.

## Sources

- `.planning/PROJECT.md` — v1.6 milestone scope and constraints (HIGH)
- `.planning/STATE.md` — current milestone state (HIGH)
- `.planning/research/STACK.md` (template) — required format (HIGH)
- `frontend/app/admin/paste/page.tsx`, `frontend/app/admin/review/page.tsx`, `frontend/app/admin/social-posts/page.tsx`, `frontend/app/admin/integracoes/page.tsx` — current admin screens missing back button (HIGH)
- `frontend/components/admin/AdminChrome.tsx` — shared admin shell (HIGH)
- `backend/app/services/cities.py`, `frontend/lib/cities.ts`, `frontend/lib/filters.ts`, `frontend/components/admin/CityChips.tsx` — current city whitelist implementation (HIGH)
- `backend/app/services/extraction/extractor.py`, `backend/app/api/v1/extract.py` — extraction/normalization/create flow (HIGH)
- `backend/app/services/intent/mapper.py`, `backend/app/api/v1/public.py` — chat/intent city whitelist coupling (HIGH)
- `backend/app/models/job.py`, `backend/app/schemas/job.py`, `backend/app/crud/jobs.py` — salary/city persistence and validation (HIGH)
- `backend/app/models/social_post.py`, `backend/app/crud/social_posts.py`, `backend/app/services/social/post_generation.py`, `backend/app/api/v1/admin.py`, `backend/app/models/social_account.py`, `backend/app/services/social/instagram_readiness.py` — social draft/readiness/approval patterns (HIGH)

---
*Stack research for: v1.6 Ajustes Admin, Cidades e Social*
*Researched: 2026-11-29*