# Pitfalls Research

**Domain:** Adding admin UX polish, city whitelist restriction, social draft auto-prefill, and salary default normalization to an existing job board (EmpregaNoix v1.6)
**Researched:** 2026-11-29
**Confidence:** HIGH for codebase integration risks (verified against current backend/frontend/admin/social/extraction code); MEDIUM for operational migration execution (depends on chosen deploy/DB workflow); HIGH for UX/regression patterns in this codebase

## Critical Pitfalls

### Pitfall 1: Destructive city whitelist cleanup deletes more than jobs

**What goes wrong:**
The "simplest path" to remove jobs outside the new whitelist (`Santa Bárbara d'Oeste`, `Americana`, `Sumaré`, `Nova Odessa`) is executed as a raw delete without understanding side effects. In the current schema, `social_posts.job_id` has `ON DELETE CASCADE` (`backend/alembic/versions/0004_social_foundation.py`), and social logs/media-related records hang off social posts/jobs. A naive `DELETE FROM jobs WHERE city NOT IN (...)` can silently remove draft/published/failed social history, audit trails, and operational evidence. In production, this is irreversible unless a backup/export exists.

**Why it happens:**
The requirement explicitly allows the simplest removal option, so implementers optimize for speed. The job table looks self-contained, and the admin UI already treats jobs as the primary object. Cascade behavior is easy to miss because it is defined in migrations, not in the ORM model.

**How to avoid:**
- Before deleting, run an inventory query in the target environment: count jobs outside whitelist by `status`, city, and whether they have `social_posts`/logs. Save the result in the migration/plan artifact or PR description.
- Prefer a deliberate admin/scripted SQL path with explicit transaction boundaries and pre/post counts. For Neon/Postgres, take a backup/export or at minimum export affected rows (`COPY`/JSON dump) before deletion.
- Make the delete criteria explicit and canonical: compare against the **new canonical DB values**, not raw slugs/labels. Include NULL/blank/legacy-city edge cases intentionally.
- Decide and document cascade acceptance: if deleting jobs should also delete social artifacts, state it; if not, you cannot use simple job delete. The current FK shape means simple job delete *will* cascade.
- Run deletion after code paths understand the new whitelist, or gate it carefully; otherwise the app may expose old cities briefly or behave inconsistently during rollout.

**Warning signs:**
- Migration/script contains `DELETE FROM jobs` with no pre-count SELECT and no mention of `social_posts`.
- No environment-specific execution note (local/staging/prod) for a destructive data operation.
- Post-delete verification only checks job count, not orphan/cascade effects or public/admin behavior.
- "Simplest path" interpreted as manual ad-hoc SQL in production console with no saved query.

**Phase to address:**
Phase 1 — City whitelist contract & data migration. Verify with a dry-run inventory, backup/export evidence, and post-migration counts showing only allowed cities remain.

---

### Pitfall 2: City whitelist is updated in one layer but not all authoritative sources

**What goes wrong:**
The city whitelist becomes inconsistent across layers. Today the canonical city contract is duplicated: `backend/app/services/cities.py` (`CITY_ALIASES`, `CANONICAL_TO_SLUG`, `ACTIVE_CITY_SLUG_ORDER`), `backend/app/services/extraction/extractor.py` (`ALLOWED_CITIES`, `CITY_MAP`, `normalize_city`), `backend/app/schemas/job.py` (`resolve_city` validation), `frontend/lib/cities.ts` (`CitySlug`, `CITY_OPTIONS`, aliases), admin filter components (`CityChips`/review/public UI assumptions), and tests/fixtures seeded with old SP/RJ/BH/Remoto. A partial update causes bugs like: extraction saves `needs_review` for valid new cities; admin edit rejects valid city; public filter cannot select new city; old city still appears in UI; intent/chat mapping behavior drifts.

**Why it happens:**
The old whitelist was small and stable, so duplication was tolerable. v1.6 changes the business domain, not just a string list. Developers often update the visible UI constant and miss extraction normalization, schema validation, or tests.

