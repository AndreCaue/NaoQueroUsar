# Phase 39: Administrative Extraction Engine - Context

**Gathered:** 2026-12-03
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 39 entrega o **Administrative Extraction Engine** do milestone v1.7: evolução do pipeline admin de extração de vagas (colar texto WhatsApp/Telegram → extrair → revisar) para suportar grandes volumes e textos reais desestruturados, com processamento incremental e rastreabilidade.

**Escopo desta fase (ROADMAP):** remoção de limites artificiais de caracteres, multi-extração, pré-processamento de mensagens.

**Requisitos alvo desta fase:**
- **ADM-AI-01** — Remoção de limites artificiais de caracteres: aceitar grandes volumes; estimar tokens antes do envio; dividir em lotes inteligentes quando necessário; processamento incremental com controle de concorrência; preservação integral do conteúdo original; indicadores de progresso e cancelamento/reprocessamento de lotes com falhas.
- **ADM-AI-02** — Extração de múltiplas vagas: identificar vaga única/múltiplas independentes/anúncio com diversos cargos/mesma vaga em cidades diferentes/info complementar/vaga anterior/mensagens que não são vagas/anúncios duplicados/conteúdo incompleto ou ambíguo; cada vaga independente gera registro estruturado; informações compartilhadas associadas somente quando relação clara; nunca misturar informações de vagas diferentes.
- **ADM-AI-03** — Pré-processamento de mensagens: interpretar textos reais WhatsApp (emojis, caracteres especiais, formatação WA/Markdown, abreviações, erros ortográficos, quebras inconsistentes, timestamps/datas, remetentes, encaminhadas, telefones em formatos diferentes, links, ALL CAPS, repetição); limpeza remove ruído sem eliminar informação relevante; conteúdo original preservado para rastreabilidade.

**Fora de escopo nesta fase (fases posteriores do v1.7):** Structured Outputs/JSON Schema strict e política completa de não-alucinação (Phase 40 / ADM-AI-05,06,07), detecção de duplicidades em banco/similaridade completa e experiência admin avançada (Phase 41 / ADM-AI-08,09), chatbot de busca do usuário (Phases 42-43 / USR-AI-*), otimizações GROQ-* transversais completas exceto onde necessário para suportar ADM-AI-01.

</domain>

<decisions>
## Implementation Decisions

### Lotes, progresso e controle (ADM-AI-01)

- **D-01:** Adotar **job assíncrono + polling** para extrações grandes. Substituir/evoluir o fluxo síncrono atual (`POST /admin/extract`, timeout 180s, `ExtractForm` aguardando resposta) por um modelo de job persistido com status por lote, consultado por polling no frontend. Deve suportar progresso, cancelamento e reprocessamento de lotes com falha. *(SSE/streaming ao vivo foi considerado, mas descartado por maior complexidade de infra/proxy/timeouts.)*
- **D-02:** **Concorrência sequencial por job**. Processar 1 lote por vez dentro de um job, com delay configurável entre lotes (evolução do `EXTRACT_CHUNK_DELAY_SECONDS`). Não usar paralelismo de lotes no mesmo job nesta fase. Planejamento deve manter limite explícito de concorrência e respeito aos limites da Groq.
- **D-03:** **Salvar lotes OK, retry de lote falho**. Cada lote bem-sucedido é persistido incrementalmente; lotes com falha ficam marcados com erro pt-BR e podem ser reprocessados individualmente pelo admin. Isso evolui o comportamento atual de commit atômico por extração (D-03 no extractor atual) para semântica incremental por lote/job, sem perder trabalho já extraído.
- **D-04:** **Painel por lote na UI admin**. Mostrar lista de lotes com status (`pendente/rodando/ok/falhou/cancelado` ou equivalente), contagem extraída, erro pt-BR e ações **Cancelar job** / **Reprocessar lote falho**. Progresso agregado sozinho é insuficiente.

### Limites, batching e preservação do original (ADM-AI-01)

