# Phase 40: Structured Outputs and No-Hallucination Policy - Context

**Gathered:** 2026-12-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 40 entrega o endurecimento do pipeline de extração admin (Groq -> validação/normalização -> persistência) para vagas coladas em texto livre: saídas estruturadas previsíveis (JSON Schema/Structured Outputs), política de não-alucinação aplicada na prática, validação semântica antes de persistir e normalização salarial.

**Escopo desta fase (ROADMAP):** Structured Outputs and No-Hallucination Policy — JSON Schema, semantic validation, salary normalization.

**Requisitos alvo desta fase:**
- **ADM-AI-05** — Política de não-alucinação: nunca inventar salários, benefícios, empresas, contatos, requisitos, localizações ou regime de contratação; ausente vira `null`/estado equivalente; diferenciar confirmado/normalizado/ambíguo/ausente; associar campos críticos a trechos do texto quando possível; inferências marcadas como inferências (nunca como confirmadas pelo anunciante).
- **ADM-AI-06** — Structured Outputs e validação: JSON Schema Structured Outputs da Groq com strict mode; schema centralizado, validação em runtime, tipagem consistente, tratamento de respostas inválidas, tentativas limitadas de recuperação, validação monetária/contatos/enums/campos desconhecidos; usar bibliotecas já presentes no projeto; validar semanticamente antes da persistência mesmo com JSON estruturalmente correto.
- **ADM-AI-07 (recorte desta fase)** — Normalização salarial: normalizar salário para formato canônico legível preservando evidência/original quando necessário. A camada centralizada completa de normalização (cargos/benefícios/siglas/cidade além do que já existe) fica fora desta fase, exceto base reutilizável mínima que não expanda escopo.

**Fora de escopo nesta fase:** normalização semântica ampla de cargos/benefícios/siglas (ADM-AI-07 completo) além do salário; detecção de duplicidades e UX/admin avançada (Phase 41 / ADM-AI-08/09); busca conversacional do usuário (Phases 42-43 / USR-AI-*); otimizações Groq transversais completas (GROQ-*/OBS-*/TST-* além do necessário para suportar o contrato desta fase).

</domain>

<decisions>
## Implementation Decisions

### Normalização salarial (ADM-AI-07 recorte)

- **D-01:** **Saída canônica em texto.** Normalizar `salary` para formato padrão legível no próprio campo texto (ex.: "R$ 2.500,00", "R$ 2.000,00 a R$ 3.000,00", "A combinar"). Não criar campos numéricos/estruturados novos de salário nesta fase.
- **D-02:** **Salário ambíguo = normaliza + needs_review.** Casos como "até 2 mil", "a partir de R$ 1.800", "2k + comissão", "ganhos de até..." recebem normalização best-effort para texto canônico, mas a vaga é marcada `needs_review` com motivo explícito de ambiguidade salarial.
- **D-03:** **Escopo ADM-AI-07 limitado a salário na Fase 40.** Não expandir para normalização de cargos, siglas de benefícios (VT/VR/VA) ou camada completa de equivalências nesta fase. A implementação deve evitar acoplamento que impeça evolução futura, mas sem entregar essas normalizações agora.
- **D-04:** **Preservar original no metadado de extração/proveniência.** Quando houver normalização salarial, guardar o valor original em metadado de extração/proveniência (auditoria/rastreabilidade), sem poluir o contrato público. Não depender de novo campo público/admin visível; `source_snippet`/texto original continuam como evidência de apoio.

### Política de não-alucinação (ADM-AI-05)

- **D-05:** **Manifestação por regras + motivos (sem UI nova de confiança).** Manter modelo simples: campos não ancorados viram `null`/limpos/descartados/`needs_review` com motivos claros e acionáveis. Não criar sistema de confiança/proveniência por campo na UI admin nesta fase.
- **D-06:** **Inferência não explícita não é persistida como fato.** Campos inferidos sem evidência explícita no texto (ex.: senioridade, regime CLT/PJ, categoria, modalidade) não devem ser salvos como confirmados. Ficam ausentes (`null`) ou geram motivo/needs_review conforme criticidade; nunca apresentados como confirmados pelo anunciante.
- **D-07:** **Evidência mínima = grounding literal no trecho-fonte.** Para campos críticos (título, cidade, contatos, salário), a confirmação exige ancoragem no texto-fonte (match literal/normalizado equivalente conforme regra de grounding). Resolução de tensão com normalização salarial: primeiro comprovar evidência do salário no texto original (grounding), depois aplicar normalização canônica; a normalização é transformação pós-grounding, não invenção.
- **D-08:** **Ausente vs ambíguo tratados de forma diferente.** Ausente vira `null` (ou default já definido como "A combinar" para salário ausente, conforme regra existente) com motivo quando útil. Ambíguo/inconsistente vira `needs_review` com razão específica. Nunca inventar valor.

