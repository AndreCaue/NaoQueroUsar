# Phase 43: Search Enhancement, Memory & No-Results - Context

**Gathered:** 2026-12-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Evoluir a busca conversacional pública (construída sobre a fundação da Fase 42) para entregar:
1. **Memória conversacional multi-turn** (`USR-AI-06`): manter, refinar, remover ou resetar critérios estruturados ao longo da conversa, com isolamento por sessão/aba e sem depender do envio de histórico ilimitado à Groq.
2. **Tratamento completo de ausência de resultados** (`USR-AI-07`): diagnosticar critérios restritivos com base em dados reais do banco, sugerir relaxamentos guiados com contagens reais e exibir alternativas claramente rotuladas sem inventar vagas nem remover filtros silenciosamente.
3. **Respostas fundamentadas e consultas/comparações sobre vagas exibidas** (`USR-AI-08`, `USR-AI-09`): responder perguntas específicas e comparações sobre vagas já recuperadas usando exclusivamente dados reais revalidados no backend, mantendo a proteção de contato (revelação no modal da vaga).
4. **Evolução híbrida de busca** (parte restante de `USR-AI-04`): expandir sinônimos/famílias profissionais e similaridade textual nativa gratuita (Postgres `pg_trgm`/fuzzy com fallback seguro), diferenciando cargos equivalentes (`exact`) de cargos relacionados (`approximate`).

Fora desta fase: criação de serviços pagos ou banco vetorial externo, alteração do pipeline administrativo de extração (Fases 39-41/44), ou exposição direta de contatos brutos no payload do chat.

</domain>

<decisions>
## Implementation Decisions

### Memória conversacional e ciclo de sessão
- **D-01:** Estado estruturado no cliente + validação no backend (stateless no servidor). O `ChatWidget` envia no `POST /public/chat-search` os critérios ativos (`previous_criteria`) e os IDs das últimas vagas exibidas (`shown_job_ids`) em estrutura compacta; o backend valida, sanitiza e aplica regras de negócio sem exigir tabela de sessão ou Redis no tier gratuito.
- **D-02:** Classificação de operação de turno + merge determinístico no backend. A IA classifica a intenção do turno (`new_search`, `refine`, `remove_filter`, `reset`, `followup_question`) e extrai apenas o delta estruturado; o backend executa o merge determinístico (ex.: "esquece o salário" remove apenas o critério salarial; mudança de cargo/assunto sem conectivo de refinamento inicia nova busca).
- **D-03:** Interface com chips de filtros ativos removíveis (`×`) + botão "Nova pesquisa" no `ChatPanel`. O usuário visualiza os critérios atualmente em memória e pode remover filtros individuais ou limpar todo o contexto com 1 clique.
- **D-04:** Ciclo de vida no navegador via `sessionStorage` isolado por aba. Preserva histórico da conversa e filtros ativos ao fechar/reabrir o painel ou navegar/recarregar na mesma aba, mas isola entre abas e limpa ao fechar a aba (privacidade em dispositivos compartilhados).

### Ausência de resultados e relaxamento guiado
- **D-05:** Diagnóstico determinístico no backend por relaxamento controlado (leave-one-out). Quando `exact_total == 0`, o backend testa individualmente quais filtros ativos desbloqueiam vagas reais no banco e retorna apenas sugestões com contagem real (`> 0`).
- **D-06:** Mensagem explicativa clara + botões/chips clicáveis com contagem real na UI (ex.: `"Remover filtro de salário (4)"`, `"Incluir outras cidades (2)"`). Clicar no chip aplica o relaxamento na memória da conversa e executa a nova busca sem nunca remover filtros silenciosamente.
- **D-07:** Quando `exact_total == 0` e `approximate_total > 0`, abrir a resposta com aviso explícito explicando quais critérios impediram correspondência exata antes de exibir os chips de relaxamento e a seção `Aproximadas / dados não confirmados`.
- **D-08:** Quando `exact_total == 0` e `approximate_total == 0` (zero resultados totais), informar ausência total, apresentar os chips de relaxamento com contagem real que liberam vagas e exibir alternativas (ex.: outras cidades da whitelist ou mesmo cargo sem filtros extras) apenas em seção separada claramente rotulada como alternativa, preservando acesso à busca manual.

