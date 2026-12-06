# Phase 42: User Conversational Search Fundamental - Research

**Researched:** 2026-12-06
**Domain:** Conversational job search (NL intent extraction, deterministic DB-grounded filtering, two-bucket matching, layered ranking, additive chat UI)
**Confidence:** HIGH

## User Constraints

> Copied verbatim from `.planning/phases/42-user-conversational-search-fundamental/42-CONTEXT.md`.

### Decisions

#### Critérios e filtros (contrato estruturado)
- **D-01:** Critérios não estruturados no schema (salário, modalidade, regime, experiência, jornada, benefícios) são aplicados por regras determinísticas no backend. O LLM apenas interpreta a intenção; o backend valida e decide filtros/operadores permitidos. Sem SQL gerado pelo LLM.
- **D-02:** Conjunto de primeira classe na Fase 42: `q`/cargo-termos, cidade(s) na whitelist canônica, salário (min/max/`acima de`/`a partir de`) por parse, regime (CLT/PJ/estágio/temporário/outro), modalidade (presencial/híbrido; remoto apenas sinalizado como fora da cobertura), experiência (`sem experiência` / exige experiência) e benefícios-chave explícitos (VT/VR/VA/plano saúde/odonto). Jornada/escolaridade/CNH/bairro/região ficam como sinal textual aproximado (não filtro duro determinístico de exclusão/obrigatoriedade forte).
- **D-03:** Salário usa parse conservador com evidência. Formatos aceitos: valores explícitos (R$ 1.800, 2.500,00, 2,5 mil/2.5k, faixa 2000-3000). Comparar só com número confiável. `A combinar`/ausente/ambíguo = desconhecido. Semântica: `acima de X` = `> X`; `a partir de X` = `>= X` (conforme USR-AI-02).
- **D-04:** Alternativas no mesmo campo usam OR; campos diferentes usam AND. Ex.: "Americana, mas também aceito Santa Bárbara" ou "CLT ou PJ" = OR dentro do campo. Cidades continuam restritas à whitelist (Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré).

#### Obrigatório vs preferência vs exclusão vs desconhecido
- **D-05:** Requisito obrigatório só vira match exato quando confirmado no dado. Se obrigatório estiver ausente/ambíguo, a vaga não entra como exata; pode entrar como aproximada/"dado não confirmado" (sem afirmar compatibilidade). Violação explícita de requisito obrigatório não entra como correspondência exata. (Alinha USR-AI-05.)
- **D-06:** Classificação padrão: critério afirmado diretamente = obrigatório; `prefiro/se possível/seria bom` = preferência (ranking); `não quero/sem` (negação de atributo) = exclusão; `ou/pode ser` = alternativa. Seguir os exemplos de USR-AI-02.
- **D-07:** Exclusão remove vaga somente com evidência confirmada no texto/campo (ex.: menciona PJ/fim de semana). Sem evidência = desconhecido (não afirmar violação; tratamento conforme obrigatoriedade/ bucket aproximado). `Sem experiência` / `primeiro emprego` é critério positivo detectado por sinais textuais ("não exige experiência", "primeiro emprego", equivalentes).
- **D-08:** Resultados separados em dois buckets: `exact` (confirma obrigatórios) e `approximate` (não viola obrigatório explícito, mas tem dado desconhecido/preferência parcial relevante). Exatos primeiro; aproximados apenas em seção separada rotulada como aproximado/dado não confirmado. UX completa de ausência de resultados rica fica para Fase 43.

#### Match e ranking básico
- **D-09:** Correspondência da Fase 42 = normalização determinística (acento/caixa/pontuação), siglas comuns (VT/VR/VA/CLT/PJ), expressões salariais ("2 mil", "2k") e mapa pequeno versionado de sinônimos/famílias críticas (ex.: caixa/atendente, React/frontend, estoque/logística, primeiro emprego/sem experiência). Sem embeddings/semântica. Busca híbrida/semântica ampla e expansão maior de sinônimos ficam para Fase 43 (USR-AI-04).
- **D-10:** Ranking determinístico por camadas: gate pré-ranking (obrigatórios confirmados; exclusões explícitas fora). Score por cargo/termo (peso maior), cidade confirmada, salário compatível, regime/modalidade/experiência, benefícios/preferências confirmadas, com recência como desempate. Sem porcentagem fake. Pesos/config versionados e testáveis.
- **D-11:** Preferências: confirmação soma pontos; desconhecido é neutro (não soma, não penaliza); conflito explícito reduz score mas não exclui, salvo quando o critério for obrigatório.
- **D-12:** Matching por campo quando o sinal tiver origem clara: salário em `salary`; benefícios em `benefits` (+ fallback textual controlado); regime/experiência/modalidade/jornada em `title/activities/requirements/benefits` conforme o sinal. `q` textual continua usando `search_text`. Estratégia determinística e auditável.

