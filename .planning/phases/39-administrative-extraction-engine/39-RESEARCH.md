# Phase 39: Administrative Extraction Engine - Research

**Researched:** 2026-12-04
**Domain:** Async admin extraction jobs (FastAPI + SQLAlchemy async + Groq structured extraction) for large WhatsApp/Telegram pastes
**Confidence:** MEDIUM

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
### Lotes, progresso e controle (ADM-AI-01)

- **D-01:** Adotar **job assA-ncrono + polling** para extraAA�es grandes. Substituir/evoluir o fluxo sA-ncrono atual (`POST /admin/extract`, timeout 180s, `ExtractForm` aguardando resposta) por um modelo de job persistido com status por lote, consultado por polling no frontend. Deve suportar progresso, cancelamento e reprocessamento de lotes com falha. *(SSE/streaming ao vivo foi considerado, mas descartado por maior complexidade de infra/proxy/timeouts.)*
- **D-02:** **ConcorrA�ncia sequencial por job**. Processar 1 lote por vez dentro de um job, com delay configurA�vel entre lotes (evoluAA�o do `EXTRACT_CHUNK_DELAY_SECONDS`). NA�o usar paralelismo de lotes no mesmo job nesta fase. Planejamento deve manter limite explA-cito de concorrA�ncia e respeito aos limites da Groq.
- **D-03:** **Salvar lotes OK, retry de lote falho**. Cada lote bem-sucedido Ac persistido incrementalmente; lotes com falha ficam marcados com erro pt-BR e podem ser reprocessados individualmente pelo admin. Isso evolui o comportamento atual de commit atA'mico por extraAA�o (D-03 no extractor atual) para semA�ntica incremental por lote/job, sem perder trabalho jA� extraA-do.
- **D-04:** **Painel por lote na UI admin**. Mostrar lista de lotes com status (`pendente/rodando/ok/falhou/cancelado` ou equivalente), contagem extraA-da, erro pt-BR e aAA�es **Cancelar job** / **Reprocessar lote falho**. Progresso agregado sozinho Ac insuficiente.

### Limites, batching e preservaAA�o do original (ADM-AI-01)

- **D-05:** **Sem limite rA-gido baixo de caracteres/entrada**. Remover cap pequeno fixo de uso; aceitar textos grandes, estimar tokens/custo e dividir em lotes. Manter apenas salvaguardas tAccnicas de infra/abuso (ex.: limite mA�ximo de request/body/armazenamento configurA�vel, proteAA�o de custo/rate limit) com mensagem clara. `EXTRACT_MAX_TEXT_BYTES=262144` nA�o deve permanecer como barreira arbitrA�ria baixa para o caso de uso alvo.
- **D-06:** **Cap de vagas por extraAA�o/job alto e configurA�vel**. Substituir o comportamento atual de `EXTRACT_MAX_JOBS=50` por teto alto configurA�vel via env; acima do teto, avisar com orientaAA�o clara (novo envio/reprocessamento/continuaAA�o conforme desenho do job), sem perder conteA�do original.
- **D-07:** **Chunking por tokens + limites naturais**. Estimar tokens antes do envio (`len/4` ou heurA-stica equivalente documentada) e dividir por orAamento de tokens, preferindo cortes em fronteiras naturais (linha em branco, separadores de mensagem/vaga, blocos) e evitando quebrar contatos/salA�rios/blocos relevantes. EvoluAA�o do `chunk_text` atual, nA�o substituiAA�o por segmentaAA�o frA�gil por vaga.
- **D-08:** **Salvar texto original integral no job de extraAA�o**. Persistir o conteA�do original completo no registro do job de extraAA�o; lotes devem referenciar slices/offsets/metadados necessA�rios para auditoria e reprocessamento. `source_snippet` por vaga continua A�til, mas nA�o Ac suficiente para ADM-AI-01.

### PrAc-processamento WhatsApp (ADM-AI-03)

- **D-09:** **Limpeza conservadora**. Remover/normalizar ruA-do estrutural A3bvio: timestamps, IDs de remetente, marcadores "Mensagem encaminhada", quebras/espaAos excessivos e formataAA�o WhatsApp/Markdown bA�sica. Manter emojis, links, telefones e conteA�do textual potencialmente relevante como estA�o, salvo normalizaAA�es explicitamente decididas abaixo. Limpeza nA�o pode eliminar informaAA�o relevante.
- **D-10:** **Persistir original + prAc-processado**. AlAcm do texto original integral (D-08), salvar a versA�o prAc-processada/normalizada usada na extraAA�o (ou equivalente por lote com rastreabilidade clara). Isso suporta auditoria, debug, grounding e reprocessamento fiel.
- **D-11:** **Remover repetiAA�o A3bvia**. Deduplicar blocos idA�nticos/quase idA�nticos e remover marcadores de encaminhamento/repetiAA�o A3bvios; manter qualquer bloco com potencial sinal de vaga para a LLM/classificaAA�o decidir. NA�o remover agressivamente conteA�do por heurA-stica fraca.
- **D-12:** **Normalizar cA3pia enviada**. Na cA3pia prAc-processada enviada A� LLM, padronizar telefones/URLs/e-mails para formatos canA'nicos (ex.: telefone BR/E.164 quando aplicA�vel, URL limpa), sem alterar o original armazenado. Campos estruturados continuam podendo ser normalizados no pA3s-processamento.

### Casos multi-vaga ambA-guos (ADM-AI-02)

