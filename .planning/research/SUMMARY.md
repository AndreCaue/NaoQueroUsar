# Project Research Summary

**Project:** EmpregaNoix
**Milestone:** v1.6 Ajustes Admin, Cidades e Social
**Domain:** Brownfield subsequent milestone — admin UX polish, city whitelist migration, social draft auto-prefill, salary default normalization
**Researched:** 2026-11-29
**Confidence:** HIGH

## Executive Summary

v1.6 is a focused brownfield milestone on an existing Next.js 16 + FastAPI + SQLAlchemy/Neon + Groq + Meta social pipeline. The four requested changes — admin back-to-panel navigation, strict city whitelist replacement with data cleanup, automatic Facebook/Instagram draft prefill with readiness-aware disablement, and defaulting missing salary to `"A combinar"` — fit the current stack without new runtime dependencies. Research consensus is to implement these as targeted pattern changes in existing modules, not as new subsystems: reuse `next/link` for navigation, keep city rules as explicit canonical whitelists per layer, use an Alembic data migration for out-of-whitelist job cleanup, reuse existing social draft generation/upsert/readiness primitives behind an idempotent best-effort service, and normalize salary at write boundaries.

The recommended approach is dependency-first and safety-first. City contract changes should land before cleanup because the canonical allowed set defines what is deleted and what extraction/validation accepts. Salary normalization should be centralized at write boundaries with no backfill. Social draft auto-fill should commit jobs first, then prefill drafts in isolated best-effort steps; drafts must never overwrite admin edits, never auto-publish, and must remain visible but disabled/tagged when a platform is not ready. Admin navigation is low-risk UI polish but should be consistent across the four named screens.

Key risks are integration drift and destructive side effects, not technology selection. The main mitigations are: a city-contract checklist across backend/frontend/extraction/intent/tests; a pre-counted, FK-aware Alembic cleanup migration; idempotent non-blocking draft prefill with provider isolation; explicit readiness vs draft-existence vs publish-enabled state; and salary normalization only on scoped write paths with `exclude_unset`-safe behavior. One product ambiguity must be resolved during planning: the exact meaning of "criar vaga revisada" as a draft-prefill trigger.

## Key Findings

### Recommended Stack

No new dependencies are recommended. v1.6 should use the existing validated stack and patterns already present in the codebase. The only structural addition is an Alembic data migration for deterministic city cleanup; all other work is implementation in existing Next.js/FastAPI/SQLAlchemy/Groq/social modules.

**Core technologies:**
- **Existing Next.js 16 App Router + Tailwind v4:** admin back button and readiness tags — simple, accessible, no new UI/nav framework.
- **Existing FastAPI + Pydantic v2 + SQLAlchemy 2.x async:** city validation, salary normalization, draft prefill orchestration — keep boundaries explicit and async-safe.
- **Existing Alembic:** out-of-whitelist job cleanup — auditable, deploy-pipeline-friendly, preferable to ad-hoc production SQL.
- **Existing Groq/social draft services:** FB/IG draft generation — reuse `post_generation.py`, `crud/social_posts.py`, readiness/account models; avoid new queue/worker infrastructure.

**Critical stack/pattern decisions:**
- **No new libraries/services:** no geo API, no queue/Celery/Redis, no breadcrumb framework, no backfill migration.
- **Deterministic draft auto-fill preferred:** use template/deterministic generation for auto-prefill (especially IG; FB template fallback preferred) to avoid extraction latency/cost/timeouts from Groq. Keep manual FB "Gerar com IA" for richer regeneration.
- **Stored readiness, not live Graph probes:** gate auto-prefill/publish state from persisted `SocialAccount`/IG readiness fields; do not call Meta Graph during extraction/create.
- **Data cleanup by Alembic `op.execute`:** simplest reproducible path; verify FK cascades before delete (`social_posts.job_id` cascades).

### Expected Features

**Must have (table stakes):**
- **Back-to-admin button on 4 screens** — explicit `Voltar para Painel admin` link to `/admin` on `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes`; predictable, accessible, not `router.back()`.
- **End-to-end city whitelist replacement** — only `Santa Bárbara d'Oeste`, `Americana`, `Sumaré`, `Nova Odessa`; update backend canonical service, extractor, schemas, frontend options, public/chat/intent copies, tests/fixtures.
- **Out-of-whitelist existing job cleanup** — simplest safe deterministic path; remove jobs outside new whitelist with FK awareness and audit/count evidence.
- **Social draft auto-fill with no auto-publish** — create/prefill FB/IG drafts on defined trigger(s); drafts remain draft, never dispatched.
- **Readiness-aware disabled draft state** — draft kept but publish disabled/tagged per platform when not ready; FB/IG independent; actionable pt-BR indicator.
- **Salary default `"A combinar"`** — missing/blank/null salary normalized on new extraction and edit/save/review; no backfill for untouched existing jobs.