#### Contrato API e chat
- **D-13:** Evoluir `POST /public/chat-search` e o `IntentContract` atual de forma aditiva/compatível (preservar `applied_params.q/city/sort` e `results` existentes). Adicionar campos opcionais para critérios estruturados, classificação exato/aproximado e metadados de match. Não quebrar `ChatWidget/Panel/Composer` atuais.
- **D-14:** UI da Fase 42 mostra interpretação (aplicado/ignorado/aproximado + motivo) e resultados em duas seções: "Correspondências exatas" e "Aproximadas / dados não confirmados" (quando houver). Mobile-first, sem fluxo multi-turn/memória/comparação (Fase 43).
- **D-15:** API expõe metadados estruturados de match por item (critérios confirmados/aproximados/desconhecidos, motivos/códigos). Sem dados sensíveis/contato. Facilita testes e prepara USR-AI-08.
- **D-16:** Localização fora da cobertura segue regra atual: cidade fora da whitelist ou "remoto"/"perto de casa" (sem cidade suportada explícita) não viram filtro aplicado; interpretação marca ignorado/fora da cobertura com mensagem clara. Busca segue com demais critérios válidos. Não inferir cobertura regional.

### Claude's Discretion
- Formato interno exato do schema de critérios/operadores (nomes de campos/códigos), desde que cubra D-01..D-08 e seja validado no backend.
- Implementação concreta do parser de salário e do mapa de sinônimos (estrutura de arquivo/config), desde que determinísticos, versionados e testáveis.
- Pesos iniciais do ranking e fórmula de desempate (mantendo recência como desempate e sem porcentagem fake).
- Forma de paginação/contagem com dois buckets, preservando compatibilidade do contrato atual.
- Redação pt-BR dos labels/motivos na UI, mantendo clareza e acessibilidade mobile.

### Deferred Ideas
- Memória conversacional / refinamento incremental multi-turn (USR-AI-06) — Phase 43.
- Ausência de resultados com sugestões ricas e relaxamento guiado (USR-AI-07) — Phase 43.
- Resposta fundamentada rica e comparação entre vagas encontradas (USR-AI-08/09) — Phase 43.
- Busca híbrida/semântica ampla e expansão grande de sinônimos/famílias (restante USR-AI-04) — Phase 43.

---

## Project Constraints (from AGENTS.md)

Extracted from `./AGENTS.md`:
- **Frontend:** Next.js 16 (App Router, `16.4.6`) + Tailwind CSS (`4.3.3`) + dark mode (`#0f0a1a` / `#1a1025`, roxo `#8b5cf6` / `#a78bfa`, botão Doações `#facc15`).
- **Backend:** FastAPI (`0.143.0`, Python), async SQLAlchemy (`2.1.4`) + `asyncpg` (`0.32.0`) + Pydantic v2 (`2.14.1`).
- **Database:** Neon (Postgres gratuito). No `jobs` schema: **não adicionar colunas indiscriminadamente** (ADM-AI-04/Phase 44 já consolidou que os campos existentes `title`, `company`, `activities`, `requirements`, `salary`, `benefits`, `city`, `search_text` são a fonte de verdade).
- **LLM:** Groq gratuito — `openai/gpt-oss-20b` (padrão) com `openai/gpt-oss-120b` fallback via `GROQ_MODEL` / `GROQ_MODEL_FALLBACK` (nunca usar modelos aposentados `llama-3.1-8b-instant` / `llama-3.3-70b`).
- **Locale & Design:** Português (Brasil) pt-BR para todos os labels, motivos e datas; dark mode minimalista, mobile-first.
- **Core Value & Security:** Busca pública anônima sem cadastro/login e **sem exposição de `contact_email`/`contact_phone`** (`JobPublic` nunca expõe contato). Sem SQL gerado pelo LLM; tratar entrada do usuário como dado não confiável (delimitadores `<CONSULTA_BUSCA>`).
- **Workflow:** Executar alterações por meio do fluxo GSD (`/gsd-execute-phase`).

---

## Summary

Phase 42 transforms `POST /api/v1/public/chat-search` from a basic single-city + `q` text-search wrapper into a deterministic, DB-grounded conversational search engine supporting multi-criteria pt-BR queries (`USR-AI-01`..`05`). Today, `backend/app/services/intent/mapper.py` discards `salary`, converts `work_mode`/`contract_type`/`seniority` into noisy tokens appended to `q`, rejects multiple supported cities as `"conflict_resolved"`, and passes only `(q, city, sort)` to `crud.jobs.list_published`. Meanwhile, `jobs.search_text` only indexes `title`, `company`, `activities`, and `requirements` (`0003_search_text_requirements.py`), meaning `benefits` and `salary` are completely invisible to `q` searches.

The clean, zero-dependency architecture is to keep the LLM strictly as an untrusted intent parser (`IntentLLMOutput` expanded additively for modality/alternatives/exclusions/benefits/experience/salary-operator), validate and normalize everything deterministically in the backend (reusing `backend/app/services/extraction/semantic.py` for BRL/k/mil salary parsing and `backend/app/services/cities.py` for the 4-city whitelist), fetch eligible published jobs safely via SQLAlchemy parameterized queries (filtering by `status == 'published'`, `expires_at > now()`, optional multi-city `IN (...)` whitelist, and broad candidate retrieval when structured/synonym criteria exist), and then run a deterministic, pure-Python **two-bucket evaluator + layered ranker** (`exact` vs `approximate`) with auditable per-job match metadata.

