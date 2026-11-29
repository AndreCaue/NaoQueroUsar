# Feature Research

**Domain:** v1.6 Ajustes Admin, Cidades e Social — subsequent milestone (admin UX consistency, city whitelist migration, social draft prefill/readiness, salary defaulting)
**Researched:** 2026-11-29
**Confidence:** HIGH

## Milestone Context

This is a **subsequent milestone** on an existing brownfield product (EmpregaNoix). Research focuses only on the four v1.6 changes requested in PROJECT.md:

1. Botão “Voltar para Painel admin” (`/admin`) nas 4 telas admin: Colar vagas, Revisar vagas, Publicações no Facebook e Integrações.
2. Whitelist de cidades restrita a Santa Bárbara d’Oeste, Americana, Sumaré e Nova Odessa (extração/filtro/validação/UI); vagas existentes fora da nova whitelist removidas pela opção mais simples.
3. Preenchimento automático de rascunhos de postagem Facebook e Instagram ao extrair/criar vaga revisada, respeitando prontidão de cada plataforma (rascunho mantido; desabilitado com tag/indicador quando não pronto).
4. Salário ausente preenchido com “A combinar” na extração de novas vagas e ao editar/salvar/revisar (sem backfill em vagas existentes).

**Existing baseline (HIGH, inspected):** admin routes exist at `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes` with `AdminChrome` header links for Publicações/Integrações; cities are currently `São Paulo`, `Rio de Janeiro`, `Belo Horizonte`, `Remoto` in `frontend/lib/cities.ts` and `backend/app/services/cities.py`; extraction normalizes via `backend/app/services/extraction/extractor.py` (`ALLOWED_CITIES`, `CITY_MAP`); social drafts are on-demand generate/save APIs (`/social-post/generate`, `/social-post`, `/instagram/social-post*`) with readiness checks via `MetaIntegrationStatus.instagram` and `prepare_instagram_media`; salary is nullable (`Job.salary String(80)`, `JobUpdate.salary | None`, extraction can persist `None`).

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist. Missing these = the change feels incomplete, inconsistent, or operationally risky.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Back-to-admin button on all 4 target screens** | Admin users expect a predictable escape hatch to the dashboard. Today only header links exist for Social Posts/Integrations; Paste/Review have no explicit “back to panel” action. | LOW | Add a clear link/button labeled `Voltar para Painel admin` pointing to `/admin` on `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes`. Keep it visually consistent (same placement/style pattern), keyboard-focusable, and not duplicative/confusing with existing `AdminChrome` nav. Login is not in scope. |
| **City whitelist enforced end-to-end** | If whitelist changes, extraction, admin edit validation, public filter, and chat/intent mapping must agree; otherwise jobs become unfilterable/invalid or UI shows stale options. | MEDIUM | Update all canonical city sources: `backend/app/services/cities.py` (`CITY_ALIASES`, `CANONICAL_TO_SLUG`, `ACTIVE_CITY_SLUG_ORDER`), `backend/app/services/extraction/extractor.py` (`ALLOWED_CITIES`, `CITY_MAP`), `frontend/lib/cities.ts` (`CitySlug`, `CITY_OPTIONS`, aliases), any tests/fixtures/docs expecting old cities. Include admin `JobUpdate` city validation (`resolve_city`), public filters, chat intent mapper city normalization/whitelist. |
| **Existing out-of-whitelist jobs removed by simplest path** | Leaving old-city jobs creates data/UI inconsistency with the new strict whitelist. Milestone explicitly requires removal by simplest path. | MEDIUM | Simplest path should be defined explicitly at plan time: likely one-time DB cleanup (migration/script/admin op) deleting jobs whose `city` not in new whitelist, plus handling dependent social posts/logs/media as FK/cascade requires. Must be idempotent/safe to rerun. Avoid complex remap UI. Document what is deleted and why. |
| **Extraction normalizes new cities and rejects/flags unknowns clearly** | Extraction is the main ingestion path; it must not silently emit old canonical cities or accept unsupported cities as valid. | MEDIUM | `normalize_city` currently maps obvious variants to old set; needs new variants for Santa Bárbara d’Oeste, Americana, Sumaré, Nova Odessa (accents/case/hyphen/slash/spacing variants). Unknown cities should follow existing D-05/D-06 behavior: keep raw text but mark `needs_review` with clear reason, never silently coerce to wrong city. |
| **Social draft auto-fill does not publish or bypass review** | Auto-filling drafts is convenience; accidental publishing would be a severe trust/safety regression. | LOW | Auto-created/prefilled drafts must remain drafts (`status=draft`) with no dispatch. Respect existing approval flow: site approve remains site-first; FB/IG publish behavior unchanged except prefill availability. Never auto-enable publish in a way that surprises admin. |
| **Readiness-aware draft prefill behavior is visible** | Milestone requires “respeitando prontidão de cada plataforma (rascunho mantido; desabilitado com tag/indicador quando não pronto)”. Admin needs to understand why a draft can’t be published. | MEDIUM | For each platform, prefill/create draft content when possible, but keep publish action disabled/unavailable when platform is not ready. Show clear pt-BR tag/indicator (e.g., “Não pronto”, “Reconectar”, “Prontidão pendente”) near FB/IG draft controls. Reuse existing readiness sources: Meta integration status / IG readiness states (`ready`, `missing_permissions`, `needs_reconnect`, `unknown`, etc.) and FB connection state. |
| **Salary missing defaults to “A combinar” on new extraction** | Milestone explicitly requires this; avoids empty salary gaps in newly extracted jobs and aligns with existing display fallback copy already seen in seed/UI. | LOW | In extraction normalization/persistence path, if salary is absent/blank after grounding/clipping, set `salary="A combinar"` for newly extracted rows. Keep DB constraint compatibility (`String(80)`; “A combinar” fits). Do not backfill existing jobs. |
| **Salary missing defaults to “A combinar” on edit/save/review** | Admin edits/review saves should not reintroduce empty salary if the product rule is “ausente => A combinar”. | LOW | Apply in admin update/save/review paths where job salary is edited/persisted (e.g., `JobUpdate` validation/normalization, review dialog submit, any admin CRUD save). Blank/whitespace becomes “A combinar”; explicit non-empty value preserved. No backfill of untouched existing records. |

