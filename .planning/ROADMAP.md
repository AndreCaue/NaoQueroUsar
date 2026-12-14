# Roadmap: EmpregaNoix

## Milestones

- ✅ **v1.1 EmpregaNoix** — Phases 7–13 (shipped 2026-11-15, audit `gaps_found` accepted) — [Archive](./milestones/v1.1-ROADMAP.md)
- ✅ **v1.2 Integração com Facebook Pages** — Phases 14–18 (shipped 2026-11-17, audit missing / gaps+handoffs accepted) — [Archive](./milestones/v1.2-ROADMAP.md)
- ✅ **v1.3 Chatbot Inteligente de Busca de Vagas** — Phases 19–25 (shipped 2026-11-22, audit `tech_debt` accepted) — [Archive](./milestones/v1.3-ROADMAP.md)
- ✅ **v1.4 Polimento UX e Admin** — Phases 26–28 (shipped 2026-11-23, audit `tech_debt` accepted) — [Archive](./milestones/v1.4-ROADMAP.md)
- ✅ **v1.5 Integração Instagram na Revisão** — Phases 29–33 (shipped 2026-11-27, audit `tech_debt` accepted) — [Archive](./milestones/v1.5-ROADMAP.md)
- ✅ **v1.6 Ajustes Admin, Cidades e Social** — Phases 34–38 (shipped 2026-12-03, audit `gaps_found` accepted) — [Archive](./milestones/v1.6-ROADMAP.md)
- ✅ **v1.7 Chatbot Revisão e Melhoria** — Phases 39–44 (shipped 2026-12-06, audit `gaps_found` accepted) — [Archive](./milestones/v1.7-ROADMAP.md)
- 🚧 **v1.8 Analytics, Observabilidade, SEO e Inteligência Comportamental** — Phases 45–52 (in progress)

## Phases

<details>
<summary>✅ v1.3 Chatbot Inteligente de Busca de Vagas (Phases 19–25) — SHIPPED 2026-11-22</summary>

- [x] Phase 19: Contrato de intenção e mapeamento seguro (2/2 plans) — completed 2026-11-17
- [x] Phase 20: API pública de chat-search resiliente (2/2 plans) — completed 2026-11-18
- [x] Phase 21: Interface de chat e integração no board (2/2 plans) — completed 2026-11-18
- [x] Phase 22: Qualidade, hardening e validação operacional (3/3 plans) — completed 2026-11-18
- [x] Phase 23: Fechamento de débitos de auditoria e validação v1.3 (5/5 plans) — completed 2026-11-20
- [x] Phase 24: Corrigir conflito crítico de cidade e resíduos de review (3/3 plans) — completed 2026-11-22
- [x] Phase 25: Reconciliar gates de fechamento e revalidar auditoria v1.3 (2/2 plans) — completed 2026-11-22

</details>

<details>
<summary>✅ v1.4 Polimento UX e Admin (Phases 26–28) — SHIPPED 2026-11-23</summary>

- [x] Phase 26: Acesso Admin Dedicado (2/2 plans) — completed 2026-11-22
- [x] Phase 27: Controles por Ambiente (1/1 plans) — completed 2026-11-22
- [x] Phase 28: Polimento UX da Home (3/3 plans) — completed 2026-11-23

</details>

<details>
<summary>✅ v1.5 Integração Instagram na Revisão (Phases 29–33) — SHIPPED 2026-11-27</summary>

- [x] Phase 29: Meta/IG Readiness & Media Foundation (3/3 plans) — completed 2026-11-23
- [x] Phase 30: Instagram Review Experience (3/3 plans) — completed 2026-11-25
- [x] Phase 31: Independent Publish Pipeline (2/2 plans) — completed 2026-11-25
- [x] Phase 32: Hardening, Regression & Operations (2/2 plans) — completed 2026-11-26
- [x] Phase 33: v1.5 Verification & Traceability Reconciliation (1/1 plan) — completed 2026-11-27

</details>

<details>
<summary>✅ v1.6 Ajustes Admin, Cidades e Social (Phases 34–38) — SHIPPED 2026-12-03</summary>