**How to avoid:**
- Create an explicit "city contract change checklist" in the plan: backend canonical service, extractor allowlist/map, job schema validation, public/admin city filters, frontend city constants/helpers, seeds/tests, and any docs/copy that mention old cities.
- Keep canonical DB value as the source of truth and ensure every layer resolves to it. For new cities, define: canonical label, slug, accepted aliases/typos, and display order.
- Add parity tests: backend `resolve_city`/extractor normalization and frontend `resolveCitySlugFromText`/`CITY_OPTIONS` should agree for the new allowed set and reject old cities.
- Update fixtures and golden tests that hardcode São Paulo/Rio/BH/Remoto. Avoid leaving old-city fixtures except explicit migration/regression tests.
- Search for old city strings/slugs before finishing (`sao-paulo`, `rio-de-janeiro`, `belo-horizonte`, `São Paulo`, `Rio de Janeiro`, `Belo Horizonte`).

**Warning signs:**
- PR changes `frontend/lib/cities.ts` but not `backend/app/services/cities.py` or extractor.
- New cities work in admin edit but extracted jobs become `needs_review` with "cidade fora do conjunto permitido (D-06)".
- Public board still renders old city slugs or old filters after deploy.
- Tests pass only because fixtures were minimally patched; no test covers all four new cities end-to-end.

**Phase to address:**
Phase 1 — City whitelist contract & data migration. Verify with cross-layer tests for all 4 new cities and explicit rejection/absence of old cities.

---

### Pitfall 3: New city aliases and accents are under-normalized, causing false `needs_review` or invalid saves

**What goes wrong:**
The new whitelist includes punctuation/accents/casing that are easy to mistype in WhatsApp/Telegram text: `Santa Bárbara d'Oeste` (apostrophe variants, accent, `d Oeste`, `d'oeste`, `Sta Barbara`), `Sumaré`/`Sumare`, `Nova Odessa`, `Americana`. Extraction or admin validation rejects legitimate variants, sending jobs to `needs_review` or blocking admin save. Worse, a sloppy normalization accepts ambiguous strings and stores non-canonical city names that no longer match filters.

**Why it happens:**
Current normalization is intentionally small/explicit (`CITY_MAP` in extractor, `CITY_ALIASES` in `cities.py`). New names have more orthographic variation than `SP/RJ/BH/Remoto`. Developers add only the exact pretty name and forget real-world paste input.

**How to avoid:**
- Define an explicit alias table for the four cities, including common pt-BR variants: no-accent, no-apostrophe, `d oeste`/`doeste`/`d'oeste`/`d’ oeste`, `sta`/`santa`, case variants. Keep it small and unambiguous.
- Normalize consistently in all entry points: extraction (`extractor.normalize_city`), admin/public resolve (`services/cities.resolve_city`), and frontend helper (`resolveCitySlugFromText`) if used for UI hints.
- Preserve the canonical DB label exactly as chosen by product. Do not store slug or partially normalized form in `Job.city`.
- Add tests with real WhatsApp-style variants and near-misses. Near-misses should not map to a wrong city.
- Be careful with apostrophe Unicode: input may contain `'`, `’`, or backtick-like chars.

**Warning signs:**
- Unit tests only cover canonical labels, not aliases/accents/apostrophes.
- `Santa Bárbara d'Oeste` works when pasted perfectly but fails as `Santa Barbara d Oeste`.
- Extractor and `resolve_city` disagree for the same string.
- DB ends up with mixed spellings of the same city.

**Phase to address:**
Phase 1 — City whitelist contract & data migration. Verify with normalization tests for canonical, alias, accent/apostrophe variants, and rejection cases.

---

### Pitfall 4: Social draft auto-prefill blocks extraction/review or overwrites admin intent

