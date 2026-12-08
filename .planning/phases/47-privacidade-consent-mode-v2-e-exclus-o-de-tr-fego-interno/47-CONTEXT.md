# Phase 47: Privacidade, Consent Mode v2 e Exclusão de Tráfego Interno - Context

**Gathered:** 2026-12-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Garantir conformidade técnica com Google Consent Mode v2 (Basic), disponibilizar banner de consentimento LGPD responsivo sem padrões manipulativos, atualizar a Política de Privacidade (`/privacidade`) e excluir todo tráfego administrativo, de desenvolvimento, previews e testes automatizados da coleta de analytics. Todas as funcionalidades essenciais (vagas, busca, reveal de contato e chatbot) devem continuar operando normalmente mesmo quando o consentimento é negado.

</domain>

<decisions>
## Implementation Decisions

### Banner de Consentimento (PRIV-02)
- **D-01:** O banner será exibido como uma **barra fixa discreta no rodapé (bottom bar)**, ocupando pouco espaço vertical, sem bloquear a visualização das vagas e evitando sobreposição com o botão flutuante do chatbot (`ChatLauncher`) no canto inferior direito.
- **D-02:** Os botões **"Aceitar"** e **"Rejeitar"** terão a mesma proeminência visual (sem dark patterns).
- **D-03:** A escolha do usuário será persistida em `localStorage`, permitindo reabrir e alterar/revogar preferências a qualquer momento por meio de um link **"Preferências de cookies"** no rodapé público (ao lado de Privacidade e Termos de Uso) e de um botão dedicado na página `/privacidade`.

### Consent Mode v2 Basic (PRIV-01)
- **D-04:** Os 4 sinais do Consent Mode v2 (`ad_storage`, `ad_user_data`, `ad_personalization` e `analytics_storage`) devem ser inicializados como `'denied'` por padrão antes de qualquer carregamento do GTM.
- **D-05:** Adoção de **Basic Consent Mode estrito**: o script do GTM (`googletagmanager.com/gtm.js`) só é injetado após o usuário clicar em **"Aceitar"** (`analytics_storage: 'granted'`), garantindo zero chamadas de rede para o Google enquanto o consentimento estiver pendente ou rejeitado.
- **D-06:** Os sinais publicitários (`ad_storage`, `ad_user_data`, `ad_personalization`) permanecem sempre em `'denied'`, mesmo após o aceite de analytics.
- **D-07:** Eventos anteriores ao aceite (incluindo o `page_view` inicial) não são enfileirados nem armazenados em buffer; quando o usuário clica em **"Aceitar"**, dispara apenas o `page_view` da página atual e os eventos subsequentes.

### Exclusão de Tráfego Interno (PRIV-04)
- **D-08:** O carregamento do GTM e o envio (`push`) para `window.dataLayer` serão bloqueados em ambiente de desenvolvimento (`NODE_ENV === 'development'`, `localhost`/`127.0.0.1`), previews da Vercel, testes automatizados (`navigator.webdriver` / `NODE_ENV === 'test'`) e com flag desativada (`NEXT_PUBLIC_ANALYTICS_ENABLED=false`). Em `development`, permanece apenas o `console.debug("[Analytics]", ...)` local para inspeção durante o desenvolvimento.
- **D-09:** Além do bloqueio nas rotas `/admin/*`, se houver sessão administrativa autenticada (`nqu_admin_token` presente no navegador) ao navegar em páginas públicas (`/`), o GTM e o disparo de eventos também devem ser bloqueados.
- **D-10:** Incluir guia objetivo de configuração de filtro de tráfego interno no GA4 (conforme `PRIV-04`).

### Política de Privacidade (`/privacidade` — PRIV-03)
- **D-11:** Atualizar as seções existentes de cookies e analytics em `frontend/app/(public)/privacidade/page.tsx` e adicionar explicação objetiva sobre GTM, GA4, Consent Mode v2 (sem anúncios, sem PII), garantia de funcionamento integral do site mesmo com consentimento negado e botão in-page para gerenciar/revogar preferências de cookies.

