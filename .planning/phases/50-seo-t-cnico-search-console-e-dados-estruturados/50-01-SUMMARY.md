---
phase: 50-seo-t-cnico-search-console-e-dados-estruturados
plan: 01
subsystem: seo
tags: [nextjs, seo, robots, sitemap, metadata, open-graph, google-search-console]
requires: []
provides:
  - "frontend/lib/seo/siteUrl.ts (getSiteUrl, parseSiteUrl, getGoogleSiteVerification, parseGoogleSiteVerification)"
  - "frontend/lib/seo/sitemapJobs.ts (fetchSitemapJobs paginando com limit=50 e degradação segura)"
  - "frontend/app/robots.ts e frontend/app/sitemap.ts (force-dynamic)"
  - "Metadados canônicos, Open Graph pt_BR, noindex condicional (?q=/?vaga=) e /admin noindex,nofollow"
  - "Documentação Google Search Console em docs/analytics-setup.md e frontend/.env.example"
affects:
  - frontend/app/(public)/layout.tsx
  - frontend/app/(public)/page.tsx
  - frontend/app/(public)/doacoes/page.tsx
  - frontend/app/(public)/privacidade/page.tsx
  - frontend/app/(public)/termos-de-uso/page.tsx
  - frontend/app/admin/layout.tsx
tech-stack:
  added: []
  patterns:
    - "MetadataRoute.Robots e MetadataRoute.Sitemap nativos do Next.js App Router"
    - "Sitemap paginado limit=50 com timeout 8s e fallback seguro para rotas estáticas"
key-files:
  created:
    - frontend/lib/seo/siteUrl.ts
    - frontend/lib/seo/sitemapJobs.ts
    - frontend/app/robots.ts
    - frontend/app/sitemap.ts
    - frontend/lib/seo/sitemapJobs.test.ts
    - frontend/lib/seo/seoRoutes.test.ts
    - frontend/lib/seo/metadataContract.test.ts
  modified:
    - frontend/app/(public)/layout.tsx
    - frontend/app/(public)/page.tsx
    - frontend/app/(public)/doacoes/page.tsx
    - frontend/app/(public)/privacidade/page.tsx
    - frontend/app/(public)/termos-de-uso/page.tsx
    - frontend/app/admin/layout.tsx
    - frontend/.env.example
    - docs/analytics-setup.md
key-decisions:
  - "Usar rotas nativas app/robots.ts e app/sitemap.ts com dynamic='force-dynamic' e paginação limit=50 respeitando o teto da API pública"
  - "Manter canonical='/' na Home e emitir robots={ index: false, follow: true } quando ?q= ou ?vaga= estiverem presentes"
patterns-established:
  - "Helpers NEXT_PUBLIC_* em frontend/lib/seo/siteUrl.ts com leitura estática de process.env e fallback seguro"
requirements-completed: [SEOO-01]
duration: 6min
completed: 2026-12-13
---

# Phase 50 Plan 01: Infraestrutura Técnica de SEO e Search Console Summary

**Infraestrutura técnica de SEO (`SEOO-01`) implementada com `robots.ts`, `sitemap.ts` dinâmico paginado (`limit=50`), metadados canônicos/Open Graph em pt-BR, `noindex` condicional na Home e `/admin`, e guia de verificação no Google Search Console.**

## Performance

- **Duration:** 6 min
- **Tasks:** 3
- **Files modified:** 15 (7 criados, 8 atualizados)

## Accomplishments
- Criados `frontend/lib/seo/siteUrl.ts` e `frontend/lib/seo/sitemapJobs.ts` com paginação `limit=50`, teto de 40 páginas, timeout de 8s e degradação segura para `[]` em erros HTTP/rede.
- Criadas rotas nativas `frontend/app/robots.ts` (liberando `/`, `/vagas/`, `/doacoes`, `/privacidade`, `/termos-de-uso` e bloqueando `/admin` e `/admin/`) e `frontend/app/sitemap.ts` (`dynamic = "force-dynamic"`).
- Atualizados metadados de `(public)/layout.tsx`, `(public)/page.tsx` (`generateMetadata` com `canonical: "/"` e `noindex, follow` em `?q=`/`?vaga=`), `/doacoes`, `/privacidade`, `/termos-de-uso` e `/admin/layout.tsx` (`noindex, nofollow`).
- Documentada `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` em `frontend/.env.example` e guia completo de verificação Meta Tag / DNS TXT / envio de sitemap em `docs/analytics-setup.md`.

## Task Commits

1. **Task 1-3: SEO infra, metadata & GSC docs** - `feat(50-01): implement technical SEO infra, metadata and GSC docs`

## Verification

- `cd frontend && npx vitest run lib/seo/sitemapJobs.test.ts lib/seo/seoRoutes.test.ts lib/seo/metadataContract.test.ts` — 3 arquivos, 16 testes passaram (exit code 0).

## Self-Check: PASSED