- [x] Phase 34: City Contract, Cleanup, and Compatibility (4/4 plans) — completed 2026-11-29
- [x] Phase 35: Salary Default Normalization (1/1 plan) — completed 2026-11-29
- [x] Phase 36: Social Draft Auto-Prefill and Readiness UX (5/5 plans) — completed 2026-11-30
- [x] Phase 37: Admin Navigation Polish and Regression Sweep (2/2 plans) — completed 2026-12-02
- [x] Phase 38: CITY-02 Cleanup Evidence & Operational Closure (2/2 plans) — completed 2026-12-03

</details>

<details>
<summary>✅ v1.7 Chatbot Revisão e Melhoria (Phases 39–44) — SHIPPED 2026-12-06</summary>

- [x] Phase 39: Administrative Extraction Engine — LLM character limit removal, multi-extraction, message preprocessing (8/8 plans) — completed 2026-12-05
- [x] Phase 40: Structured Outputs and No-Hallucination Policy — JSON Schema, semantic validation, salary normalization (3/3 plans) — completed 2026-12-05
- [x] Phase 41: Admin Experience and Duplicate Detection — duplicate identification, editable review workflow (4/4 plans) — completed 2026-12-06 (UAT 3/3; verification reconciled)
- [x] Phase 42: User Conversational Search Fundamental — NL intent, DB search, basic ranking (4/4 plans) — completed 2026-12-06
- [x] Phase 43: Search Enhancement, Memory & No-Results — hybrid search, conversational memory, absence handling (3/3 plans) — completed 2026-12-07
- [x] Phase 44: ADM-AI-04 Structured Attribute Ownership & Schema Evaluation — gap closure for orphaned ADM-AI-04 (1/1 plans) — completed 2026-12-06

</details>

### 🚧 v1.8 Analytics, Observabilidade, SEO e Inteligência Comportamental (Phases 45–52)

**Milestone Goal:** Implementar infraestrutura gratuita, centralizada e compatível com LGPD/Consent Mode v2 de analytics (GTM + GA4), SEO técnico (Search Console, sitemap, robots, JobPosting), atribuição UTM, performance (Core Web Vitals) e especificação de dashboard no Looker Studio, preservando integralmente as funcionalidades existentes e os chatbots.

- [x] **Phase 45: Auditoria Técnica e Planejamento** — Mapear arquitetura, rotas, componentes, privacidade, SEO e baseline de performance antes de qualquer implementação (completed 2026-12-07)
- [x] **Phase 46: Infraestrutura Centralizada de Analytics e Integração GTM/GA4** — Camada tipada (`AnalyticsProvider`, `AnalyticsService`, `AnalyticsEventMap`, `AnalyticsConsent`, `trackEvent`, `trackPageView`), variáveis de ambiente e container único GTM (completed 2026-12-07)
- [x] **Phase 47: Privacidade, Consent Mode v2 e Exclusão de Tráfego Interno** — Basic Consent Mode (`denied` por padrão), banner responsivo sem dark patterns, Política de Privacidade atualizada e bloqueio de rotas/sessões admin, dev e testes (completed 2026-12-08)
- [x] **Phase 48: Instrumentação Comportamental das Vagas e Pesquisas** — Eventos do board (`job_view` deduplicado, `job_search`, `filter_applied`, `job_apply_click` key event, `whatsapp_click`, `email_click`, `search_no_results`; `job_share`/`job_favorite` N/A) com parâmetros estruturados e zero PII (completed 2026-12-12)
- [x] **Phase 49: Instrumentação do Chatbot Público e Campanhas UTM** — Eventos do chatbot público sem conteúdo/prompts/PII, exclusão total do chatbot admin e preservação/documentação de atribuição UTM (completed 2026-12-12)
- [x] **Phase 50: SEO Técnico, Search Console e Dados Estruturados** — `sitemap.xml`, `robots.txt`, canônicas, Open Graph, avaliação/implementação de `/vagas/[id]` com `Schema.org JobPosting` (sem inventar dados) e retorno 404/410 para expiradas (completed 2026-12-14)
- [ ] **Phase 51: Performance, Testes e Prevenção de Regressões** — Comparativo Core Web Vitals (LCP/INP/CLS) antes/depois via PageSpeed Insights e suíte Vitest cobrindo consentimento, dedupe, exclusão admin/dev, PII, ad-blocker e chatbots
- [ ] **Phase 52: Documentação, Looker Studio e Validação Final** — Guia `docs/analytics-setup.md`, template JSON importável do GTM, especificação de dashboard no Looker Studio e checklist final de validação

