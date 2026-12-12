# Phase 49: Instrumentação do Chatbot Público e Campanhas UTM - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-12
**Phase:** 49-Instrumentação do Chatbot Público e Campanhas UTM
**Areas discussed:** Métricas e Latência do Chatbot, Gatilhos de Interação do Chatbot, Preservação e Atribuição UTM, Padronização e Taxonomia de Campanhas

---

## Métricas e Latência do Chatbot

### Pergunta 1: Medição de latência da requisição do chatbot (`response_time_ms`)
| Option | Description | Selected |
|--------|-------------|----------|
| Medir no cliente a chamada | Medir no cliente o tempo total da chamada da API (Date.now() ou performance.now() em torno de chatSearch) e enviar response_time_ms em chatbot_results_returned e chatbot_error | ✓ |
| Medir apenas em caso de sucesso | Medir apenas em caso de sucesso (omitindo latência de chamadas com erro) | |
| Você decide | Adotar o padrão recomendado de performance.now() em milissegundos inteiros | |

**User's choice:** Medir no cliente o tempo total da chamada da API (Date.now() ou performance.now() em torno de chatSearch) e enviar response_time_ms em chatbot_results_returned e chatbot_error

### Pergunta 2: Métricas no evento `chatbot_results_returned`
| Option | Description | Selected |
|--------|-------------|----------|
| Detalhamento por buckets | Enviar results_count, exact_count, approximate_count e response_time_ms (ampliando ChatbotResultsReturnedParams para refletir os dois buckets do v1.7) | ✓ |
| Apenas total simples | Enviar apenas results_count e response_time_ms (mantendo o schema atual estrito) | |
| Você decide | Adotar o detalhamento com exact_count e approximate_count opcionais | |

**User's choice:** Enviar results_count, exact_count, approximate_count e response_time_ms (ampliando ChatbotResultsReturnedParams para refletir os dois buckets do v1.7)

### Pergunta 3: Registros no evento `chatbot_error`
| Option | Description | Selected |
|--------|-------------|----------|
| Categorias técnicas padronizadas | Categorias técnicas padronizadas e seguras (error_code como "429", "500", "network_error", "timeout", "disabled", stage: "request" \| "parsing" \| "network", response_time_ms; nunca enviar mensagens livres ou dados do erro) | ✓ |
| HTTP Status + texto sanitizado | Código HTTP + status texto sanitizado pelo sanitizer.ts | |
| Você decide | Adotar categorias técnicas restritas e seguras | |

**User's choice:** Categorias técnicas padronizadas e seguras (error_code como "429", "500", "network_error", "timeout", "disabled", stage: "request" \| "parsing" \| "network", response_time_ms; nunca enviar mensagens livres ou dados do erro)

### Pergunta 4: Registros no evento `chatbot_message_sent`
| Option | Description | Selected |
|--------|-------------|----------|
| Métricas contextuais estruturadas | Registrar message_length (caracteres), turn_number (número do turno), has_active_filters (booleano) e action_type ("new_message" \| "retry" \| "load_more" \| "apply_criteria"), com estrita exclusão de qualquer texto da mensagem | ✓ |
| Apenas tamanho e filtros | Registrar apenas message_length e has_filters simples | |
| Você decide | Usar métricas contextuais estruturadas mantendo estrita privacidade | |

**User's choice:** Registrar message_length (caracteres), turn_number (número do turno), has_active_filters (booleano) e action_type ("new_message" \| "retry" \| "load_more" \| "apply_criteria"), com estrita exclusão de qualquer texto da mensagem

---

## Gatilhos de Interação do Chatbot

### Pergunta 1: Disparo do evento `chatbot_open`
| Option | Description | Selected |
|--------|-------------|----------|
| A cada abertura do painel | Disparar a cada transição de fechado para aberto (isOpen: false → true) com trigger_location: "floating_launcher", mensurando todas as aberturas reais do painel | ✓ |
| Primeira abertura por aba | Disparar apenas na primeira abertura por sessão/aba (deduplicado em memória) | |
| Você decide | Disparar a cada abertura real do usuário | |

**User's choice:** Disparar a cada transição de fechado para aberto (isOpen: false → true) com trigger_location: "floating_launcher", mensurando todas as aberturas reais do painel

### Pergunta 2: Parâmetros e integração de `chatbot_job_click`
| Option | Description | Selected |
|--------|-------------|----------|
| Disparar chatbot_job_click + job_view | Disparar chatbot_job_click com job_id, job_title, city e match_bucket ("exact" \| "approximate" \| "alternative"), e ao abrir o modal disparar o job_view canônico com source_type: "chatbot" | ✓ |
| Disparar apenas chatbot_job_click | Disparar apenas chatbot_job_click (sem disparar job_view para evitar duplicidade de intenção) | |
| Você decide | Disparar chatbot_job_click no card do chat e job_view com source_type: "chatbot" no modal | |