- **D-13:** **Mesma vaga em cidades diferentes = uma vaga por cidade**. Criar registros independentes por cidade, replicando campos compartilhados (cargo, empresa, contatos, requisitos, benefA-cios etc.) com rastreabilidade da mesma origem/lote/input. CompatA-vel com schema atual (`Job.city` string A�nica) e filtros/board existentes.
- **D-14:** **Complemento de vaga anterior: mesclar sA3 se relaAA�o clara**. Se o texto trouxer informaAA�o complementar claramente referente A� vaga anterior no mesmo input/bloco (ex.: "mesma vaga", "vaga acima", referA�ncia inequA-voca), mesclar no registro da vaga anterior. Caso contrA�rio, nA�o misturar; criar item separado ou marcar `needs_review` conforme evidA�ncia.
- **D-15:** **Duplicados no mesmo texto: sinalizar, sem dedup DB**. Detectar duplicatas A3bvias dentro do mesmo input e marcar como descartada/`needs_review` com motivo claro; **nA�o** comparar com vagas jA� existentes no banco nesta fase. ComparaAA�o/similaridade em banco Ac escopo de ADM-AI-08 / Phase 41.
- **D-16:** **NA�o-vaga descartada; ambA-guo/incompleto vai para revisA�o**. Mensagens claramente nA�o-vaga sA�o descartadas com motivo/snippet; conteA�do ambA-guo/incompleto mas com sinal de vaga vira `needs_review` com razA�o especA-fica. Nunca misturar informaAA�es de vagas diferentes.

### OpenCode's Discretion

- Formato exato do modelo de persistA�ncia do job assA-ncrono (tabelas/campos/A-ndices), desde que suporte lotes, status, erros pt-BR, cancelamento, reprocessamento e rastreabilidade do original/prAc-processado.
- EstratAcgia de polling (intervalo, backoff, endpoint shape) e detalhes visuais do painel por lote, desde que entreguem progresso, cancelamento e reprocessamento.
- HeurA-stica concreta de fronteiras naturais no chunker (parA�grafo, separador WhatsApp, marcadores de vaga), desde que respeite orAamento de tokens e nA�o quebre blocos relevantes.
- RepresentaAA�o interna de offsets/slices por lote e vA-nculo entre lote, texto original e vagas geradas.
- Regras exatas de deduplicaAA�o "quase idA�ntica" dentro do mesmo input, desde que sejam conservadoras e auditA�veis.
- EstratAcgia de normalizaAA�o canA'nica de telefone/URL/e-mail na cA3pia enviada (bibliotecas/helpers), desde que original seja preservado e grounding/validaAA�o nA�o piorem.

### Deferred Ideas (OUT OF SCOPE)

- **Dedup DB-wide / similaridade entre vagas existentes** �?" ADM-AI-08 / Phase 41. Na Fase 39, apenas sinalizar duplicados A3bvios dentro do mesmo texto.
- **Structured Outputs completos + polA-tica rigorosa de nA�o-alucinaAA�o/validaAA�o semA�ntica centralizada** �?" ADM-AI-05/06/07 / Phase 40 (evoluir sem quebrar o que jA� existe).
- **ExperiA�ncia admin avanAada de ediAA�o/aprovaAA�o em massa e revisA�o rica** �?" ADM-AI-09 / Phase 41.
- **Busca conversacional do usuA�rio, ranking, memA3ria, ausA�ncia de resultados** �?" USR-AI-* / Phases 42-43.
- **OtimizaAA�o transversal completa de rate limits/cotas/telemetria Groq** �?" GROQ-03/04/05, OBS-01, TST-01 em fases apropriadas; Fase 39 sA3 implementa o controle mA-nimo necessA�rio para ADM-AI-01.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ADM-AI-01 | Remover limites artificiais de caracteres; aceitar grandes volumes; estimar tokens antes do envio; dividir em lotes inteligentes; processamento incremental com controle de concorrência; preservar conteúdo original integral; indicadores de progresso e cancelamento/reprocessamento de lotes com falhas. | Async extraction job + batch tables; token-budget chunking evolution; per-batch transactions/session factory; polling endpoints; cancel/retry semantics; original/preprocessed storage; configurable high technical caps. |
| ADM-AI-02 | Identificar vaga única/múltiplas independentes/anúncio com diversos cargos/mesma vaga em cidades diferentes/complemento de vaga anterior/não-vaga/duplicado no mesmo texto/incompleto ou ambíguo; cada vaga independente vira registro; associar compartilhado só com relação clara; nunca misturar vagas diferentes. | Prompt/schema guidance, post-processing classifier rules, D-13 split-by-city replication, D-14 conservative merge heuristic, D-15 same-input dedupe marker, D-16 discard vs needs_review routing; grounding preserved. |
| ADM-AI-03 | Pré-processar textos reais WhatsApp (emojis, formatação, timestamps/remetentes/encaminhadas, telefones/links/maiúsculas/repetição/quebras) com limpeza conservadora; remover ruído sem perder info relevante; preservar original para rastreabilidade. | New preprocessing module producing `normalized_text` + trace metadata; conservative line-noise removal, dedupe obvious repeats, canonicalize phone/url/email in LLM copy only; store original and preprocessed. |
</phase_requirements>

## Summary

