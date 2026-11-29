---
gsd_state_version: 1.0
milestone: v1.6
milestone_name: Ajustes Admin, Cidades e Social
status: executing
stopped_at: Phase 34 context updated (gap closure/handoff decisions)
last_updated: "2026-11-29T23:33:47.822Z"
last_activity: 2026-11-29 -- Phase 34 planning complete
progress:
  total_phases: 4
  completed_phases: 2
  total_plans: 3
  completed_plans: 7
  percent: 50
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-11-29)

**Core value:** Qualquer pessoa encontra uma vaga e o contato para se candidatar em segundos — sem cadastro, sem login, sem fricção.
**Current focus:** Phase 35 complete — next: Phase 34 (city-contract-cleanup-and-compatibility) or Phase 36 per dependency order

## Current Position

Phase: 35 (salary-default-normalization) — COMPLETE
Plan: 1 of 1 complete
Status: Ready to execute
Last activity: 2026-11-29 -- Phase 34 planning complete

Progress: [█████░░░░░] 50%

## Performance Metrics

**Velocity (v1.3):**

- Phases: 7 (19-25)
- Plans completed: 19
- Summaries: 20
- Timeline: 2026-11-17 → 2026-11-22
- Commits (v1.2..HEAD): 159
- Git diff: 313 files changed, +28139/-31792

**By Phase:**

| Phase | Plans | Status |
|-------|-------|--------|
| 19 | 2/2 | Complete |
| 20 | 2/2 | Complete |
| 21 | 2/2 | Complete |
| 22 | 3/3 | Complete |
| 23 | 5/5 | Complete |
| 24 | 3/3 | Complete |
| 25 | 2/2 | Complete |
| 26 | 2/2 | Complete |
| 27 | 1/1 | Complete |
| 28 | 3/3 | Complete |
| 29 | 3/3 | Complete |
| 30 | 3/3 | Complete |
| 31 | 2/2 | Complete |
| 32 | 2/2 | Complete |
| 33 | 1/1 | Complete |
| 34 | 0/TBD | Not started |
| 35 | 1/1 | Complete |
| 36 | 0/TBD | Not started |
| 37 | 0/TBD | Not started |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- v1.5 roadmap: 4 phases (29-32), coarse granularity, continuing numbering from v1.4. All 17 v1.5 requirements mapped (META/IMAG/REVW/PUBL/HARD).
- Research SUMMARY.md suggested 4 phases; adopted with same dependency chain and explicit discuss-phase decision callouts.
- Instagram publish must remain independent from Facebook (no regression, no coupling). Site-first/best-effort social patterns from v1.2 remain relevant.
- Open decisions (resolve in discuss-phase/plan-time, not silently assumed): image origin (logo/card gerado/upload), card format/storage/serving, image generation strategy, token renewal/alert strategy.
- Meta permission/App Review/Advanced Access assumptions must be confirmed before live rollout; keep Graph API version config-driven.
- Ambiguous IG publish outcomes must never trigger blind auto-retry; rate-limit handling must avoid retry storms and treat `content_publishing_limit` as runtime authority.
- v1.3/v1.4 accepted residuals remain accepted carry-over unless explicitly pulled into scope.
- [Phase ?]: 29-01: IG readiness additive on SocialAccount; FB status authoritative, IG refreshed on connect/verify (D-13/D-14/D-15)
- [Phase 29]: Public IG media serves exact job_id+version hash and rebuilds only when requested version matches current job hash
- [Phase 29]: IG media hash uses only card-relevant job fields; contact-only edits do not invalidate version hash
- [Phase 29]: Integrations UI shows additive IG readiness with actionable pt-BR states; META-03 live Meta verification is explicit handoff (D-15)
- [Phase 33]: Audit reconciliation closed by objective evidence only: 30-VERIFICATION passed 4/4 (REVW-01, 30-03 commit 9f58c15, history preserved), 32-VERIFICATION passed with 9/9 automated + 32-HUMAN-UAT 4/4, 31-VALIDATION normalized (phase-level evidence, no Nyquist fabrication), REQUIREMENTS 17/17 coherent.
- [Phase 35]: Salary normalized only on touched write boundaries (admin PUT explicit/omitted semantics, approve, extraction/API persist); no DB backfill and no UI fallback.
- [v1.6 Roadmap]: 4 phases (34-37), coarse granularity, continuing from Phase 33. All 9 v1.6 requirements mapped (NAV/CITY/SALR/SOCL). Dependency chain: city contract/cleanup -> salary normalization -> social draft auto-prefill/readiness UX -> admin nav polish/regression sweep.