**User's choice:** Disparar chatbot_job_click com job_id, job_title, city e match_bucket ("exact" \| "approximate" \| "alternative"), e ao abrir o modal disparar o job_view canônico com source_type: "chatbot"

### Pergunta 3: Critério para `chatbot_no_results`
| Option | Description | Selected |
|--------|-------------|----------|
| total === 0 com indicadores | Disparar quando total === 0 (nenhuma vaga retornada), acompanhado de has_relaxations (se há sugestões de relaxamento) e has_alternatives (se há vagas alternativas), sem texto de prompt | ✓ |
| exact_total === 0 | Disparar quando exact_total === 0 mesmo que haja aproximadas (sinalizando busca imperfeita) | |
| Você decide | Disparar quando total === 0 absoluto de resultados | |

**User's choice:** Disparar quando total === 0 (nenhuma vaga retornada), acompanhado de has_relaxations (se há sugestões de relaxamento) e has_alternatives (se há vagas alternativas), sem texto de prompt

### Pergunta 4: Interações de "Aplicar busca ao board" e filtros
| Option | Description | Selected |
|--------|-------------|----------|
| Adicionar chatbot_apply_to_board | Incluir evento chatbot_apply_to_board (mensurando a transição do chat para o board tradicional) e registrar alterações de filtros via action_type em chatbot_message_sent | ✓ |
| Manter estrito a CHAT-01 | Ficar estritamente nos 6 eventos previstos pelo requisito CHAT-01 (sem evento adicional de apply_to_board) | |
| Você decide | Incluir chatbot_apply_to_board opcional para mensurar conversão de uso | |

**User's choice:** Incluir evento chatbot_apply_to_board (mensurando a transição do chat para o board tradicional) e registrar alterações de filtros via action_type em chatbot_message_sent

---

## Preservação e Atribuição UTM

### Pergunta 1: Armazenamento dos parâmetros UTM
| Option | Description | Selected |
|--------|-------------|----------|
| sessionStorage (nqu_utm_params) | Armazenar em sessionStorage (ex: nqu_utm_params), mantendo a atribuição durante toda a visita na aba sem persistir cookies desnecessários ou cruzar sessões (alinhado à LGPD) | ✓ |
| Em memória | Armazenar apenas em memória no React state (perde parâmetros se o usuário der F5/recarregar a página) | |
| localStorage com TTL | Armazenar em localStorage com TTL de 30 dias (atribuição estendida) | |
| Você decide | Adotar sessionStorage para persistência da visita ativa | |

**User's choice:** Armazenar em sessionStorage (ex: nqu_utm_params), mantendo a atribuição durante toda a visita na aba sem persistir cookies desnecessários ou cruzar sessões (alinhado à LGPD)

### Pergunta 2: Proteção dos links internos contra poluição de UTM
| Option | Description | Selected |
|--------|-------------|----------|
| Ingestão passiva no AnalyticsProvider | Ingestão passiva no AnalyticsProvider: captura os parâmetros UTM da URL inicial, salva no sessionStorage e preserva todos os links internos (router, filtros, paginação, modais) 100% limpos de UTMs | ✓ |
| Sanitizador global de links | Sanitizador global de links no cliente (interceptor de cliques que remove parâmetros utm_* de links que apontam para o domínio local) | |
| Você decide | Ingestão passiva garantindo que nenhum helper de URL gere UTMs internas | |

**User's choice:** Ingestão passiva no AnalyticsProvider: captura os parâmetros UTM da URL inicial, salva no sessionStorage e preserva todos os links internos (router, filtros, paginação, modais) 100% limpos de UTMs

### Pergunta 3: Inclusão das UTMs em eventos customizados
| Option | Description | Selected |
|--------|-------------|----------|
| Injetar no dataLayer / helper | Expor parâmetros UTM armazenados como dados de contexto da sessão no dataLayer / eventos-chave via helper (getStoredUtmParams()), permitindo análises ricas no Looker Studio além da atribuição nativa do GA4 | ✓ |
| Atribuição nativa do GA4 apenas | Deixar a atribuição 100% nativa do GA4 através do page_view inicial com a URL de entrada, sem injetar campos UTM em eventos customizados | |
| Você decide | Disponibilizar helper getStoredUtmParams() e injetar nos eventos principais do board e chatbot | |

**User's choice:** Expor parâmetros UTM armazenados como dados de contexto da sessão no dataLayer / eventos-chave via helper (getStoredUtmParams()), permitindo análises ricas no Looker Studio além da atribuição nativa do GA4