### Validação semântica antes de persistir (ADM-AI-06)

- **D-09:** **Contato inválido: limpar e aplicar D-05.** E-mail malformado ou telefone sem dígitos suficientes é tratado como contato inválido (`null`/limpo). Se restar outro contato válido, o fluxo segue (salvar/needs_review conforme demais regras). Se não restar nenhum contato válido, a vaga é descartada (regra D-05).
- **D-10:** **Salário: parse + plausibilidade.** Validar salários reconhecíveis (valor fixo, faixa, "a combinar") e sinalizar valores incoerentes (negativo, lixo, faixa invertida, "R$ 0" suspeito). Ambíguo/incoerente não deve ser salvo como confirmado silenciosamente; usar normalização best-effort + `needs_review` quando houver evidência, ou motivo claro.
- **D-11:** **Enums/whitelist: preservar raw útil + needs_review fora do contrato.** Valores fora de enum/whitelist suportado não são coagidos silenciosamente para valor "parecido". Preservar raw quando útil e marcar `needs_review` com motivo claro. Padrão já existente para cidade deve ser mantido.
- **D-12:** **Validação semântica centralizada no pipeline.** Concentrar normalização/validação semântica em camada/módulo central chamado pelo extractor antes da persistência (reutilizável por job runner/endpoint de extração). Usar Pydantic/helpers/bibliotecas já presentes no projeto; evitar regra espalhada.

### Contrato de saída/erro do LLM (ADM-AI-06)

- **D-13:** **Resposta inválida após retry de reparo = falha do lote.** Se o LLM continuar retornando JSON inválido/schema quebrado após tentativa limitada de correção, o lote falha com erro pt-BR acionável; lotes já concluídos permanecem salvos; admin pode reprocessar o lote. Não abortar o job inteiro por um lote inválido.
- **D-14:** **Schema strict simples; semântica fora do schema.** Manter JSON Schema focado em forma/tipos/required (compatível com strict mode) e colocar regras de negócio (whitelist, plausibilidade salarial, formato de contato, ambiguidade) na validação semântica pós-parse. Evitar restrições de schema que aumentem rejeição frágil sem ganho real.
- **D-15:** **0 vagas válidas com texto presente = lote OK com alerta.** Quando um lote não produzir vaga válida, tratar como concluído com alerta "nenhuma vaga válida identificada" e motivos/descartes quando disponíveis; preservar original/rastreabilidade. Não inventar vaga.
- **D-16:** **Rastreabilidade por motivos agregados.** Explicar ajustes/rejeições por motivos agregados por vaga/lote (padrão atual: "campo X não confere...", "cidade fora da whitelist...", ambiguidade salarial etc.). Não introduzir rastreio por campo persistido complexo nesta fase.

### OpenCode's Discretion

- Desenho exato da API interna do módulo central de normalização/validação (funções, dataclasses, ordem das regras), desde que seja centralizado, testável e reutilizável.
- Formato exato do metadado de proveniência salarial (chave/estrutura) e onde persistir dentro do contexto de extração/job, desde que preserve original + normalizado e não quebre contratos existentes.
- Heurística concreta de parsing/normalização salarial (faixa, "a partir de", "até", "mil/k", comissão) e limites de plausibilidade, desde que conservadora e com needs_review para ambiguidade.
- Regras exatas de validação de e-mail/telefone reutilizando helpers existentes (`email-validator`/Pydantic/normalização atual), sem afrouxar D-05.
- Texto exato das mensagens pt-BR de motivo/alerta, mantendo clareza operacional para o admin.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Escopo e produto
- `.planning/ROADMAP.md` §"Phase 40: Structured Outputs and No-Hallucination Policy" — objetivo/limite da fase; fases 41-43 como fronteira de escopo.
- `.planning/REQUIREMENTS.md` §"ADM-AI-05", §"ADM-AI-06", §"ADM-AI-07" — contrato normativo da fase (não-alucinação, structured outputs/validação, normalização).
- `.planning/PROJECT.md` §"Core Value", §"Constraints", §"Key Decisions" — pt-BR, stack (FastAPI/Pydantic/Groq), LLM apenas extrai parâmetros, site-first/sem invenção.

### Decisões anteriores a preservar
- `.planning/phases/39-administrative-extraction-engine/39-CONTEXT.md` — D-01..D-16 (job assíncrono por lotes, original/pré-processado preservados, D-05/D-06 comportamento, D-13..D-16 multi-vaga).
- `.planning/STATE.md` §"Accumulated Context / Decisions" — decisões recentes e guardrails operacionais.