- **D-05:** **Sem limite rígido baixo de caracteres/entrada**. Remover cap pequeno fixo de uso; aceitar textos grandes, estimar tokens/custo e dividir em lotes. Manter apenas salvaguardas técnicas de infra/abuso (ex.: limite máximo de request/body/armazenamento configurável, proteção de custo/rate limit) com mensagem clara. `EXTRACT_MAX_TEXT_BYTES=262144` não deve permanecer como barreira arbitrária baixa para o caso de uso alvo.
- **D-06:** **Cap de vagas por extração/job alto e configurável**. Substituir o comportamento atual de `EXTRACT_MAX_JOBS=50` por teto alto configurável via env; acima do teto, avisar com orientação clara (novo envio/reprocessamento/continuação conforme desenho do job), sem perder conteúdo original.
- **D-07:** **Chunking por tokens + limites naturais**. Estimar tokens antes do envio (`len/4` ou heurística equivalente documentada) e dividir por orçamento de tokens, preferindo cortes em fronteiras naturais (linha em branco, separadores de mensagem/vaga, blocos) e evitando quebrar contatos/salários/blocos relevantes. Evolução do `chunk_text` atual, não substituição por segmentação frágil por vaga.
- **D-08:** **Salvar texto original integral no job de extração**. Persistir o conteúdo original completo no registro do job de extração; lotes devem referenciar slices/offsets/metadados necessários para auditoria e reprocessamento. `source_snippet` por vaga continua útil, mas não é suficiente para ADM-AI-01.

### Pré-processamento WhatsApp (ADM-AI-03)

- **D-09:** **Limpeza conservadora**. Remover/normalizar ruído estrutural óbvio: timestamps, IDs de remetente, marcadores "Mensagem encaminhada", quebras/espaços excessivos e formatação WhatsApp/Markdown básica. Manter emojis, links, telefones e conteúdo textual potencialmente relevante como estão, salvo normalizações explicitamente decididas abaixo. Limpeza não pode eliminar informação relevante.
- **D-10:** **Persistir original + pré-processado**. Além do texto original integral (D-08), salvar a versão pré-processada/normalizada usada na extração (ou equivalente por lote com rastreabilidade clara). Isso suporta auditoria, debug, grounding e reprocessamento fiel.
- **D-11:** **Remover repetição óbvia**. Deduplicar blocos idênticos/quase idênticos e remover marcadores de encaminhamento/repetição óbvios; manter qualquer bloco com potencial sinal de vaga para a LLM/classificação decidir. Não remover agressivamente conteúdo por heurística fraca.
- **D-12:** **Normalizar cópia enviada**. Na cópia pré-processada enviada à LLM, padronizar telefones/URLs/e-mails para formatos canônicos (ex.: telefone BR/E.164 quando aplicável, URL limpa), sem alterar o original armazenado. Campos estruturados continuam podendo ser normalizados no pós-processamento.

### Casos multi-vaga ambíguos (ADM-AI-02)

- **D-13:** **Mesma vaga em cidades diferentes = uma vaga por cidade**. Criar registros independentes por cidade, replicando campos compartilhados (cargo, empresa, contatos, requisitos, benefícios etc.) com rastreabilidade da mesma origem/lote/input. Compatível com schema atual (`Job.city` string única) e filtros/board existentes.
- **D-14:** **Complemento de vaga anterior: mesclar só se relação clara**. Se o texto trouxer informação complementar claramente referente à vaga anterior no mesmo input/bloco (ex.: "mesma vaga", "vaga acima", referência inequívoca), mesclar no registro da vaga anterior. Caso contrário, não misturar; criar item separado ou marcar `needs_review` conforme evidência.
- **D-15:** **Duplicados no mesmo texto: sinalizar, sem dedup DB**. Detectar duplicatas óbvias dentro do mesmo input e marcar como descartada/`needs_review` com motivo claro; **não** comparar com vagas já existentes no banco nesta fase. Comparação/similaridade em banco é escopo de ADM-AI-08 / Phase 41.
- **D-16:** **Não-vaga descartada; ambíguo/incompleto vai para revisão**. Mensagens claramente não-vaga são descartadas com motivo/snippet; conteúdo ambíguo/incompleto mas com sinal de vaga vira `needs_review` com razão específica. Nunca misturar informações de vagas diferentes.

### OpenCode's Discretion

- Formato exato do modelo de persistência do job assíncrono (tabelas/campos/índices), desde que suporte lotes, status, erros pt-BR, cancelamento, reprocessamento e rastreabilidade do original/pré-processado.
- Estratégia de polling (intervalo, backoff, endpoint shape) e detalhes visuais do painel por lote, desde que entreguem progresso, cancelamento e reprocessamento.
- Heurística concreta de fronteiras naturais no chunker (parágrafo, separador WhatsApp, marcadores de vaga), desde que respeite orçamento de tokens e não quebre blocos relevantes.
- Representação interna de offsets/slices por lote e vínculo entre lote, texto original e vagas geradas.
- Regras exatas de deduplicação "quase idêntica" dentro do mesmo input, desde que sejam conservadoras e auditáveis.
- Estratégia de normalização canônica de telefone/URL/e-mail na cópia enviada (bibliotecas/helpers), desde que original seja preservado e grounding/validação não piorem.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase / Product Scope