**What goes wrong:**
Auto-filling Facebook/Instagram drafts on extraction or reviewed-job creation introduces side effects into critical flows. Common failures: extraction becomes slower/fails because FB draft generation calls Groq or requires `SITE_PUBLIC_URL`; a draft is regenerated on every save/open and overwrites admin edits; both providers are treated as one unit so IG-not-ready blocks FB; or drafts are created repeatedly causing noisy updates/conflicts.

**Why it happens:**
The current system has on-demand draft endpoints (`/generate`, `/save`) and approval-time social registration. v1.6 moves draft creation earlier. Teams reuse generation endpoints directly without idempotency/ownership rules. The existing FB draft generator is LLM+fallback and depends on public link config; IG draft is deterministic but has media/readiness/publish-enabled semantics.

**How to avoid:**
- Make auto-prefill **best-effort and non-blocking**. Job extraction/save/review must succeed even if social draft prefill fails. Log structured warning with `job_id/provider/error_type`, never tokens.
- Define idempotency: create draft only if missing for `(job_id, provider)` and status is not frozen; never overwrite an existing draft text/schedule unless explicitly regenerated by admin.
- Separate provider behavior: Facebook and Instagram prefill independently. One provider failure/readiness issue must not prevent the other draft.
- Respect readiness semantics as product state, not hard generation failure: if platform not ready, still keep draft (if generated) but persist/derive `publish_enabled=false` or disabled/blocked indicator according to v1.6 contract. Do not pretend ready.
- Avoid LLM latency in synchronous extraction request if possible. Instagram template is cheap/deterministic; Facebook LLM generation may need fallback-only mode, async/background, or generate-on-first-review-open depending on accepted UX/perf tradeoff. Pick one and test it.
- Add regression tests for existing review/approve flow: Facebook-only, Instagram-only, both, neither, not-ready, already-edited draft.

**Warning signs:**
- Extraction endpoint latency spikes or returns 503/422 because Groq/SITE_PUBLIC_URL failed while creating drafts.
- Opening review dialog changes draft text unexpectedly.
- IG disabled/not-ready causes FB draft to disappear or not be created.
- Duplicate social_posts rows or IntegrityError on `(job_id, provider)`.
- `publish_enabled` becomes true by default for not-ready platform.

**Phase to address:**
Phase 3 — Social draft auto-prefill & readiness semantics. Verify with extraction/review flows under FB connected, IG not ready, neither ready, and existing edited draft cases.

---

### Pitfall 5: Platform readiness is confused with draft existence, causing wrong UI and publish behavior

**What goes wrong:**
The UI shows a draft as ready/publishable when the platform is not connected/ready, or shows "not ready" and hides/deletes the draft that the admin expects to review. Instagram currently has readiness states (`ready`, `missing_linkage`, `missing_permissions`, `needs_reconnect`, `unknown`) and media/publish validation; Facebook has connection status. Auto-prefill can accidentally set `publish_enabled` incorrectly, or the frontend can infer readiness from draft presence. Result: admin approves expecting social publish but it is skipped/blocked, or cannot edit a valid draft because controls are over-disabled.

**Why it happens:**
Readiness and draft lifecycle are related but different. Existing code computes IG readiness from Meta/account state and validates IG media at approve/generate/save time. A new "auto-filled draft" feature tempts developers to couple "draft created" == "will publish".

**How to avoid:**
- Model three independent concepts per provider: **draft content exists**, **provider ready/configured**, **publish enabled for this job/provider**. UI must display all three clearly.
- For not-ready platforms, keep draft editable (unless frozen by status rules) but disable publish action/toggle with an actionable pt-BR tag/reason. Do not discard draft text.
- On readiness changes (reconnect, permissions fixed), do not silently flip `publish_enabled` without policy; prefer recomputing suggested state and surfacing action to admin.
- Reuse existing safe readiness sources: `instagram_readiness.py` and social account status. Do not call Meta directly from draft-render paths in a way that makes UI flaky.
- Make approve behavior explicit: site-first publish remains independent; social provider with not-ready/disabled draft should be skipped/warned with clear code, never blocking the other provider or site.

