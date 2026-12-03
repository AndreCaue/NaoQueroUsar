# Roadmap: EmpregaNoix

## Milestones

- ✅ **v1.1 EmpregaNoix** — Phases 7–13 (shipped 2026-11-15, audit `gaps_found` accepted) — [Archive](./milestones/v1.1-ROADMAP.md)
- ✅ **v1.2 Integração com Facebook Pages** — Phases 14–18 (shipped 2026-11-17, audit missing / gaps+handoffs accepted) — [Archive](./milestones/v1.2-ROADMAP.md)
- ✅ **v1.3 Chatbot Inteligente de Busca de Vagas** — Phases 19–25 (shipped 2026-11-22, audit `tech_debt` accepted) — [Archive](./milestones/v1.3-ROADMAP.md)
- ✅ **v1.4 Polimento UX e Admin** — Phases 26–28 (shipped 2026-11-23, audit `tech_debt` accepted) — [Archive](./milestones/v1.4-ROADMAP.md)
- ✅ **v1.5 Integração Instagram na Revisão** — Phases 29–33 (shipped 2026-11-27, audit `tech_debt` accepted) — [Archive](./milestones/v1.5-ROADMAP.md)
- 🚧 **v1.6 Ajustes Admin, Cidades e Social** — Phases 34–37 (in progress)

## Phases

<details>
<summary>✅ v1.3 Chatbot Inteligente de Busca de Vagas (Phases 19–25) — SHIPPED 2026-11-22</summary>

- [x] Phase 19: Contrato de intenção e mapeamento seguro (2/2 plans) — completed 2026-11-17
- [x] Phase 20: API pública de chat-search resiliente (2/2 plans) — completed 2026-11-18
- [x] Phase 21: Interface de chat e integração no board (2/2 plans) — completed 2026-11-18
- [x] Phase 22: Qualidade, hardening e validação operacional (3/3 plans) — completed 2026-11-18
- [x] Phase 23: Fechamento de débitos de auditoria e validação v1.3 (5/5 plans) — completed 2026-11-20
- [x] Phase 24: Corrigir conflito crítico de cidade e resíduos de review (3/3 plans) — completed 2026-11-22
- [x] Phase 25: Reconciliar gates de fechamento e revalidar auditoria v1.3 (2/2 plans) — completed 2026-11-22

</details>

<details>
<summary>✅ v1.4 Polimento UX e Admin (Phases 26–28) — SHIPPED 2026-11-23</summary>

- [x] Phase 26: Acesso Admin Dedicado (2/2 plans) — completed 2026-11-22
- [x] Phase 27: Controles por Ambiente (1/1 plans) — completed 2026-11-22
- [x] Phase 28: Polimento UX da Home (3/3 plans) — completed 2026-11-23

</details>

<details>
<summary>✅ v1.5 Integração Instagram na Revisão (Phases 29–33) — SHIPPED 2026-11-27</summary>

- [x] Phase 29: Meta/IG Readiness & Media Foundation (3/3 plans) — completed 2026-11-23
- [x] Phase 30: Instagram Review Experience (3/3 plans) — completed 2026-11-25
- [x] Phase 31: Independent Publish Pipeline (2/2 plans) — completed 2026-11-25
- [x] Phase 32: Hardening, Regression & Operations (2/2 plans) — completed 2026-11-26
- [x] Phase 33: v1.5 Verification & Traceability Reconciliation (1/1 plan) — completed 2026-11-27

</details>

### 🚧 v1.6 Ajustes Admin, Cidades e Social (In Progress)

**Milestone Goal:** Polir o fluxo administrativo e padronizar regras operacionais de cidades, salário e rascunhos sociais na extração/revisão.

- [x] **Phase 34: City Contract, Cleanup, and Compatibility** - Enforce the 4-city whitelist across stack and safely remove out-of-whitelist jobs (completed 2026-11-29)
- [x] **Phase 35: Salary Default Normalization** - Normalize missing salary to "A combinar" on new extraction and touched admin flows (completed 2026-11-29)
- [x] **Phase 36: Social Draft Auto-Prefill and Readiness UX** - Auto-fill FB/IG drafts best-effort with readiness-aware, non-destructive behavior (completed 2026-11-30)
- [x] **Phase 37: Admin Navigation Polish and Regression Sweep** - Add predictable back-to-admin navigation and confirm v1.6 regressions (completed 2026-12-02)
- [x] **Phase 38: CITY-02 Cleanup Evidence & Operational Closure** - Execute target-environment city cleanup and capture auditable evidence to close CITY-02 (completed 2026-12-03)

## Phase Details

### Phase 34: City Contract, Cleanup, and Compatibility

