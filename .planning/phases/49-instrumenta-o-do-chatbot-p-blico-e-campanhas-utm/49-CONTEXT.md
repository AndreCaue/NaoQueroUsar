# Phase 49: Instrumentação do Chatbot Público e Campanhas UTM - Context

**Gathered:** 2026-12-12
**Status:** Ready for planning

<domain>
## Phase Boundary

Instrumentar o chatbot público de busca (`ChatWidget`, `ChatLauncher`, `ChatPanel`, `ChatThread`, `ChatComposer`, `ChatResultItem`) com telemetria comportamental e métricas de latência e assertividade sem expor conteúdo de mensagens, prompts, respostas de IA ou PII; garantir que o chatbot administrativo (/admin/*) permaneça 100% fora do rastreamento comportamental público; e implementar a ingestão passiva, armazenamento e atribuição de parâmetros UTM (`utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`) via `sessionStorage`, preservando todos os links internos 100% limpos e documentando a taxonomia de campanhas para Instagram, Facebook, WhatsApp e Google.

</domain>

<decisions>
## Implementation Decisions

### Métricas e Latência do Chatbot (`CHAT-01`)
- **D-01:** A latência de resposta do chatbot será medida no cliente como o tempo total em milissegundos inteiros (`performance.now()` / `Date.now()`) em torno da chamada `chatSearch()`, enviando `response_time_ms` nos eventos `chatbot_results_returned` e `chatbot_error`.
- **D-02:** O evento `chatbot_results_returned` enviará os parâmetros estruturados `results_count` (total de itens exibidos), `exact_count` (total de vagas no bucket exato), `approximate_count` (total de vagas no bucket aproximado) e `response_time_ms` (ampliando `ChatbotResultsReturnedParams` para refletir os dois buckets do v1.7).
- **D-03:** O evento `chatbot_error` utilizará categorias técnicas padronizadas e estritamente seguras em `error_code` (ex.: `"429"`, `"500"`, `"network_error"`, `"timeout"`, `"disabled"`), `stage` (`"request"` | `"parsing"` | `"network"`) e `response_time_ms`. É estritamente proibido incluir mensagens livres de erro, prompts ou dados de exceção.
- **D-04:** O evento `chatbot_message_sent` registrará apenas métricas contextuais estruturadas: `message_length` (caracteres digitados), `turn_number` (posição do turno na conversa), `has_active_filters` (booleano indicando se há critérios ativos na sessão) e `action_type` (`"new_message"` | `"retry"` | `"load_more"` | `"apply_criteria"`), garantindo a exclusão total de qualquer texto da mensagem.

### Gatilhos de Interação do Chatbot (`CHAT-01`)
- **D-05:** O evento `chatbot_open` será disparado a cada transição de fechado para aberto (`isOpen: false → true`) no `ChatPanel` com `trigger_location: "floating_launcher"`.
- **D-06:** O evento `chatbot_job_click` será disparado ao clicar em qualquer card de vaga dentro do chat (`ChatResultItem`), enviando `job_id`, `job_title`, `city` e `match_bucket` (`"exact"` | `"approximate"` | `"alternative"`). Ao abrir o modal `JobDetailDialog`, o evento `job_view` canônico da Fase 48 é disparado com `source_type: "chatbot"`.
- **D-07:** O evento `chatbot_no_results` será disparado quando `total === 0` (zero resultados retornados no total), acompanhado de `has_relaxations` (booleano se há sugestões de relaxamento leave-one-out) e `has_alternatives` (booleano se há vagas alternativas recomendadas), sem texto do prompt.
- **D-08:** Será criado o evento `chatbot_apply_to_board` para mensurar quando o visitante clica em "Ver no board" / `handleApplyToBoard` (com `applied_filters_count`), e alterações de filtros por chips serão registradas com `action_type: "apply_criteria"` em `chatbot_message_sent`.

### Preservação e Atribuição UTM (`CHAT-02`)
- **D-09:** Os parâmetros UTM da URL inicial (`utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`) serão capturados e armazenados em `sessionStorage` (chave `nqu_utm_params`), mantendo a atribuição durante toda a visita na aba sem persistir cookies desnecessários nem cruzar sessões de abas (compatibilidade LGPD).
- **D-10:** A captura de UTMs será feita por ingestão passiva na hidratação do `AnalyticsProvider` (Client Component), preservando 100% dos links internos (`router.push`, `buildBoardHref`, paginação, filtros, modais) completamente limpos de query strings UTM, prevenindo auto-referrals artificiais no GA4.
- **D-11:** Os parâmetros UTM armazenados serão disponibilizados via helper `getStoredUtmParams()` para enriquecimento de contexto da sessão no `dataLayer` e envio nos eventos principais do board e do chatbot, permitindo cruzamento de campanhas no Looker Studio.
- **D-12:** A atribuição de campanha na sessão utilizará o modelo **last-touch**: se uma nova navegação na mesma aba contiver novos parâmetros UTM válidos, o `sessionStorage` é atualizado com a campanha mais recente.

### Padronização e Taxonomia de Campanhas (`CHAT-02`)
- **D-13:** A taxonomia dos parâmetros UTM adotará convenção estrita em minúsculas (kebab-case com hífens), com normalização automática (`toLowerCase()`) na leitura no cliente (ex.: `utm_source=instagram`, `utm_medium=social-post`, `utm_campaign=vagas-sp`, `utm_source=facebook&utm_medium=social-page`, `utm_source=whatsapp&utm_medium=chat-group`, `utm_source=google&utm_medium=cpc`).
- **D-14:** Todos os valores de UTM passarão obrigatoriamente pela sanitização via `sanitizer.ts` antes de persistir no `sessionStorage` ou expor ao `dataLayer` (removendo e-mails, telefones, caracteres de controle e truncando em 100 caracteres por parâmetro).
- **D-15:** A taxonomia de campanhas e exemplos de URLs para Instagram (bio, feed, stories), Facebook (post, página), WhatsApp (grupos, listas) e Google (cpc, orgânico) serão documentados em uma seção dedicada em `docs/analytics-setup.md`.
- **D-16:** A captura inicial de UTMs será resiliente e direta via `window.location.search` na hidratação do cliente, garantindo funcionamento mesmo em links diretos de vaga (`?vaga=<id>`) ou rotas com hash antes de substituições no histórico.

### the agent's Discretion
- Nome exato dos tipos auxiliares e chaves de contrato em `frontend/lib/analytics/types.ts` para acomodar `exact_count`, `approximate_count`, `response_time_ms`, `action_type` e `chatbot_apply_to_board`.
- Organização do helper de gerenciamento de UTMs em `frontend/lib/analytics/utm.ts` ou similar.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Planejamento e Requisitos da Milestone v1.8
- `.planning/PROJECT.md` — Visão do EmpregaNoix, core value e constraints de stack
- `.planning/REQUIREMENTS.md` — Requisitos `CHAT-01`, `CHAT-02`
- `.planning/ROADMAP.md` — Objetivo e critérios de sucesso da Fase 49
- `docs/auditoria-v1.8.md` — Seções 3.3 e 6.2 (Pontos de injeção no chatbot e fluxo de UTMs)

### Camada Centralizada de Analytics (Fases 46, 47 e 48)
- `frontend/lib/analytics/types.ts` — Contratos de eventos de analytics
- `frontend/lib/analytics/service.ts` — `trackEvent` e `trackPageView` centralizados
- `frontend/lib/analytics/sanitizer.ts` — Sanitização de PII e limite de 100 caracteres
- `frontend/lib/analytics/provider.tsx` — Injeção global e rastreamento de rotas SPA
- `.planning/phases/48-instrumenta-o-comportamental-das-vagas-e-pesquisas/48-CONTEXT.md` — Decisões de `job_view`, `job_apply_click` e deduplicação

### Componentes do Chatbot Público (Pontos de Injeção)
- `frontend/components/board/chat/ChatWidget.tsx` — Orquestrador do chat público (estado, `chatSearch`, `handleApplyToBoard`, `runSend`, `handleLoadMore`, `runCriteriaAction`)
- `frontend/components/board/chat/ChatLauncher.tsx` — Botão flutuante de abertura do chat
- `frontend/components/board/chat/ChatPanel.tsx` — Painel do chat (`isOpen`, fechar, chips)
- `frontend/components/board/chat/ChatThread.tsx` — Lista de turnos da conversa
- `frontend/components/board/chat/ChatComposer.tsx` — Campo de input e envio de mensagem
- `frontend/components/board/chat/ChatResultItem.tsx` — Card de vaga no chat (`onOpen`)
- `frontend/lib/api.ts` — Chamadas `chatSearch()` e `getChatSearchStatus()`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/lib/analytics/service.ts` (`trackEvent`) — Aplica sanitização, verifica Consent Mode v2, bloqueia tráfego admin/dev e faz log `[Analytics]` em ambiente de desenvolvimento.
- `frontend/lib/analytics/sanitizer.ts` — Trunca em 100 caracteres, remove e-mails, telefones BR e caracteres especiais.
- `frontend/lib/analytics/types.ts` — Já possui tipos iniciais para `ChatbotOpenParams`, `ChatbotMessageSentParams`, `ChatbotResultsReturnedParams`, `ChatbotJobClickParams`, `ChatbotNoResultsParams`, `ChatbotErrorParams`.

### Established Patterns
- `ChatWidget.tsx` orquestra a máquina de estados do chat, requisições para `chatSearch()`, histórico de `turns`, paginação de resultados e filtro por chips.
- Interações no chat reutilizam o `JobDetailDialog` canônico para exibição da vaga ao clicar no `ChatResultItem`.

### Integration Points
- `frontend/components/board/chat/ChatWidget.tsx` — Disparo de `chatbot_open`, `chatbot_message_sent`, `chatbot_results_returned`, `chatbot_job_click`, `chatbot_no_results`, `chatbot_error` e `chatbot_apply_to_board` com medição de latência `performance.now()`.
- `frontend/lib/analytics/provider.tsx` — Ingestão de parâmetros UTM da URL via `window.location.search` no `useEffect` de inicialização e persistência no `sessionStorage`.
- `frontend/lib/analytics/types.ts` — Extensão das interfaces de parâmetros do chatbot e adição de `chatbot_apply_to_board`.
- `docs/analytics-setup.md` — Documentação das URLs de exemplo para Instagram, Facebook, WhatsApp e Google.

</code_context>

<specifics>
## Specific Ideas

- Garantir que NENHUMA mensagem digitada pelo usuário seja gravada no `sessionStorage`, enviada ao `dataLayer` ou registrada nos eventos de analytics.
- Garantir que links internos e navegações SPA nunca anexem parâmetros UTM na URL.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 49-Instrumentação do Chatbot Público e Campanhas UTM*
*Context gathered: 2026-12-12*