### Differentiators (Competitive Advantage)

Features that set the product apart. Not required, but valuable.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Consistent admin nav affordance pattern** | Small polish that reduces admin friction across repeated daily curation flows. | LOW | Use same component/pattern for all 4 screens (and optionally future admin screens) to avoid one-off styling. Could be a small shared `AdminBackToPanelLink` or inline pattern; keep AdminChrome lean. |
| **Platform-specific readiness tags with action guidance** | Makes social prefill useful instead of confusing; admin sees “draft ready, publish blocked until reconnect” rather than silent failure. | MEDIUM | Tag/indicator should include reason and next action where possible: link to `/admin/integracoes` for reconnect/readiness issues. Keep Facebook and Instagram independent (no cross-blocking). Align with existing safe pt-BR messaging patterns. |
| **Idempotent auto-prefill** | Prevents duplicate drafts/noisy updates when extraction/review is retried or reopened. | MEDIUM | Auto-fill should upsert only when needed: create draft if missing; optionally refresh only when still draft and untouched/empty? Define rule carefully to avoid overwriting admin-edited drafts. Existing `upsert_draft` and frozen/non-draft guards are useful. |
| **Simple, auditable city cleanup report** | Admin/operator confidence during destructive data cleanup. | LOW | If cleanup runs as script/migration, log/count removed jobs by city/status before/after. Not a full UI, but a clear operational output. |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem good but create problems.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| **Auto-publish social drafts when ready** | “If draft is filled and ready, just publish.” | Violates review-first safety; accidental posts, wrong copy/image/timing; conflicts with existing site-first/best-effort approval model. | Auto-fill draft only; require explicit admin review/approve/publish action. |
| **Backfill all existing salaries to “A combinar”** | Seems consistent. | Milestone explicitly says “sem backfill em vagas existentes”; historical data mutation is unnecessary and may misrepresent old records. | Apply default only on new extraction and on edit/save/review touchpoints. |
| **Complex city remap/migration UI** | “Let admin remap old cities to new ones.” | New whitelist is a different geographic scope (RMC interior SP), not a rename of old capitals; remap guesses wrong city. Adds UI/logic for one-time cleanup. | Simplest path: remove jobs outside whitelist via controlled cleanup script/migration with clear logging. |
| **Silent auto-overwrite of admin-edited social drafts** | Keep drafts “fresh”. | Destroys manual curation; admin loses edits/regenerations. | Only auto-prefill when no draft exists, or when draft is empty/system-generated and explicitly safe to refresh; never overwrite user-edited non-empty draft without explicit action. |
| **Block Facebook draft when Instagram not ready (or vice versa)** | Simplifies UI. | Regresses v1.5 isolation principle; one platform’s readiness should not block other platform draft/edit/review. | Independent per-platform readiness/tag/disabled publish state; keep drafts visible/editable where safe. |
| **Global “Voltar” browser-history behavior** | Easy to implement with `router.back()`. | Unpredictable: may send admin to login, external page, or prior filtered state. | Explicit link to `/admin` with fixed label `Voltar para Painel admin`. |