- `.planning/ROADMAP.md` — Phase 39 entry: "Administrative Extraction Engine - LLM character limit removal, multi-extraction, message preprocessing (5/5 plans)"; Phase 40/41 boundaries para evitar scope creep.
- `.planning/REQUIREMENTS.md` — ADM-AI-01, ADM-AI-02, ADM-AI-03 (escopo desta fase); ADM-AI-04..09, GROQ-*, INT-*, SEC-*, OBS-*, TST-* como contexto de restrições futuras.
- `.planning/PROJECT.md` — Core value, stack constraints, idioma pt-BR, operação admin único, LLM só para extração de parâmetros, decisões de auth/custos.
- `.planning/STATE.md` — Estado atual do milestone v1.7; usar com cautela pois contém inconsistências históricas, mas registra decisões recentes.

### Existing Extraction Pipeline (must understand before changing)

- `backend/app/services/extraction/extractor.py` — Orquestração atual: chunking, count pre-pass, grounding, D-05/D-06, caps, classificação save/needs_review/discard, `ExtractionResult`.
- `backend/app/services/extraction/chunking.py` — Chunker atual por orçamento de tokens com parágrafos/linhas/palavras; base para D-07.
- `backend/app/services/extraction/client.py` — Chamada Groq strict, delimiters anti-prompt-injection, retry 429, model fallback, `dead_models`.
- `backend/app/services/extraction/schema.py` — `EXTRACTION_JSON_SCHEMA`, `ExtractedJobRaw`, `ExtractionLLMOutput`, `JobCandidate`.
- `backend/app/services/extraction/grounding.py` — Grounding usado para anti-alucinação/validação de campos contra chunk.
- `backend/app/services/extraction/phones.py` — Normalização de telefone usada no pós-processamento.
- `backend/app/services/extraction/blocklist.py` — Limpeza/blocklist existente (`strip_blocked_terms`, `TERM_REMOVED_ALERT`).
- `backend/app/api/v1/extract.py` — Endpoint admin atual síncrono, validação de tamanho, timeout 504, commit atômico, social draft pós-commit, construção de alertas.
- `backend/app/schemas/extract.py` — Contratos de request/response/alerts do endpoint de extração.
- `backend/app/core/config.py` — Caps/timeouts/modelos atuais (`EXTRACT_MAX_TEXT_BYTES`, `EXTRACT_MAX_JOBS`, `EXTRACT_CHUNK_MAX_TOKENS`, `EXTRACT_CHUNK_DELAY_SECONDS`, `EXTRACT_TIMEOUT_SECONDS`, `GROQ_*`).
- `backend/app/crud/jobs.py` — Persistência de jobs extraídos (`bulk_create_pending` e fluxos relacionados).
- `backend/app/models/job.py` — Modelo `Job`, campos, status e colunas usadas pelo pipeline.
- `backend/app/db/session.py` — Sessão async SQLAlchemy / transações.

### Admin UI / UX

- `frontend/app/admin/paste/page.tsx` — Página admin de colagem/extração.
- `frontend/app/admin/paste/ExtractForm.tsx` — UX atual: textarea, submit síncrono, loading, resumo, alerts, descartadas, nova extração.
- `frontend/lib/api.ts` — Cliente `extractJobs` e tipos de summary usados pelo frontend.
- `frontend/lib/blocklist.ts` — Remoção client-side de termo bloqueado antes do envio.
- `frontend/app/admin/review/ReviewQueue.tsx` — Destino operacional das vagas `pending/needs_review` após extração.

### Codebase Guidance

