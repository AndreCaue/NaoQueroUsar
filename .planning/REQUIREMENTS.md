# Requirements: EmpregaNoix — v1.8 Analytics, Observabilidade, SEO e Inteligência Comportamental

**Defined:** 2026-12-06
**Core Value:** Qualquer pessoa encontra uma vaga e o contato para se candidatar em segundos — sem cadastro, sem login, sem fricção.

## v1.8 Requirements

### Auditoria Técnica e Planejamento (`AUDT`)

- [x] **AUDT-01**: Auditoria integral da arquitetura atual (rotas, componentes, serviços, env vars, política de privacidade, SEO e estado dos chatbots) documentando gaps e dependências antes da implementação.
- [x] **AUDT-02**: Baseline de performance (LCP, INP, CLS, FCP, TTFB) registrado antes das alterações de analytics e SEO.

### Infraestrutura Centralizada de Analytics e GTM/GA4 (`ANLY`)

- [x] **ANLY-01**: Camada centralizada e tipada (`AnalyticsProvider`, `AnalyticsService`, `AnalyticsEventMap`, `AnalyticsConsent`, `trackEvent`, `trackPageView`) desacoplada dos componentes, sem chamadas diretas a `dataLayer` espalhadas.
- [x] **ANLY-02**: Integração única com Google Tag Manager (`NEXT_PUBLIC_GTM_ID`) e flag global (`NEXT_PUBLIC_ANALYTICS_ENABLED`), com `.env.example` atualizado e GA4 configurado dentro do GTM sem duplicidade.
- [x] **ANLY-03**: Compatibilidade com navegação SPA (`usePathname`) e SSR, carregamento assíncrono não bloqueante e resiliência a bloqueadores de anúncios / GTM indisponível.
- [x] **ANLY-04**: Sanitização de parâmetros e URLs (remoção de PII, e-mails, telefones, tokens e limite de 100 chars por valor GA4).

### Privacidade, Consent Mode v2 e Exclusão Interna (`PRIV`)

- [ ] **PRIV-01**: Google Consent Mode v2 (Basic) com `ad_storage`, `ad_user_data`, `ad_personalization` e `analytics_storage` em `'denied'` por padrão antes do carregamento do GTM; sinais publicitários permanecem negados.
- [ ] **PRIV-02**: Banner de consentimento responsivo, sem padrões manipulativos ("Aceitar" e "Rejeitar" com mesma proeminência), persistência da escolha e opção posterior para alterar/revogar preferências.
- [ ] **PRIV-03**: Política de Privacidade (`/privacidade`) atualizada para refletir GTM, GA4, Consent Mode v2 e direitos LGPD, mantendo funcionalidades essenciais operantes independentemente do consentimento.
- [ ] **PRIV-04**: Exclusão de tráfego interno/administrativo (rotas `/admin/*`, sessão admin autenticada, desenvolvimento, testes automatizados e previews) e guia de filtro de tráfego interno no GA4.

### Instrumentação de Vagas e Pesquisas (`JOBS`)

- [ ] **JOBS-01**: Eventos comportamentais das vagas adaptados às funcionalidades existentes (`job_view`, `job_search`, `filter_applied`, `job_apply_click`, `whatsapp_click`, `email_click`, `job_share`, `search_no_results`, e `job_favorite` se aplicável).
- [ ] **JOBS-02**: Parâmetros estruturados (`job_id`, `job_category`, `job_city`, `job_state`, `employment_type`, `work_model`, `salary_range`, `filter_type`, `results_count`, `application_method`, `source_context`) sem descrições completas, contatos ou texto livre não sanitizado.
- [ ] **JOBS-03**: Deduplicação de `job_view` contra re-renderizações/StrictMode do React e marcação de `job_apply_click` como Key Event (intenção, nunca candidatura concluída).

### Chatbot Público e Campanhas UTM (`CHAT`)

- [ ] **CHAT-01**: Instrumentação do chatbot público (`chatbot_open`, `chatbot_message_sent`, `chatbot_results_returned`, `chatbot_job_click`, `chatbot_no_results`, `chatbot_error`) com métricas de uso, resultados e latência, sem conteúdo de mensagens, prompts, respostas da IA, PII ou tokens; chatbot admin totalmente excluído.
- [ ] **CHAT-02**: Preservação de atribuição UTM (`utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`) na navegação interna sem adicionar UTMs a links internos, com exemplos documentados para Instagram, Facebook, WhatsApp e Google.

