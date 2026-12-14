---
phase: 50-seo-t-cnico-search-console-e-dados-estruturados
plan: 03
subsystem: seo
tags: [nextjs, ssr, json-ld, job-posting, not-found, analytics]
requires:
  - "50-01 (getSiteUrl)"
  - "50-02 (buildJobPostingJsonLd, serializeJsonLd)"
provides:
  - "frontend/app/(public)/vagas/[id]/page.tsx (SSR com generateMetadata, JSON-LD JobPosting e 404/500)"
  - "frontend/app/(public)/vagas/[id]/not-found.tsx"
  - "frontend/components/board/JobDetailView.tsx"
  - "Link 'Abrir página da vaga' em JobDetailDialog.tsx"
  - "JobViewSourceType estendido com 'job_page'"
affects:
  - frontend/lib/analytics/viewDeduplication.ts
  - frontend/components/board/JobDetailDialog.tsx
tech-stack:
  added: []
  patterns:
    - "cache(fetchJob) compartilhado entre generateMetadata e Page"
    - "Propagação de BoardError para error.tsx (500) e notFound() para UUID inválido ou 404"
key-files:
  created:
    - frontend/components/board/JobDetailView.tsx
    - frontend/app/(public)/vagas/[id]/page.tsx
    - frontend/app/(public)/vagas/[id]/not-found.tsx
    - frontend/lib/seo/jobPageContract.test.ts
  modified:
    - frontend/lib/analytics/viewDeduplication.ts
    - frontend/components/board/JobDetailDialog.tsx
key-decisions:
  - "Validar isUuid(id) antes de chamar fetchJob e deixar BoardError propagar para (public)/error.tsx"
  - "Manter RevealContact e ReportJobDialog em JobDetailView e adicionar link discreto 'Abrir página da vaga' no JobDetailDialog"
patterns-established:
  - "Página pública SSR de vaga com generateMetadata + JSON-LD + analytics source_type='job_page'"
requirements-completed: [SEOO-02]
duration: 6min
completed: 2026-12-13
---

# Phase 50 Plan 03: Página Individual SSR de Vaga (`/vagas/[id]`) Summary

**Página individual SSR `/vagas/[id]` criada com `generateMetadata`, JSON-LD `JobPosting`, 404 nativo em pt-BR, propagação de `BoardError`, analytics `"job_page"` e link `"Abrir página da vaga"` no modal da Home.**

## Performance

- **Duration:** 6 min
- **Tasks:** 3
- **Files modified:** 6 (4 criados, 2 atualizados)

## Accomplishments
- Estendido `JobViewSourceType` em `frontend/lib/analytics/viewDeduplication.ts` para incluir `"job_page"`.
- Criado `frontend/components/board/JobDetailView.tsx` com `RevealContact`, `ReportJobDialog`, link `"Ver todas as vagas"` para `/` e disparo único `trackJobViewOnce(job, "job_page")`.
- Adicionado link `<Link href={/vagas/${job.id}}>Abrir página da vaga</Link>` ao rodapé secundário de `JobDetailDialog.tsx`.
- Criadas as rotas `frontend/app/(public)/vagas/[id]/page.tsx` (com `cache(fetchJob)`, `isUuid(id)`, `notFound()`, `generateMetadata` e `<script type="application/ld+json">`) e `frontend/app/(public)/vagas/[id]/not-found.tsx`.
- Criado `frontend/lib/seo/jobPageContract.test.ts` e validada toda a suíte Vitest + lint + `next build`.

## Task Commits

1. **Task 1-3: /vagas/[id] SSR page, JobDetailView, dialog link & tests** - `feat(50-03): add SSR /vagas/[id] page with JobPosting JSON-LD`

## Verification

- `cd frontend && npx vitest run lib/seo/` — 6 arquivos, 33 testes passaram.
- `cd frontend && npm test` — 29 arquivos, 182 testes passaram.
- `cd frontend && npm run lint` — 0 erros.
- `cd frontend && npm run build` — build de produção Next.js 16.4.6 concluído com sucesso (`ƒ /vagas/[id]`, `○ /robots.txt`, `ƒ /sitemap.xml`).

## Self-Check: PASSED