**Warning signs:**
- `publish_enabled` defaults to true for IG draft when no IG account is linked.
- Draft disappears after reconnect or readiness refresh.
- Admin sees "Rascunho pronto" but approve returns skipped/warning due to readiness.
- Disabled toggle has no reason/tag, so admin cannot tell why.

**Phase to address:**
Phase 3 — Social draft auto-prefill & readiness semantics. Verify with UI states for ready/not_connected/missing_permissions/needs_reconnect/unknown and approve outcomes.

---

### Pitfall 6: Salary default "A combinar" is applied in some paths but not others

**What goes wrong:**
New jobs still end up with `salary=null` or blank salary because only one path was changed. Current code has multiple salary write/read paths: extraction schema allows `salary` null; extractor clears ungrounded minor fields and can set `minor["salary"]=None`; `bulk_create_pending` persists `salary=row.get("salary")`; admin `JobUpdate` accepts `salary` nullable and trims no default; frontend `EditJobDialog` sends `salary.trim() || null`; review/create flows may construct payloads differently. If any path misses normalization, the UI/card/social templates show inconsistent "A combinar" behavior, and future code keeps reintroducing nulls.

**Why it happens:**
Salary is "optional" in the current model and intentionally nullable. The new rule is a product default, not a DB NOT NULL constraint. Developers patch the most visible form and miss extraction, API schema, or CRUD.

**How to avoid:**
- Define one canonical normalization rule: `missing/blank salary => "A combinar"` for v1.6 write paths; do not backfill existing rows. Implement it at the closest shared boundary for each flow: extractor post-grounding, `JobUpdate`/create schema or CRUD normalization, and frontend submit guard.
- Be explicit about where *not* to apply: historical rows remain as-is; read paths should display stored value. Do not add a DB default that rewrites semantics unexpectedly.
- Add tests for every write path named in scope: extraction result persisted, admin edit/save, review/approve-adjacent save flow if applicable. Include blank string, whitespace, null, and already-filled salary.
- Keep max length in mind: `"A combinar"` is short, but normalization must happen before length/validation edge cases.
- Confirm social templates: IG/FB templates already include salary when present; "A combinar" will become present. That is usually fine, but verify copy looks natural.

**Warning signs:**
- Extraction creates jobs with `salary=None` while admin save sets `"A combinar"`.
- Clearing salary in edit UI saves null and detail page hides salary section again.
- Tests only cover API schema, not extractor/CRUD.
- Backfill migration appears despite requirement "sem backfill em vagas existentes".

**Phase to address:**
Phase 2 — Salary default normalization. Verify with extraction, admin edit/save, review queue, and public/detail rendering; confirm existing rows unchanged.

---

### Pitfall 7: Admin "Voltar para Painel admin" breaks layout, focus, or route consistency

**What goes wrong:**
The back button is added ad-hoc to the four target screens and creates UX regressions: inconsistent placement/style, duplicated navigation with `AdminChrome` top links, wrong target on nested flows, poor mobile hit area, or broken keyboard/focus order. Some pages are server components (`paste/page.tsx`), others client components; a shared component may accidentally require client hooks everywhere. The button can also appear on `/admin` itself or login in future refactors, or conflict with existing "Voltar ao site" patterns.

**Why it happens:**
The requirement names four screens, so implementers patch each page quickly. Admin layout already has global chrome and no breadcrumbs. There is no shared "admin page header" pattern.