#### Phase 45: Auditoria Técnica e Planejamento
**Goal:** Auditar integralmente o código atual (rotas, componentes, serviços, privacidade, SEO e chatbots) e registrar o baseline de performance antes de qualquer alteração.
**Depends on:** Nothing (first phase of v1.8)
**Requirements:** AUDT-01, AUDT-02
**Success Criteria** (what must be TRUE):
  1. Documento de auditoria técnica lista todas as rotas públicas/admin, componentes do board/chatbot, integrações de analytics/SEO existentes e estado da Política de Privacidade.
  2. Gaps e dependências (incluindo decisão sobre páginas individuais `/vagas/[id]` vs modal e funcionalidades existentes como `job_share`/`job_favorite`) estão documentados.
  3. Baseline de Core Web Vitals (LCP, INP, CLS, FCP, TTFB) está registrado com data e metodologia (lab vs campo).

#### Phase 46: Infraestrutura Centralizada de Analytics e Integração GTM/GA4
**Goal:** Criar a camada centralizada, tipada e resiliente de analytics integrada exclusivamente ao Google Tag Manager (com GA4 configurado dentro do GTM).
**Depends on:** Phase 45
**Requirements:** ANLY-01, ANLY-02, ANLY-03, ANLY-04
**Success Criteria** (what must be TRUE):
  1. `AnalyticsProvider`, `AnalyticsService`, `AnalyticsEventMap`, `AnalyticsConsent`, `trackEvent` e `trackPageView` existem de forma centralizada sem chamadas diretas a `dataLayer` espalhadas pela UI.
  2. `NEXT_PUBLIC_GTM_ID` e `NEXT_PUBLIC_ANALYTICS_ENABLED` controlam o carregamento único do GTM, com `.env.example` atualizado e sem credenciais privadas no frontend.
  3. Navegação SPA dispara `page_view` único por transição sem bloquear SSR/renderização e sem falhar quando GTM está bloqueado por ad-blocker ou desativado.
  4. Sanitizador remove PII, e-mails, telefones e tokens de URLs/parâmetros e respeita o limite de 100 caracteres por valor do GA4.

#### Phase 47: Privacidade, Consent Mode v2 e Exclusão de Tráfego Interno
**Goal:** Garantir conformidade técnica com Google Consent Mode v2 (Basic), atualizar a Política de Privacidade e excluir todo tráfego administrativo, de desenvolvimento e de testes.
**Depends on:** Phase 46
**Requirements:** PRIV-01, PRIV-02, PRIV-03, PRIV-04
**Success Criteria** (what must be TRUE):
  1. Script de inicialização define os 4 sinais do Consent Mode v2 como `'denied'` antes do GTM carregar, e sinais publicitários permanecem negados.
  2. Banner responsivo oferece "Aceitar" e "Rejeitar" com mesma proeminência, persiste a escolha e permite alterar/revogar preferências posteriormente via rodapé/privacidade.
  3. `/privacidade` reflete GTM, GA4, Consent Mode v2 e direitos LGPD, e todas as funcionalidades essenciais (vagas, busca, reveal, chatbot) funcionam mesmo com consentimento negado.
  4. Nenhum evento ou tag GTM dispara em `/admin/*`, com sessão admin autenticada, em ambiente de desenvolvimento/testes automatizados ou com flag desativada.

#### Phase 48: Instrumentação Comportamental das Vagas e Pesquisas
**Goal:** Instrumentar as interações reais dos visitantes com vagas, buscas, filtros e cliques de contato sem enviar PII ou duplicar visualizações.
**Depends on:** Phase 47
**Requirements:** JOBS-01, JOBS-02, JOBS-03
**Success Criteria** (what must be TRUE):
  1. Eventos `job_view`, `job_search`, `filter_applied`, `job_apply_click`, `whatsapp_click`, `email_click`, `job_share` e `search_no_results` (e `job_favorite` se aplicável) disparam nos fluxos reais existentes via `trackEvent`.
  2. Todos os eventos enviam apenas parâmetros estruturados permitidos, sem descrições completas, contatos de recrutadores ou texto livre não sanitizado.
  3. `job_view` é deduplicado contra re-renderizações/StrictMode do React e `job_apply_click` está documentado como Key Event de intenção (nunca candidatura concluída).

