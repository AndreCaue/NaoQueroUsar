# Phase 39: Administrative Extraction Engine - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-03
**Phase:** 39-administrative-extraction-engine
**Areas discussed:** Lotes e progresso UX, Limites de muitos jobs, Pré-processamento WhatsApp, Casos multi-vaga ambíguos

---

## Lotes e progresso UX

| Option | Description | Selected |
|--------|-------------|----------|
| Job assíncrono + polling | Cria job de extração persistido (status por lote), frontend faz polling; permite cancelar e reprocessar lote falho. Mais simples de operar em Vercel/Railway, mas UX atualiza por intervalo. | ✓ |
| SSE/streaming ao vivo | Endpoint retorna eventos de progresso (SSE/stream) por lote em tempo real; cancelamento/reprocessamento exigem canal/estado adicional. UX mais imediata, mas mais complexo em infra/proxy/timeouts. | |
| Você decide | Deixo a escolha de transporte/arquitetura para o planejamento, desde que atenda progresso, cancelamento e reprocessamento por lote. | |

**User's choice:** Job assíncrono + polling
**Notes:** Alinhado a ADM-AI-01 (progresso, cancelamento, reprocessamento de lotes com falha). Evolui o POST /admin/extract síncrono atual.

| Option | Description | Selected |
|--------|-------------|----------|
| Sequencial por job | Processa 1 lote por vez por job, com delay configurável entre lotes. Mais seguro para cota Groq/free tier e mais simples de depurar. | ✓ |
| Paralelismo limitado | Processa N lotes em paralelo (ex.: 2-3) com semáforo/rate control. Mais rápido em textos grandes, mas aumenta risco de 429 e complexidade de retry/cancelamento. | |
| Você decide | Planejamento define a estratégia, desde que haja limite explícito de concorrência e respeito aos limites da Groq. | |

**User's choice:** Sequencial por job
**Notes:** Mantém previsibilidade com rate limits Groq/free tier.

| Option | Description | Selected |
|--------|-------------|----------|
| Salvar ok, retry falho | Cada lote bem-sucedido é persistido incrementalmente; lotes com falha ficam marcados e o admin pode reprocessar só eles. Evita perder trabalho já extraído. | ✓ |
| Tudo ou nada por job | Se qualquer lote falhar, nada da extração é salvo; admin reprocessa o job inteiro. Mais simples de consistência, mas perde progresso em textos grandes. | |
| Você decide | Planejamento define a semântica de commit/retry, desde que lotes falhos possam ser reprocessados sem perder conteúdo original. | |

**User's choice:** Salvar ok, retry falho
**Notes:** Evolui D-03 atômico atual para semântica incremental por lote.

| Option | Description | Selected |
|--------|-------------|----------|
| Painel por lote | Lista lotes com status (pendente/rodando/ok/falhou/cancelado), contagem extraída, erro pt-BR e ações cancelar job / reprocessar lote falho. Mais controle e rastreabilidade. | ✓ |
| Progresso agregado | Barra/percentual geral + contadores totais, com apenas ações "Cancelar" e "Reprocessar falhas". Menos detalhe por lote, UI mais simples. | |
| Você decide | Planejamento define o nível de detalhe, desde que existam progresso, cancelamento e reprocessamento de falhas visíveis ao admin. | |

**User's choice:** Painel por lote
**Notes:** Controle operacional por lote explícito.

---

## Limites de muitos jobs

| Option | Description | Selected |
|--------|-------------|----------|
| Sem limite rígido baixo | Remover cap pequeno fixo; aceitar textos grandes, estimar tokens/custo e dividir em lotes. Manter apenas salvaguardas técnicas de infra (tamanho máximo de request/armazenamento) com mensagem clara. | ✓ |
| Cap alto configurável | Aumentar para um limite alto configurável por env (ex.: MBs), rejeitando acima disso com orientação de dividir. Mais previsível operacionalmente, mas ainda impõe teto. | |
| Você decide | Planejamento define a política de limite de entrada, desde que não haja limite arbitrário pequeno e haja salvaguardas contra abuso/custo. | |

**User's choice:** Sem limite rígido baixo
**Notes:** Responde diretamente a ADM-AI-01; manter apenas salvaguardas técnicas.