### Claude's Discretion
- Nome exato da chave de `localStorage` e estrutura do módulo de gerenciamento de consentimento em `frontend/lib/analytics/` (ex.: `consent.ts` + componente de banner em `frontend/components/privacy/` ou `frontend/components/analytics/`).
- Ajustes visuais exatos da barra fixa no rodapé respeitando os tokens do dark mode (`bg-surface`, `border-line`, `text-fg`, `#8b5cf6` / `#a78bfa`) e z-index compatível com `ChatLauncher` e modais `<dialog>`.
- Organização do guia de filtro de tráfego interno no GA4 (em `docs/`).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Planejamento e Requisitos da Milestone v1.8
- `.planning/PROJECT.md` — Visão do EmpregaNoix, core value e constraints de stack
- `.planning/REQUIREMENTS.md` — Requisitos `PRIV-01`, `PRIV-02`, `PRIV-03`, `PRIV-04`
- `.planning/ROADMAP.md` — Objetivo e critérios de sucesso da Fase 47
- `.planning/phases/46-infraestrutura-centralizada-de-analytics-e-integra-o-gtm-ga4/46-CONTEXT.md` — Decisões da camada centralizada de analytics
- `docs/auditoria-v1.8.md` — Seções 1.1, 1.2, 2.3 e 3.1 (rotas, layout público, `auth.ts` e estado atual de `/privacidade`)

### Código Existente de Referência
- `frontend/lib/analytics/provider.tsx` — `AnalyticsProvider` atual onde o consentimento e o bloqueio de GTM serão integrados
- `frontend/lib/analytics/service.ts` — `AnalyticsService` com `updateConsent` e `trackEvent`/`trackPageView`
- `frontend/lib/analytics/types.ts` — `AnalyticsConsent` e `AnalyticsConsentStatus`
- `frontend/lib/auth.ts` — `TOKEN_KEY = "nqu_admin_token"` para detecção de sessão admin autenticada
- `frontend/lib/publicEnv.ts` — Flags `isAnalyticsEnabled` e `getGtmId`
- `frontend/app/(public)/layout.tsx` — Layout público onde o banner e o link no rodapé serão integrados
- `frontend/app/(public)/privacidade/page.tsx` — Página atual da Política de Privacidade

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/lib/analytics/service.ts` — Já possui `AnalyticsService.updateConsent(consent: Partial<AnalyticsConsent>)` e `AnalyticsConsent` tipado em `types.ts`.
- `frontend/lib/auth.ts` — Exporta `TOKEN_KEY = "nqu_admin_token"` como fonte única da chave de sessão admin.
- `frontend/lib/publicEnv.ts` — Utilitários `isAnalyticsEnabled()` e `getGtmId()` com fallback seguro.

### Established Patterns
- Server Components por padrão no App Router (`layout.tsx`, `(public)/layout.tsx`, `privacidade/page.tsx`), isolando interações de browser/storage/hooks em Client Components (`'use client'`).
- Exclusão inicial de `/admin` já presente em `AnalyticsProvider` via `pathname?.startsWith("/admin")`.

### Integration Points
- `frontend/lib/analytics/provider.tsx` — Controle de inicialização do Consent Mode v2 (`denied` por padrão), injeção condicional do GTM somente após aceite em produção sem sessão admin, e bloqueio de `AnalyticsRouteTracker`.
- `frontend/lib/analytics/service.ts` — Bloqueio de `dataLayer.push` quando consentimento não foi concedido ou quando o tráfego for interno/admin/dev/preview/teste.
- `frontend/app/(public)/layout.tsx` — Inclusão do banner de consentimento e do link "Preferências de cookies" no rodapé.
- `frontend/app/(public)/privacidade/page.tsx` — Atualização do texto LGPD + GTM/GA4/Consent Mode v2 e botão para reabrir preferências.

</code_context>

<specifics>
## Specific Ideas

- Garantir que todas as funcionalidades essenciais (listagem de vagas, busca/filtros, reveal de contato com Turnstile e chatbot público) funcionem 100% normalmente quando o usuário rejeita ou ainda não respondeu ao banner de cookies.
- Evitar que o banner no rodapé cubra o botão flutuante do `ChatLauncher` no mobile e desktop.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 47-Privacidade, Consent Mode v2 e Exclusão de Tráfego Interno*
*Context gathered: 2026-12-08*