### SEO Técnico, Search Console e Dados Estruturados (`SEOO`)

- [x] **SEOO-01**: `sitemap.xml` e `robots.txt` nativos no Next.js App Router (excluindo `/admin`), URLs canônicas, meta titles/descriptions e Open Graph para páginas públicas.
- [x] **SEOO-02**: Avaliação e implementação de páginas individuais de vagas (`/vagas/[id]`) com `Schema.org JobPosting` apenas com dados reais verificados (sem inventar salários/datas/empresas) e retorno 404/410 para vagas expiradas/inexistentes.

### Performance, Testes e Prevenção de Regressões (`PERF`)

- [ ] **PERF-01**: Comparativo de Core Web Vitals (LCP ≤ 2,5s, INP ≤ 200ms, CLS ≤ 0,1) antes e depois via PageSpeed Insights, diferenciando dados de laboratório e campo.
- [ ] **PERF-02**: Suíte automatizada em Vitest cobrindo envio de eventos, tipagem, ausência de duplicidade, navegação SPA, consentimento (aceito/rejeitado/revogado), exclusão admin/dev, sanitização PII, analytics desativado/bloqueado e não-regressão dos chatbots.

### Documentação e Looker Studio (`DOCS`)

- [ ] **DOCS-01**: Guia `docs/analytics-setup.md` completo (GA4, GTM, Consent Mode, Search Console, sitemap, Looker Studio, UTMs, testes manuais DebugView/Tag Assistant, troubleshooting e separação código vs manual).
- [ ] **DOCS-02**: Template JSON importável de container GTM (com IDs substituíveis) e especificação detalhada do dashboard no Looker Studio (Visão geral, Aquisição, Vagas, Inteligência artificial, SEO) com dimensões/métricas personalizadas no GA4.

## Future Requirements

- **GROQ-01..05**: Otimização e gerenciamento de rate limits, configuração independente admin/usuário, eficiência de tokens e lotes (candidato pós-v1.8).
- **INT-AI-01..03 / SEC-01 / OBS-01 / TST-01**: Contrato compartilhado completo, proteção contra prompt injection, observabilidade backend e suíte/benchmark dedicada (candidato pós-v1.8).

## Out of Scope

- Dashboard administrativo próprio de analytics — Looker Studio com conectores gratuitos oficiais cobre esta necessidade nesta milestone.
- Ferramentas pagas de analytics, monitoramento ou observabilidade.
- Rastreamento publicitário, remarketing ou fingerprinting de usuários.
- Envio de PII, contatos de recrutadores, texto livre não sanitizado ou conteúdo de mensagens/prompts do chatbot ao GA4.
- Instrumentação comportamental pública do chatbot administrativo.

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| AUDT-01 | Phase 45 | Complete |
| AUDT-02 | Phase 45 | Complete |
| ANLY-01 | Phase 46 | Complete |
| ANLY-02 | Phase 46 | Complete |
| ANLY-03 | Phase 46 | Complete |
| ANLY-04 | Phase 46 | Complete |
| PRIV-01 | Phase 47 | Pending |
| PRIV-02 | Phase 47 | Pending |
| PRIV-03 | Phase 47 | Pending |
| PRIV-04 | Phase 47 | Pending |
| JOBS-01 | Phase 48 | Pending |
| JOBS-02 | Phase 48 | Pending |
| JOBS-03 | Phase 48 | Pending |
| CHAT-01 | Phase 49 | Pending |
| CHAT-02 | Phase 49 | Pending |
| SEOO-01 | Phase 50 | Complete |
| SEOO-02 | Phase 50 | Complete |
| PERF-01 | Phase 51 | Pending |
| PERF-02 | Phase 51 | Pending |
| DOCS-01 | Phase 52 | Pending |
| DOCS-02 | Phase 52 | Pending |

**Coverage:**
- v1.8 requirements: 21 total
- Mapped to phases: 21
- Unmapped: 0 ✓

---
*Requirements defined: 2026-12-06*
*Last updated: 2026-12-06 after v1.8 milestone initialization*