- `.planning/codebase/` — Não há mapas de codebase nesta sessão; se forem gerados antes do planejamento, usar como complemento.
- `.planning/phases/01-phase-01/01-CONTEXT.md` — Contexto histórico antigo; útil apenas como referência de convenções iniciais, não como escopo atual de v1.7.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- `backend/app/services/extraction/extractor.py`: já possui orquestração de chunking, count pre-pass, grounding, classificação `save/save_needs_review/discard`, caps e alertas de divergência/truncamento. Evoluir para job assíncrono incremental preservando regras de grounding/classificação.
- `backend/app/services/extraction/chunking.py`: chunker determinístico por orçamento de tokens com fronteiras parágrafo/linha/palavra e invariantes de losslessness; base direta para D-07.
- `backend/app/services/extraction/client.py`: seam Groq com strict JSON schema, retry 429, fallback de modelo, `dead_models`, delimiters e sanitização anti-prompt-injection; reaproveitar no processamento por lote.
- `backend/app/api/v1/extract.py`: contrato atual do endpoint admin e mapeamento de `ExtractionResult` para summary/alerts; será ponto de migração para criação/consulta/cancelamento/reprocessamento de jobs.
- `frontend/app/admin/paste/ExtractForm.tsx`: fluxo atual de paste/submit/summary/erros; base para painel por lote com polling.
- `backend/app/models/job.py` e `backend/app/crud/jobs.py`: persistência de vagas extraídas e status `pending/needs_review/invalid`/etc.; podem exigir extensões para rastreabilidade de job/lote/origem.

### Established Patterns

- **LLM como extrator de parâmetros, não corpus**: Groq extrai dados estruturados; persistência/busca/regras permanecem determinísticas.
- **D-05 atual (extractor):** só título ausente/ungrounded ou ausência de ambos contatos descartam; outros defeitos viram `needs_review`. D-16 estende isso para "não-vaga" vs "ambíguo/incompleto".
- **D-06 atual (extractor):** cidade óbvia normaliza para whitelist canônica; fora da whitelist/remoto mantém raw e vira `needs_review` com razão pt-BR. Não alterar esse contrato silenciosamente.
- **Grounding contra chunk enviado**: campos críticos/menores são verificados contra o texto do chunk; qualquer pré-processamento deve preservar capacidade de grounding e rastreabilidade.
- **Alertas pt-BR acionáveis**: summary atual expõe divergência, truncamento, descartadas e overflow; novo modelo assíncrono deve manter clareza operacional.
- **Admin-only + JWT**: endpoints de extração ficam sob `/admin` com `require_admin`.

### Integration Points

- **API admin extração:** `backend/app/api/v1/extract.py` e router em `backend/app/api/v1/__init__.py` / `backend/app/main.py` (conforme wiring atual) para novos endpoints de job/lotes/polling/reprocessamento/cancelamento.
- **Persistência:** novos modelos/tabelas Alembic para extraction job/batch (nomes a definir no planejamento), vinculando texto original integral, texto pré-processado e resultados por lote.
- **Frontend admin paste:** `frontend/app/admin/paste/ExtractForm.tsx` + `frontend/lib/api.ts` para criar job, pollar status, cancelar e reprocessar.
- **Fila de revisão:** vagas salvas como `pending/needs_review` continuam aparecendo no fluxo existente de revisão (`frontend/app/admin/review/*`, `backend/app/api/v1/jobs.py`).
- **Config/env:** `backend/app/core/config.py` e `.env.example` para novos caps/configurações de job assíncrono, mantendo segredos fora do frontend.

</code_context>

<specifics>
## Specific Ideas

- O usuário quer suportar "grandes volumes de texto (múltiplas mensagens WhatsApp)" sem limite arbitrário pequeno; a UX atual de "Extraindo... isso pode levar até ~2 minutos" não escala para esse caso.
- Painel por lote deve dar controle operacional real: ver o que rodou, o que falhou, por quê, cancelar e reprocessar falhas.
- Preservar integralmente o original é requisito explícito; a cópia enviada à LLM pode ser normalizada, mas o original deve permanecer auditável.
- Casos ambíguos de multi-vaga devem ser tratados com cautela: "nunca misturar informações de vagas diferentes" é regra dura.

</specifics>

<deferred>
## Deferred Ideas

- **Dedup DB-wide / similaridade entre vagas existentes** — ADM-AI-08 / Phase 41. Na Fase 39, apenas sinalizar duplicados óbvios dentro do mesmo texto.
- **Structured Outputs completos + política rigorosa de não-alucinação/validação semântica centralizada** — ADM-AI-05/06/07 / Phase 40 (evoluir sem quebrar o que já existe).
- **Experiência admin avançada de edição/aprovação em massa e revisão rica** — ADM-AI-09 / Phase 41.
- **Busca conversacional do usuário, ranking, memória, ausência de resultados** — USR-AI-* / Phases 42-43.
- **Otimização transversal completa de rate limits/cotas/telemetria Groq** — GROQ-03/04/05, OBS-01, TST-01 em fases apropriadas; Fase 39 só implementa o controle mínimo necessário para ADM-AI-01.

</deferred>

---

*Phase: 39-administrative-extraction-engine*
*Context gathered: 2026-12-03*