| Option | Description | Selected |
|--------|-------------|----------|
| Cap alto configurável | Aumentar bastante o teto (ex.: centenas) e torná-lo configurável por env; acima do teto, avisar e pedir novo envio/reprocessamento. Equilibra escala e proteção. | ✓ |
| Sem cap de vagas | Não impor limite fixo de vagas; processar todas as vagas detectadas em lotes. Depende só de salvaguardas de tempo/custo/rate limit. Maior flexibilidade, maior risco operacional. | |
| Manter 50 ajustável | Manter um cap conservador padrão (50) mas configurável. Mais seguro, pode exigir dividir textos grandes com frequência. | |

**User's choice:** Cap alto configurável
**Notes:** Substitui EXTRACT_MAX_JOBS=50 rígido por teto alto configurável.

| Option | Description | Selected |
|--------|-------------|----------|
| Chunking por tokens + limites naturais | Manter orçamento de tokens, mas preferir cortes em fronteiras naturais (linha em branco, separadores de mensagem/vaga) e evitar quebrar blocos de contato/salário. Evolução do chunker atual. | ✓ |
| Um lote por vaga detectada | Tentar segmentar vagas antes da LLM e enviar lotes por vaga/bloco. Pode reduzir mistura, mas depende de heurística prévia e falha em textos bagunçados. | |
| Você decide | Planejamento define a estratégia de batching inteligente, desde que estime tokens antes do envio e não quebre conteúdo relevante. | |

**User's choice:** Chunking por tokens + limites naturais
**Notes:** Evolução do chunk_text atual; preserva blocos relevantes.

| Option | Description | Selected |
|--------|-------------|----------|
| Salvar texto integral no job | Persistir o texto original completo no registro do job de extração (e lotes referenciam offsets/slices). Facilita reprocessar lote falho e auditoria. | ✓ |
| Salvar só slices por lote | Guardar apenas o trecho de cada lote e snippets por vaga, sem armazenar o texto integral em um único campo. Menos armazenamento, mas reconstituir/reprocessar pode ficar limitado. | |
| Você decide | Planejamento define a estratégia de preservação, desde que o conteúdo original possa ser recuperado para rastreabilidade e reprocessamento. | |

**User's choice:** Salvar texto integral no job
**Notes:** Atende ADM-AI-01 "preservação integral do conteúdo original".

---

## Pré-processamento WhatsApp

| Option | Description | Selected |
|--------|-------------|----------|
| Conservadora (Recommended) | Remover/normalizar ruído estrutural óbvio: timestamps, IDs de remetente, "Mensagem encaminhada", quebras/espacos excessivos, formatação WA básica. Manter emojis, links, telefones e conteúdo textual como estão para grounding. | ✓ |
| Agressiva normalizadora | Além da conservadora, normalizar emojis/símbolos, ALL CAPS, abreviações comuns e linhas repetidas antes da LLM. Pode melhorar extração, mas aumenta risco de alterar significado/grounding. | |
| Você decide | Planejamento define o pipeline de limpeza, desde que ruído óbvio saia, info relevante permaneça e o original seja preservado. | |

**User's choice:** Conservadora (Recommended)
**Notes:** Prioriza não perder informação relevante; original preservado.

| Option | Description | Selected |
|--------|-------------|----------|
| Original + pré-processado | Salvar texto original integral e também a versão pré-processada/normalizada usada na extração (ou por lote). Facilita auditoria, debug e reprocessamento fiel. | ✓ |
| Só original integral | Salvar apenas o original; pré-processamento é reaplicado quando necessário. Menos dados, mas reprocessamentos futuros podem divergir se as regras mudarem. | |
| Você decide | Planejamento define o que persistir, desde que o original seja preservado e haja rastreabilidade suficiente. | |

**User's choice:** Original + pré-processado
**Notes:** Suporta auditoria/grounding/debug.

| Option | Description | Selected |
|--------|-------------|----------|
| Remover repetição óbvia | Deduplicar blocos idênticos/quase idênticos e remover marcadores de encaminhamento/repetição óbvios; manter qualquer bloco com potencial sinal de vaga para a LLM decidir. | ✓ |
| Deixar para a LLM | Não remover blocos por heurística, além da limpeza conservadora já escolhida; a LLM classifica o que não é vaga. Menos risco de apagar algo útil, mais ruído/custo de tokens. | |
| Você decide | Planejamento define a política, desde que ruído óbvio não gere vagas falsas e conteúdo relevante não seja perdido. | |

**User's choice:** Remover repetição óbvia
**Notes:** Heurística conservadora; mantém blocos com potencial sinal de vaga.