**Primary recommendation:** Build a pure, testable `backend/app/services/search/` (or `intent/criteria.py` + `search/matcher.py` + `search/ranker.py`) module that consumes `Job` rows from `list_published` / a parameterized candidate query and evaluates `SearchCriteria` (required / preferred / excluded / unknown) deterministically, evolving `IntentContract`, `ChatSearchResponse`, and `ChatResultsList` additively so existing callers and tests remain intact.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| NL query → untrusted structured candidate | API / Backend (`services/intent/client.py`) | — | Calls Groq (`GROQ_MODEL`) with `<CONSULTA_BUSCA>` delimiters and strict JSON schema; never touches DB |
| Criterion validation, normalization, operator/city/salary parsing | API / Backend (`services/intent/mapper.py`) | — | Server-authoritative; enforces 4-city whitelist, `> X` vs `>= X`, OR-within-field / AND-across-fields |
| Eligible job retrieval (`published`, non-expired, parameterized SQL) | Database / Storage (`crud/jobs.py`) | API / Backend | Single source of truth (`_published_filters`); no LLM-generated SQL; no contact fields |
| Two-bucket classification (`exact` vs `approximate`), evidence matching, layered ranking | API / Backend (`services/search/`) | — | Deterministic, unit-testable without DB/LLM; produces auditable match reasons per job |
| Rendering interpretation, exact/approximate sections, match badges | Browser / Client (`components/board/chat/`) | — | Mobile-first presentation of backend-computed buckets and reasons; no client-side ranking/filtering |

---

## Standard Stack

Phase 42 requires **no new external packages** on either backend or frontend. Every capability is built on the existing verified project stack:

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.143.0 `[VERIFIED: backend/pyproject.toml]` | Public endpoint `POST /api/v1/public/chat-search` | Already hosts the chat-search route and rate limiter |
| Pydantic | 2.14.1 `[VERIFIED: backend/pyproject.toml]` | Strict `IntentLLMOutput`, `SearchCriteria`, `ChatSearchResponse` | `extra="forbid"` and runtime validation |
| SQLAlchemy (async) | 2.1.4 `[VERIFIED: backend/pyproject.toml]` | Parameterized queries on `Job` (`asyncpg` 0.32.0) | Prevents SQL injection; shares `_published_filters` |
| Groq Python SDK | 1.7.0 `[VERIFIED: backend/pyproject.toml]` | `openai/gpt-oss-20b` + `openai/gpt-oss-120b` fallback | Strict `json_schema` structured outputs |
| Next.js / React | 16.4.6 / 19.1.1 `[VERIFIED: frontend/package.json]` | `ChatWidget`, `ChatInterpretation`, `ChatResultsList` | Existing client chat components |
| Tailwind CSS | 4.3.3 `[VERIFIED: frontend/package.json]` | Dark-mode mobile-first styling | Existing design tokens (`bg-surface`, `bg-canvas`, `border-line`, `text-accent-soft`) |

### Supporting (Existing Internal Modules to Reuse)
| Module | Purpose | Reuse in Phase 42 |
|--------|---------|-------------------|
| `backend/app/services/extraction/semantic.py` | BRL/k/mil salary parsing (`_parse_brl_number`, `_KMIL_RE`, `_RANGE_RE`, `_extract_amounts_from_ambiguous`, `_fold`) | Reuse for parsing `Job.salary` and user salary expressions without duplicating regexes |
| `backend/app/services/cities.py` | Canonical 4-city whitelist (`resolve_city`, `CITY_ALIASES`, `ACTIVE_CITY_SLUG_ORDER`) | Single source of truth for city resolution (supporting multi-city OR lists) |
| `backend/app/crud/jobs.py` | `_published_filters`, `list_published` | Single source of truth for `status == published` and `expires_at > now()` |

**Installation:** None required.

---

## Architecture Patterns

### System Architecture Diagram

```
User NL query (pt-BR)
  │
  ▼
POST /api/v1/public/chat-search (public.py)
  │  [rate limit + length validation + CHAT_SEARCH_ENABLED gate]
  ▼
Intent Client (services/intent/client.py)
  │  [Groq strict json_schema + <CONSULTA_BUSCA> prompt injection guard]
  ▼
Untrusted IntentLLMOutput
  │
  ▼
Deterministic Mapper (services/intent/mapper.py)
  │  ├── Whitelist 4 cities (supports multi-city OR; rejects Remoto/"perto de casa")
  │  ├── Salary parser & operator (> vs >= vs range) via semantic.py
  │  ├── Modality: obrigatório / preferência / exclusão / alternativa
  │  └── Controlled synonym & abbreviation normalization (VT/VR/VA/CLT/PJ)
  ▼
Validated SearchCriteria + IntentContract (aplicado / aproximado / ignorado)
  │
  ▼
DB Candidate Retrieval (crud/jobs.py)
  │  [Parameterized SQLAlchemy: status='published', expires_at > now(), city IN (...)]
  │  [Broadened candidate fetch when structured/synonym criteria are active]
  ▼
Deterministic Matcher & Two-Bucket Ranker (services/search/)
  │  ├── Hard Gate: confirmed exclusions OUT; missing/ambiguous required -> approximate
  │  ├── Exact Bucket: all required criteria confirmed in target Job fields
  │  ├── Approximate Bucket: no confirmed violation, but unknown/partial evidence
  │  └── Layered Score: role/q > city > salary > contract/mode/exp > benefits/prefs > recency
  ▼
ChatSearchResponse (additive: preserves results.items/total + adds exact/approximate & match_meta)
  │
  ▼
Frontend ChatResultsList + ChatInterpretation (mobile-first, two sections)
```