**Should have (differentiators):**
- **Idempotent no-overwrite auto-fill guard** — never overwrite admin-edited/frozen/published drafts; safe on retries/reopens.
- **Platform-specific readiness tags with action guidance** — reason + link/guidance to `/admin/integracoes` where useful.
- **Cleanup dry-run/report output** — counts by city/status/social impact before destructive delete.

**Defer (v2+):**
- **Admin-configurable city whitelist** — fixed regional scope for now; config UI adds governance complexity.
- **Bulk draft regeneration policies** — auto-fill + manual regenerate covers current workflow.
- **Auto-publish on ready** — explicitly rejected; violates review-first safety.

### Architecture Approach

The architecture remains the existing monolith split (Next.js admin/public UI + FastAPI API + Postgres + social services), with small cross-cutting changes. City handling should follow a canonical-whitelist-with-adapters pattern: `services/cities.py` as backend authority, extractor/intent/frontend as aligned adapters with parity tests. Draft auto-fill should follow best-effort side effects after primary commit: persist jobs first, then prefill drafts in isolated provider-aware steps. Readiness should gate publish enablement, not draft existence.

**Major components:**
1. **City contract adapters** (`backend/app/services/cities.py`, `backend/app/services/extraction/extractor.py`, `frontend/lib/cities.ts`, intent/public copy) — single canonical city set, alias normalization, no drift.
2. **Job write boundaries** (`extractor.py`, `schemas/job.py`, admin update/review paths, `EditJobDialog.tsx`) — normalize missing salary to `"A combinar"` without backfill or `exclude_unset` overwrite.
3. **Social draft prefill service/helper** (new small service, called from extraction/create trigger) — idempotent upsert of FB/IG drafts, best-effort, provider-isolated, readiness-gated `publish_enabled`.
4. **Admin review/integration UX** (`EditJobDialog.tsx`, review/social screens, shared back-link pattern) — visible readiness tags/disabled controls, consistent back-to-panel navigation.

### Critical Pitfalls

1. **Destructive city cleanup cascades beyond jobs** — inventory affected jobs/social rows first, backup/export evidence, use Alembic data migration, and verify FK behavior; `social_posts.job_id` cascades.
2. **City whitelist updated in only some layers** — use a contract checklist and parity tests across `cities.py`, extractor, schemas, frontend `cities.ts`, filters, intent/public copy, and fixtures; search old city strings/slugs.
3. **Social draft auto-prefill blocks or overwrites admin intent** — commit jobs first; prefill drafts best-effort; idempotent by `(job_id, provider)`; never overwrite edited/frozen/published drafts; isolate FB and IG failures.
4. **Readiness confused with draft existence** — model draft existence, provider readiness, and publish enablement separately; keep draft visible/editable where safe but disabled/tagged with actionable reason when not ready.
5. **Salary default applied inconsistently or mutates legacy data** — normalize `None`/blank/whitespace to `"A combinar"` only in scoped write paths (new extraction, edit/save/review); respect `exclude_unset`; no DB backfill.

## Implications for Roadmap

Based on research, suggested phase structure:

### Phase 1: City Contract, Cleanup, and Compatibility
**Rationale:** City whitelist is cross-cutting and destructive; it defines canonical data used by extraction, validation, filters, intent, and cleanup. It must be settled before draft/salary behavior depends on normalized job data.
**Delivers:** New 4-city canonical whitelist across backend/frontend/extraction/intent; alias/normalization tests; Alembic data migration removing jobs outside whitelist with pre/post counts and FK awareness.
**Addresses:** End-to-end city whitelist replacement, out-of-whitelist cleanup, city normalization/alias handling.
**Avoids:** Pitfall 1 (destructive cascade), Pitfall 2 (whitelist drift), Pitfall 3 (accent/apostrophe normalization).

### Phase 2: Salary Default Normalization
**Rationale:** Small, high-confidence write-boundary change with clear scope and low coupling to social prefill. Landing it before/alongside extraction-touching work prevents new null salaries from entering flows that later gain auto-drafts.
**Delivers:** `"A combinar"` default for missing salary on new extraction and edit/save/review; no backfill; frontend submit/display consistency.
**Uses:** Existing Pydantic validation, extractor normalization, JobUpdate/edit dialog boundaries.
**Avoids:** Pitfall 6 (inconsistent salary default / legacy mutation).

### Phase 3: Social Draft Auto-Prefill and Readiness UX
**Rationale:** Highest behavioral complexity and main product ambiguity. Depends on stable job creation/edit behavior and requires careful readiness semantics to avoid regressions in FB/IG review/publish flow.
**Delivers:** Idempotent best-effort FB/IG draft prefill on agreed trigger(s); readiness-gated `publish_enabled`; disabled/tagged not-ready indicators in review/social UX; provider-isolated failure handling.
**Uses:** Existing `post_generation.py`, `crud/social_posts.py`, `SocialAccount`/IG readiness fields, review dialog controls.
**Avoids:** Pitfall 4 (blocking/overwrite), Pitfall 5 (readiness vs draft existence), anti-feature auto-publish.

