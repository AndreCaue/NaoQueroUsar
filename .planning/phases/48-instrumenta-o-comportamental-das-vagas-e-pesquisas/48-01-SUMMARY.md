---
phase: 48-instrumenta-o-comportamental-das-vagas-e-pesquisas
plan: 01
subsystem: analytics
tags: [ga4, analytics, job_view, deduplication, react, vitest]

requires:
  - phase: 47-privacidade-consent-mode-v2-e-exclus-o-de-tr-fego-interno
    provides: AnalyticsService with Consent Mode v2 gating and PII sanitization
provides:
  - In-memory session deduplication utility trackJobViewOnce + resetViewDeduplication
  - Modal and deep-link job_view instrumentation on JobDetailDialog and JobGrid
affects: [48-02, 48-03, analytics-reporting]

tech-stack:
  added: []
  patterns:
    - "Module-level Set<string> session deduplication immune to React StrictMode and re-renders"
    - "sourceType propagation (modal_card vs deep_link) from JobGrid to JobDetailDialog"

key-files:
  created:
    - frontend/lib/analytics/viewDeduplication.ts
    - frontend/lib/analytics/viewDeduplication.test.ts
  modified:
    - frontend/components/board/JobDetailDialog.tsx
    - frontend/components/board/JobGrid.tsx

key-decisions:
  - "Used module-level Set<string> in viewDeduplication.ts so job_view fires at most once per job.id per browser tab session"
  - "Formatted city via cityLabel(job.city) before sending to trackEvent"

patterns-established:
  - "trackJobViewOnce(job, sourceType): centralized deduplicated job_view emitter"

requirements-completed: [JOBS-01, JOBS-02, JOBS-03]

duration: 4min
completed: 2026-12-12
---

# Phase 48 Plan 01: Deduplicação de job_view e Instrumentação do Modal de Vagas Summary

**Implementada a deduplicação em memória por sessão de aba para `job_view` e instrumentada a abertura do modal `JobDetailDialog` via card (`modal_card`) ou deep link `?vaga=<id>` (`deep_link`).**

## Performance

- **Duration:** 4 min
- **Started:** 2026-12-12T00:30:00Z
- **Completed:** 2026-12-12T00:34:00Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Utilitário `viewDeduplication.ts` criado com `trackJobViewOnce` e `resetViewDeduplication`, garantindo envio único por `job.id` na sessão e mapeamento de cidade via `cityLabel`.
- `JobDetailDialog` e `JobGrid` instrumentados para distinguir aberturas por clique no card (`modal_card`) e por deep link inicial `?vaga=<id>` (`deep_link`).
- Suíte de testes `viewDeduplication.test.ts` (4 testes) e toda a suíte `lib/analytics/` (57 testes) aprovadas junto com `tsc --noEmit`.

## Task Commits

1. **Task 1: Criar utilitário de deduplicação viewDeduplication.ts e seus testes** - `c3ec0e9` (feat)
2. **Task 2: Instrumentar JobGrid e JobDetailDialog para disparar job_view** - committed in `feat(48-01): instrument JobDetailDialog and JobGrid with job_view`

## Files Created/Modified
- `frontend/lib/analytics/viewDeduplication.ts` - Deduplicação em memória e disparo de `job_view`
- `frontend/lib/analytics/viewDeduplication.test.ts` - Testes unitários de payload, omissão de `company` vazia, deduplicação e reset
- `frontend/components/board/JobDetailDialog.tsx` - Prop `sourceType` e `useEffect` disparando `trackJobViewOnce` ao abrir
- `frontend/components/board/JobGrid.tsx` - Controle de `sourceType` (`deep_link` para `initialJob`, `modal_card` para `handleOpen`)

## Decisions Made
None - followed plan as specified.

## Deviations from Plan
None - plan executed exactly as written (adjusted test fixture city slugs to match `frontend/lib/cities.ts` canonical cities).

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Wave 1 complete; Wave 2 plans (`48-02` e `48-03`) podem ser executados imediatamente.

---
*Phase: 48-instrumenta-o-comportamental-das-vagas-e-pesquisas*
*Completed: 2026-12-12*
