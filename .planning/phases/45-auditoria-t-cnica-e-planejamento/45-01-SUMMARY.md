---
phase: 45-auditoria-t-cnica-e-planejamento
plan: 01
subsystem: docs
tags: [auditoria, analytics, seo, core-web-vitals, lgpd]
requires: []
provides:
  - "docs/auditoria-v1.8.md (AUDT-01 e AUDT-02)"
affects:
  - "Phase 46 (Infraestrutura Analytics / GTM)"
  - "Phase 47 (Consent Mode v2 / Privacidade)"
  - "Phase 48 (Eventos de Vagas e Pesquisas)"
  - "Phase 49 (Eventos do Chatbot Público e UTM)"
  - "Phase 50 (SEO Técnico e /vagas/[id])"
  - "Phase 51 (Comparativo CWV e Testes)"
tech-stack:
  added: []
  patterns:
    - "Coexistência de /vagas/[id] (UUID, sem slug) com modal JobDetailDialog.tsx na Home /"
    - "Exclusão total de /admin/* e chatbot admin de analytics público"
key-files:
  created:
    - docs/auditoria-v1.8.md
  modified: []
key-decisions:
  - "D-07/D-08: /vagas/[id] (UUID exato, sem slug) coexistindo com JobDetailDialog.tsx na Home /"
  - "D-10: job_share e job_favorite registrados como N/A (não implementadas)"
  - "D-06: CrUX indisponível em produção registrado explicitamente como 'dados de campo indisponíveis (CrUX)'"
patterns-established: []
requirements-completed:
  - AUDT-01
  - AUDT-02
duration: 15min
completed: 2026-12-07
---

# Phase 45 Plan 01: Auditoria Técnica e Baseline CWV Summary

**Auditoria técnica integral da arquitetura do EmpregaNoix (`AUDT-01`) e baseline de Core Web Vitals em produção (`AUDT-02`) consolidados em `docs/auditoria-v1.8.md`, sem alterações no código-fonte da aplicação.**

## Performance

- **Duration:** ~15 min
- **Completed:** 2026-12-07
- **Tasks:** 4 (Task 1 auditoria, Task 2 tentativa API PSI, Task 3 coleta manual assistida, Task 4 consolidação e testes)
- **Files modified:** 1 (`docs/auditoria-v1.8.md`)

## Accomplishments

- Mapeamento completo de rotas públicas (`/`, `/doacoes`, `/privacidade`, `/termos-de-uso`) e administrativas (`/admin/*`), componentes do board (`frontend/components/board/`), chatbot público (`frontend/components/board/chat/`), componentes admin, libs (`frontend/lib/`) e variáveis de ambiente (`frontend/.env.example`, apenas nomes).
- Auditoria de gaps de LGPD/Consent Mode v2 em `frontend/app/(public)/privacidade/page.tsx` e gaps de SEO técnico (`sitemap.ts`, `robots.ts`, `/vagas/[id]`, canonicals, `JobPosting`).
- Registro da decisão de coexistência entre `/vagas/[id]` (UUID exato, sem slug) e o modal `JobDetailDialog.tsx`, e confirmação de `job_share` / `job_favorite` como **N/A (não implementadas)**.
- Coleta de baseline de Core Web Vitals em produção (`https://empreganoix.com.br/`) via coleta manual em `https://pagespeed.web.dev/` (após `429 Too Many Requests` na API PSI v5 sem chave): Performance Score **95 (Mobile)** e **99 (Desktop)**, e status **dados de campo indisponíveis (CrUX)**.
- Suíte Vitest (`cd frontend && npm test`) executada com **11/11 arquivos e 60/60 testes passando**.

## Deviations from Plan

- Na coleta manual da Task 3, o usuário informou os Performance Scores (`95` Mobile / `99` Desktop), os pesos Lighthouse (`LCP +25`, `FCP +10`, `CLS +25`, `TBT +30`, `SI +9`) e o status CrUX (`No Data`), optando por prosseguir sem os valores individuais em `s`/`ms`. Conforme política de não fabricação, os campos individuais em `s`/`ms` e `TTFB` foram registrados literalmente como *não informado na coleta manual*.

## Next Phase Readiness

- Fase 45 concluída. Pronto para iniciar a **Fase 46** (Infraestrutura Centralizada de Analytics e Integração GTM/GA4).

---
*Phase: 45-auditoria-t-cnica-e-planejamento*
*Completed: 2026-12-07*