#### Phase 49: Instrumentação do Chatbot Público e Campanhas UTM
**Goal:** Instrumentar o chatbot público sem expor conteúdo de conversas e garantir preservação fiel de parâmetros UTM para campanhas sociais e de busca.
**Depends on:** Phase 47
**Requirements:** CHAT-01, CHAT-02
**Success Criteria** (what must be TRUE):
  1. Chatbot público dispara `chatbot_open`, `chatbot_message_sent`, `chatbot_results_returned`, `chatbot_job_click`, `chatbot_no_results` e `chatbot_error` com contagens e latência, sem mensagens, prompts, respostas da IA ou PII.
  2. Chatbot administrativo permanece totalmente fora do rastreamento comportamental público.
  3. Parâmetros UTM (`utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`) são preservados na entrada e navegação interna sem serem adicionados a links internos.

#### Phase 50: SEO Técnico, Search Console e Dados Estruturados
**Goal:** Implementar infraestrutura técnica de SEO no Next.js 16 App Router e preparar verificação, sitemap e elegibilidade para Google Search Console e Google for Jobs.
**Depends on:** Phase 45
**Requirements:** SEOO-01, SEOO-02
**Plans:** 3/3 plans complete

Plans:
- [x] 50-01-PLAN.md — Infraestrutura SEO (`robots.ts`, `sitemap.ts`, `siteUrl`, `sitemapJobs`), metadados canônicos/OG/`noindex` e guia Google Search Console (`SEOO-01`)
- [x] 50-02-PLAN.md — Parser conservador de salário BRL e construtor `Schema.org JobPosting` via TDD (`SEOO-02`)
- [x] 50-03-PLAN.md — Página SSR `/vagas/[id]`, `not-found.tsx`, `JobDetailView`, link no `JobDetailDialog` e testes de contrato (`SEOO-02`)
**Success Criteria** (what must be TRUE):
  1. `sitemap.xml` e `robots.txt` válidos são servidos dinamicamente excluindo `/admin/*`, com URLs canônicas, meta titles/descriptions e Open Graph nas páginas públicas.
  2. Páginas individuais de vagas (`/vagas/[id]`, se aprovadas na auditoria da Fase 45) emitem `Schema.org JobPosting` apenas com dados reais do registro (sem inventar salários/datas/empresas) e retornam 404/410 para vagas expiradas.
  3. Listagens genéricas (`/`) não contêm `JobPosting` e a verificação no Google Search Console está documentada.

#### Phase 51: Performance, Testes e Prevenção de Regressões
**Goal:** Validar o impacto de performance pós-implementação e cobrir toda a camada de analytics, consentimento, SEO e chatbots com testes automatizados.
**Depends on:** Phase 48, Phase 49, Phase 50
**Requirements:** PERF-01, PERF-02
**Success Criteria** (what must be TRUE):
  1. Comparativo antes/depois no PageSpeed Insights está registrado com metas de referência (LCP ≤ 2,5s, INP ≤ 200ms, CLS ≤ 0,1) e distinção clara entre dados de laboratório e campo.
  2. Suíte Vitest passa integralmente cobrindo envio tipado, ausência de duplicidade, navegação SPA, consentimento (aceito/rejeitado/revogado), exclusão admin/dev, sanitização PII, modo desativado/ad-blocker e não-regressão dos chatbots.

