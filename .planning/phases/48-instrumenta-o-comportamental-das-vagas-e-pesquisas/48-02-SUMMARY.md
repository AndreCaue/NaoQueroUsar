---
phase: 48-instrumenta-o-comportamental-das-vagas-e-pesquisas
plan: 02
subsystem: analytics
tags: [ga4, analytics, job_search, filter_applied, search_no_results, vitest]

requires:
  - phase: 48-instrumenta-o-comportamental-das-vagas-e-pesquisas
    plan: 01
    provides: trackJobViewOnce and base analytics layer
provides:
  - Search and filter behavioral telemetry on BoardToolbar (job_search, filter_applied, search_no_results)
  - events.test.ts test suite validating PII sanitization and structured parameters
affects: [48-03, analytics-reporting]

tech-stack:
  added: []
  patterns:
    - "Debounced and submitted search event dispatching without intermediate typing chatter"
    - "Ref-guarded search_no_results dispatch only when total is 0 with active search or city filters"

key-files:
  created:
    - frontend/lib/analytics/events.test.ts
  modified:
    - frontend/components/board/BoardToolbar.tsx

key-decisions:
  - "job_search only fires upon commit (after 300ms debounce or Enter) with trimmed length > 0"
  - "search_no_results deduplicated per filter key via lastNoResultsKeyRef"

patterns-established:
  - "filter_applied sends filter_type and filter_value (city slug or sort value)"

requirements-completed: [JOBS-01, JOBS-02]

duration: 4min
completed: 2026-12-12
---

# Phase 48 Plan 02: Instrumentação de Busca, Filtros e Busca Sem Resultados no BoardToolbar Summary

**Instrumentadas as interações de busca (`job_search`), filtros de cidade e ordenação (`filter_applied`) e estado sem resultados (`search_no_results`) no `BoardToolbar`, acompanhado por suíte de testes unitários com garantia de sanitização de PII.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-12-12T00:40:00Z
- **Completed:** 2026-12-12T00:44:00Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- `BoardToolbar.tsx` instrumentado:
  - Disparo de `job_search` no `commit` para buscas com termo preenchido, associando `results_count` e `city_filter`.
  - Disparo de `filter_applied` na alteração de cidade (`filter_type: "city"`, `filter_value: slug | "todas"`) e ordenação (`filter_type: "sort"`).
  - Disparo de `search_no_results` em efeito monitorado por ref para não disparar em loop, quando `total === 0` com filtro ou busca ativos.
- Suíte de testes `events.test.ts` criada e validando truncamento a 100 caracteres, sanitização de PII e estrutura correta dos eventos.

## Task Commits

1. **Task 1: Instrumentar BoardToolbar com eventos de busca e filtros** - `b7da24b` (feat)
2. **Task 2: Criar suíte de testes de integração frontend/lib/analytics/events.test.ts** - `3cfbbfd` (test)

## Files Created/Modified
- `frontend/components/board/BoardToolbar.tsx` - Disparo de telemetria no `commit` e no monitoramento de resultados vazios
- `frontend/lib/analytics/events.test.ts` - Testes unitários para `job_search`, `filter_applied` e `search_no_results`

## Decisions Made
None - followed plan as specified.

## Deviations from Plan
None.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Plan 48-02 concluído com sucesso; Plan 48-03 (`RevealContact`, `contactEvents.test.ts` e auditoria) em execução.

---
*Phase: 48-instrumenta-o-comportamental-das-vagas-e-pesquisas*
*Completed: 2026-12-12*