Phase 39 evolves the existing synchronous admin extraction pipeline (`POST /api/v1/admin/extract` + `ExtractForm` waiting up to ~180s) into an async, auditable, batch-oriented engine. The current code is a good seam: `app/services/extraction/*` already provides delimiter-safe Groq calls, strict JSON schema parsing, token-budget chunking, grounding, D-05/D-06 classification, and DB-independent orchestration (`extract_jobs` returns `ExtractionResult`). The planner should preserve these seams and add a job/batch persistence + runner layer around them, rather than rewriting extraction logic.

The main architectural change is control flow and persistence semantics: today the endpoint does one in-request extraction and one atomic `bulk_create_pending` + `session.commit()` (all-or-nothing). D-01/D-03 require persisted job status, per-batch incremental commits, progress polling, cancel, and retry of failed batches. That means the runner must use fresh DB sessions per batch (`async_session_factory()` pattern, like the scheduler), never the request-scoped `Depends(get_session)` session after the response returns.

The main product-risk areas are (1) losing content/traceability when chunking/preprocessing large WhatsApp pastes, (2) mixing or dropping multi-vaga cases, and (3) operational failures (timeouts, 429s, model churn) during long jobs. The plan should treat original text as immutable evidence, make preprocessing/chunking lossless and conservative, keep Groq concurrency sequential per job, and make every batch outcome visible and reprocessable in pt-BR.

**Primary recommendation:** Add an `extraction_jobs` + `extraction_job_batches` (names discretionary) persisted workflow, run batches sequentially in a background asyncio task using per-batch DB sessions, reuse `chunk_text`/`call_extraction`/grounding/classifier, and move the admin UI to "create job -> poll status -> retry failed batch/cancel".

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Admin paste UX, progress panel, cancel/retry actions | Frontend (Next.js client component) | API | UI state/polling lives in `ExtractForm`/admin page; backend remains source of truth for job state. |
| Job creation/status/cancel/retry endpoints | API / Backend (FastAPI) | Database | Admin-only control plane; validates input, persists jobs, enforces auth. |
| Batch execution, Groq calls, pacing, retries | Backend service layer | Groq API | Existing `client.py`/`extractor.py` seams; sequential per-job orchestration is business/runtime logic. |
| Original/preprocessed text, batch status, extracted jobs | Database / Storage (Postgres/Neon) | Backend ORM | D-08/D-10/D-03 require durable traceability and incremental persistence. |
| WhatsApp normalization/dedupe heuristics | Backend deterministic service | — | Must be conservative/auditable; no LLM for cleanup decisions beyond extraction itself. |
| LLM structured extraction | External Groq API | Backend | Groq extracts parameters only; schema/grounding/DB rules remain deterministic. |

## Project Constraints (from AGENTS.md)

- Follow GSD workflow / do not make direct repo edits outside GSD flow unless explicitly asked. (Process constraint; this research output is the requested GSD artifact.)
- Stack fixed: Next.js 16 App Router + Tailwind; FastAPI; Neon Postgres; Groq free models (`openai/gpt-oss-20b` default, `openai/gpt-oss-120b` fallback); Turnstile; Vercel + Railway/Render. [VERIFIED: `./AGENTS.md`]
- pt-BR user-facing text, dark/minimal admin UI, admin-only single-master. [VERIFIED: `./AGENTS.md`]
- No paid services / keep free-tier-safe limits. [VERIFIED: `./AGENTS.md`, `./.planning/REQUIREMENTS.md`]

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard | Confidence |
|---------|---------|---------|--------------|------------|
| FastAPI | 0.143.0 (project stack) | Admin extraction endpoints (`/admin/extract*`) | Already used; async endpoints + dependency injection (`require_admin`, `get_session`). | HIGH |
| SQLAlchemy async ORM | 2.1.4 (project stack) | Job/batch persistence models, transactions | Existing models/CRUD use `Mapped`/`mapped_column` + `AsyncSession`. | HIGH |
| Alembic | 1.20.0 (project stack) | Migration for extraction job/batch tables | Existing migrations 0001-0010; async env imports models in `alembic/env.py`. | HIGH |
| asyncpg | 0.32.0 (project stack) | Neon/Postgres async driver | Already configured in `db/session.py` (`statement_cache_size=0`). | HIGH |
| Groq Python SDK (`groq`) | 1.7.0 (project stack) | Per-batch structured extraction calls | Existing seam in `services/extraction/client.py` with retry/fallback/strict schema. | HIGH |
| Pydantic v2 | 2.14.1 (project stack) | Request/response schemas and LLM output validation | Existing extraction schemas and API contracts. | HIGH |
| Next.js 16 + React 19 + TS | 16.4.0 / 19.3.0 / TS 7.0.2 (project stack) | Admin paste page polling UI | Existing admin UI; client component fits polling/state. | HIGH |

### Supporting
| Library | Version | Purpose | When to Use | Confidence |
|---------|---------|---------|-------------|------------|
| `asyncio` stdlib | Python stdlib | Background task, sequential batch loop, sleep/pacing, timeout | Launch job runner after job creation; enforce D-02 sequential batches and delay. | HIGH |
| `re`/`unicodedata` stdlib | Python stdlib | Conservative WhatsApp preprocessing, boundary detection | D-09/D-11/D-12 normalization without adding deps. | HIGH |
| `uuid`/`datetime` stdlib | Python stdlib | Job/batch IDs, timestamps | Persisted status/audit fields. | HIGH |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| In-process `asyncio.create_task` runner | APScheduler one-off jobs / external queue worker | APScheduler is already used for periodic expiry but adding one-off job orchestration is less explicit than a small runner service; external queue (Celery/Redis/RQ) is out of scope/costly for free-tier single-admin. |
| DB polling from frontend | SSE/WebSocket | D-01 explicitly chose polling over SSE/streaming due to infra/proxy/timeout complexity. |
| Heuristic token estimator (`len/4`) | Provider tokenizer/count endpoint | No tokenizer dependency in repo; heuristic is already used and sufficient for safe budgeting when paired with margins and existing TPM pacing. Count endpoint would add coupling/latency. [ASSUMED] |
| DB-backed job state | In-memory job dict | In-memory loses progress on restart and breaks audit/retry; conflicts with D-08/D-03. |