## Feature Dependencies

```
[City whitelist constants update]
    └──requires──> [Frontend city options/slugs/labels update]
    └──requires──> [Backend city aliases/resolve_city/ACTIVE order update]
    └──requires──> [Extraction ALLOWED_CITIES/CITY_MAP update]
    └──requires──> [Chat/intent city whitelist + tests update]

[Out-of-whitelist job cleanup]
    └──requires──> [New whitelist finalized]
    └──requires──> [FK/cascade awareness for social_posts/logs/media]
    └──enhances──> [Public/admin city filter consistency]

[Social draft auto-fill on extract/create reviewed job]
    └──requires──> [Existing social draft upsert/generation services]
    └──requires──> [Platform readiness sources (Meta/FB status, IG readiness)]
    └──requires──> [Clear definition of "criar vaga revisada" trigger point]
    └──conflicts──> [Auto-overwrite admin-edited drafts]

[Readiness-aware disabled draft with tag/indicator]
    └──requires──> [Social draft auto-fill or existing draft display]
    └──requires──> [Per-platform readiness state in review/admin UI]
    └──enhances──> [Independent FB/IG publish safety]

[Salary default "A combinar"]
    └──requires──> [Extraction normalization/persistence touchpoint]
    └──requires──> [JobUpdate/review save normalization touchpoint]
    └──conflicts──> [Existing-job backfill]
```

### Dependency Notes

- **City whitelist update requires all city sources:** There are at least two canonical sources today (`frontend/lib/cities.ts`, `backend/app/services/cities.py`) plus extraction-specific `ALLOWED_CITIES/CITY_MAP` in `backend/app/services/extraction/extractor.py`. Missing one causes UI/API/extraction drift.
- **Cleanup requires FK awareness:** `social_posts`, `social_post_logs`, `social_media_assets`, and publish pipeline records may reference jobs. Simplest cleanup must still be safe; verify cascade/delete order before implementation.
- **Social auto-fill requires trigger clarity:** Milestone says “ao extrair/criar vaga revisada”. Extraction trigger is clear (`/api/v1/admin/extract` creates rows). “Criar vaga revisada” needs confirmation during requirements/planning: it may mean creating/saving a job in review, approving/editing a reviewed job, or another admin action. Do not guess; make trigger explicit.
- **Readiness-aware draft conflicts with blind auto-enable:** Draft can be prefilled but publish must remain disabled/tagged when not ready. `publish_enabled` and readiness gates already exist for IG; Facebook readiness/connection needs equivalent clear indicator.
- **Salary default conflicts with backfill:** Existing rows must remain unchanged unless touched by the specified edit/save/review flows.

## MVP Definition

### Launch With (v1.6)

Minimum viable milestone — what’s needed to satisfy the stated v1.6 outcome.

- [ ] **Back-to-admin button on 4 screens** — explicit navigation consistency requested by milestone.
- [ ] **City whitelist replaced end-to-end** — new allowed cities only: Santa Bárbara d’Oeste, Americana, Sumaré, Nova Odessa.
- [ ] **Out-of-whitelist existing jobs removed by simplest safe path** — data matches new rule; cleanup is deterministic and documented.
- [ ] **Social drafts auto-filled on defined trigger(s)** — FB/IG draft prefill happens automatically at required point(s), with no auto-publish.
- [ ] **Readiness-aware disabled state + tag/indicator** — draft kept, but platform-not-ready state is visible and blocks publish action for that platform only.
- [ ] **Salary defaults to “A combinar” on new extraction and edit/save/review** — missing salary normalized at required touchpoints; no backfill.

### Add After Validation (v1.6.x)

Features to add once core is working.

- [ ] **Cleanup dry-run/report command** — trigger: operator wants confidence before/after destructive city cleanup.
- [ ] **Shared admin back-nav component used by all admin pages** — trigger: more admin screens added or styling drift appears.