| Option | Description | Selected |
|--------|-------------|----------|
| Normalizar cópia enviada | Na cópia pré-processada, padronizar telefones/URLs/e-mails para formatos canônicos (ex.: telefone E.164/BR, URL limpa), sem alterar o original armazenado. Ajuda a LLM e validação. | ✓ |
| Manter formato original | Não reformatar telefones/links no texto enviado; apenas extrair e normalizar nos campos estruturados. Menos transformação, mas LLM pode errar mais em formatos bagunçados. | |
| Você decide | Planejamento define, desde que contatos/links não sejam perdidos e o original permaneça preservado. | |

**User's choice:** Normalizar cópia enviada
**Notes:** Original preservado; cópia enviada à LLM pode ser canônica.

---

## Casos multi-vaga ambíguos

| Option | Description | Selected |
|--------|-------------|----------|
| Uma vaga por cidade | Criar registros independentes por cidade, replicando campos compartilhados (cargo, empresa, contatos, requisitos etc.) com rastreabilidade da mesma origem. Compatível com schema/filtros atuais. | ✓ |
| Manter uma vaga marcada | Criar uma única vaga com cidade principal e marcar como `needs_review`/observação indicando outras cidades. Evita duplicar cards, mas perde filtragem correta por cidade. | |
| Você decide | Planejamento define a representação, desde que não misture vagas diferentes e a cidade suportada fique correta para busca/filtro. | |

**User's choice:** Uma vaga por cidade
**Notes:** Compatível com Job.city único e filtros existentes.

| Option | Description | Selected |
|--------|-------------|----------|
| Mesclar se relação clara | Se a referência à vaga anterior for explícita no texto (ex.: "mesma vaga", "vaga acima"), mesclar no registro da vaga anterior; caso contrário, criar item separado/needs_review. | ✓ |
| Sempre item separado | Nunca mesclar automaticamente; criar registro/nota separada marcada para revisão quando detectar complemento. Mais seguro contra mistura, mas pode gerar mais trabalho manual. | |
| Você decide | Planejamento define a regra, desde que não misture vagas diferentes e preserve a relação clara quando existir. | |

**User's choice:** Mesclar se relação clara
**Notes:** Regra dura: nunca misturar informações de vagas diferentes.

| Option | Description | Selected |
|--------|-------------|----------|
| Sinalizar no texto, sem dedup DB | Detectar duplicatas óbvias dentro do mesmo input e marcar como descartada/needs_review com motivo; não comparar com vagas já existentes no banco (isso fica para Fase 41). | ✓ |
| Dedup completa já na 39 | Incluir comparação com banco e similaridade textual já na Fase 39. Mais completo, mas expande escopo para ADM-AI-08/Fase 41. | |
| Você decide | Planejamento define o limite, desde que o admin seja avisado sobre duplicados óbvios no texto sem antecipar toda a Fase 41. | |

**User's choice:** Sinalizar no texto, sem dedup DB
**Notes:** Limite de escopo explícito: ADM-AI-08/Phase 41 fica para depois.

| Option | Description | Selected |
|--------|-------------|----------|
| Descartar não-vaga; revisar ambíguo | Mensagens claramente não-vaga são descartadas com motivo/snippet; conteúdo ambíguo/incompleto mas com sinal de vaga vira `needs_review` com razão específica. | ✓ |
| Tudo vira needs_review | Não-vaga e ambíguo entram como `needs_review` para o admin decidir. Evita perda, mas polui a fila de revisão com lixo. | |
| Você decide | Planejamento define a classificação, desde que nunca misture vagas diferentes e o admin tenha motivo claro. | |

**User's choice:** Descartar não-vaga; revisar ambíguo
**Notes:** Mantém fila de revisão útil; descarta lixo com motivo/snippet.

---

## OpenCode's Discretion

Nenhuma área foi explicitamente delegada como "Você decide" pelo usuário; todas as escolhas foram concretas. Detalhes de implementação (schema DB exato, shape de endpoints, intervalo de polling, heurísticas de fronteira/dedup quase idêntica) ficam a critério do planejamento desde que respeitem as decisões D-01..D-16.

## Deferred Ideas

- Dedup DB-wide/similaridade contra vagas existentes (ADM-AI-08 / Phase 41).
- Structured Outputs completos e política rigorosa de não-alucinação/validação semântica (ADM-AI-05/06/07 / Phase 40).
- Experiência admin avançada de edição/aprovação em massa (ADM-AI-09 / Phase 41).
- Busca conversacional do usuário (USR-AI-* / Phases 42-43).
- Otimização transversal completa Groq/observabilidade/testes (GROQ-03/04/05, OBS-01, TST-01).