**Goal**: The platform enforces the new 4-city regional whitelist consistently and existing out-of-whitelist jobs are removed safely
**Depends on**: Phase 33
**Requirements**: CITY-01, CITY-02, CITY-03
**Success Criteria** (what must be TRUE):

  1. Admin extraction/review and public/chat flows only accept or present `Santa Bárbara d'Oeste`, `Americana`, `Sumaré`, `Nova Odessa` as valid cities.
  2. A city outside the whitelist is rejected with clear pt-BR validation/review feedback and is never silently coerced into a whitelisted city.
  3. Jobs previously stored outside the new whitelist are absent from the database after a deterministic cleanup, with auditable pre/post counts and FK/cascade-safe execution.
  4. Automated tests and fixtures covering city normalization, filters, intent/chat, and extraction reflect only the 4-city whitelist.

**Plans**: TBD
**Operational handoff:** CLOSED (2026-12-03) — target-environment `alembic upgrade head` executed and evidence captured in `34-CLEANUP-EVIDENCE.md` and `34-08-SUMMARY.md` (`remaining_outside_whitelist=0`, `deletion_complete=true`).
**UI hint**: yes
**Research flags / Open questions**:

- Audit all `jobs` FK dependents before deletion (known: `social_posts.job_id` cascades); include dependent cleanup/order in Alembic migration if needed.
- Capture pre-count/export evidence by city/status and social impact before destructive delete; keep operation deterministic and auditable.
- Maintain a city-contract checklist across `backend/app/services/cities.py`, extractor, schemas, frontend `cities.ts`, filters, intent/public copy, and fixtures; do not silently coerce old cities.

### Phase 35: Salary Default Normalization

**Goal**: New or touched job records never persist missing salary; they normalize to "A combinar" without mutating untouched legacy records
**Depends on**: Phase 34
**Requirements**: SALR-01, SALR-02
**Success Criteria** (what must be TRUE):

  1. When extraction produces a job with salary missing, null, empty, or whitespace-only, the saved/reviewed job shows salary as "A combinar".
  2. When an admin edits, saves, or reviews a job and provides salary as missing, blank, or whitespace-only, the persisted value becomes "A combinar".
  3. Explicit non-empty salary values provided by extraction or admin are preserved exactly after save/review.
  4. Existing jobs not touched by extraction, edit, save, or review keep their current salary values with no backfill migration.

**Plans:** 1/1 plans complete

Plans:

- [x] 35-01-PLAN.md ? Normalize salary on admin and extraction write boundaries (SALR-01, SALR-02)

**Research flags / Open questions**:

- Define `exclude_unset` / partial-update semantics explicitly: omitted salary field must not mutate; blank/null/whitespace provided must normalize to `"A combinar"`.
- Keep normalization at write boundaries only (new extraction, edit/save/review); no DB backfill of untouched jobs.

### Phase 36: Social Draft Auto-Prefill and Readiness UX

**Goal**: Admin gets useful FB/IG drafts automatically at the right job-creation/review moments, with platform readiness clearly enforced and no unsafe publish/overwrite behavior
**Depends on**: Phase 35
**Requirements**: SOCL-01, SOCL-02, SOCL-03
**Success Criteria** (what must be TRUE):

  1. After the defined job extraction/review-create trigger completes, Facebook and Instagram drafts exist or are idempotently ensured without blocking the main admin operation.
  2. When a platform is not ready, its draft remains visible but publish/action controls are disabled with a clear pt-BR readiness tag or indicator; Facebook and Instagram states behave independently.
  3. Auto-fill never auto-publishes, never dispatches publish jobs, and never overwrites an admin-edited, frozen, or published social draft without explicit admin action.
  4. Failures in one platform's draft prefill do not prevent the other platform draft or the primary job flow from completing.

**Plans**: 5/5 plans complete

**Wave 1**

- [x] 36-01-PLAN.md — Persistir prontidão e autorização por plataforma

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 36-02-PLAN.md — Garantir rascunhos determinísticos nos três gatilhos

**Wave 3** *(blocked on Waves 1 and 2 completion)*

- [x] 36-03-PLAN.md — Expor prontidão e aplicar consentimento na aprovação

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 36-04-PLAN.md — Proteger processamento e permitir continuação manual

**Wave 5** *(blocked on Wave 4 completion)*

- [x] 36-05-PLAN.md — Integrar prontidão e publicação manual na UI

**Cross-cutting constraints**

- Avaliar prontidão e consentimento por plataforma, com confirmação explícita após reconexão.
- Preservar rascunhos existentes e manter o preenchimento automático fora da fila de publicação.

**UI hint**: yes
**Research flags / Open questions**:

- Resolve exact "criar vaga revisada" trigger touchpoints before planning (extraction-created pending/needs_review jobs vs admin review save/edit/approve transitions); implement behind an idempotent shared helper.
- Decide FB auto-fill generation mode: deterministic template preferred by research to avoid latency/cost/timeouts; LLM only with strict budget if explicitly chosen.
- Confirm FB not-ready contract interaction with `publish_enabled`/approve/register flow (draft may exist while publish/action disabled).
- Use stored readiness (`SocialAccount`/IG readiness fields), not live Meta Graph probes during extraction/create; keep FB/IG provider isolation.

### Phase 37: Admin Navigation Polish and Regression Sweep