### Future Consideration (v2+)

Features to defer until product-market fit is established.

- [ ] **Admin-configurable city whitelist** — defer because current scope is fixed regional whitelist; config UI adds governance/validation complexity.
- [ ] **Bulk draft regeneration policies** — defer because auto-fill + manual regenerate already cover core workflow; policy engine is premature.

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Back-to-admin button on 4 screens | HIGH | LOW | P1 |
| City whitelist end-to-end replacement | HIGH | MEDIUM | P1 |
| Out-of-whitelist job cleanup (simplest safe path) | HIGH | MEDIUM | P1 |
| Salary “A combinar” on new extraction | HIGH | LOW | P1 |
| Salary “A combinar” on edit/save/review | HIGH | LOW | P1 |
| Social draft auto-fill on defined trigger(s) | HIGH | MEDIUM | P1 |
| Readiness-aware disabled draft tag/indicator | HIGH | MEDIUM | P1 |
| Idempotent no-overwrite auto-fill guard | MEDIUM | MEDIUM | P1 |
| Cleanup dry-run/report | MEDIUM | LOW | P2 |
| Shared admin back-nav component | LOW | LOW | P3 |

**Priority key:**
- P1: Must have for launch
- P2: Should have, add when possible
- P3: Nice to have, future consideration

## Competitor Feature Analysis

| Feature | Competitor A | Competitor B | Our Approach |
|---------|--------------|--------------|--------------|
| Admin back navigation | Generic admin dashboards (Django Admin / Retool-style) provide breadcrumbs/back links | Simple internal tools often rely on browser back only | Use explicit `Voltar para Painel admin` link to `/admin` on the 4 named screens; predictable, no history surprises. |
| Geographic scope control | Job boards usually have broad city catalogs/autocomplete | Local boards often hardcode a service area | Keep strict whitelist, but replace with the 4 requested RMC cities; enforce in extraction, validation, UI, and filters. |
| Social draft assistance | Social schedulers (Buffer/Hootsuite patterns) auto-generate drafts but gate publishing by account connection | Manual-only posting tools avoid drafts entirely | Auto-fill FB/IG drafts for admin speed, but keep drafts non-publishing and block per-platform actions when not ready, with clear tag/indicator. |
| Missing salary handling | Many job boards show “Não informado”/“A combinar” | Some hide salary entirely | Normalize missing salary to `A combinar` at extraction/edit/save/review touchpoints; no historical backfill. |

## Detailed Behavior Notes

### 1) Admin “Voltar para Painel admin”

- **Screens:** `/admin/paste` (Colar vagas), `/admin/review` (Revisar vagas), `/admin/social-posts` (Publicações no Facebook), `/admin/integracoes` (Integrações).
- **Label/destination:** exact intent is clear from milestone: label “Voltar para Painel admin”, destination `/admin`.
- **Placement:** should be visible near top of page content (before/near H1) or another consistent location; avoid burying below fold on mobile. `AdminChrome` already has header nav links, but milestone asks for button on these screens — satisfy explicitly.
- **A11y:** keyboard reachable, visible focus, adequate contrast on dark admin theme, no icon-only control.
- **Edge cases:** do not show on `/admin/login`; `/admin` dashboard itself does not need it.

### 2) City Whitelist Restriction + Cleanup

- **New whitelist:** Santa Bárbara d’Oeste, Americana, Sumaré, Nova Odessa. No Remoto/SP/RJ/BH in the new set (per milestone scope).
- **Normalization:** accept obvious accent/case/hyphen/spacing variants and map to canonical accented names. Store canonical DB value consistently.
- **Extraction:** `ALLOWED_CITIES`/`CITY_MAP`/`normalize_city` must move to new set. Unknown/out-of-whitelist cities should become `needs_review` with reason (existing D-06 behavior), not discarded solely for city unless existing rules require.
- **Admin edit validation:** `JobUpdate.city` currently resolves through `resolve_city`; invalid city should return clear validation error.
- **Public/UI:** city filters, slugs, labels, sort/order, and any empty-state copy must reflect only the 4 cities. Public filter should only expose active/published cities as it does today, but within the new whitelist.
- **Cleanup (simplest path):** remove existing jobs outside whitelist. “Simplest” should prefer a deterministic one-off backend operation (migration or script/runbook command) over new admin UI. Verify dependent rows: social posts/logs/media/assets and any FK behavior. Cleanup must not touch jobs inside whitelist.
- **Edge cases:** jobs with old slug/canonical values, null/blank city (should not exist given model), city stored with unexpected spacing/case, jobs already published. Decide whether cleanup hard-deletes jobs (aligns with project hard-delete posture) vs marks invalid; milestone says “removidas”, favor hard delete with cascade safety.