### Pergunta 4: Tratamento de sobreposição de UTMs (First-touch vs Last-touch)
| Option | Description | Selected |
|--------|-------------|----------|
| Last-touch na sessão | Last-touch na sessão: se uma nova URL carregar novos parâmetros UTM válidos, atualiza o sessionStorage com a campanha mais recente (consistente com o modelo padrão do GA4) | ✓ |
| First-touch estrito | First-touch estrito: preserva sempre a primeira campanha de entrada na aba, ignorando UTMs subsequentes | |
| Você decide | Adotar o modelo last-touch por ser o padrão de mercado do Google Analytics | |

**User's choice:** Last-touch na sessão: se uma nova URL carregar novos parâmetros UTM válidos, atualiza o sessionStorage com a campanha mais recente (consistente com o modelo padrão do GA4)

---

## Padronização e Taxonomia de Campanhas

### Pergunta 1: Convenção de nomenclatura dos parâmetros UTM
| Option | Description | Selected |
|--------|-------------|----------|
| Kebab-case minúsculo estrito | Convenção estrita em minúsculas (lowercase com hífens/kebab-case) e normalização automática na ingestão do client (ex: utm_source=instagram, utm_medium=social-post, utm_campaign=vagas-sp, whatsapp/chat-group, google/cpc) | ✓ |
| Case-sensitive livre | Case-sensitive livre (preservar exatamente as maiúsculas/minúsculas digitadas ou configuradas na URL de entrada) | |
| Você decide | Adotar kebab-case minúsculo com normalização na leitura | |

**User's choice:** Convenção estrita em minúsculas (lowercase com hífens/kebab-case) e normalização automática na ingestão do client (ex: utm_source=instagram, utm_medium=social-post, utm_campaign=vagas-sp, whatsapp/chat-group, google/cpc)

### Pergunta 2: Sanitização dos parâmetros UTM
| Option | Description | Selected |
|--------|-------------|----------|
| Passar pelo sanitizer.ts | Passar todos os valores UTM pelo sanitizer.ts antes de persistir no sessionStorage ou expor ao dataLayer (removendo e-mails, telefones, caracteres de controle e truncando em 100 caracteres) | ✓ |
| Texto puro | Armazenar como texto puro sem sanitização específica e delegar o tratamento aos filtros nativos do GA4 | |
| Você decide | Aplicar sanitizer.ts em todos os campos UTM prevenindo vazamento de PII na raiz | |

**User's choice:** Passar todos os valores UTM pelo sanitizer.ts antes de persistir no sessionStorage ou expor ao dataLayer (removendo e-mails, telefones, caracteres de controle e truncando em 100 caracteres)

### Pergunta 3: Local de documentação da taxonomia
| Option | Description | Selected |
|--------|-------------|----------|
| Seção em docs/analytics-setup.md | Seção dedicada em docs/analytics-setup.md com tabela canônica de parâmetros para Instagram (bio, feed, stories), Facebook (post, página), WhatsApp (grupos, listas) e Google (cpc/busca) | ✓ |
| Documento separado em docs/campanhas-utm.md | Documento separado dedicado em docs/campanhas-utm.md exclusivo para a equipe de marketing/curadoria | |
| Você decide | Centralizar em docs/analytics-setup.md para manter toda a especificação de observabilidade em documento único | |

**User's choice:** Seção dedicada em docs/analytics-setup.md com tabela canônica de parâmetros para Instagram (bio, feed, stories), Facebook (post, página), WhatsApp (grupos, listas) e Google (cpc/busca)

### Pergunta 4: Resiliência na leitura inicial de UTMs
| Option | Description | Selected |
|--------|-------------|----------|
| window.location.search direto | Leitura direta e imediata de window.location.search na hidratação do AnalyticsProvider (Client Component), garantindo a captura dos parâmetros UTM mesmo em links diretos de vaga (?vaga=<id>) antes de qualquer substituição de histórico | ✓ |
| useSearchParams do Next.js apenas | Confiar exclusivamente no hook useSearchParams do Next.js (sujeito a limites de boundary/Suspense) | |
| Você decide | Adotar a leitura resiliente via window.location.search com fallback seguro | |

**User's choice:** Leitura direta e imediata de window.location.search na hidratação do AnalyticsProvider (Client Component), garantindo a captura dos parâmetros UTM mesmo em links diretos de vaga (?vaga=<id>) antes de qualquer substituição de histórico

---

## the agent's Discretion

- Nome das interfaces auxiliares em `frontend/lib/analytics/types.ts`.
- Organização do utilitário `frontend/lib/analytics/utm.ts`.

## Deferred Ideas

None — discussion stayed within phase scope.