**How to avoid:**
- Create a tiny shared pattern/component for admin subpages (e.g., back link + title block) or a consistent in-page header. Keep styling aligned with existing admin tokens/classes.
- Use the exact target `/admin` and visible label "Voltar para Painel admin" as specified; make it keyboard accessible and >=44px tap target on mobile.
- Do not add it to `/admin` dashboard or `/admin/login` unless specified. Add regression checks for the four named screens: Colar vagas, Revisar vagas, Publicações no Facebook, Integrações.
- Be careful with `AdminChrome`: it already links to Publicações/Integrações in header. Back-to-panel should complement, not create confusing duplicate primary navigation.
- Verify focus order: back link should be reachable before or near page title, and dialog open/close flows should not trap focus unexpectedly after adding new header elements.

**Warning signs:**
- Each screen has slightly different text (`Voltar`, `Painel`, `Voltar para painel admin`).
- Button appears twice or pushes title layout differently across pages.
- Mobile layout overflows or tap target is tiny.
- Client/server component boundary errors from shared component.

**Phase to address:**
Phase 4 — Admin navigation polish. Verify visual/focus checks on the four screens at mobile and desktop widths.

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Hard-delete old-city jobs with ad-hoc SQL and no export | Fastest way to satisfy "opção mais simples" | Irreversible data loss, hidden cascade deletion of social history, no audit of what was removed | Only in throwaway local dev; never for shared/staging/prod without backup/export and counts |
| Update city allowlist only in frontend constants | UI looks fixed quickly | Backend/extraction/schema still accept/reject old rules; inconsistent bugs across flows | Never |
| Auto-generate FB/IG drafts inside extraction request with full LLM path | Meets "preenchido automaticamente" literally | Extraction latency/failure rate increases; Groq/link config outages block core admin flow | Only if strict timeout/fallback/isolation proven; prefer non-blocking/best-effort |
| Set `publish_enabled=true` whenever draft exists | Simpler state model | Not-ready platforms appear publishable; admin gets false confidence and approve warnings | Never |
| Implement salary default only in EditJobDialog | Quick UI fix | Extraction/API/other write paths still persist null/blank; inconsistency returns | Never |
| Copy-paste back button into four pages with slightly different markup | No shared component work | Inconsistent accessibility/spacing/label; future admin pages drift | Acceptable only as temporary spike; refactor before merge if pattern repeats |

## Integration Gotchas

Common mistakes when connecting to external services.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Neon/Postgres data cleanup | Assuming deleting jobs only affects `jobs` table | Check FK graph first; `social_posts.job_id` cascades on delete. Inventory affected rows and back up before destructive cleanup. |
| Groq (Facebook draft generation) | Calling LLM draft generation in synchronous extraction and treating failure as fatal | Make auto-prefill best-effort; fall back to template or defer generation. Never block job extraction/save on Groq. |
| Meta/Instagram readiness | Treating `unknown`/transient readiness as `not_connected` or `ready` | Preserve readiness state granularity; keep draft but disable/mark publish as blocked/not ready with actionable reason. |
| `SITE_PUBLIC_URL` / public link builder | Auto-prefill FB draft assumes valid public URL in all environments | Handle `SocialPostLinkError` gracefully; FB draft prefill should degrade safely with actionable admin signal, not break core flow. |
| Existing social publish pipeline | Creating drafts during extraction/review without considering approve-time registration | Keep approve site-first and provider-independent. Auto-prefill must create/update draft records compatible with existing `upsert_draft`/status lifecycle. |

## Performance Traps

Patterns that work at small scale but fail as usage grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Synchronous FB+IG draft generation during paste extraction | Paste/extract request becomes slow; timeout risk increases | Keep extraction focused on job persistence; generate IG template inline if cheap, defer or fallback FB LLM generation | Large paste batches, Groq latency spikes, or many jobs extracted at once |
| Per-job readiness/API calls repeated on every render in review queue | Review page becomes chatty and slow; rate-limit/transient errors | Cache/batch readiness/status where appropriate; load per selected job; keep readiness state explicit | Dozens of jobs in queue or frequent refreshes |
| Delete-by-one-job loops in app code for whitelist cleanup | Long-running cleanup, partial progress, lock contention | Use set-based SQL delete with pre-count and transaction; run off-request | Hundreds/thousands of legacy rows or production DB latency |
| Rebuilding social drafts on every admin edit/save | Unnecessary writes, audit noise, possible overwrite races | Only prefill when draft missing; regenerate only on explicit action | Frequent edits/reviews by admin |