### Consultas sobre vagas e comparações (USR-AI-09)
- **D-09:** Para perguntas sobre vagas já exibidas ("Qual paga melhor?", "Qual o horário da segunda vaga?", "Compare as duas primeiras", "Mostre apenas as que possuem vale-transporte"), o backend reconsulta as vagas no banco por ID (`shown_job_ids`) — garantindo que apenas vagas ainda publicadas e não expiradas sejam usadas (`INT-AI-03`) — e executa ordenações, filtros e comparações de forma determinística no Python (sem enviar todas as descrições à Groq).
- **D-10:** Privacidade de contato mantida em perguntas de candidatura ("Como faço para me candidatar?"). Não expor telefone/WhatsApp/e-mail/link bruto no texto do chat; orientar o passo a passo e fornecer botão/link direto para abrir o modal da vaga (`?vaga=<id>`), onde o usuário clica em "Mostrar contato".
- **D-11:** Apresentação estruturada no chat: comparações de 2–3 vagas exibem resumo objetivo + bloco comparativo estruturado por atributos (salário, cidade, regime, benefícios, requisitos) com link para cada vaga; sub-filtros sobre vagas já listadas ("Quais ficam em Americana?", "Mostre só com VT") exibem os cards filtrados correspondentes.
- **D-12:** Transparência para dados ausentes em consultas/comparações: se um atributo perguntado (salário, horário, experiência) não estiver informado na vaga (`A combinar` ou ausente), declarar explicitamente que o dado não foi informado no anúncio, nunca inferindo nem ordenando dado ausente como confirmado.

### Busca híbrida e formato da resposta (USR-AI-04 / USR-AI-08)
- **D-13:** Evolução híbrida 100% gratuita: expandir o mapa versionado de sinônimos e famílias profissionais em `backend/app/services/search/config.py` e combinar com similaridade textual nativa do Postgres (`pg_trgm` / `similarity` + `unaccent`, com fallback determinístico em Python caso a extensão não esteja disponível no ambiente de teste/local) para tolerar erros de digitação e variações.
- **D-14:** Separação transparente de equivalência vs relação (`USR-AI-04`): sinônimos diretos/equivalentes (ex.: `"Aux. Administrativo"` ↔ `"Auxiliar Administrativo"`, `"Dev React"` ↔ `"Desenvolvedor Frontend"`) podem compor correspondência `exact` quando confirmarem os demais obrigatórios; cargos relacionados da mesma família ou matches apenas por similaridade fuzzy entram em `approximate` com motivo explícito (ex.: `"Cargo relacionado: Atendente de loja"`).
- **D-15:** Mensagem textual do assistente gerada de forma determinística no backend por templates pt-BR ricos usando exclusivamente dados reais recuperados (zero chamada extra à Groq, zero risco de alucinação e menor latência).
- **D-16:** Enriquecimento enxuto de `ChatResultItem.tsx`: manter layout mobile-first compacto exibindo cargo, empresa (quando informada), cidade, salário, até 2–3 benefícios/requisitos relevantes em destaque, motivos (`reasons_ptbr`) e link/ação para abrir os detalhes (`?vaga=<id>`), sem transformar o card em bloco longo de texto.

### the agent's Discretion
- Estrutura exata dos novos campos aditivos em `ChatSearchRequest`, `IntentContract` e `ChatSearchResponse` (preservando retrocompatibilidade com clientes da Fase 42).
- Limite máximo de `shown_job_ids` trafegados no contexto do turno (ex.: últimas 20–50 vagas do turno ativo) e heurística exata de desempate entre `refine` vs `new_search`.
- Thresholds numéricos da similaridade textual (`pg_trgm` / fallback fuzzy) e organização interna das famílias profissionais no `config.py`.
- Redação final das mensagens pt-BR determinísticas e layout responsivo do bloco comparativo de 2–3 vagas.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Escopo e requisitos (Phase 43)
- `.planning/ROADMAP.md` — Phase 43 goal/boundary ("Search Enhancement, Memory & No-Results — hybrid search, conversational memory, absence handling").
- `.planning/REQUIREMENTS.md` §"USR-AI-04" — Busca híbrida e relevância (sinônimos, famílias profissionais, similaridade textual, diferenciação de cargos relacionados).
- `.planning/REQUIREMENTS.md` §"USR-AI-06" — Memória conversacional (manter/adicionar/remover/alterar filtros, nova pesquisa, reset, isolamento).
- `.planning/REQUIREMENTS.md` §"USR-AI-07" — Ausência de resultados (sem invenção, sem remoção silenciosa, diagnóstico de restrições, sugestões e alternativas separadas).
- `.planning/REQUIREMENTS.md` §"USR-AI-08" — Respostas fundamentadas (dados reais, IDs reais, cards existentes, clareza e concisão).
- `.planning/REQUIREMENTS.md` §"USR-AI-09" — Consultas específicas e comparações sobre vagas anteriores.
- `.planning/REQUIREMENTS.md` §"INT-AI-01".."INT-AI-03", §"SEC-01", §"GROQ-01".."GROQ-04" — Guardrails de fonte única de verdade, prompt injection, preservação do tier gratuito e eficiência de tokens.

