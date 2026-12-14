---
phase: 50-seo-t-cnico-search-console-e-dados-estruturados
plan: 02
subsystem: seo
tags: [schema-org, json-ld, job-posting, tdd, salary-parser, xss]
requires: []
provides:
  - "frontend/lib/seo/salaryParser.ts (parseSalaryForJobPosting, ParsedBaseSalary)"
  - "frontend/lib/seo/jobPosting.ts (buildJobPostingJsonLd, serializeJsonLd)"
affects:
  - frontend/app/(public)/vagas/[id]/page.tsx
tech-stack:
  added: []
  patterns:
    - "Parser conservador de salário em BRL: retorna null em casos ambíguos/não mensais"
    - "Serialização segura de JSON-LD escapando '<' como '\\u003c'"
key-files:
  created:
    - frontend/lib/seo/salaryParser.ts
    - frontend/lib/seo/salaryParser.test.ts
    - frontend/lib/seo/jobPosting.ts
    - frontend/lib/seo/jobPosting.test.ts
  modified: []
key-decisions:
  - "Omitir hiringOrganization quando company for nulo/vazio e omitir baseSalary quando salary não for claramente mensal em BRL"
  - "Manter texto original de salary dentro de description quando presente e nunca fabricar employmentType, jobLocationType ou contatos"
patterns-established:
  - "JSON-LD sempre construído a partir de JobPublic e serializado via serializeJsonLd"
requirements-completed: [SEOO-02]
duration: 4min
completed: 2026-12-13
---

# Phase 50 Plan 02: Dados Estruturados Schema.org JobPosting (TDD) Summary

**Lógica pura e conservadora de `Schema.org JobPosting` (`SEOO-02`) implementada via TDD com parser de salário em BRL (`salaryParser.ts`), construtor fiel aos dados reais (`jobPosting.ts`) e serialização segura contra XSS.**

## Performance

- **Duration:** 4 min
- **Tasks:** 2
- **Files modified:** 4 criados

## Accomplishments
- Implementado `parseSalaryForJobPosting` em `frontend/lib/seo/salaryParser.ts` aceitando valores únicos e faixas mensais em `R$` (>= R$ 100) e retornando `null` para `"A combinar"`, comissões, valores por hora/dia, moedas estrangeiras e benefícios.
- Implementados `buildJobPostingJsonLd` e `serializeJsonLd` em `frontend/lib/seo/jobPosting.ts` com `cityLabel`, omissão de `hiringOrganization` sem empresa, omissão de `baseSalary` mantendo o texto original em `description`, e escape de `<` (`\u003c`).

## Task Commits

1. **Task 1-2: TDD salaryParser + JobPosting JSON-LD** - `feat(50-02): add conservative salary parser and JobPosting JSON-LD builder`

## Verification

- `cd frontend && npx vitest run lib/seo/salaryParser.test.ts lib/seo/jobPosting.test.ts` — 2 arquivos, 12 testes passaram (exit code 0).

## Self-Check: PASSED