## Security Mistakes

Domain-specific security issues beyond general web security.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Destructive cleanup endpoint/script without strong admin/ops guardrails | Accidental or malicious mass deletion of jobs/social history | Keep cleanup as explicit migration/ops task; require admin/secret auth if endpoint; log actor and counts; avoid public exposure |
| Logging raw draft generation/provider errors with sensitive payloads | Leak of tokens, URLs with secrets, or sensitive content in logs | Reuse existing safe logging patterns; log error type/code/job_id/provider only |
| Auto-prefill bypasses existing social validation/sanitization | Policy-violating or malformed drafts get persisted | Reuse `generate_*_draft_for_job`, `sanitize_and_enforce_policy`, `upsert_draft`, and IG validation helpers |
| Treating "not ready" as harmless UI-only state | Admin may publish unintended/invalid social content through inconsistent server checks | Enforce readiness/publish-enabled/media validation server-side at save/approve/publish boundaries |

## UX Pitfalls

Common user experience mistakes in this domain.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Back button label/placement differs across admin screens | Admin loses orientation; feature feels unfinished | Use same label "Voltar para Painel admin", same placement/style, same target `/admin` on all four screens |
| Draft auto-filled but no indication it is disabled due to readiness | Admin thinks Instagram/Facebook will publish; later sees warning/skip | Show draft content, but disabled toggle/tag with clear reason (`Integração não pronta`, `Reconexão necessária`, etc.) |
| Salary field silently becomes "A combinar" in old jobs during unrelated edits | Historical data changes without operator intent | Only apply default on v1.6-scoped write paths/new extractions; do not backfill or silently mutate untouched legacy rows |
| Removing old cities makes existing saved filter/bookmark confusing | Admin/public user sees empty/invalid filter state | Handle unknown old city params gracefully: clear filter or show neutral empty state with guidance; do not crash |
| Auto-prefill overwrites manually refined draft | Admin loses work and trust | Prefill only when missing; explicit regenerate action for replacement |

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **City whitelist:** Often missing extractor + schema + frontend + tests parity — verify all four new cities are accepted everywhere and old SP/RJ/BH/Remoto are rejected/removed from active selection.
- [ ] **City cleanup:** Often missing cascade/export verification — verify affected job counts before/after, confirm `social_posts`/logs impact is understood, and keep backup/export evidence.
- [ ] **Salary default:** Often missing extraction/write-path coverage — verify blank/null salary becomes `"A combinar"` on extraction, edit/save, and review flows, with no backfill on existing rows.
- [ ] **Social auto-prefill:** Often missing idempotency — verify existing edited drafts are not overwritten on reopen/re-extract/review.
- [ ] **Readiness semantics:** Often missing disabled-not-deleted behavior — verify not-ready provider keeps draft content but shows blocked/disabled tag and cannot publish.
- [ ] **Admin nav:** Often missing mobile/focus regression check — verify "Voltar para Painel admin" appears on all four target screens, hits `/admin`, and is keyboard/tap accessible.

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Old-city jobs deleted with unintended cascade | HIGH | Restore affected rows from backup/export; if no backup, rebuild jobs manually from source texts/logs where possible and accept social history loss. Document incident. |
| City whitelist partially updated | MEDIUM | Patch all contract sources (backend service, extractor, schema, frontend, tests), add parity tests, redeploy; re-run extraction/review validation on affected jobs. |
| Auto-prefill overwrote admin drafts | MEDIUM | Restore draft text from `social_post_logs`/DB backup if available; otherwise manually reconstruct. Add idempotent "only create if missing" guard immediately. |
| Not-ready provider drafts marked publishable | LOW | Force `publish_enabled=false`/blocked state for affected provider rows, surface readiness warning, and require admin review before next approve/publish. |
| Salary default incorrectly backfilled legacy jobs | MEDIUM | Restore original salaries from backup/export if available; otherwise identify rows modified by migration timestamp/window and manually correct. Add no-backfill regression test. |

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Destructive city whitelist cleanup deletes more than jobs | Phase 1: City whitelist contract & data migration | Dry-run inventory shows affected jobs/social rows; backup/export exists; post-delete DB contains only allowed cities and expected cascade outcome is documented |
| City whitelist updated in one layer but not all authoritative sources | Phase 1: City whitelist contract & data migration | Tests cover backend resolve/extractor/frontend options; old cities absent from filters; new cities pass extract/edit/public flows |
| New city aliases/accents under-normalized | Phase 1: City whitelist contract & data migration | Alias matrix tests pass for all four cities; near-miss/ambiguous inputs do not map incorrectly |
| Social draft auto-prefill blocks or overwrites flows | Phase 3: Social draft auto-prefill & readiness semantics | Extraction/review succeeds when Groq/link/readiness fail; existing drafts unchanged; provider failures isolated |
| Readiness confused with draft existence | Phase 3: Social draft auto-prefill & readiness semantics | Not-ready providers keep editable draft, disabled publish/tagged reason; ready providers behave normally; approve remains site-first |
| Salary default applied inconsistently | Phase 2: Salary default normalization | Extraction/edit/save paths persist `"A combinar"` for missing salary; existing rows unchanged; UI/detail/social render consistently |
| Admin back button causes nav/UX regressions | Phase 4: Admin navigation polish | All four target screens show same label/link; mobile tap target/focus order OK; no duplicate/conflicting nav |