### 3) Social Draft Auto-Fill with Readiness

- **Trigger stated:** “ao extrair/criar vaga revisada”. Extraction trigger maps to existing extract flow that creates pending/needs_review jobs. “Criar vaga revisada” should be confirmed in planning; likely means when job is created/reviewed in admin review flow (or saved/approved context). Implementation must not guess — define exact trigger(s) in requirements/plan.
- **Platforms:** Facebook and Instagram independently. Both drafts prefilled.
- **Readiness respected:** if platform not ready, keep draft but disable publish/post action with visible tag/indicator. “Not ready” should be per platform and actionable.
- **Facebook readiness:** depends on Meta connection/page/token state; existing integrations and social status surfaces should be reused.
- **Instagram readiness:** existing `MetaInstagramReadiness` states include `ready`, `not_connected`, `missing_linkage`, `missing_permissions`, `needs_reconnect`, `unknown`. UI already shows readiness in Integrations; review flow should surface clear tag/indicator.
- **Draft lifecycle:** do not overwrite admin-edited drafts silently. Do not auto-dispatch. Do not mark as scheduled/published. Preserve `publish_enabled` semantics (IG has explicit field; FB behavior should be checked).
- **Edge cases:** extraction creates many jobs at once (bulk) — auto-fill should be efficient and failure-tolerant (draft prefill failure must not fail extraction save). Jobs with missing required social fields; IG media not prepared yet; FB link/SITE_PUBLIC_URL issues; readiness unknown/transient.

### 4) Salary Default “A combinar”

- **Scope:** new extraction and edit/save/review. No backfill.
- **Normalization rule:** treat `None`, empty string, whitespace-only as missing => `A combinar`. Preserve meaningful explicit values (including “A combinar”, ranges, “R$ ...”).
- **Touchpoints:** extraction row construction (`extract.py` / extractor/candidate normalization), admin job update schema or CRUD path, review edit/save flow, any create/review endpoint that persists salary. Ensure Pydantic schema and DB width (`String(80)`) accept value.
- **UX:** edit form may show “A combinar” as prefilled value; admin can replace it. Avoid re-emptying on save.
- **Edge cases:** salary with only punctuation/spaces, very long salary clipped by extractor (should still result in valid value; if clipped to empty unlikely), copy/paste from extraction, jobs previously saved with null remain null until touched by in-scope flows.

## Sources

- `.planning/PROJECT.md` — milestone v1.6 goal, target features, constraints, key decisions (HIGH)
- `.planning/STATE.md` — current milestone state and carry-over context (HIGH)
- `frontend/app/admin/page.tsx` — admin dashboard cards/links (HIGH)
- `frontend/app/admin/layout.tsx`, `frontend/components/admin/AdminChrome.tsx` — admin shell/nav behavior (HIGH)
- `frontend/app/admin/paste/page.tsx`, `frontend/app/admin/review/page.tsx`, `frontend/app/admin/social-posts/page.tsx`, `frontend/app/admin/integracoes/page.tsx` — target screen structure (HIGH)
- `frontend/lib/cities.ts`, `backend/app/services/cities.py` — current city whitelist/aliases/slugs (HIGH)
- `backend/app/services/extraction/extractor.py`, `backend/app/api/v1/extract.py` — extraction normalization, D-06 city behavior, persistence flow (HIGH)
- `backend/app/schemas/job.py`, `backend/app/models/job.py` — salary/city/contact schema constraints (HIGH)
- `backend/app/api/v1/admin.py` — approve, social draft generate/save/status, IG readiness/media validation, publish flow (HIGH)
- `backend/app/services/social/post_generation.py` — FB/IG draft generation and template behavior (HIGH)
- `backend/app/services/social/instagram_readiness.py` — IG readiness states/messages (HIGH)
- `.planning/research/SUMMARY.md`, `.planning/research/STACK.md`, `.planning/research/FEATURES.md`, `.planning/research/ARCHITECTURE.md` — prior v1.5 research patterns (MEDIUM, background context)

---
*Feature research for: v1.6 Ajustes Admin, Cidades e Social*
*Researched: 2026-11-29*