**Goal**: Admins can return to the admin panel predictably from key admin screens, and v1.6 behaviors are regression-checked
**Depends on**: Phase 36
**Requirements**: NAV-01
**Success Criteria** (what must be TRUE):

  1. `/admin/paste`, `/admin/review`, `/admin/social-posts`, and `/admin/integracoes` each show a clearly labeled "Voltar para Painel admin" control that navigates to `/admin`.
  2. The back control is keyboard accessible with visible focus and does not use `router.back()` or history-dependent behavior.
  3. The back control works consistently on mobile and desktop layouts without obscuring existing page actions.
  4. Targeted regression checks confirm v1.6 city, salary, social draft, and navigation behaviors remain intact across affected admin and public flows.

**Plans:** 2/2 plans complete

Plans:
**Wave 1**

- [x] 37-01-PLAN.md — Shared AdminBackToPanelLink, 4 admin page wiring, NAV-01 contract guard (NAV-01)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 37-02-PLAN.md — Manual smoke checklist and targeted v1.6 regression sweep (NAV-01)

**UI hint**: yes
**Research flags / Open questions**:

- Keep navigation as explicit `next/link`/anchor to `/admin` (no router history dependency).
- Include regression sweep for old-city strings/slugs, salary write boundaries, and social draft idempotency/no-overwrite/no-auto-publish invariants.

### Phase 38: CITY-02 Cleanup Evidence & Operational Closure

**Goal**: Close the CITY-02 audit gap by executing the deterministic out-of-whitelist city cleanup in the target environment and capturing auditable evidence
**Depends on**: Phase 34
**Requirements**: CITY-02
**Gap Closure:** Closes gaps from v1.6 audit
**Success Criteria** (what must be TRUE):

  1. `cd backend && alembic upgrade head` is executed in the target environment with required backup/snapshot controls, producing `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]` logs.
  2. `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md` is filled with real ambiente, timestamp UTC, operador, pre/post counts by city/status, Remoto, social impact, and `remaining_outside_whitelist=0`.
  3. Gap-closure artifacts reconcile the Phase 34 handoff (`34-08-PLAN.md` has no SUMMARY) and update planning state/traceability for CITY-02 closure.
  4. A targeted re-verification/audit can confirm CITY-02 as satisfied with objective evidence.

**Plans:** 2/2 plans complete

Plans:

- [x] 38-01-PLAN.md — Pre-flight migration/test fix, target-env alembic upgrade head checkpoint, and 34-CLEANUP-EVIDENCE.md capture (CITY-02)
- [x] 38-02-PLAN.md — Post-cleanup DB test verification, 34-08-SUMMARY.md closure, and REQUIREMENTS/STATE/ROADMAP reconciliation (CITY-02)

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 19. Contrato de intenção e mapeamento seguro | v1.3 | 2/2 | Complete | 2026-11-17 |
| 20. API pública de chat-search resiliente | v1.3 | 2/2 | Complete | 2026-11-18 |
| 21. Interface de chat e integração no board | v1.3 | 2/2 | Complete | 2026-11-18 |
| 22. Qualidade, hardening e validação operacional | v1.3 | 3/3 | Complete | 2026-11-18 |
| 23. Fechamento de débitos de auditoria e validação v1.3 | v1.3 | 5/5 | Complete | 2026-11-20 |
| 24. Corrigir conflito crítico de cidade e resíduos de review | v1.3 | 3/3 | Complete | 2026-11-22 |
| 25. Reconciliar gates de fechamento e revalidar auditoria v1.3 | v1.3 | 2/2 | Complete | 2026-11-22 |
| 26. Acesso Admin Dedicado | v1.4 | 2/2 | Complete | 2026-11-22 |
| 27. Controles por Ambiente | v1.4 | 1/1 | Complete | 2026-11-22 |
| 28. Polimento UX da Home | v1.4 | 3/3 | Complete | 2026-11-23 |
| 29. Meta/IG Readiness & Media Foundation | v1.5 | 3/3 | Complete | 2026-11-23 |
| 30. Instagram Review Experience | v1.5 | 3/3 | Complete | 2026-11-25 |
| 31. Independent Publish Pipeline | v1.5 | 2/2 | Complete | 2026-11-25 |
| 32. Hardening, Regression & Operations | v1.5 | 2/2 | Complete | 2026-11-26 |
| 33. v1.5 Verification & Traceability Reconciliation | v1.5 | 1/1 | Complete | 2026-11-27 |
| 34. City Contract, Cleanup, and Compatibility | v1.6 | 4/4 | Complete   | 2026-11-29 |
| 35. Salary Default Normalization | v1.6 | 1/1 | Complete | 2026-11-29 |
| 36. Social Draft Auto-Prefill and Readiness UX | v1.6 | 5/5 | Complete | 2026-11-30 |
| 37. Admin Navigation Polish and Regression Sweep | v1.6 | 2/2 | Complete    | 2026-12-02 |
| 38. CITY-02 Cleanup Evidence & Operational Closure | v1.6 | 2/2 | Complete | 2026-12-03 |
