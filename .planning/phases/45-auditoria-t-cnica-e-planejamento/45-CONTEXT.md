# Phase 45: Auditoria Técnica e Planejamento - Context

**Gathered:** 2026-12-07
**Status:** Ready for planning

<domain>
## Phase Boundary

Auditar integralmente o estado atual do EmpregaNoix (rotas públicas e administrativas, componentes do board e dos chatbots, serviços/libs, variáveis de ambiente, integrações de analytics/SEO existentes, Política de Privacidade e contratos relevantes do backend) e registrar o baseline de performance (Core Web Vitals) antes de qualquer implementação da milestone v1.8. Novas implementações de analytics, consentimento, SEO ou UI ficam fora desta fase (Fases 46–52).

</domain>

<decisions>
## Implementation Decisions

### Destino e formato da auditoria
- **D-01:** O documento final da auditoria técnica e do baseline de performance será salvo em `docs/` no repositório (ex: `docs/auditoria-v1.8.md`), versionado junto aos demais documentos (`docs/DEPLOY.md`, `docs/TESTING-DB.md`).
- **D-02:** Auditoria técnica e baseline de Core Web Vitals serão consolidados em um único documento (`docs/auditoria-v1.8.md`) para consulta rápida nas Fases 46–52.
- **D-03:** O inventário técnico terá nível completo com o papel de cada item: listará todas as rotas públicas e `/admin/*`, componentes do board e dos chatbots, libs/serviços, variáveis de ambiente e pontos exatos de injeção para as Fases 46–50.

### Baseline de Core Web Vitals
- **D-04:** O baseline de Core Web Vitals (LCP, INP, CLS, FCP, TTFB) será coletado no ambiente de **produção** (URL pública na Vercel via PageSpeed Insights), garantindo comparativo justo na Fase 51.
- **D-05:** O baseline cobrirá a rota **Home (`/`)** em **Mobile e Desktop**.
- **D-06:** A coleta será feita via API do PageSpeed Insights (ou coleta manual assistida); caso não haja volume suficiente para dados de campo (CrUX), o documento deve registrar explicitamente "dados de campo indisponíveis (CrUX)" junto aos dados de laboratório, com data e metodologia.

### Decisão `/vagas/[id]` vs modal
- **D-07:** A auditoria recomendará a criação de páginas individuais de vagas coexistindo com o modal atual (`JobDetailDialog.tsx`) na Home (`/`): o clique no card na listagem continua abrindo o modal para manter a fluidez do board, enquanto a rota dedicada habilita URLs indexáveis com `Schema.org JobPosting` e retorno 404/410 para vagas expiradas na Fase 50 (`SEOO-02`).
- **D-08:** O formato de URL a documentar como referência para a Fase 50 é o padrão exato `/vagas/[id]` (sem slug), alinhado literalmente ao `SEOO-02` e imune a alterações no título da vaga.

### Profundidade no backend e features futuras
- **D-09:** A auditoria do backend FastAPI será focada em contratos e SEO: mapear endpoints públicos de vagas, campos do modelo/schema `Job` relevantes para `JobPosting` e parâmetros estruturados do GA4, comportamento atual para vagas expiradas/inexistentes (404/410) e endpoints dos chatbots público e administrativo.
- **D-10:** Funcionalidades citadas nos requisitos como `job_share` e `job_favorite` devem ser verificadas diretamente no código atual (`JobCard.tsx`, `JobDetailDialog.tsx`); caso não existam hoje, devem ser registradas como **N/A (não implementadas)** para a Fase 48 (sem criar UI nova apenas para gerar eventos).

### Claude's Discretion
- Organização interna das seções e tabelas dentro de `docs/auditoria-v1.8.md` (desde que cubra todos os itens de `AUDT-01` e `AUDT-02`).
- Estratégia de coleta automatizada via API do PageSpeed Insights vs checkpoint manual assistido caso a URL de produção ou cota da API exija intervenção do usuário.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Planejamento e Requisitos da Milestone v1.8
- `.planning/PROJECT.md` — Visão do EmpregaNoix, core value e constraints de stack/idioma/design
- `.planning/REQUIREMENTS.md` — Requisitos `AUDT-01` e `AUDT-02` e escopo das Fases 46–52
- `.planning/ROADMAP.md` — Objetivo e critérios de sucesso da Fase 45 e dependências com Fases 46 e 50

### Documentação e Código Existente de Referência
- `docs/DEPLOY.md` — Contexto de deploy (Vercel / backend) e variáveis de ambiente documentadas
- `frontend/app/layout.tsx` — Root layout (`lang="pt-BR"`, `dark`, viewport)
- `frontend/app/(public)/privacidade/page.tsx` — Estado atual da Política de Privacidade (última atualização em 3 de dezembro de 2026)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/app/(public)/` — Rotas públicas atuais: `page.tsx` (`/`), `doacoes/page.tsx`, `privacidade/page.tsx`, `termos-de-uso/page.tsx`, além de `layout.tsx`, `loading.tsx`, `error.tsx`.
- `frontend/app/admin/` — Rotas administrativas atuais: `page.tsx`, `login/page.tsx`, `paste/page.tsx`, `review/page.tsx`, `social-posts/page.tsx`, `integracoes/page.tsx`.
- `frontend/components/board/` — Componentes do board (`JobCard.tsx`, `JobDetailDialog.tsx`, `JobGrid.tsx`, `BoardToolbar.tsx`, `SortDropdown.tsx`, `Pagination.tsx`, `RevealContact.tsx`, `ReportJobDialog.tsx`, `AdSlot.tsx`) e chatbot público (`chat/ChatWidget.tsx`, `chat/ChatLauncher.tsx`, `chat/ChatPanel.tsx`, `chat/ChatThread.tsx`, `chat/ChatComposer.tsx`, `chat/ChatResultsList.tsx`, `chat/ChatResultItem.tsx`, `chat/ChatInterpretation.tsx`).
- `frontend/lib/` — Utilitários de API, autenticação, filtros, contatos, sessão de chat e variáveis públicas (`api.ts`, `auth.ts`, `filters.ts`, `jobs.ts`, `contacts.ts`, `chatSession.ts`, `chatApply.ts`, `publicEnv.ts`).

### Established Patterns
- O board público usa modal (`JobDetailDialog.tsx`) para exibir detalhes da vaga; ainda não existem `sitemap.ts`, `robots.ts` ou rota `vagas/[id]` em `frontend/app/`.
- `frontend/app/(public)/privacidade/page.tsx` já menciona Google Analytics em caráter condicional ("caso o Google Analytics seja utilizado"), precisando de auditoria de gaps para Consent Mode v2 e GTM na Fase 47.

### Integration Points
- Pontos de injeção futuros (Fases 46–50) a mapear na auditoria: `frontend/app/layout.tsx` / `(public)/layout.tsx` (GTM, Consent Mode, banner), `frontend/app/admin/layout.tsx` (exclusão de tráfego interno), componentes de `board/` e `board/chat/` (eventos comportamentais) e metadados/rotas SEO em `frontend/app/`.

</code_context>

<specifics>
## Specific Ideas

- Manter distinção explícita entre dados de laboratório (Lighthouse/PSI) e dados de campo (CrUX), registrando quando CrUX estiver indisponível.
- Deixar claro na auditoria que `job_share` e `job_favorite` são condicionais às funcionalidades reais existentes no código (N/A se ausentes).

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 45-auditoria-t-cnica-e-planejamento*
*Context gathered: 2026-12-07*
