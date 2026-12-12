---
phase: 48-instrumenta-o-comportamental-das-vagas-e-pesquisas
plan: 03
subsystem: analytics
tags: [ga4, analytics, job_apply_click, whatsapp_click, email_click, key-event, vitest]

requires:
  - phase: 48-instrumenta-o-comportamental-das-vagas-e-pesquisas
    plan: 01
    provides: base analytics layer and trackEvent
provides:
  - Application intent telemetry (job_apply_click Key Event) and contact channel clicks (whatsapp_click, email_click)
  - Unit test suite contactEvents.test.ts verifying no recruiter/visitor PII is leaked
  - Formal documentation update in docs/auditoria-v1.8.md registering job_apply_click as Key Event and job_share/job_favorite as N/A
affects: [49, analytics-reporting, documentation]

tech-stack:
  added: []
  patterns:
    - "Telemetry emission on contact reveal start (job_apply_click Key Event) and link clicks without PII payload"

key-files:
  created:
    - frontend/lib/analytics/contactEvents.test.ts
  modified:
    - frontend/components/board/RevealContact.tsx
    - docs/auditoria-v1.8.md

key-decisions:
  - "job_apply_click is registered as a Key Event of application intent (triggered at reveal start)"
  - "job_share and job_favorite are formally documented as N/A due to absence in product UI"

patterns-established:
  - "Contact events pass only job_id and channel; raw phone numbers and emails are never sent"

requirements-completed: [JOBS-01, JOBS-02, JOBS-03]

duration: 4min
completed: 2026-12-12
---

# Phase 48 Plan 03: Instrumentação de Intenção de Candidatura, Contatos no RevealContact e Documentação Summary

**Instrumentados os eventos `job_apply_click` (Key Event de intenção de candidatura), `whatsapp_click` e `email_click` no `RevealContact` sem vazamento de PII, acompanhados por suíte de testes unitários e atualização formal da documentação do projeto.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-12-12T00:54:00Z
- **Completed:** 2026-12-12T00:58:00Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- `RevealContact.tsx` instrumentado:
  - Disparo de `job_apply_click` ao iniciar a verificação de contato (`startVerification`), identificando o canal provável (`whatsapp` / `email`).
  - Disparo de `whatsapp_click` e `email_click` nos botões revelados transmitindo apenas `job_id` e `channel`.
- Suíte `contactEvents.test.ts` criada e aprovada (3 testes), atestando a total ausência de números de telefone e e-mails nos payloads enviados ao dataLayer.
- `docs/auditoria-v1.8.md` atualizado com o registro formal de `job_apply_click` como Key Event e o status **N/A (Não Aplicável)** para `job_share` e `job_favorite`.

## Task Commits

1. **Task 1: Instrumentar RevealContact para job_apply_click, whatsapp_click e email_click** - `6095d9c` (feat)
2. **Task 2: Criar testes unitários para eventos de contato e atualizar documentação de Key Event / N/A** - `1c6f8ff` (test)

## Files Created/Modified
- `frontend/components/board/RevealContact.tsx` - Instrumentação de `job_apply_click`, `whatsapp_click` e `email_click`
- `frontend/lib/analytics/contactEvents.test.ts` - Testes unitários de payload e ausência de PII em contatos
- `docs/auditoria-v1.8.md` - Documentação formal de Key Event e N/A

## Decisions Made
None - followed plan as specified.

## Deviations from Plan
None.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Todos os planos da Fase 48 (`48-01`, `48-02`, `48-03`) foram concluídos e testados com 100% de sucesso.
- Pronta para verificação final da Fase 48 e atualização do estado global.

---
*Phase: 48-instrumenta-o-comportamental-das-vagas-e-pesquisas*
*Completed: 2026-12-12*