### Produto, estado e base da Fase 42
- `.planning/PROJECT.md` — Core value (vaga + contato sem cadastro), stack (Next.js 16 / FastAPI / Neon / Groq free), pt-BR, 4 cidades canônicas.
- `.planning/STATE.md` — Estado atual do projeto e decisões acumuladas.
- `.planning/phases/42-user-conversational-search-fundamental/42-CONTEXT.md` — Contrato estruturado de critérios, buckets `exact`/`approximate`, parser salarial e evolução aditiva da API/UI.

No external specs — requirements are fully captured in the decisions above and REQUIREMENTS.md.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/schemas/chat.py`: `ChatSearchRequest`, `ChatSearchResponse`, `ChatSearchResults`, `ChatSearchMatchItem`, `MatchMetadata` — base aditiva para receber contexto conversacional (`previous_criteria`, `shown_job_ids`) e retornar memória ativa, relaxamentos, mensagem fundamentada e comparações.
- `backend/app/services/intent/schema.py`, `parser.py`, `mapper.py`, `client.py`: pipeline de intenção com fallback seguro — estender para operação de turno (`refine`/`remove_filter`/`new_search`/`reset`/`followup_question`) e merge determinístico.
- `backend/app/services/search/config.py`, `matcher.py`, `ranker.py`, `salary.py`: motor determinístico de matching/ranking da Fase 42 — ponto central para expandir sinônimos/famílias, similaridade textual e diagnóstico leave-one-out.
- `backend/app/crud/jobs.py`: consultas publicadas e filtradas no Postgres — reutilizar para reconsulta por IDs ativos (`INT-AI-03`) e contagens de relaxamento.
- `frontend/components/board/chat/ChatWidget.tsx`, `ChatThread.tsx`, `ChatPanel.tsx`, `ChatInterpretation.tsx`, `ChatResultsList.tsx`, `ChatResultItem.tsx`: UI modular já integrada com `JobDetailDialog` (`?vaga=<id>`) e paginação por buckets.

### Established Patterns
- LLM interpreta intenção/delta; backend valida, consulta DB e calcula rankings/comparações de forma determinística.
- Evolução aditiva de contratos HTTP e TypeScript sem quebrar consumidores existentes.
- Contatos nunca são expostos no payload público do chat (`JobPublic`), apenas revelados client-side no modal da vaga.
- Degradação segura sem vazar detalhes internos em erros ou falhas de LLM.

### Integration Points
- `backend/app/api/v1/public.py` (`POST /public/chat-search`): orquestrar memória/delta, busca híbrida, diagnóstico de ausência de resultados e consultas/comparações sobre `shown_job_ids`.
- `backend/app/services/search/*` & `backend/app/services/intent/*`: lógica de turno, relaxamento, similaridade e comparação determinística.
- `frontend/lib/api.ts` & `frontend/components/board/chat/*`: persistência em `sessionStorage`, chips de filtros ativos removíveis, botões de relaxamento com contagem, bloco comparativo e enriquecimento compacto do `ChatResultItem`.

</code_context>

<specifics>
## Specific Ideas

- Exemplos-alvo de `USR-AI-06`: "Quero vagas administrativas em Americana" → "Apenas as que pagam acima de R$ 2.500" → "Pode incluir Nova Odessa também" → "Esquece a exigência de salário".
- Exemplos-alvo de `USR-AI-07`: "Não encontrei vagas administrativas em Americana com salário confirmado acima de R$ 3.000. Encontrei vagas administrativas com salário não informado..." + chips clicáveis com contagem real.
- Exemplos-alvo de `USR-AI-09`: "Qual dessas vagas paga melhor?", "Qual oferece mais benefícios?", "Alguma delas não exige experiência?", "Quais ficam em Americana?", "Qual é o horário da segunda vaga?", "Como faço para me candidatar?", "Compare as duas primeiras.", "Mostre apenas as que possuem vale-transporte".

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 43-search-enhancement-memory-no-results*
*Context gathered: 2026-12-06*
