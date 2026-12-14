# Phase 51: Performance, Testes e Prevenção de Regressões - Context

**Gathered:** 2026-12-14
**Status:** Ready for planning

<domain>
## Phase Boundary

Validar o impacto de performance pós-implementação das Fases 46–50 (comparativo antes/depois via PageSpeed Insights diferenciando dados de laboratório e de campo, com metas `LCP ≤ 2,5s`, `INP ≤ 200ms`, `CLS ≤ 0,1`, corrigindo eventuais violações de meta se ocorrerem) e consolidar a suíte automatizada em Vitest cobrindo envio tipado de eventos, ausência de duplicidade, navegação SPA, consentimento (aceito/rejeitado/revogado), exclusão admin/dev, sanitização PII, analytics desativado/bloqueado por ad-blocker, não-regressão dos chatbots (público e admin) e gate consolidado de verificação.

</domain>

<decisions>
## Implementation Decisions

### Coleta e Formato do Comparativo PageSpeed (`PERF-01`)
- **D-01:** O comparativo pós-implementação medirá a **Home (`/`)** (para comparação direta com o baseline) e **uma página real de vaga (`/vagas/[id]`)** criada na Fase 50.
- **D-02:** A coleta usará a **API PageSpeed Insights v5** (caso disponível/sem bloqueio por quota) com **fallback para coleta manual guiada em `pagespeed.web.dev`** (instruções exatas dos campos a registrar: Performance Score, LCP, FCP, CLS, TBT e status CrUX — sem fabricar métricas).
- **D-03:** O comparativo antes/depois será registrado em um **novo documento `docs/performance-v1.8.md`**, referenciando o baseline histórico em `docs/auditoria-v1.8.md` (Seção 8) sem sobrescrever o registro da Fase 45.

### Tratamento de Desvios nas Metas Core Web Vitals (`PERF-01`)
- **D-04:** Se alguma métrica pós-implementação **violar as metas** (`LCP > 2,5s`, `TBT/INP > 200ms` ou `CLS > 0,1`), esta fase deve **corrigir a causa raiz** (ex.: carregamento de GTM, `ConsentBanner`, scripts/fontes) e re-medir; se estiver dentro das metas, apenas registrar o comparativo.
- **D-05:** Enquanto os **dados de campo (CrUX)** continuarem indisponíveis em produção (`No Data`), o **TBT (Total Blocking Time)** do Lighthouse Lab será usado como proxy operacional de responsividade para a meta de `≤ 200ms`, registrando explicitamente que `INP` de campo está *indisponível (CrUX)*.

### Profundidade da Suíte Vitest (`PERF-02`)
- **D-06:** Adotar arquitetura **híbrida no Vitest**: manter `environment: "node"` como padrão para testes unitários/contrato em `lib/**/*.test.ts` (preservando os 182 testes atuais rápidos) e adicionar suporte a **`jsdom` + `@testing-library/react`** com diretiva `@vitest-environment jsdom` por arquivo para testes de DOM/componentes React críticos (`AnalyticsProvider`, `ConsentBanner`, chatbots).
- **D-07:** Expandir o `include` em `frontend/vitest.config.ts` para cobrir `lib/**/*.test.ts` e **`components/**/*.test.tsx`**, mantendo os novos testes de componentes co-localizados ao lado de seus respectivos componentes.

### Lacunas de Regressão e Gate de Verificação (`PERF-02`)
- **D-08:** A suíte de não-regressão dos chatbots cobrirá **ambos os chatbots**:
  - **Chatbot público:** envio dos eventos instrumentados sem vazar conteúdo de mensagens, prompts, respostas da IA ou PII, e manutenção do fluxo de busca/clique.
  - **Chatbot admin:** garantia de que nunca dispara eventos de analytics público e continua operando sem regressão.
- **D-09:** Criar um **script único consolidado no `frontend/package.json`** (executando `vitest run`, `tsc --noEmit` e `lint`) como gate de prevenção de regressões, sem adicionar novos workflows de CI externos (`.github/workflows/`).