### Phase 4: Admin Navigation Polish and Regression Sweep
**Rationale:** Low-risk, isolated UI polish that can be done anytime, but finishing with a regression sweep ensures all four v1.6 behaviors are coherent across admin screens and tests.
**Delivers:** Consistent `Voltar para Painel admin` link on four target screens; mobile/focus/accessibility checks; targeted test/fixture updates for old cities and new behaviors.
**Addresses:** Admin back button, consistency/differentiator polish.
**Avoids:** Pitfall 7 (admin nav/focus/layout regressions).

### Phase Ordering Rationale

- **Dependencies first:** city contract defines valid data and cleanup scope; salary normalization should be in place before auto-prefill creates drafts for newly extracted/reviewed jobs.
- **Risk isolation:** destructive data cleanup and social side effects are separated into their own phases with explicit verification gates.
- **Best-effort boundaries:** draft prefill comes after primary write-path stability, preserving site-first/review-first behavior.
- **Polish last:** admin back button is independent and low risk; bundling final regression sweep catches cross-phase drift.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 1:** Low external research need, but needs careful codebase audit for all old city strings/slugs and FK dependents of `jobs` before deletion.
- **Phase 3:** Needs product clarification before planning: exact "criar vaga revisada" trigger; FB not-ready draft contract (`publish_enabled=false` interaction with existing approve/register flow); whether FB auto-fill uses template-only or LLM with strict budget.

Phases with standard patterns (skip research-phase):
- **Phase 2:** Standard write-boundary normalization/defaulting pattern; well understood in existing Pydantic/CRUD/UI flow.
- **Phase 4:** Standard Next.js/Tailwind accessible link/navigation polish.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All four changes fit existing stack; research found no justified new dependencies. |
| Features | HIGH | PROJECT.md scope is clear; codebase inspection confirms affected screens/flows and expected table stakes. |
| Architecture | HIGH | Integration points and build order grounded in inspected files; one trigger semantic remains ambiguous. |
| Pitfalls | HIGH | Pitfalls derived from concrete codebase patterns: duplicated city contracts, FK cascade on `social_posts.job_id`, draft lifecycle/readiness semantics, multi-path salary writes. |

**Overall confidence:** HIGH

### Gaps to Address

- **"Criar vaga revisada" trigger scope:** clarify whether auto-fill runs only on extraction-created pending/needs_review jobs, or also on admin review save/edit/approve transitions. Plan around an idempotent shared helper so the confirmed trigger(s) can call it.
- **Facebook not-ready auto-draft behavior:** confirm whether auto-created FB drafts should be `publish_enabled=false` when FB not connected/ready, and how this interacts with current approve-time FB registration/scheduling expectations.
- **FB auto-fill generation mode:** decide template-only auto-fill (recommended for latency/cost) vs LLM auto-fill with tight timeout/budget. Requirement states auto-filled draft, not necessarily LLM-generated.
- **Job FK/cascade audit before cleanup:** verify all tables referencing `jobs.id` beyond `social_posts`; include dependent cleanup/order in Alembic migration if needed.
- **Salary on omitted update fields:** define rule explicitly: if salary field omitted in `exclude_unset` update, do not mutate; if provided as blank/null, normalize to `"A combinar"`.

## Sources

### Primary (HIGH confidence)
- `.planning/PROJECT.md` — v1.6 milestone goal, scope, constraints, key decisions.
- `.planning/research/STACK.md` — stack delta, no-new-deps recommendation, pattern guidance.
- `.planning/research/FEATURES.md` — table stakes, differentiators, anti-features, dependency graph.
- `.planning/research/ARCHITECTURE.md` — component boundaries, data flows, build order, modified/new file map.
- `.planning/research/PITFALLS.md` — critical pitfalls, prevention, phase mapping.
- Codebase references cited by research: `backend/app/services/cities.py`, `backend/app/services/extraction/extractor.py`, `backend/app/api/v1/extract.py`, `backend/app/api/v1/admin.py`, `backend/app/api/v1/public.py`, `backend/app/schemas/job.py`, `backend/app/models/job.py`, `backend/app/crud/jobs.py`, `backend/app/crud/social_posts.py`, `backend/app/models/social_post.py`, `backend/app/services/social/post_generation.py`, `backend/app/services/social/instagram_readiness.py`, `frontend/lib/cities.ts`, `frontend/app/admin/*`, `frontend/app/admin/review/EditJobDialog.tsx`.

### Secondary (MEDIUM confidence)
- `.planning/STATE.md` and prior milestone research summaries — background context for existing social/admin patterns; useful but not the primary source for v1.6 scope.

### Tertiary (LOW confidence)
- None. This synthesis is grounded in project docs and codebase-inspected research files; external library behavior was not re-verified beyond what research already captured.

---
*Research completed: 2026-11-29*
*Ready for roadmap: yes*