**Installation:** No new packages required for the planned scope.

```bash
# No new pip/npm packages expected.
# If planners choose a tokenizer later (not recommended for Phase 39), document justification first.
```

**Version verification:** Stack versions were read from `AGENTS.md` / `.planning/PROJECT.md` and current code manifests (`backend/requirements.txt`, `frontend/package.json` not re-read in this run). [ASSUMED] Runtime package versions match manifests in this environment.

## Architecture Patterns

### System Architecture Diagram

```text
Admin (browser /admin/paste)
  |
  | paste large text + submit
  v
ExtractForm.tsx (client)
  |  POST /api/v1/admin/extractions          (create job)
  |  GET  /api/v1/admin/extractions/{id}      (poll status + batches)
  |  POST /api/v1/admin/extractions/{id}/cancel
  |  POST /api/v1/admin/extractions/{id}/batches/{batch_id}/retry
  v
FastAPI admin extraction router  ------------------------------.
  | validates auth (require_admin)                            |
  | validates technical caps (bytes/jobs)                     |
  | stores original_text + normalized_text                   |
  | creates ExtractionJob + ExtractionBatches (queued)        |
  | launches background runner (asyncio.create_task)          |
  v                                                           |
ExtractionJobRunner (backend service, sequential per job)     |
  | for each batch in order:                                  |
  |   - open new AsyncSession (async_session_factory)          |
  |   - mark batch running / commit                            |
  |   - preprocess/resolve batch text (from stored offsets)    |
  |   - call_extraction(chunk)  --> Groq API (strict JSON)    |
  |   - ground + classify + D-13..D-16 post-rules             |
  |   - bulk insert extracted Job rows for this batch          |
  |   - mark batch ok/failed + counters / commit               |
  |   - sleep EXTRACT_CHUNK_DELAY_SECONDS                     |
  | stop early if cancel requested                             |
  v                                                           |
Postgres/Neon                                                 |
  - extraction_jobs (original, normalized, status, counters)  |
  - extraction_job_batches (order, offsets, status, error)    |
  - jobs (existing extracted vacancies: pending/needs_review) |
                                                              |
Admin review queue (/admin/review) <--------------------------'
  reads jobs.status pending/needs_review as today
```

### Recommended Project Structure

```text
backend/app/
├── api/v1/
│   └── extract.py                 # evolve to job endpoints (create/status/cancel/retry)
├── schemas/
│   └── extract.py                 # add job/batch response schemas; keep summary fields reusable
├── models/
│   ├── job.py                     # existing extracted vacancy
│   └── extraction_job.py          # NEW: ExtractionJob + ExtractionJobBatch (discretionary names)
├── crud/
│   ├── jobs.py                    # existing vacancy persistence
│   └── extraction_jobs.py         # NEW: create job/batches, status transitions, retry/cancel
├── services/extraction/
│   ├── client.py                  # keep Groq seam/retries/fallback
│   ├── chunking.py                # evolve boundaries (D-07) keeping losslessness
│   ├── preprocessing.py           # NEW: conservative WhatsApp cleanup + canonical copy (D-09..D-12)
│   ├── extractor.py               # reuse/refactor row processing; expose per-batch extraction helper
│   └── job_runner.py              # NEW: sequential async runner, per-batch commits, cancel/retry
frontend/
├── app/admin/paste/
│   ├── page.tsx
│   └── ExtractForm.tsx            # polling + batch panel + cancel/retry
└── lib/api.ts                     # typed extraction-job client functions
```

### Pattern 1: Async Job + Polling (D-01/D-04)
**What:** Create a persisted extraction job immediately, return job ID, process in background, poll for aggregate + per-batch status.
**When to use:** Any paste that may exceed current 180s sync budget or produce many batches.
**Example:**
```python
# Source: codebase pattern (FastAPI dependency + async session factory) [VERIFIED: backend/app/api/v1/extract.py, backend/app/db/session.py]
@router.post("/admin/extractions", response_model=ExtractionJobResponse)
async def create_extraction_job(payload: ExtractRequest, session: AsyncSession = Depends(get_session), _=Depends(require_admin)):
    job = await create_extraction_job_with_batches(session, payload.text, settings)
    await session.commit()
    asyncio.create_task(run_extraction_job(job.id))  # runner opens its own sessions
    return to_response(job)

@router.get("/admin/extractions/{job_id}", response_model=ExtractionJobResponse)
async def get_extraction_job(job_id: UUID, session: AsyncSession = Depends(get_session), _=Depends(require_admin)):
    return await load_job_with_batches(session, job_id)
```