### Recommended Project Structure

```
backend/app/
├── services/
│   ├── intent/
│   │   ├── schema.py          # Additive evolution: operators, modalities, exclusions, multi-city, benefits, experience
│   │   ├── client.py          # Updated INTENT_JSON_SCHEMA & SYSTEM_PROMPT for USR-AI-01/02
│   │   ├── mapper.py          # Deterministic validation, multi-city OR, salary op, exclusion/preference mapping
│   │   └── parser.py          # Orchestration + effectively-empty check updated for structured criteria
│   └── search/                # NEW pure deterministic search/ranking package
│       ├── __init__.py
│       ├── config.py          # Versioned weights, synonym families (D-09), benefit/regime/experience signal patterns
│       ├── salary.py          # Job.salary evidence parser reusing extraction/semantic.py helpers
│       ├── matcher.py         # Per-job field-targeted evaluation -> MatchAssessment (exact | approximate | excluded)
│       └── ranker.py          # Layered deterministic scoring & recency tie-break (D-10, D-11)
├── crud/jobs.py               # Extend with multi-city & candidate fetch sharing _published_filters
├── schemas/chat.py            # Additive fields on ChatSearchResults / ChatSearchJobItem (JobPublic + match_meta)
└── api/v1/public.py           # Wire intent -> DB candidate fetch -> matcher/ranker -> ChatSearchResponse

frontend/
├── lib/api.ts                 # Additive TypeScript types for buckets & match metadata
└── components/board/chat/
    ├── ChatInterpretation.tsx # Render multi-city, salary ops, exclusions, preferences clearly in pt-BR
    ├── ChatResultsList.tsx    # Render "Correspondências exatas" and "Aproximadas / dados não confirmados"
    └── ChatResultItem.tsx     # Render concise match badges/reasons (without contact/percentage)
```

### Pattern 1: Additive Intent Schema & Operator Representation (D-01..D-06)
**What:** Extend `IntentLLMOutput` and `IntentContract` without breaking existing `applied_params` (`q`, `city`, `sort`).
**Key design:**
- Every structured criterion in `SearchCriteria` carries:
  - `mode`: `"required" | "preferred" | "excluded"` (D-06: direct = required; `prefiro/se possível/seria bom` = preferred; `não quero/sem` = excluded).
  - `values`: list of normalized values (OR semantics within the same field, e.g. `cities: ["Americana", "Santa Bárbara d'Oeste"]`, `contract_types: ["clt", "pj"]`).
