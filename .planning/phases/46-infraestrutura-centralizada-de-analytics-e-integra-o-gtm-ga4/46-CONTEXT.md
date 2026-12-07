# Phase 46: Infraestrutura Centralizada de Analytics e Integração GTM/GA4 - Context

**Gathered:** 2026-12-07
**Status:** Ready for planning

<domain>
## Phase Boundary

Criar a camada centralizada, tipada e resiliente de analytics integrada exclusivamente ao Google Tag Manager (com GA4 configurado dentro do GTM). Inclui os componentes e utilitários centralizados `AnalyticsProvider`, `AnalyticsService`, `AnalyticsEventMap`, `AnalyticsConsent`, `trackEvent` e `trackPageView`, suporte a variáveis de ambiente (`NEXT_PUBLIC_GTM_ID`, `NEXT_PUBLIC_ANALYTICS_ENABLED`), carregamento assíncrono não-bloqueante do GTM, suporte a navegação SPA no Next.js App Router e sanitizador centralizado de PII (URLs, e-mails, telefones, tokens e limite de 100 caracteres por valor no GA4).

</domain>

<decisions>
## Implementation Decisions

### Resiliência e Fallback a Bloqueadores (ANLY-03)
- **D-01:** `trackEvent` e `trackPageView` devem utilizar `try/catch` global com no-op silencioso em produção quando o GTM estiver bloqueado por ad-blocker ou com analytics desativado (`NEXT_PUBLIC_ANALYTICS_ENABLED=false`), evitando quebrar a UI ou poluir o console do usuário final.
- **D-02:** O `AnalyticsService` deve garantir a inicialização segura do array global `window.dataLayer = window.dataLayer || []` antes de realizar o `.push()`, prevenindo a perda de eventos disparados antes ou durante a hidratação inicial do React.
- **D-03:** O sanitizador PII (ANLY-04) deve aplicar fallback seguro com valores neutros (ex: `[sanitized]` / `[invalid_url]`) em caso de strings malformadas ou falha no parser de URLs, sem interromper ou cancelar o disparo do evento.
- **D-04:** Em ambiente de desenvolvimento (`NODE_ENV === 'development'`), os eventos sanitizados disparados via `trackEvent` / `trackPageView` serão exibidos no console através de `console.debug` formatado com a tag `[Analytics]`.

### Claude's Discretion
- Organização interna dos arquivos da camada em `frontend/lib/analytics/` (`provider.tsx`, `service.ts`, `types.ts`, `sanitizer.ts`).
- Estrutura exata de regex e parsers auxiliares do sanitizador de PII (garantindo remoção de e-mail, telefone BR, tokens e truncamento em 100 caracteres).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Planejamento e Requisitos da Milestone v1.8
- `.planning/PROJECT.md` — Visão do EmpregaNoix, core value e constraints de stack
- `.planning/REQUIREMENTS.md` — Requisitos `ANLY-01`, `ANLY-02`, `ANLY-03`, `ANLY-04`
- `.planning/ROADMAP.md` — Objetivo e critérios de sucesso da Fase 46
- `docs/auditoria-v1.8.md` — Seção 1.1 e 3.2 (Mapeamento de layouts, env vars e pontos de injeção)

### Código Existente de Referência
- `frontend/app/layout.tsx` — Root layout onde o `AnalyticsProvider` e script GTM serão injetados
- `frontend/lib/publicEnv.ts` — Padrão de leitura de variáveis públicas de ambiente
- `frontend/.env.example` — Arquivo de exemplo para inclusão de `NEXT_PUBLIC_GTM_ID` e `NEXT_PUBLIC_ANALYTICS_ENABLED`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/lib/publicEnv.ts` — Utilitário de leitura segura de envs públicas no client/server.
- `frontend/app/layout.tsx` — Root layout em Server Component (`<html lang="pt-BR">`), ponto único para encapsular o `AnalyticsProvider` client-side.

### Established Patterns
- Estrutura Next.js 16 App Router com Server Components por padrão. Componentes com hooks (`usePathname`, `useSearchParams`, `useEffect`) isolados com `'use client'`.
- Leitura de flags de ambiente com fallback seguro em `lib/publicEnv.ts`.

### Integration Points
- `frontend/app/layout.tsx` — Injeção do `AnalyticsProvider` e do container GTM.
- `frontend/.env.example` — Adição das variáveis `NEXT_PUBLIC_GTM_ID` e `NEXT_PUBLIC_ANALYTICS_ENABLED`.

</code_context>

<specifics>
## Specific Ideas

- Garantir que NENHUMA chamada direta a `window.dataLayer.push` exista fora do `AnalyticsService` centralizado.
- Garantir truncamento estrito de valores de parâmetros em 100 caracteres por causa do limite do GA4.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 46-Infraestrutura Centralizada de Analytics e Integração GTM/GA4*
*Context gathered: 2026-12-07*