### Pattern 2: Per-batch transaction with fresh session (D-03/D-02)
**What:** Runner processes one batch at a time; each batch uses a new session/transaction and commits its own outcome.
**When to use:** Long-running background work sharing asyncpg engine.
**Example:**
```python
# Source: scheduler/session pattern [VERIFIED: backend/app/core/scheduler.py, backend/app/db/session.py]
async def run_extraction_job(job_id: UUID) -> None:
    while True:
        async with async_session_factory() as session:
            batch = await claim_next_pending_batch(session, job_id)  # marks running + commit
            if batch is None:
                return
        try:
            result = await extract_batch(batch_text, settings)  # no DB session held
        except Exception as exc:
            async with async_session_factory() as session:
                await mark_batch_failed(session, batch.id, pt_br_error(exc))
                await session.commit()
            continue

        async with async_session_factory() as session:
            await bulk_create_pending(session, result.rows)
            await mark_batch_ok(session, batch.id, counters=...)
            await session.commit()
        await asyncio.sleep(settings.EXTRACT_CHUNK_DELAY_SECONDS)
```

### Pattern 3: Lossless preprocessing with dual text (D-08/D-09/D-10/D-12)
**What:** Keep `original_text` immutable; derive `normalized_text` for extraction and store it. Preprocessing removes obvious noise but never drops unknown content.
**When to use:** Before chunking/count pre-pass/LLM call.
**Example:**
```python
# Source: new pattern, aligned with existing blocklist seam [VERIFIED: backend/app/services/extraction/blocklist.py]
original = payload.text
normalized = preprocess_whatsapp_text(original)  # conservative cleanup + canonical phone/url/email in copy only
chunks = chunk_text(normalized, settings.EXTRACT_CHUNK_MAX_TOKENS)
# persist original + normalized + chunk offsets/snapshots for audit/retry
```

### Anti-Patterns to Avoid
- **Background task using request `AsyncSession`:** request session is closed/rolled back by dependency lifecycle; causes missing writes or closed-session errors.
- **One big transaction for whole job:** reintroduces current all-or-nothing failure and loses successful batches on late failure/timeout.
- **Preprocessing that mutates/deletes unknown lines aggressively:** violates D-09/D-03 traceability and can drop real vacancy data.
- **Parallel batch calls in same job:** violates D-02 and risks Groq free-tier 429 storms.
- **DB-wide dedupe in this phase:** violates scope boundary (ADM-AI-08 / Phase 41).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Strict LLM output parsing | Ad-hoc JSON regex/parser loops | Existing `call_extraction` + `ExtractionLLMOutput` + schema | Already handles fences, strict schema, validation retry, 429, dead models. [VERIFIED: `client.py`, `schema.py`] |
| DB migrations | Manual SQL files/scripts outside Alembic | Alembic revision in `backend/alembic/versions` | Project uses Alembic async env and model metadata imports. [VERIFIED: `alembic/env.py`, versions] |
| Prompt-injection delimiter escaping | New escaping scheme | `sanitize_untrusted` / `wrap_untrusted` | Existing WR-04 defense and tests; keep one source of truth. [VERIFIED: `client.py`] |
| Phone normalization | New phone parser | `normalize_phone` for validation and canonicalization rules already aligned to project | Existing BR/E.164 behavior and edge-case handling. [VERIFIED: `phones.py`] |
| Admin auth | Custom token checks per endpoint | `Depends(require_admin)` | Consistent 401 behavior. [VERIFIED: `deps.py`] |

**Key insight:** Phase 39 is mainly an orchestration/state/UX evolution around a working extraction core. Rewriting extraction primitives would increase regression risk and blur D-05/D-06 grounding behavior.

## Common Pitfalls

### Pitfall 1: Background runner uses closed request session
**What goes wrong:** Job is created but batches never persist, or intermittent `Session closed`/missing commits.
**Why it happens:** FastAPI dependency session is scoped to request; `asyncio.create_task` outlives it.
**How to avoid:** Runner opens `async_session_factory()` per batch/state transition; request handler only creates job and commits.
**Warning signs:** Tests pass only when calling runner directly; production job stays `queued/running` with no batch updates.

### Pitfall 2: "Incremental save" accidentally duplicates rows on retry
**What goes wrong:** Retrying a failed batch inserts the same vacancies again.
**Why it happens:** Batch retry reruns extraction after previous partial inserts.
**How to avoid:** Define batch outcome persistence atomically: insert rows + mark batch ok in same DB transaction. Only retry batches with no committed success; on retry, clear/rebuild only that batch's pending artifacts. Keep idempotency key per batch (job_id + batch_index + attempt).
**Warning signs:** Same `source_snippet`/title/city appears twice after retry.

### Pitfall 3: Preprocessing breaks grounding
**What goes wrong:** Grounding discards real fields because LLM saw normalized text but code grounds against raw chunk differently (or vice versa).
**Why it happens:** Mismatch between text sent to LLM, text stored for audit, and text used by grounding.
**How to avoid:** Make the normalized batch text the single source for count pre-pass, LLM call, and grounding for that batch; persist original separately; store offsets/mapping metadata.
**Warning signs:** Spike in `needs_review`/discard reasons like "não confere com o texto-fonte" on obvious fields.

### Pitfall 4: Aggressive dedupe removes real jobs
**What goes wrong:** Similar but distinct vacancies (same company, different role/city/shift) get dropped.
**Why it happens:** Dedupe based on loose hash/fuzzy text only.
**How to avoid:** D-11/D-15 only for identical/obvious-near-identical blocks in same input; prefer exact normalized-text hash + conservative similarity threshold and mark as needs_review/discarded with reason/snippet, never silent.
**Warning signs:** Multi-vacancy paste loses items after "cleanup".