## Sources

- EmpregaNoix codebase (HIGH confidence, inspected 2026-11-29):
  - `.planning/PROJECT.md`, `.planning/STATE.md` — v1.6 milestone scope and constraints.
  - `backend/app/services/cities.py` — canonical city aliases/slugs/order used by public/admin resolution.
  - `backend/app/services/extraction/extractor.py` — `ALLOWED_CITIES`, `CITY_MAP`, normalization, `needs_review` classification, salary clipping/grounding.
  - `backend/app/services/extraction/schema.py` — extraction salary/city contract.
  - `backend/app/schemas/job.py` — `JobUpdate` city resolution and salary/contact validation.
  - `backend/app/crud/jobs.py` — published/admin listing, active cities, create/update behavior.
  - `backend/app/api/v1/extract.py` — synchronous extraction, no social prefill today.
  - `backend/app/api/v1/admin.py` — approve/review/update flows, social draft endpoints, IG validation, site-first approve behavior.
  - `backend/app/services/social/post_generation.py` — FB LLM/template draft generation, `SITE_PUBLIC_URL` dependency, IG deterministic template.
  - `backend/app/crud/social_posts.py` — draft upsert/freeze/status semantics, retry/readiness-related state.
  - `backend/app/services/social/instagram_readiness.py` — readiness states and actionable messaging.
  - `backend/alembic/versions/0004_social_foundation.py` — `social_posts.job_id` FK `ON DELETE CASCADE`.
  - `frontend/lib/cities.ts` — frontend city slug/label/alias contract.
  - `frontend/app/admin/*/page.tsx`, `frontend/components/admin/AdminChrome.tsx`, `frontend/app/admin/review/ReviewQueue.tsx`, `frontend/app/admin/review/EditJobDialog.tsx` — current admin navigation and review/edit behavior.
- Official docs (MEDIUM confidence, used as background; not re-fetched in this run): PostgreSQL FK/cascade behavior, Next.js App Router layout/navigation patterns, Meta Graph/Instagram readiness constraints (already reflected in codebase).

---
*Pitfalls research for: EmpregaNoix v1.6 — Ajustes Admin, Cidades e Social*
*Researched: 2026-11-29*