- **Salary:** `min: float | None`, `min_op: Literal["gt", "gte"] | None` (`acima de` → `"gt"`, `a partir de` → `"gte"`, explicit range → `"gte"`/`"lte"`), `max: float | None`, `max_op: Literal["lt", "lte"] | None`, `mode: "required" | "preferred"`.
- **Experience:** `no_experience: bool | None` (positive signal `"sem experiência"` / `"primeiro emprego"`, D-07) + `mode`.
- **Benefits:** list of canonical keys (`"vt"`, `"vr"`, `"va"`, `"plano_saude"`, `"odonto"`) + `mode` (required vs preferred vs excluded).
- **Work mode / Contract type:** list of enum values + `mode` (`required` / `preferred` / `excluded`). Remember: `work_mode = "remoto"` is **never** applied as a city filter; if user asks for remote, mark `work_mode`/`city` with `remote_outside_coverage` and clear pt-BR explanation (D-16).
- **Backward compatibility for `applied_params`:**
  - `applied_params.q`: keep clean role/keyword terms (do **not** dump `"clt"`, `"remoto"`, `"pleno"` into `applied_params.q` when they are now handled as structured criteria! Wait: verify if any existing test asserts `applied_params.q` contains them — let's check `test_intent_mapper.py` during planning).
  - `applied_params.city`: set to the canonical city string when **exactly 1** supported city is applied; `None` when 0 or 2+ cities are applied (while `applied_params.cities` or `criteria.cities` carries the full list).
  - `applied_params.sort`: `"recentes" | "antigas" | None`.

### Pattern 2: Conservative Evidence Parsing for `Job.salary` & Field-Targeted Matching (D-03, D-07, D-12)
**What:** `Job` has no structured `salary_min`, `contract_type`, or `benefits_list` columns — all attributes live in `title`, `company`, `activities`, `requirements`, `salary`, `benefits`, `city` (`backend/app/models/job.py`).
**How to match deterministically without hallucinating:**
1. **Salary (`Job.salary` only, D-12):**
   - Reuse `_fold`, `_parse_brl_number`, `_KMIL_RE`, `_RANGE_RE`, `_extract_amounts_from_ambiguous` from `app/services/extraction/semantic.py`.
   - If `Job.salary` is `None`, blank, or `"A combinar"` (case-insensitive) → state is `UNKNOWN` (never `exact` for a required salary filter; eligible for `approximate`).
   - If `Job.salary` is a clean fixed value `V` → range `[V, V]`.
   - If `Job.salary` is a clean range `[A, B]` → range `[A, B]`.
   - If `Job.salary` has `"A partir de X"` → lower bound `>= X`, upper bound `None` (so `salary > 3000` is NOT confirmed by `"A partir de R$ 2.500,00"` → `UNKNOWN`, whereas `"A partir de R$ 3.500,00"` IS confirmed `> 3000`).
   - If `Job.salary` has `"Até X"` → upper bound `<= X`, lower bound `None` (so `salary > 3000` when `X <= 3000` is a **confirmed violation** → excluded from both `exact` and `approximate` if required!).
2. **Benefits (`Job.benefits` primary + controlled fallback in `activities`/`requirements`, D-12):**
   - Normalize via unaccent + lowercase. Match canonical tokens & abbreviations:
     - `vt`: `vt`, `vale transporte`, `vale-transporte`
     - `vr`: `vr`, `vale refeicao`, `vale-refeição`, `ticket refeicao`
     - `va`: `va`, `vale alimentacao`, `vale-alimentação`, `cesta basica` (keep `va` and `cesta basica` distinct or documented)
     - `plano_saude`: `plano de saude`, `convenio medico`, `assistencia medica`, `unimed`
     - `odonto`: `plano odontologico`, `convenio odontologico`, `odonto`
   - If `Job.benefits` is `None`/empty and fallback text has no mention → `UNKNOWN` (not confirmed, not violated).
3. **Contract type (`clt`, `pj`, `estagio`, `temporario`, `outros`) & Work mode (`presencial`, `hibrido`) & Experience (`sem_experiencia`) & Textual signals (`jornada`, `escolaridade`, `cnh`, `bairro`):**
   - Search `title`, `activities`, `requirements`, `benefits` (unaccented, lowercased, word-boundary regexes).
   - **Exclusion rule (D-07):** `"não quero PJ"` excludes a job **only** if `\bpj\b` or `pessoa juridica` / `mei` is explicitly evidenced in the job fields. If no regime is mentioned, it is `UNKNOWN` (passes gate, goes to `approximate` if another required criterion is unknown, or `exact` if all positive required criteria are confirmed and no exclusion is evidenced — wait: D-07 says *"Exclusão remove vaga somente com evidência confirmada no texto/campo. Sem evidência = desconhecido (não afirmar violação; tratamento conforme obrigatoriedade/bucket aproximado)."* Double-check this subtle point: if user says `"não quero PJ"`, a job with unknown regime should NOT be excluded, and if it has no other unconfirmed required fields, marking the exclusion as `"not_violated_unknown"` or placing it in `approximate` if strict confirmation is needed — let's make this explicit and configurable!).
   - **`sem_experiencia` (D-07):** Positive signals: `"sem experiencia"`, `"nao exige experiencia"`, `"não é necessário experiência"`, `"primeiro emprego"`, `"nao precisa de experiencia"`. Negative/violation signals (contradicting `sem_experiencia`): `"experiencia minima"`, `"com experiencia"`, `"experiencia comprovada"`, `"\d+\s*anos?\s+de\s+experiencia"`.

### Pattern 3: DB Retrieval Strategy (Avoiding False Negatives with `search_text`)
**What:** Currently `list_published(q=...)` does `Job.search_text.like('%' + normalized_q + '%')`.
**Why that breaks Phase 42 if used naively:**
1. `Job.search_text` is a single substring `LIKE '%...%'` over `title || company || activities || requirements` (`0003_search_text_requirements.py`). If `q` has `"auxiliar administrativo"` and the job says `"Auxiliar de Escritório / Administrativo"`, `LIKE '%auxiliar administrativo%'` returns **0 rows**!
2. If the user asks `"vaga que tenha convênio médico"` (`q=None`, `benefits=["plano_saude"]`), `benefits` is **not** in `search_text`!
3. If the user asks `"operador de caixa"` and the DB has `"Atendente de Caixa"` (D-09 synonym family), `LIKE '%operador de caixa%'` returns **0 rows**!

**Recommended DB retrieval pattern (safe, fast, 100-500 jobs/month scale):**
- Keep `_published_filters` (`Job.status == JobStatus.published`, `Job.expires_at > func.now()`) as the mandatory base predicate.
- Apply **safe SQL-level city filter** when `cities` is non-empty: `Job.city.in_(canonical_cities)` (OR within whitelist).
- For `q` / synonym families / structured criteria (`salary`, `benefits`, `contract_type`, `work_mode`, `experience`):
  - **Option A (Recommended for 100-500 jobs/month):** Fetch all active published jobs matching the safe SQL base + optional `Job.city.in_(cities)` (typically < 200 rows, single indexed query on `(status, expires_at, city)`), then run the deterministic Python `matcher` + `ranker` in memory, and paginate the combined `[exact..., approximate...]` or bucketed result!
  - **Why Option A is superior for Phase 42:** Zero risk of SQL `LIKE` dropping synonym matches (`React` ↔ `frontend`, `caixa` ↔ `atendente`), multi-word order variations, or `benefits`/`salary` matches; 100% deterministic; 100% testable in unit tests without needing Postgres trigram extensions; and `total` + pagination across `exact` and `approximate` buckets remain 100% consistent.
  - **Guardrail:** Cap candidate fetch at e.g. `LIMIT 500` ordered by `created_at DESC, id DESC` so even unexpected DB growth stays bounded.

### Pattern 4: Two-Bucket Pagination & Additive API Contract (D-08, D-13, D-14, D-15)
**What:** Preserve `ChatSearchResults.items`, `page`, `limit`, `total` while adding two-bucket structure and per-item match metadata.
**Recommended contract:**
- On `ChatSearchResults`:
  - Keep `items: list[JobPublic]` (concatenated `[exact..., approximate...]` for the requested page, so existing consumers and `JobPublic` contract keep working).
  - Keep `page`, `limit`, `total` (`total = exact_total + approximate_total`).
  - Add optional/defaulted fields:
    - `exact_items: list[ChatSearchMatchItem] = []` (or `match_bucket: "exact" | "approximate"` + `match_meta` per item, plus `exact_total: int`, `approximate_total: int`).
    - Having `exact_items` and `approximate_items` (each containing `{ job: JobPublic, bucket: "exact" | "approximate", match: MatchMetadata }`) **alongside** `items: list[JobPublic]` makes the frontend rendering of the two sections trivial and pagination-safe, while preserving 100% backward compatibility for `results.items`!
- **Per-item `MatchMetadata` (D-15):**
  - `bucket`: `"exact" | "approximate"`
  - `confirmed`: list of criterion labels/codes confirmed (e.g. `["city:Americana", "salary:>=3000", "benefit:plano_saude"]`)
  - `unknown`: list of criterion labels/codes not confirmed in job data (e.g. `["salary:unknown"]`)
  - `conflicting_preferences`: list of soft preferences that conflicted
  - `reasons_ptbr`: concise human-readable pt-BR badges/reasons (e.g. `["Cidade confirmada: Americana", "Salário não informado"]`).
  - **Zero contact fields** (`JobPublic` never has `contact_email` / `contact_phone`).

### Anti-Patterns to Avoid
- **Putting `salary`, `contract_type`, or `work_mode` back into `applied_params.q`:** That was the v1.3 workaround and caused false negatives when jobs didn't contain the literal word `"clt"` or `"presencial"`.
- **Generating SQL from LLM output:** Strictly forbidden by `USR-AI-03`, `SEC-01`, and `D-01`.
- **Fake percentage scores (e.g., "87% compatível"):** Explicitly forbidden by `USR-AI-05` and `D-10`. Use clear bucket labels and confirmed/unconfirmed criterion badges instead.
- **Duplicating salary parsing regexes:** `app/services/extraction/semantic.py` already handles `R$ 1.800`, `2.500,00`, `2,5 mil`, `2.5k`, and ranges. Reuse its helpers.
- **Inferring regional coverage:** `"perto de casa"`, `"remoto"`, `"Campinas"`, `"SBO"` (if not in `CITY_ALIASES` — note `CITY_ALIASES` in `cities.py` deliberately has `# No SBO, no Remoto`) must NOT be coerced into a city filter.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| BRL / `k` / `mil` / range salary parsing | New regex parser from scratch | `app/services/extraction/semantic.py` (`_parse_brl_number`, `_KMIL_RE`, `_RANGE_RE`, `_fold`) | Already tested in Phase 40 for pt-BR edge cases (`2.500`, `2,5 mil`, `2.500,00`) |
| City normalization & 4-city whitelist | Custom city dict in `intent/mapper.py` or `search/` | `app/services/cities.py` (`resolve_city`, `CITY_ALIASES`) | Single source of truth across public, admin, and intent |
| Published/non-expired SQL predicates | Custom `Job.status == 'published'` clauses | `app/crud/jobs.py` (`_published_filters`) | Guarantees `expires_at > func.now()` is never forgotten |
| Prompt injection delimiters & JSON repair | Custom Groq wrapper | `app/services/intent/client.py` (`wrap_untrusted`, `strict_response_format`, `call_intent_llm`) | Already implements `<CONSULTA_BUSCA>`, strict schema, 1-retry repair, model fallback |

---

## Common Pitfalls

### Pitfall 1: Existing Broken Test in `test_intent_parser.py` & Legacy `SAO_PAULO` in `test_chat_search_api.py`
**What happens:** Running `pytest tests/test_intent_parser.py` right now fails 1 test (`test_extract_and_map_intent_maps_coherent_candidate_deterministically`) because it still asserts `"SP"` + `"remoto"` yields `conflict_resolved` instead of `not_in_whitelist` (a leftover from v1.6 city whitelist changes). Similarly, `test_chat_search_api.py` defines `SAO_PAULO = "São Paulo"` at line 26.
**How to avoid:** Fix or update legacy city test assertions in the Wave where `intent/mapper.py` is updated so the full intent test suite is 100% green.

### Pitfall 2: `"A combinar"` or Missing Data Treated as Match (or as Violation)
**What happens:** A user searches `"vaga pagando acima de 3 mil"`. A job has `salary="A combinar"` or `salary=None`.
- If treated as a match → violates `D-03`/`D-05` (false promise).
- If treated as a violation and excluded → hides valid jobs that might pay > 3k!
**How to avoid:** Unknown/ambiguous salary fails the `exact` gate and routes the job to `approximate` with reason `"Salário não confirmado"`, **never** to `exact` and **never** excluded unless a confirmed upper bound (e.g. `"R$ 2.000,00"` or `"Até R$ 2.500,00"`) contradicts `> 3000`.

### Pitfall 3: `"Sem experiência"` vs `"Experiência"` Negation Trap
**What happens:** Naive substring search for `"experiencia"` matches `"Não exige experiência"` AND `"Exige experiência de 2 anos"`.
**How to avoid:** Check explicit negative-requirement phrases (`"nao exige experiencia"`, `"sem experiencia"`, `"primeiro emprego"`, `"nao precisa de experiencia"`) before positive-requirement phrases (`"experiencia comprovada"`, `"com experiencia"`, `"experiencia minima"`).

### Pitfall 4: `ChatWidget.tsx` `handleLoadMore` and `canApplyChatToBoard`
**What happens:** `ChatWidget.tsx` appends `response.results.items` on `handleLoadMore` and checks `canApplyChatToBoard(lastResponse.interpretation)` using `applied_params`.
**How to avoid:** Keep `applied_params.q/city/sort` populated for compatible board filters, and if `exact_items`/`approximate_items` are paginated, ensure `handleLoadMore` merges buckets cleanly or disables/handles pagination without duplicating items.

### Pitfall 5: `pytest` DB Schema Drift in Local/Test Environments
**What happens:** `STATE.md` (Phase 37-02) notes that DB-backed tests can fail if the test DB hasn't run latest Alembic migrations (`jobs.social_prefill_failures`).
**How to avoid:** Keep all intent mapping, salary parsing, synonym normalization, two-bucket matching, and layered ranking **100% pure Python (zero DB dependency)** so they run in `< 0.5s` via `pytest`, and isolate DB query tests in `test_chat_search_api.py` / `test_public_search.py` using the shared `db_session` fixture.

---

## Code Examples

### 1. Reusing `semantic.py` for Conservative Salary Comparison
```python
# Source: backend/app/services/extraction/semantic.py (verified in repo)
from decimal import Decimal
from app.services.extraction.semantic import (
    _canonicalize_clean_fixed,
    _canonicalize_clean_range,
    _extract_amounts_from_ambiguous,
    _fold,
)

# Parse Job.salary into (min_val, max_val, is_lower_bounded_only, is_upper_bounded_only)
# - "A combinar" / None -> (None, None, False, False) -> UNKNOWN
# - "R$ 2.500,00" -> (Decimal("2500.00"), Decimal("2500.00"), False, False)
# - "2000 - 3000" -> (Decimal("2000"), Decimal("3000"), False, False)
# - "A partir de R$ 3.000,00" -> (Decimal("3000.00"), None, True, False)
# - "Até R$ 2.500,00" -> (None, Decimal("2500.00"), False, True)
```

### 2. Multi-City OR Filter in `crud/jobs.py`
```python
# Source pattern: backend/app/crud/jobs.py (_published_filters)
def _published_filters(*, q: str | None = None, city: str | None = None, cities: list[str] | None = None) -> list:
    filters: list = [Job.status == JobStatus.published, Job.expires_at > func.now()]
    if cities:
        filters.append(Job.city.in_(cities))
    elif city:
        filters.append(Job.city == city)
    # ... existing q filter ...
    return filters
```

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Active published jobs in Neon are <= ~500 rows at any time (14-day TTL, 100-500 jobs/month), making in-memory deterministic matching over SQL-filtered candidates fast (<10ms). | Architecture Patterns (Pattern 3) | If active jobs ever exceed 5,000+, would need SQL pre-filtering for synonyms/salary; mitigated by `LIMIT 500` cap and pure-service boundary. |

---

## Open Questions

1. **Exclusion of jobs with unknown regime/attribute (e.g. `"não quero PJ"` when job has no regime mentioned):**
   - What we know: D-07 states *"Exclusão remove vaga somente com evidência confirmada no texto/campo. Sem evidência = desconhecido (não afirmar violação; tratamento conforme obrigatoriedade/bucket aproximado)."*
   - Recommendation: When an exclusion is active (`excluded: ["pj"]`) and a job has **confirmed** `"pj"`, exclude it completely. When the job has **no** regime mentioned (`unknown`), do not exclude it; place it in `approximate` with reason `"Regime de contratação não informado (não confirma ausência de PJ)"` so `exact` remains strictly guaranteed.

---

## Validation Architecture

`workflow.nyquist_validation` is `true` in `.planning/config.json`.

### Test Framework
| Property | Value |
|----------|-------|
| Backend Framework | `pytest 9.1.1` + `pytest-asyncio` (`asyncio_mode = "auto"`) |
| Backend Config | `backend/pyproject.toml` |
| Backend Quick Run | `cd backend && pytest tests/test_intent_mapper.py tests/test_intent_schema.py tests/test_intent_client.py -q` |
| Backend Full Unit Suite | `cd backend && pytest tests/test_intent_*.py tests/test_search_*.py -q` |
| Frontend Framework | `vitest 2.1.9` |
| Frontend Config | `frontend/vitest.config.ts` |
| Frontend Quick Run | `cd frontend && npm run test:chat` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| USR-AI-01 | NL pt-BR intent parsing (informal, salary shorthand `3 mil`/`2.5k`, multi-city, no-experience, benefits, exclusions) | unit (mocked Groq) | `cd backend && pytest tests/test_intent_client.py tests/test_intent_parser.py -q` | ✅ (extend) |
| USR-AI-02 | Criterion classification (required vs preferred vs excluded vs OR alternatives; `> X` vs `>= X`; 4-city whitelist; remote outside coverage) | unit | `cd backend && pytest tests/test_intent_mapper.py -q` | ✅ (extend) |
| USR-AI-03 | DB-grounded search via parameterized SQLAlchemy (no LLM SQL, no contact leak, `published` + `expires_at > now()` only) | integration (API) | `cd backend && pytest tests/test_chat_search_api.py -q` | ✅ (extend) |
| USR-AI-04 | Deterministic normalization, abbreviations (`VT`/`VR`/`VA`/`CLT`/`PJ`), and critical synonym families (`caixa`/`atendente`, `React`/`frontend`, `estoque`/`logística`, `primeiro emprego`/`sem experiência`) | unit | `cd backend && pytest tests/test_search_matcher.py -q` | ❌ Wave 0 |
| USR-AI-05 | Two-bucket gate (`exact` vs `approximate`), unknown salary/attributes never in `exact`, layered deterministic ranking + recency tie-break, no fake % | unit | `cd backend && pytest tests/test_search_ranker.py -q` | ❌ Wave 0 |
| D-13/D-14 | Frontend types, `canApplyChatToBoard`, rendering of interpretation + exact/approximate sections | unit (Vitest) | `cd frontend && npm run test:chat` | ✅ (extend) |

### Sampling Rate
- **Per task commit:** Quick run (`pytest tests/test_intent_*.py tests/test_search_*.py -q` or `npm run test:chat`) — `< 2s`.
- **Per wave merge:** Full backend unit suite + `npm run test` + `npm run lint` in frontend.
- **Phase gate:** All unit + integration tests green and `npm run build` clean before `$gsd-verify-work`.

### Wave 0 Gaps
- [ ] `backend/tests/test_search_salary.py` — covers conservative BRL/`k`/`mil`/range/`a partir de`/`acima de`/`A combinar` parsing and comparison.
- [ ] `backend/tests/test_search_matcher.py` — covers USR-AI-04 synonym families, abbreviations, field-targeted matching, and exact vs approximate vs excluded gating.
- [ ] `backend/tests/test_search_ranker.py` — covers USR-AI-05 layered weights, preference scoring, conflict penalty, and recency tie-break.
- [ ] Fix legacy `"SP"`/`"São Paulo"` assertions in `backend/tests/test_intent_parser.py` and `backend/tests/test_chat_search_api.py`.

---

## Security Domain

`security_enforcement` is enabled (absent in `config.json` = enabled).

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Public anonymous search by design |
| V3 Session Management | no | Stateless single-turn in Phase 42 (session memory is Phase 43) |
| V4 Access Control | yes | `JobPublic` schema + `_published_filters` enforce no unpublished/expired jobs and no `contact_email`/`contact_phone` |
| V5 Input Validation | yes | Pydantic `extra="forbid"` on `IntentLLMOutput` & `ChatSearchRequest`; `<CONSULTA_BUSCA>` delimiters; parameterized SQLAlchemy only |
| V6 Cryptography | no | No secrets/tokens handled in search flow |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Prompt injection in user query | Elevation of Privilege / Tampering | `sanitize_untrusted` + `wrap_untrusted` (`<CONSULTA_BUSCA>`) in `intent/client.py`; LLM output treated as untrusted candidate; backend mapper enforces whitelist & allowed operators |
| SQL injection via NL criteria | Tampering | Zero LLM-generated SQL (`D-01`); SQLAlchemy bound parameters (`Job.city.in_(...)`, `like(..., escape="\\")`) |
| Contact leakage in chat results | Information Disclosure | `JobPublic` omits `contact_email` and `contact_phone`; contact only via `/reveal-contact` + Turnstile |
| Quota exhaustion on Groq free tier | Denial of Service | `@limiter.limit(chat_search_limit)` + `CHAT_SEARCH_MAX_MESSAGE_CHARS` + `CHAT_SEARCH_INTENT_TIMEOUT_SECONDS` |

---

## Sources

### Primary (HIGH confidence — verified in codebase)
- `backend/app/services/intent/schema.py`, `client.py`, `mapper.py`, `parser.py`
- `backend/app/services/extraction/semantic.py` (Phase 40 salary normalization helpers)
- `backend/app/services/cities.py` (4-city canonical whitelist)
- `backend/app/crud/jobs.py` & `backend/app/models/job.py` & `backend/alembic/versions/0003_search_text_requirements.py`
- `backend/app/api/v1/public.py` & `backend/app/schemas/chat.py` & `backend/app/schemas/job.py`
- `frontend/lib/api.ts`, `frontend/lib/chatApply.ts`, `frontend/components/board/chat/*`
- `backend/pyproject.toml`, `backend/tests/conftest.py`, `frontend/package.json`, `frontend/vitest.config.ts`

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 100% existing project dependencies verified in `pyproject.toml` and `package.json`.
- Architecture: HIGH — all integration points, DB triggers (`search_text`), and reusable helpers (`semantic.py`, `cities.py`) directly inspected.
- Pitfalls: HIGH — verified existing test failure in `test_intent_parser.py` and `search_text` column omission of `benefits`/`salary`.

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (30 days; stable internal architecture)