### Pitfall 5: Cancel/retry races
**What goes wrong:** Canceled job keeps running; retried batch runs twice.
**Why it happens:** No status guard/locking.
**How to avoid:** State machine with allowed transitions (`queued->running->completed/partial/cancelled/failed`; `failed batch->queued/running` only). Claim batch with conditional update (`WHERE status='queued'`/`failed` and job not cancelled). Polling endpoint is read-only.
**Warning signs:** Two runners process same batch; cancelled job ends as completed.

### Pitfall 6: Groq rate-limit storms on big pastes
**What goes wrong:** Many 429s, long failures, poor progress.
**Why it happens:** Parallelism or missing pacing.
**How to avoid:** Keep D-02 sequential per job, reuse `EXTRACT_CHUNK_DELAY_SECONDS`, keep client bounded retries and `dead_models` shared inside job run. [VERIFIED: `client.py`, `config.py`]
**Warning signs:** Logs show burst of 429; multiple batches running simultaneously.

### Pitfall 7: Breaking current review queue contract
**What goes wrong:** Extracted jobs no longer appear in admin review as expected.
**Why it happens:** New statuses/fields or persistence path bypass `jobs` table.
**How to avoid:** Keep saving extracted vacancies into existing `jobs` table as `pending`/`needs_review` (or existing discard semantics); add traceability via job/batch IDs/metadata without replacing review flow.
**Warning signs:** Extraction job completes but `/admin/review` shows nothing.

## Code Examples

Verified patterns from codebase sources:

### Existing sync extraction endpoint (current behavior to evolve)
```python
# Source: backend/app/api/v1/extract.py [VERIFIED]
async with asyncio.timeout(settings.EXTRACT_TIMEOUT_SECONDS):
    result = await extract_jobs(cleaned_text, settings)
...
jobs = await bulk_create_pending(session, rows)
job_ids = [job.id for job in jobs]
await session.commit()
```

### Existing chunking contract (lossless, token-budget heuristic)
```python
# Source: backend/app/services/extraction/chunking.py [VERIFIED]
def estimate_tokens(text: str) -> int:
    return len(text) // 4

# chunks tile the input, paragraph boundaries preferred, no text dropped
chunks = chunk_text(text, settings.EXTRACT_CHUNK_MAX_TOKENS)
```

### Existing Groq seam (strict schema, 429 retry, fallback, dead models)
```python
# Source: backend/app/services/extraction/client.py [VERIFIED]
raw = await call_extraction(
    chunk, settings, client=client, sleep=sleep, dead_models=dead_models
)
# retries 429 with retry-after/backoff, marks model unavailable, sanitizes delimiters
```

### Existing per-batch/session ownership pattern for background work
```python
# Source: backend/app/core/scheduler.py [VERIFIED]
async with async_session_factory() as session:
    try:
        deleted = await delete_expired_jobs(session)
        await session.commit()
    except Exception:
        await session.rollback()
        raise
```