### the agent's Discretion
- Escolha exata do nome do script consolidado no `frontend/package.json` (ex.: `verify` ou `test:ci`) e dos arquivos específicos de teste `.test.tsx` para cobrir as lacunas de `PERF-02` (consentimento aceito/rejeitado/revogado em DOM, navegação SPA, ad-blocker/GTM indisponível no `AnalyticsProvider`, exclusão admin/dev e chatbots).
- Detalhes de formatação das tabelas Lab vs Campo em `docs/performance-v1.8.md`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Planejamento e Baseline da Milestone v1.8
- `.planning/PROJECT.md` — Visão, core value e constraints do EmpregaNoix
- `.planning/REQUIREMENTS.md` — Requisitos `PERF-01` e `PERF-02`
- `.planning/ROADMAP.md` — Objetivo e critérios de sucesso da Fase 51
- `docs/auditoria-v1.8.md` — Seção 8 (Baseline de Core Web Vitals em `2026-12-07`: Mobile `95`, Desktop `99`, CrUX `No Data`)

### Configuração de Testes e Scripts Frontend
- `frontend/vitest.config.ts` — Configuração atual do Vitest (`environment: "node"`, `include: ["lib/**/*.test.ts"]`)
- `frontend/package.json` — Scripts e dependências atuais de teste/build/lint

### Suíte Existente de Analytics, SEO e Chatbots
- `frontend/lib/analytics/service.test.ts`, `consent.test.ts`, `banner.test.ts`, `sanitizer.test.ts`, `internalTraffic.test.ts`, `viewDeduplication.test.ts`, `chatbotEvents.test.ts`, `contactEvents.test.ts`, `events.test.ts`, `contract.test.ts`, `utm.test.ts`, `privacyPage.test.ts` — Testes unitários/contrato já existentes em Node
- `frontend/lib/seo/jobPageContract.test.ts`, `jobPosting.test.ts`, `metadataContract.test.ts`, `salaryParser.test.ts`, `seoRoutes.test.ts`, `sitemapJobs.test.ts` — Testes de SEO da Fase 50
- `frontend/lib/chatApply.test.ts`, `chatComposer.contract.test.ts`, `chatFocus.test.ts`, `chatSession.test.ts` — Testes unitários/contrato existentes de chat

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/vitest.config.ts` — Já configurado com alias `@` apontando para a raiz de `frontend/` e `globals: false`.
- 29 arquivos de teste (`182` testes passando em `lib/**/*.test.ts`) já cobrem grande parte das regras puras de sanitização, consentimento, deduplicação, tráfego interno, UTM, eventos de vaga/chatbot e contratos de SEO.

### Established Patterns
- `vitest` v2.1.9 está instalado em `frontend/package.json`; atualmente roda apenas em `environment: "node"` sem `jsdom` ou `@testing-library/react`.
- Convenção de testes com `globals: false` (imports explícitos de `vitest`: `describe`, `it`, `expect`, `vi`).

### Integration Points
- `frontend/vitest.config.ts` — Expansão de `include` para `components/**/*.test.tsx`.
- `frontend/package.json` — Adição de `jsdom`, `@testing-library/react` (e `@testing-library/jest-dom` se útil) e script consolidado de verificação.
- `docs/performance-v1.8.md` — Novo artefato de comparativo Core Web Vitals referenciando `docs/auditoria-v1.8.md`.

</code_context>

<specifics>
## Specific Ideas

- Manter distinção explícita entre dados de laboratório (Lighthouse Lab) e dados de campo (CrUX Field Data) em `docs/performance-v1.8.md`, sem fabricar métricas caso CrUX continue `No Data`.
- Garantir que testes em `jsdom` cubram o ciclo de vida real no DOM: `AnalyticsProvider` com GTM bloqueado/desativado, `ConsentBanner` (aceitar/rejeitar/revogar), navegação SPA e ambos os chatbots (público e admin).

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 51-Performance, Testes e Prevenção de Regressões*
*Context gathered: 2026-12-14*