#### Phase 52: Documentação, Looker Studio e Validação Final
**Goal:** Entregar documentação operacional completa, template importável do GTM e especificação do dashboard Looker Studio separando claramente o que é código do que exige configuração manual nas contas Google.
**Depends on:** Phase 51
**Requirements:** DOCS-01, DOCS-02
**Success Criteria** (what must be TRUE):
  1. `docs/analytics-setup.md` cobre criação GA4/GTM, env vars, tags/triggers, Key Events, dimensões personalizadas, Consent Mode, Search Console, Looker Studio, UTMs, DebugView/Tag Assistant e troubleshooting.
  2. Template JSON importável do GTM (com placeholders substituíveis) e especificação das 5 seções do Looker Studio (Visão geral, Aquisição, Vagas, IA, SEO) estão documentados sem inventar validações externas ainda não executadas.

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 19. Contrato de intenção e mapeamento seguro | v1.3 | 2/2 | Complete | 2026-11-17 |
| 20. API pública de chat-search resiliente | v1.3 | 2/2 | Complete | 2026-11-18 |
| 21. Interface de chat e integração no board | v1.3 | 2/2 | Complete | 2026-11-18 |
| 22. Qualidade, hardening e validação operacional | v1.3 | 3/3 | Complete | 2026-11-18 |
| 23. Fechamento de débitos de auditoria e validação v1.3 | v1.3 | 5/5 | Complete | 2026-11-20 |
| 24. Corrigir conflito crítico de cidade e resíduos de review | v1.3 | 3/3 | Complete | 2026-11-22 |
| 25. Reconciliar gates de fechamento e revalidar auditoria v1.3 | v1.3 | 2/2 | Complete | 2026-11-22 |
| 26. Acesso Admin Dedicado | v1.4 | 2/2 | Complete | 2026-11-22 |
| 27. Controles por Ambiente | v1.4 | 1/1 | Complete | 2026-11-22 |
| 28. Polimento UX da Home | v1.4 | 3/3 | Complete | 2026-11-23 |
| 29. Meta/IG Readiness & Media Foundation | v1.5 | 3/3 | Complete | 2026-11-23 |
| 30. Instagram Review Experience | v1.5 | 3/3 | Complete | 2026-11-25 |
| 31. Independent Publish Pipeline | v1.5 | 2/2 | Complete | 2026-11-25 |
| 32. Hardening, Regression & Operations | v1.5 | 2/2 | Complete | 2026-11-26 |
| 33. v1.5 Verification & Traceability Reconciliation | v1.5 | 1/1 | Complete | 2026-11-27 |
| 34. City Contract, Cleanup, and Compatibility | v1.6 | 4/4 | Complete | 2026-11-29 |
| 35. Salary Default Normalization | v1.6 | 1/1 | Complete | 2026-11-29 |
| 36. Social Draft Auto-Prefill and Readiness UX | v1.6 | 5/5 | Complete | 2026-11-30 |
| 37. Admin Navigation Polish and Regression Sweep | v1.6 | 2/2 | Complete | 2026-12-02 |
| 38. CITY-02 Cleanup Evidence & Operational Closure | v1.6 | 2/2 | Complete | 2026-12-03 |
| 39. Administrative Extraction Engine | v1.7 | 8/8 | Complete | 2026-12-05 |
| 40. Structured Outputs and No-Hallucination Policy | v1.7 | 3/3 | Complete | 2026-12-05 |
| 41. Admin Experience and Duplicate Detection | v1.7 | 4/4 | Complete | 2026-12-06 |
| 42. User Conversational Search Fundamental | v1.7 | 4/4 | Complete    | 2026-12-06 |
| 43. Search Enhancement, Memory & No-Results | v1.7 | 3/3 | Complete    | 2026-12-07 |
| 44. ADM-AI-04 Structured Attribute Ownership & Schema Evaluation | v1.7 | 1/1 | Complete    | 2026-12-06 |
| 45. Auditoria Técnica e Planejamento | v1.8 | 1/1 | Complete    | 2026-12-07 |
| 46. Infraestrutura Centralizada de Analytics e Integração GTM/GA4 | v1.8 | 2/2 | Complete    | 2026-12-07 |
| 47. Privacidade, Consent Mode v2 e Exclusão de Tráfego Interno | v1.8 | 2/2 | Complete    | 2026-12-08 |
| 48. Instrumentação Comportamental das Vagas e Pesquisas | v1.8 | 3/3 | Complete    | 2026-12-12 |
| 49. Instrumentação do Chatbot Público e Campanhas UTM | v1.8 | 3/3 | Complete    | 2026-12-12 |
| 50. SEO Técnico, Search Console e Dados Estruturados | v1.8 | 3/3 | Complete    | 2026-12-14 |
| 51. Performance, Testes e Prevenção de Regressões | v1.8 | 0/TBD | Not started | — |
| 52. Documentação, Looker Studio e Validação Final | v1.8 | 0/TBD | Not started | — |