### Existing Alembic/model pattern
```python
# Source: backend/app/models/job.py, backend/alembic/env.py [VERIFIED]
class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    status: Mapped[JobStatus] = mapped_column(SAEnum(...), nullable=False, server_default=text("'pending'"))
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Synchronous `POST /admin/extract` waits for full result | Async extraction job + polling (D-01) | Phase 39 | Supports large pastes, progress, cancel/retry. |
| Whole extraction committed atomically (all-or-nothing) | Per-batch incremental persistence; failed batches retryable (D-03) | Phase 39 | Preserves successful work; requires idempotent batch commits. |
| Fixed small byte cap (`EXTRACT_MAX_TEXT_BYTES=262144`) and 50 jobs cap | High configurable technical safeguards; product no arbitrary small limit (D-05/D-06) | Phase 39 | Must update config, API validation, UI copy, and overflow messaging. |
| Chunk by token-budget/paragraph/line/word only | Token-budget + natural boundaries (WhatsApp/message/vaga separators) and avoid breaking contacts/blocks (D-07) | Phase 39 | Better recall/grounding on real WhatsApp pastes. |
| Source snippet only (`jobs.source_snippet`) | Original full text + preprocessed text + batch offsets/slices (D-08/D-10) | Phase 39 | Auditable and reprocessable extraction runs. |

**Deprecated/outdated:**
- `EXTRACT_TIMEOUT_SECONDS=180` as end-user sync UX contract: incompatible with big multi-batch jobs; keep only as per-call/per-batch technical timeout if useful. [VERIFIED: config/extract endpoint]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `asyncio.create_task` in FastAPI process is acceptable on target deploy (Railway/Render/local long-running process), and no external queue is required. | Architecture / Patterns | Tasks may be lost on process restart or unavailable in serverless runtimes; would need durable worker/cron claim loop. |
| A2 | Groq `openai/gpt-oss-20b/120b` context windows are comfortably above the current 3500-token chunk budget; exact model context limits were not re-verified via official docs in this run. | Batching / limits | Overly large prompt+schema+response could fail or truncate; keep conservative budget and make it configurable. |
| A3 | Project dependency versions in `AGENTS.md`/manifests match installed/runtime versions. | Standard Stack | Minor API mismatch risk; planner should avoid version-sensitive new features. |
| A4 | "Large text" can be stored as Postgres `TEXT` columns in Neon for admin-only volume without introducing object storage in this phase. | Storage | Very large pastes may bloat DB; may need size cap/compression/external storage later. |
| A5 | Existing Groq free-tier RPM/TPM constraints still make sequential 1-batch-at-a-time + delay the safe default. | Rate limits | Throughput may be too slow or still rate-limited; tune delays/budget but keep sequential invariant. |

## Open Questions (RESOLVED)

1. **Where should the job runner execute in production?** — RESOLVED
   - Decision: use in-process async runner (`asyncio.create_task`/FastAPI background seam) with DB-persisted job/batch state. For MVP/single-worker deploy this is sufficient.
   - Guardrail: add stale-`running` recovery (timeout/heartbeat or reclaim on create/status/retry) and atomic batch/job claim guards so crash/restart or duplicate runner start cannot double-process or strand batches.
   - Multi-worker note: if deployment becomes multi-worker, require single-runner claim/leader guard before enabling parallel workers.

2. **How to represent D-14 "complemento da vaga anterior" safely?** — RESOLVED
   - Decision: conservative deterministic rule only. Auto-merge complement only when explicit marker (`mesma vaga`, `vaga acima`, `complemento`, equivalent unequivocal marker) AND a safe target exists (in-batch previous candidate or minimal same-job previous-batch context passed explicitly).
   - Fallback: if marker exists but no safe target, route to `needs_review` with pt-BR reason like "possível complemento de vaga anterior sem referência inequívoca; revisar manualmente (D-14)". Never guess across unrelated jobs/batches.

3. **Should normalized text be stored once per job or per batch?** — RESOLVED
   - Decision: store original integral text on the extraction job plus normalized full text used for extraction (or equivalent auditable normalized snapshot), and store per-batch `input_text`/slice + offsets/metadata for traceability and retry.
   - Rationale: satisfies D-08/D-10, supports per-batch retry/review, and keeps audit trail clear without losing original.

4. **How should "cap de vagas por job alto" behave operationally?** — RESOLVED
   - Decision: enforce the configured high cap (`EXTRACT_MAX_JOBS`) as a hard ceiling, but never silently drop. When reached, set `cap_reached=true` and a pt-BR `warning_message` with actionable guidance (split remaining text and send a new extraction / adjust `EXTRACT_MAX_JOBS` if appropriate). Keep original text/batches for follow-up extraction.
   - UX/API: propagate cap-hit warning in job/batch response and render visibly in admin panel.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Backend runtime/tests | ✓ | 3.14.3 (`python --version`) | — |
| Node.js | Frontend build/tests | ✓ | v24.14.1 | — |
| npm | Frontend package scripts | ✓ | 11.12.1 | — |
| PostgreSQL tools (`psql`) | Manual DB inspection | ✗ | — | Use SQLAlchemy/Alembic/app scripts; Neon console |
| Docker | Local containerized DB/services | ✗ | — | Use configured Neon/SQLite-less project DB env; local python/node |
| Redis | Queue alternative | ✗ | — | Not needed; use in-process async runner + DB state (D-02) |
| Groq API key (`GROQ_API_KEY`) | Real LLM extraction | Unknown (not inspected) | — | Tests mock Groq; runtime returns pt-BR 503 when missing (existing behavior) |

**Missing dependencies with no fallback:**
- None for Phase 39 code planning. Real Groq credentials are needed only for live/manual extraction smoke.

**Missing dependencies with fallback:**
- `psql` missing: use Alembic/SQLAlchemy and existing test harness.
- Docker/Redis missing: no fallback needed because queue is out of scope.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 + pytest-asyncio (backend) |
| Config file | `backend/pyproject.toml` (`[tool.pytest.ini_options]`, `asyncio_mode = "auto"`) |
| Quick run command | `cd backend && pytest tests/test_extraction_core.py tests/test_extractor.py -q` |
| Full suite command | `cd backend && pytest -q` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ADM-AI-01 | Create extraction job for large text; returns job id/status (no sync full wait) | integration (API) | `cd backend && pytest tests/test_extract_api.py -q` | ❌ Wave 0 |
| ADM-AI-01 | Chunking splits large text by token budget + natural boundaries without losing content | unit | `cd backend && pytest tests/test_extraction_core.py -q` | ✅ (extend) |
| ADM-AI-01 | Per-batch incremental persistence: batch ok commits rows; failed batch marked retryable | integration/service | `cd backend && pytest tests/test_extraction_job_runner.py -q` | ❌ Wave 0 |
| ADM-AI-01 | Cancel stops next batches; retry reprocesses only failed batch | integration/service | `cd backend && pytest tests/test_extraction_job_runner.py -q` | ❌ Wave 0 |
| ADM-AI-02 | Multi-job text creates separate candidates; same vacancy in multiple cities becomes one record per city | unit/service | `cd backend && pytest tests/test_extractor.py -q` | ✅ (extend) |
| ADM-AI-02 | Same-input duplicate/no-job/ambiguous complement routed to discard/needs_review with pt-BR reason | unit/service | `cd backend && pytest tests/test_extractor.py -q` | ✅ (extend) |
| ADM-AI-03 | WhatsApp preprocessing strips obvious noise, preserves relevant content, dedupes obvious repeats | unit | `cd backend && pytest tests/test_extraction_preprocessing.py -q` | ❌ Wave 0 |
| ADM-AI-03 | Original text preserved and normalized copy stored/used for extraction | integration/service | `cd backend && pytest tests/test_extraction_job_runner.py -q` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && pytest tests/test_extraction_core.py tests/test_extractor.py -q`
- **Per wave merge:** `cd backend && pytest tests/test_extraction_core.py tests/test_extractor.py tests/test_extract_api.py tests/test_extraction_job_runner.py -q`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_extract_api.py` — covers ADM-AI-01 async job endpoints (create/status/cancel/retry), auth, pt-BR errors.
- [ ] `backend/tests/test_extraction_job_runner.py` — covers per-batch persistence, retry, cancel, sequential pacing seam.
- [ ] `backend/tests/test_extraction_preprocessing.py` — covers ADM-AI-03 conservative cleanup/dedupe/canonicalization.
- [ ] `backend/tests/conftest.py` fixtures for extraction job/batch tables cleanup (if new tables added).
- [ ] Frontend test setup absent (`frontend/package.json` has no test script) — manual smoke or add Vitest only if phase scope allows; otherwise document as manual verification.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | Existing admin JWT + `Depends(require_admin)` on all extraction job endpoints. |
| V3 Session Management | yes (light) | Existing token/sessionStorage admin guard; 401 redirects to login. |
| V4 Access Control | yes | Admin-only routes for create/cancel/retry/read extraction jobs; never expose original texts publicly. |
| V5 Input Validation | yes | Pydantic request schemas, technical max body/bytes/jobs caps, UUID path params, status transition guards, pt-BR validation errors. |
| V6 Cryptography | no new crypto | No new secrets/tokens; reuse existing JWT/Turnstile config. |
| V8 Data Protection | yes | Treat pasted text as sensitive operational data; avoid logging raw pasted content; store original only for admin audit. |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Prompt injection inside pasted WhatsApp text | Tampering / Elevation of privilege (LLM instruction) | Keep `START_DELIM/END_DELIM` + `sanitize_untrusted`; treat text as data only. [VERIFIED: `client.py`] |
| Unauthenticated job status/cancel/retry access | Elevation of privilege | `require_admin` on every endpoint; no public routes. [VERIFIED: `deps.py`] |
| Large input/resource exhaustion | Denial of service | Configurable technical caps, sequential batches, bounded 429 retries, no parallel batch fan-out. [VERIFIED: `config.py`, `client.py`] |
| Sensitive data leakage in logs/errors | Information disclosure | Do not log raw original_text/normalized_text; return pt-BR actionable errors without secrets or full content. |
| Race conditions on cancel/retry | Tampering | DB state-machine guards/conditional updates and per-batch idempotency. [ASSUMED design] |

## Sources

### Primary (HIGH confidence)
- `backend/app/services/extraction/extractor.py` — current orchestration, grounding, D-05/D-06 behavior, max-jobs cap, atomic-result assumptions.
- `backend/app/services/extraction/chunking.py` — token heuristic (`len//4`), lossless tiling, paragraph/line/word fallback.
- `backend/app/services/extraction/client.py` — Groq strict schema call, delimiter sanitization, 429 retry/backoff, fallback/dead models.
- `backend/app/services/extraction/schema.py` — `EXTRACTION_JSON_SCHEMA`, `ExtractedJobRaw`, provenance fields.
- `backend/app/services/extraction/grounding.py` — grounding normalization/containment.
- `backend/app/services/extraction/phones.py` — BR phone normalization.
- `backend/app/services/extraction/blocklist.py` — conservative term removal preserving rest of text.
- `backend/app/api/v1/extract.py` — current sync admin endpoint, byte cap, timeout 504, single commit.
- `backend/app/schemas/extract.py` — current request/summary/alert contracts.
- `backend/app/core/config.py` — extraction caps/timeouts/model settings.
- `backend/app/crud/jobs.py` — `bulk_create_pending` flush-only contract; review/public queries.
- `backend/app/models/job.py` — Job fields/status/constraints.
- `backend/app/db/session.py` — `async_session_factory` and request session pattern.
- `backend/app/core/scheduler.py` — background async work using fresh session per run.
- `backend/app/deps.py` — admin auth dependency.
- `backend/app/api/v1/router.py` / `backend/app/main.py` — router wiring/lifespan.
- `backend/alembic/env.py` + `backend/alembic/versions/0010_social_draft_readiness.py` — migration/model registration pattern.
- `frontend/app/admin/paste/ExtractForm.tsx` + `frontend/lib/api.ts` — current sync UX/API contract.
- `.planning/phases/39-administrative-extraction-engine/39-CONTEXT.md` — locked decisions D-01..D-16.
- `.planning/phases/39-administrative-extraction-engine/39-AI-SPEC.md` — system classification, guardrails, eval dimensions.
- `.planning/REQUIREMENTS.md` — ADM-AI-01..03 requirement text.
- `./AGENTS.md` — project constraints.

### Secondary (MEDIUM confidence)
- None added (no external docs fetched in this run).

### Tertiary (LOW confidence / needs validation)
- Groq model context-window specifics for `openai/gpt-oss-20b/120b` and production process model details (worker restarts/multi-worker) — not verified by official docs/runtime inspection.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - verified against project code and AGENTS/project constraints.
- Architecture: MEDIUM - grounded in current codebase patterns; async runner lifecycle needs deployment-fit validation.
- Pitfalls: HIGH - directly derived from current code contracts and locked D-01..D-16.

**Research date:** 2026-12-04
**Valid until:** 2026-12-11 (fast-moving phase decisions + LLM/provider behavior)