### Roadmap Flags (v1.6)

- **Phase 34 (CITY):** Audit all `jobs` FK dependents before destructive cleanup; capture pre-count/export evidence by city/status/social impact; keep Alembic data migration deterministic and FK/cascade-safe. Maintain city-contract checklist across backend/frontend/extraction/intent/tests; no silent coercion.
- **Phase 35 (SALR):** Normalize only on scoped write boundaries (new extraction, edit/save/review). Define `exclude_unset` semantics: omitted salary does not mutate; blank/null/whitespace provided normalizes to `"A combinar"`. No backfill of untouched jobs.
- **Phase 36 (SOCL):** Resolve exact "criar vaga revisada" trigger touchpoints before planning. Prefer deterministic template auto-fill for FB/IG to avoid latency/cost; if LLM used, strict budget/timeout. Confirm FB not-ready draft contract interaction with `publish_enabled`/approve/register flow. Use stored readiness, not live Meta probes during extraction/create. Never auto-publish, never dispatch, never overwrite edited/frozen/published drafts; provider-isolated best-effort.
- **Phase 37 (NAV):** Use explicit `/admin` link (no `router.back()`); include regression sweep for city/salary/social/nav invariants.

### Pending Todos

None.

### Blockers/Concerns

- **Phase 34 CITY-02 operational handoff:** `34-CLEANUP-EVIDENCE.md` ainda PENDENTE de execução real no ambiente alvo. Handoff explícito (D-18/D-20/D-21): não bloqueia fechamento do milestone v1.6, mas cleanup operacional só fecha com evidência real preenchida (PRE/POST logs, contagens por cidade/status, Remoto, impacto social, ambiente, timestamp UTC, operador; `remaining_outside_whitelist=0`).
- **Phase 34 gap-replan decision-coverage override (2026-11-29):** `--gaps` replan criou apenas 34-07/34-08 para gaps remanescentes. Gate 13a reportou 0/25 D-NN citados porque D-01..D-16/D-24/D-25 foram implementados nos planos 34-01..34-06; D-17..D-23 são decisões de handoff/gap parcialmente referenciadas por contexto. Usuário optou por "Proceed anyway"; verify-phase pode re-superficiar.
- **v1.6 open decisions:** Exact "criar vaga revisada" trigger touchpoints; FB auto-fill generation mode (template preferred vs LLM with strict budget); FB not-ready contract interaction with `publish_enabled`/approve flow; city cleanup FK audit and pre-count/export evidence; salary `exclude_unset`/partial update semantics.
- **v1.5 open decisions (carry-over, out of v1.6 scope unless pulled in):** Image origin, card format/storage/serving, image generation strategy, and token renewal/alert strategy.
- **Meta platform verification:** Permissions/scopes/App Review/roles/tasks/Page↔IG linkage assumptions need confirmation against current Meta dashboard/app mode before live rollout.
- **v1.3 accepted residuals:** CL-02 audit-open heuristic may report u28/uik/krt/ttk `[missing]` (formally accepted, scoped; ttk PLAN-only deferred). D-14/WR-02 focus trap completo deferred. Runtime/browser/Nyquist residuals accepted per evidence.
- **Process debt:** `23-06-PLAN.md` and `23-07-PLAN.md` exist without SUMMARYs (stale gap-closure drafts superseded by Phases 24/25).
- **Carry-over (out of v1.6 scope unless pulled in):** v1.4 IntegrationsClient 401 recovery alignment, Phase 26 live smoke, Nyquist partial 26/27/28; v1.2 PUB-01..08 traceability, TEST-04/DOC-01/AUD-05 handoffs; v1.1 EXTR/PUBL/SRCH/UIUX caveats, canonical live smoke, DB-backed test reproducibility.

### Deferred Items

Items acknowledged and deferred at milestone v1.4 close on 2026-11-22:

| Category | Item | Status |
|----------|------|--------|
| quick_task | 261110-u28-bloquear-a-expressao-jacira-chavare-ao-c | missing (known v1.3 CL-02 heuristic residual; formally accepted) |
| quick_task | 261110-uik-remover-jacira-chavare-do-texto-colado-s | missing (known v1.3 CL-02 heuristic residual; formally accepted) |
| quick_task | 261111-krt-atualizar-next-16-4-6-eslint-9 | missing (known v1.3 CL-02 heuristic residual; formally accepted) |
| quick_task | 261112-ttk-escape-hatch-turnstile-teste-em-prod | missing (known v1.3 CL-02 heuristic residual; PLAN-only deferred, formally accepted) |
| uat_gap | Phase 26 26-HUMAN-UAT.md | partial (1 pending: live Turnstile/backend browser smoke) |
| verification_gap | Phase 26 26-VERIFICATION.md | human_needed (live smoke pending; no code gaps) |
| verification_gap | Phase 28 28-VERIFICATION.md | human_needed (human UAT acknowledged 2026-11-22, 5/5 passed) |

Items acknowledged and deferred at milestone v1.5 close on 2026-11-27 (user selected [A] Acknowledge all; see `.planning/v1.5-MILESTONE-AUDIT.md` for audit context):

| Category | Item | Status |
|----------|------|--------|
| uat_gap | Phase 29 29-HUMAN-UAT.md | partial (2 pending scenarios; live Meta/public HTTPS/OAuth confirmations) |
| uat_gap | Phase 31 31-HUMAN-UAT.md | partial (3 pending scenarios; live Meta/operational confirmations) |
| verification_gap | Phase 29 29-VERIFICATION.md | human_needed (live Meta readiness/public reachability/OAuth reconnect) |
| quick_task | 261110-u28-bloquear-a-expressao-jacira-chavare-ao-c | missing (known v1.3 CL-02 heuristic residual; previously accepted v1.4, re-acknowledged v1.5) |
| quick_task | 261110-uik-remover-jacira-chavare-do-texto-colado-s | missing (known v1.3 CL-02 heuristic residual; previously accepted v1.4, re-acknowledged v1.5) |
| quick_task | 261111-krt-atualizar-next-16-4-6-eslint-9 | missing (known v1.3 CL-02 heuristic residual; previously accepted v1.4, re-acknowledged v1.5) |
| quick_task | 261112-ttk-escape-hatch-turnstile-teste-em-prod | missing (known v1.3 CL-02 heuristic residual; PLAN-only deferred, previously accepted v1.4, re-acknowledged v1.5) |

### Quick Tasks Completed

| Task | Disposition | Evidence |
|------|-------------|----------|
| 261110-u28-bloquear-a-expressao-jacira-chavare-ao-c | concluded (superseded behavior) | `.planning/quick/261110-u28-bloquear-a-expressao-jacira-chavare-ao-c/261110-u28-PLAN.md`, `261110-u28-SUMMARY.md` |
| 261110-uik-remover-jacira-chavare-do-texto-colado-s | concluded (vigente) | `.planning/quick/261110-uik-remover-jacira-chavare-do-texto-colado-s/261110-uik-PLAN.md`, `261110-uik-SUMMARY.md` |
| 261111-krt-atualizar-next-16-4-6-eslint-9 | concluded (historical evidence) | `.planning/quick/261111-krt-atualizar-next-16-4-6-eslint-9/261111-krt-PLAN.md`, `261111-krt-SUMMARY.md` |
| 261112-ttk-escape-hatch-turnstile-teste-em-prod | deferred justificado (not executed) | `.planning/quick/261112-ttk-escape-hatch-turnstile-teste-em-prod/261112-ttk-PLAN.md` (PLAN-only) |

## Session Continuity

Last session: 2026-11-29T21:23:14.685Z
Stopped at: Phase 34 context updated (gap closure/handoff decisions)
Resume file: .planning/phases/34-city-contract-cleanup-and-compatibility/34-CONTEXT.md
Next: `/gsd-discuss-phase 34` — Phase 35 is complete, but roadmap dependency order places Phase 34 before Phase 36; confirm whether to execute Phase 34 next