### Pipeline de extração atual (código)
- `backend/app/services/extraction/schema.py` — JSON Schema strict atual (`EXTRACTION_JSON_SCHEMA`) e modelos Pydantic (`ExtractedJobRaw`, `ExtractionLLMOutput`, `JobCandidate`).
- `backend/app/services/extraction/client.py` — chamada Groq strict, delimiters anti-prompt-injection, retry 429, repair de schema inválido, fallback de modelo.
- `backend/app/services/extraction/grounding.py` — grounding literal normalizado (anti-alucinação) usado pelo extractor.
- `backend/app/services/extraction/extractor.py` — orquestração, classificação D-05/D-06, normalização de cidade, clipping, salário default "A combinar", motivos de needs_review/descartes.
- `backend/app/services/extraction/phones.py` — normalização de telefone.
- `backend/app/services/extraction/preprocess.py` — pré-processamento conservador (Phase 39) para referência de rastreabilidade.
- `backend/app/api/v1/extract.py` — endpoint/fluxo admin de extração e mapeamento de resultado/alertas.
- `backend/app/schemas/extract.py` — contratos de request/response da extração.
- `backend/app/models/job.py` e `backend/app/crud/jobs.py` — campos persistidos e pontos de escrita.

### UX/admin afetada indiretamente
- `frontend/app/admin/paste/ExtractForm.tsx` — exibe progresso/alertas/resultado da extração (motivos devem continuar claros em pt-BR).
- `frontend/lib/api.ts` — contrato cliente da extração.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/services/extraction/schema.py`: `EXTRACTION_JSON_SCHEMA` + Pydantic models já são a base de structured output strict; estender com cuidado para não fragilizar strict mode.
- `backend/app/services/extraction/grounding.py`: `normalize_for_grounding`/`is_grounded` já implementam a âncora anti-alucinação literal; base para D-07.
- `backend/app/services/extraction/extractor.py`: `_process_row`, `normalize_city`, `_clip`, classificação D-05/D-06 e razões pt-BR; ponto natural para plugar validação/normalização central sem quebrar semântica.
- `backend/app/services/extraction/client.py`: strict response_format + 1 repair attempt + fallback de modelo; já atende parte de ADM-AI-06.
- `backend/app/services/extraction/phones.py` e validação existente de e-mail/contato no pipeline: reaproveitar para D-09.
- `backend/app/schemas/job.py`: já usa Pydantic + validação de e-mail (`EmailStr`) no domínio de jobs; referência de biblioteca/padrão.

### Established Patterns
- **Grounding antes de aceitar campo crítico**: campos não ancorados são limpos/descartados/needs_review (D-05/T-02-05).
- **Cidade fora da whitelist não é coagida**: preserva raw e marca `needs_review` com razão pt-BR (D-06/D-12).
- **Salário ausente vira "A combinar"**: default atual no extractor; Phase 35 normalizou bordas de escrita.
- **LLM extrai parâmetros; regras de negócio são determinísticas**: não mover decisão de verdade para o prompt.
- **Falhas por lote/job assíncrono** (Phase 39): lote falho não destrói lotes OK.

### Integration Points
- `backend/app/services/extraction/extractor.py` — ponto principal para aplicar normalização salarial, validação semântica e motivos agregados antes de persistir.
- `backend/app/services/extraction/client.py` — contrato de strict schema/repair/fallback e classificação de erro pt-BR.
- `backend/app/services/extraction/*` (novo módulo central) — camada de normalização/validação semântica reutilizável.
- `backend/app/models/extraction_job.py` / metadados de lote/job — possível local para preservar original/normalizado de salário (conforme desenho do plano).
- `backend/tests/*extraction*` — suíte existente de extração/preprocess/grounding/schema; ampliar para casos ADM-AI-05/06/07.

</code_context>

<specifics>
## Specific Ideas

- Não reabrir decisões da Phase 39: job assíncrono por lotes, preservação integral do original, grounding, D-05/D-06, D-13..D-16.
- "Normalização salarial" nesta fase significa formato canônico legível + tratamento seguro de ambiguidade; não significa criar modelo numérico de remuneração.
- Para ambiguidade salarial, o usuário preferiu não perder o dado nem aceitar silenciosamente: normalizar best-effort e mandar para `needs_review` com motivo.

</specifics>

<deferred>
## Deferred Ideas

- **ADM-AI-07 completo (cargos/benefícios/siglas/cidade centralizados)** — ampliar além de salário em fase futura, com cuidado para não transformar cargos semelhantes em equivalentes.
- **Proveniência/confiança por campo na UI admin** — usuário escolheu regras+motivos nesta fase; UI de proveniência por campo fica para evolução futura.
- **Validação/normalização de novos enums (modalidade, regime, senioridade etc.)** — só quando esses campos entrarem no contrato/schema com produto definido (evitar inferência).
- **Rastreio detalhado por campo persistido** — além dos motivos agregados, apenas se houver necessidade operacional real.

</deferred>

---

*Phase: 40-structured-outputs-and-no-hallucination-policy*
*Context gathered: 2026-12-05*
