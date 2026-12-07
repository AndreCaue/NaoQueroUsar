# Phase 43: Search Enhancement, Memory & No-Results - Research

**Researched:** 2026-12-06
**Domain:** Conversational search enhancement (stateless multi-turn memory, hybrid `pg_trgm` + synonym/family matching, leave-one-out no-results diagnosis, deterministic grounded follow-up Q&A/comparisons)
**Confidence:** HIGH

## User Constraints

> Copied verbatim from `.planning/phases/43-search-enhancement-memory-no-results/43-CONTEXT.md`.

### Decisions

#### Memória conversacional e ciclo de sessão
- **D-01:** Estado estruturado no cliente + validação no backend (stateless no servidor). O `ChatWidget` envia no `POST /public/chat-search` os critérios ativos (`previous_criteria`) e os IDs das últimas vagas exibidas (`shown_job_ids`) em estrutura compacta; o backend valida, sanitiza e aplica regras de negócio sem exigir tabela de sessão ou Redis no tier gratuito.
- **D-02:** Classificação de operação de turno + merge determinístico no backend. A IA classifica a intenção do turno (`new_search`, `refine`, `remove_filter`, `reset`, `followup_question`) e extrai apenas o delta estruturado; o backend executa o merge determinístico (ex.: "esquece o salário" remove apenas o critério salarial; mudança de cargo/assunto sem conectivo de refinamento inicia nova busca).
- **D-03:** Interface com chips de filtros ativos removíveis (`×`) + botão "Nova pesquisa" no `ChatPanel`. O usuário visualiza os critérios atualmente em memória e pode remover filtros individuais ou limpar todo o contexto com 1 clique.
- **D-04:** Ciclo de vida no navegador via `sessionStorage` isolado por aba. Preserva histórico da conversa e filtros ativos ao fechar/reabrir o painel ou navegar/recarregar na mesma aba, mas isola entre abas e limpa ao fechar a aba (privacidade em dispositivos compartilhados).

#### Ausência de resultados e relaxamento guiado
- **D-05:** Diagnóstico determinístico no backend por relaxamento controlado (leave-one-out). Quando `exact_total == 0`, o backend testa individualmente quais filtros ativos desbloqueiam vagas reais no banco e retorna apenas sugestões com contagem real (`> 0`).
- **D-06:** Mensagem explicativa clara + botões/chips clicáveis com contagem real na UI (ex.: `"Remover filtro de salário (4)"`, `"Incluir outras cidades (2)"`). Clicar no chip aplica o relaxamento na memória da conversa e executa a nova busca sem nunca remover filtros silenciosamente.
- **D-07:** Quando `exact_total == 0` e `approximate_total > 0`, abrir a resposta com aviso explícito explicando quais critérios impediram correspondência exata antes de exibir os chips de relaxamento e a seção `Aproximadas / dados não confirmados`.
- **D-08:** Quando `exact_total == 0` e `approximate_total == 0` (zero resultados totais), informar ausência total, apresentar os chips de relaxamento com contagem real que liberam vagas e exibir alternativas (ex.: outras cidades da whitelist ou mesmo cargo sem filtros extras) apenas em seção separada claramente rotulada como alternativa, preservando acesso à busca manual.

#### Consultas sobre vagas e comparações (USR-AI-09)
- **D-09:** Para perguntas sobre vagas já exibidas ("Qual paga melhor?", "Qual o horário da segunda vaga?", "Compare as duas primeiras", "Mostre apenas as que possuem vale-transporte"), o backend reconsulta as vagas no banco por ID (`shown_job_ids`) — garantindo que apenas vagas ainda publicadas e não expiradas sejam usadas (`INT-AI-03`) — e executa ordenações, filtros e comparações de forma determinística no Python (sem enviar todas as descrições à Groq).
- **D-10:** Privacidade de contato mantida em perguntas de candidatura ("Como faço para me candidatar?"). Não expor telefone/WhatsApp/e-mail/link bruto no texto do chat; orientar o passo a passo e fornecer botão/link direto para abrir o modal da vaga (`?vaga=<id>`), onde o usuário clica em "Mostrar contato".
- **D-11:** Apresentação estruturada no chat: comparações de 2–3 vagas exibem resumo objetivo + bloco comparativo estruturado por atributos (salário, cidade, regime, benefícios, requisitos) com link para cada vaga; sub-filtros sobre vagas já listadas ("Quais ficam em Americana?", "Mostre só com VT") exibem os cards filtrados correspondentes.
- **D-12:** Transparência para dados ausentes em consultas/comparações: se um atributo perguntado (salário, horário, experiência) não estiver informado na vaga (`A combinar` ou ausente), declarar explicitamente que o dado não foi informado no anúncio, nunca inferindo nem ordenando dado ausente como confirmado.

#### Busca híbrida e formato da resposta (USR-AI-04 / USR-AI-08)
- **D-13:** Evolução híbrida 100% gratuita: expandir o mapa versionado de sinônimos e famílias profissionais em `backend/app/services/search/config.py` e combinar com similaridade textual nativa do Postgres (`pg_trgm` / `similarity` + `unaccent`, com fallback determinístico em Python caso a extensão não esteja disponível no ambiente de teste/local) para tolerar erros de digitação e variações.
- **D-14:** Separação transparente de equivalência vs relação (`USR-AI-04`): sinônimos diretos/equivalentes (ex.: `"Aux. Administrativo"` ↔ `"Auxiliar Administrativo"`, `"Dev React"` ↔ `"Desenvolvedor Frontend"`) podem compor correspondência `exact` quando confirmarem os demais obrigatórios; cargos relacionados da mesma família ou matches apenas por similaridade fuzzy entram em `approximate` com motivo explícito (ex.: `"Cargo relacionado: Atendente de loja"`).
- **D-15:** Mensagem textual do assistente gerada de forma determinística no backend por templates pt-BR ricos usando exclusivamente dados reais recuperados (zero chamada extra à Groq, zero risco de alucinação e menor latência).
- **D-16:** Enriquecimento enxuto de `ChatResultItem.tsx`: manter layout mobile-first compacto exibindo cargo, empresa (quando informada), cidade, salário, até 2–3 benefícios/requisitos relevantes em destaque, motivos (`reasons_ptbr`) e link/ação para abrir os detalhes (`?vaga=<id>`), sem transformar o card em bloco longo de texto.

### the agent's Discretion
- Estrutura exata dos novos campos aditivos em `ChatSearchRequest`, `IntentContract` e `ChatSearchResponse` (preservando retrocompatibilidade com clientes da Fase 42).
- Limite máximo de `shown_job_ids` trafegados no contexto do turno (ex.: últimas 20–50 vagas do turno ativo) e heurística exata de desempate entre `refine` vs `new_search`.
- Thresholds numéricos da similaridade textual (`pg_trgm` / fallback fuzzy) e organização interna das famílias profissionais no `config.py`.
- Redação final das mensagens pt-BR determinísticas e layout responsivo do bloco comparativo de 2–3 vagas.

### Deferred Ideas
- None — discussion stayed within phase scope.

---

## Project Constraints (from AGENTS.md)

- **Frontend:** Next.js 16 (`16.4.6`) + Tailwind CSS (`4.3.3`) + dark mode (`#0f0a1a` / `#1a1025`, roxo `#8b5cf6` / `#a78bfa`, botão Doações `#facc15`).
- **Backend:** FastAPI (`0.143.0`), async SQLAlchemy (`2.1.4`), `asyncpg` (`0.32.0`), Pydantic v2 (`2.14.1`).
- **Database:** Neon (Postgres gratuito). Não adicionar colunas desnecessárias em `jobs` (`title`, `company`, `activities`, `requirements`, `salary`, `benefits`, `city`, `search_text` são a fonte de verdade).
- **LLM:** Groq gratuito — `openai/gpt-oss-20b` (padrão) e `openai/gpt-oss-120b` (fallback) via `GROQ_MODEL`. Nunca usar modelos aposentados (`llama-3.1-8b-instant`, `llama-3.3-70b`).
- **Locale & Design:** pt-BR para todos os textos/datas, dark mode minimalista, mobile-first.
- **Core Value & Security:** Busca pública sem cadastro/login, **sem exposição de `contact_email`/`contact_phone`** (`JobPublic` + `/reveal-contact` com Turnstile), entrada do usuário tratada como dado não confiável (`<CONSULTA_BUSCA>`), sem SQL gerado pelo LLM.
- **Workflow:** Executar alterações via `/gsd-execute-phase`.

---

## Summary

Phase 42 is already implemented in the repository (`backend/app/services/intent/*`, `backend/app/services/search/*`, `backend/app/schemas/chat.py`, `backend/app/api/v1/public.py`, and `frontend/components/board/chat/*`) and its unit tests pass (`37 passed in 0.42s` on backend intent+search; `8 passed` on `npm run test:chat` in frontend) `[VERIFIED: pytest & vitest runs]`.

Furthermore, Postgres `pg_trgm`, `unaccent`, `immutable_unaccent(text)`, and the GIN trigram index `idx_jobs_search_trgm` on `jobs.search_text` are **already enabled** in `backend/alembic/versions/0001_initial_jobs.py` `[VERIFIED: 0001_initial_jobs.py]`, and `0003_search_text_requirements.py` keeps `search_text` synced for `title || company || activities || requirements` `[VERIFIED: 0003_search_text_requirements.py]`. No new database migrations or external packages are needed for Phase 43.

The clean architecture for Phase 43 evolves the existing Phase 42 pipeline **additively** across five deterministic backend capabilities and their corresponding mobile-first frontend controls:
1. **Stateless Turn Memory (`USR-AI-06`):** `ChatSearchRequest` accepts optional `previous_criteria`, `shown_job_ids`, and an optional direct `criteria_override` / `operation` (so chip removals `×`, relaxation clicks, and `"Nova pesquisa"` bypass Groq completely, saving free-tier tokens per `GROQ-04`). Groq classifies `turn_operation` (`new_search`, `refine`, `remove_filter`, `reset`, `followup_question`) and extracts only the delta; Python merges deterministically.
2. **Hybrid Search Equivalence vs Relation (`USR-AI-04`):** Split `SYNONYM_FAMILIES` in `services/search/config.py` into `EQUIVALENT_SYNONYM_GROUPS` (eligible for `exact` bucket per D-14) and `RELATED_ROLE_FAMILIES` (routed to `approximate` with `"Cargo relacionado: ..."`). Add Postgres `pg_trgm` `word_similarity`/`similarity` scoring in `crud/jobs.py` with a deterministic pure-Python 3-gram + `SequenceMatcher` fallback in `services/search/matcher.py` for typo tolerance (`"Correspondência aproximada por similaridade: ..."`).
3. **Leave-One-Out No-Results Diagnosis (`USR-AI-07`):** When `exact_total == 0`, evaluate single-criterion relaxations against active published jobs (fetching across all 4 cities if `cities` was filtering) to emit real-count relaxation chips (`result_count > 0`) and separated `alternatives` when `exact_total == 0 and approximate_total == 0`, never removing filters silently.
4. **Grounded Responses & Follow-Up Q&A (`USR-AI-08`, `USR-AI-09`):** Generate deterministic pt-BR assistant messages (`assistant_message`) via templates from real retrieved data (zero extra Groq call). Handle `followup_question` by re-querying `shown_job_ids` through `_published_filters` (`INT-AI-03`) and running deterministic Python handlers for salary ranking, benefit count, no-experience check, city/benefit sub-filtering, ordinal attribute lookup, 2–3 job comparison tables, and privacy-safe application guidance (`?vaga=<id>`).
5. **Tab-Isolated Frontend Session (`D-03`, `D-04`, `D-16`):** Persist turns, `activeCriteria`, `shownJobIds`, and `lastResponse` in `window.sessionStorage` (guarded for SSR), render removable active filter chips (`×`) + `"Nova pesquisa"` in `ChatPanel`, render relaxation chips and comparison blocks in `ChatResultsList` / `ChatThread`, and compactly enrich `ChatResultItem.tsx` with up to 2–3 highlighted benefits/requirements chips.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Turn operation classification (`new_search`/`refine`/`remove_filter`/`reset`/`followup_question`) & delta extraction | Backend (`services/intent/client.py`) | — | Calls Groq only for NL turns; bypasses Groq on direct UI chip/relaxation/reset actions (`GROQ-04`) |
| Deterministic criteria merge & filter removal | Backend (`services/intent/memory.py`) | — | Pure Python validation & merge; enforces 4-city whitelist and operator invariants |
| Hybrid matching (equivalent vs related vs `pg_trgm`/fuzzy) | Backend (`services/search/matcher.py`, `config.py`) | DB (`crud/jobs.py`) | Postgres `pg_trgm` when available + deterministic Python trigram/`SequenceMatcher` fallback |
| Leave-one-out relaxation & alternatives | Backend (`services/search/relaxation.py`) | DB (`crud/jobs.py`) | Tests single-filter removals against real `published` + non-expired candidates (`> 0` counts only) |
| Follow-up Q&A, ordinal lookup & 2–3 job comparisons | Backend (`services/search/followup.py`) | DB (`crud/jobs.py`) | Re-queries `shown_job_ids` with `_published_filters` (`INT-AI-03`); deterministic Python calculations; zero contact exposure |
| Grounded pt-BR assistant message templates | Backend (`services/search/responder.py`) | — | Zero extra LLM calls, zero hallucination (`D-15`) |
| `sessionStorage` lifecycle, filter chips, relaxation buttons, comparison block, enriched `ChatResultItem` | Frontend (`components/board/chat/*`, `lib/api.ts`) | — | Tab-isolated state; mobile-first dark-mode UI |

---

## Standard Stack

Phase 43 requires **no new external packages** on either backend or frontend `[VERIFIED: backend/pyproject.toml, frontend/package.json]`.

### Existing Core & Internal Modules
| Module / Tool | Version / Location | Purpose in Phase 43 |
|---------------|--------------------|---------------------|
| FastAPI + Pydantic v2 | `0.143.0` / `2.14.1` `[VERIFIED: backend/pyproject.toml]` | Additive `ChatSearchRequest` / `ChatSearchResponse` schemas |
| SQLAlchemy async + `asyncpg` | `2.1.4` / `0.32.0` `[VERIFIED: backend/pyproject.toml]` | Re-querying `shown_job_ids` with `_published_filters`, `pg_trgm` `similarity`/`word_similarity` |
| Postgres `pg_trgm` + `unaccent` | `0001_initial_jobs.py` `[VERIFIED: backend/alembic/versions/0001_initial_jobs.py]` | Native trigram similarity & `immutable_unaccent` on `jobs.search_text` |
| `difflib.SequenceMatcher` | Python stdlib `[VERIFIED: used in duplicate_detection.py]` | Pure-Python fuzzy fallback alongside 3-gram Jaccard similarity |
| `services/search/salary.py` | Phase 42 `[VERIFIED: backend/app/services/search/salary.py]` | Reuse `parse_salary_evidence` for `"Qual paga melhor?"` and comparisons |
| `services/search/config.py` | Phase 42 `[VERIFIED: backend/app/services/search/config.py]` | Expand `EQUIVALENT_SYNONYM_GROUPS`, `RELATED_ROLE_FAMILIES`, `BENEFIT_PATTERNS` |
| Next.js + React + Tailwind | `16.4.6` / `19.1.1` / `4.3.3` `[VERIFIED: frontend/package.json]` | `sessionStorage` persistence, filter chips, comparison view, `ChatResultItem` |

**Installation:** None required.

---

## Architecture Patterns

### Pattern 1: Stateless Turn Memory & Deterministic Delta Merge (`D-01`, `D-02`, `GROQ-04`)
**What:** Keep the server 100% stateless (no session table, no Redis). The client sends `previous_criteria: SearchCriteria | None` and `shown_job_ids: list[UUID]` (capped at 50).
**Optimization (`GROQ-04`):**
- Add an optional `client_action` / `criteria_override` field on `ChatSearchRequest` (e.g., `action: Literal["search", "apply_criteria", "reset"] = "search"`, `criteria_override: SearchCriteria | None = None`).
- When the user clicks a removable filter chip (`×`), a relaxation suggestion chip (`"Remover filtro de salário (4)"`), or `"Nova pesquisa"`, the frontend sends `action="apply_criteria"` (with the updated `SearchCriteria`) or resets locally — **skipping the Groq LLM call entirely** (`0` tokens, `< 20ms` latency).
- When the user types natural language (`action="search"`):
  - Send only a compact list of active filter keys to Groq (e.g. `active_filters: ["q", "cities", "salary"]`, `< 30` tokens) instead of full conversation history.
  - Groq returns `IntentLLMOutput` with additive fields:
    - `turn_operation: Literal["new_search", "refine", "remove_filter", "reset", "followup_question"] | None = None`
    - `remove_targets: list[str] | None = None` (e.g., `["salary"]`, `["cities:Americana"]`, `["benefits:vt"]`)
    - `cities_append: bool | None = None` (true for `"incluir Nova Odessa também"`)
  - Backend deterministic `merge_turn_criteria(previous_criteria, delta_contract, raw_message)` executes:
    - `reset`: returns empty `SearchCriteria()` and `is_reset=True`.
    - `remove_filter`: clones `previous_criteria`, clears only `remove_targets` (also backed by deterministic pt-BR keyword checks if Groq omits a target, e.g., `"esquece.*sal[aá]rio"` → remove `salary`).
    - `refine`: keeps `previous_criteria` fields not overwritten by delta; appends to `cities` when `cities_append` is true or message matches `\b(?:inclu\w*|tamb[eé]m|aceito|al[eé]m\s+de)\b`; merges `GroupCriteria` (`benefits`, `contract_types`, `work_modes`).
    - `new_search`: discards `previous_criteria`, uses delta only.
    - `followup_question`: preserves `previous_criteria` unchanged and routes to the follow-up handler.
  - **Safety override:** If `previous_criteria` is `None` and Groq returns `refine` or `remove_filter`, treat as `new_search`. If `shown_job_ids` is empty and Groq returns `followup_question`, return a helpful pt-BR message explaining there are no previously listed jobs to inspect yet.

### Pattern 2: Hybrid Search — Equivalence vs Relation vs `pg_trgm` / Fuzzy Fallback (`USR-AI-04`, `D-13`, `D-14`)
**What:** Separate true equivalences from related roles and typo/fuzzy matches so `exact` remains trustworthy.
1. **`config.py` separation:**
   - `EQUIVALENT_SYNONYM_GROUPS`: direct equivalents/abbreviations that mean the same role:
     - `("auxiliar administrativo", "aux administrativo", "aux. administrativo", "assistente administrativo", "assist. adm", "aux. adm")`
     - `("desenvolvedor react", "dev react", "desenvolvedor frontend", "dev frontend", "frontend", "front-end", "front end")`
     - `("operador de caixa", "atendente de caixa")`
     - `("auxiliar de estoque", "estoquista", "auxiliar de almoxarifado")`
     - `("primeiro emprego", "sem experiencia")`
     - `("vendedor", "vendedora", "consultor de vendas")`
   - `RELATED_ROLE_FAMILIES`: broader professional families where roles are related but **not** equivalent:
     - Administrative: `("auxiliar administrativo", "recepcionista", "secretaria", "assistente financeiro", "auxiliar de escritorio")`
     - Retail/Cashier: `("operador de caixa", "atendente de loja", "balconista", "vendedor", "repositor")`
     - Logistics/Warehouse: `("auxiliar de estoque", "auxiliar de logistica", "conferente", "separador", "empilhador", "almoxarife")`
     - Tech: `("desenvolvedor frontend", "desenvolvedor backend", "desenvolvedor fullstack", "programador", "suporte tecnico", "analista de sistemas", "ti")`
     - Food/Service: `("garcom", "atendente de lanchonete", "auxiliar de cozinha", "copeiro", "chapeiro")`
2. **Matching precedence in `matcher.py` (`_match_q`):**
   - `exact` / `tokens`: literal phrase or all non-stopword query tokens present in `title` / `full_norm` → `exact` eligible.
   - `equivalent`: phrase in `EQUIVALENT_SYNONYM_GROUPS` matched → `exact` eligible (`confirmed.append("q")`, `reasons.append("Cargo equivalente compatível")`).
   - `related`: phrase in `RELATED_ROLE_FAMILIES` matched → sets `has_unknown_required = True` (`approximate` bucket, `reasons.append(f"Cargo relacionado: {job.title}")`).
   - `fuzzy`: `pg_trgm` `word_similarity`/`similarity` (from Postgres when available) OR Python fallback (`0.65 * char_3gram_jaccard + 0.35 * SequenceMatcher`) against `title_norm` / `full_norm` >= threshold (e.g. `0.42` for trigram / `0.62` for title `SequenceMatcher`, ignoring short `< 4`-char queries to avoid false positives) → sets `has_unknown_required = True` (`approximate` bucket, `reasons.append(f"Correspondência aproximada por similaridade: {job.title}")`).

### Pattern 3: Leave-One-Out No-Results Diagnosis & Alternatives (`USR-AI-07`, `D-05..D-08`)
**What:** When `exact_total == 0`, diagnose which active filters block results using real DB counts—never fabricating jobs or silently dropping filters.
1. **Candidate pool for diagnosis:**
   - If `criteria.cities` was non-empty and `exact_total == 0`, fetch `all_candidates = await list_published_candidates(session, cities=None, sort=sort_order)` once (`<= 500` rows) so `"Incluir outras cidades"` can be tested with real counts.
   - Otherwise reuse the already-fetched `candidates`.
2. **Leave-one-out evaluator (`services/search/relaxation.py`):**
   - Generate single-criterion relaxations from active `criteria`:
     - Drop `salary` → label `"Remover filtro de salário"`
     - Drop `cities` → label `"Incluir outras cidades"`
     - Drop `experience` → label `"Remover exigência de sem experiência"`
     - Drop `contract_types` (or each required/excluded item) → label `"Remover filtro de contrato"`
     - Drop `work_modes` → label `"Remover filtro de modalidade"`
     - Drop each `benefits.required` → label `"Remover filtro de {benefit_label}"`
     - Drop `q` (only if other structured filters exist) → label `"Buscar qualquer cargo com os demais filtros"`
   - For each relaxed `SearchCriteria`, run `rank_search_results(pool, relaxed_criteria)` and count `len(r.exact)` (or `len(r.exact) + len(r.approximate)` if `exact == 0` and `approximate > 0`, clearly indicated).
   - Keep only suggestions with `count > 0`, sorted by `exact_count DESC`, capped at e.g. 4 chips.
   - Each suggestion returns `{ id, label_ptbr, result_count, exact_count, approximate_count, relaxed_criteria }`.
3. **Zero-total alternatives (`D-08`):**
   - When `exact_total == 0` AND `approximate_total == 0`, collect up to 5 alternative jobs from `all_candidates` (e.g., same `q` in other whitelist cities, or same `cities` without extra constraints) in a dedicated `results.alternatives: list[ChatSearchMatchItem]` field—never mixed into `exact_items` or `approximate_items`.

### Pattern 4: Deterministic Follow-Up Q&A & Comparisons over `shown_job_ids` (`USR-AI-09`, `D-09..D-12`)
**What:** Answer questions about previously shown jobs using **fresh DB rows** (`INT-AI-03`) and **pure Python** (`D-09`).
1. **DB Re-validation (`crud/jobs.py`):**
   - `list_published_by_ids(session, job_ids: list[UUID]) -> list[Job]`: queries `Job` with `*_published_filters()` AND `Job.id.in_(job_ids)`.
   - Reorder returned rows to match the exact order of `shown_job_ids` (so `"segunda vaga"` and `"duas primeiras"` match what the user actually saw).
   - If any IDs expired/unpublished since the last turn, note cleanly if none remain (`"As vagas anteriores não estão mais disponíveis..."`).
2. **Deterministic Follow-Up Router (`services/search/followup.py`):**
   - Classify follow-up subtype deterministically (via pt-BR regexes / LLM hint) without sending job descriptions to Groq:
     - `best_salary`: `"paga melhor"`, `"maior salario"` → `parse_salary_evidence(job.salary)`, sort confirmed numeric salaries descending; explicitly state if some jobs have `"A combinar"` / unconfirmed salary (`D-12`).
     - `most_benefits`: `"mais beneficios"` → count `BENEFIT_PATTERNS` hits per job, rank descending, list confirmed benefits.
     - `no_experience`: `"nao exige experiencia"`, `"sem experiencia"` → evaluate `EXPERIENCE_NO_EXP_PATTERNS` vs `EXPERIENCE_REQUIRED_PATTERNS` per job, separating confirmed vs unconfirmed.
     - `subfilter`: `"quais ficam em americana"`, `"mostre apenas.*vale-transporte"`, `"só com vt"` → filter `shown_jobs` by city or benefit/contract/mode and return matching `ChatSearchMatchItem` cards (`D-11`).
     - `ordinal_attribute`: `"horario da segunda vaga"`, `"salario da primeira"`, `"requisitos da terceira"` → resolve 1-based ordinal (`primeira`=0, `segunda`=1, `terceira`=2, `1ª`, `2ª`, etc.); extract attribute or declare `"não informado no anúncio"` (`D-12`).
     - `how_to_apply`: `"como faço para me candidatar"`, `"contato"`, `"whatsapp"`, `"email"` → **never** include `contact_email`/`contact_phone`; explain clicking the card / `"Mostrar contato"` and return action links `?vaga=<id>` (`D-10`).
     - `compare`: `"compare as duas primeiras"`, `"comparar"` → build `ChatComparisonBlock` for 2–3 jobs with attributes: `title`, `company`, `city`, `salary`, `work_mode`, `contract_type`, `benefits`, `requirements`, `schedule` (`"Não informado"` when absent), plus `job_id` for `?vaga=<id>` (`D-11`, `D-12`).

### Pattern 5: Additive Contracts & `sessionStorage` UI (`D-03`, `D-04`, `D-15`, `D-16`)
**What:** Keep Phase 42 response fields intact and add optional Phase 43 fields:
- `ChatSearchRequest`: add `previous_criteria: SearchCriteria | None = None`, `shown_job_ids: list[UUID] = Field(default_factory=list, max_length=50)`, `action: Literal["search", "apply_criteria", "reset"] = "search"`, `criteria_override: SearchCriteria | None = None`.
- `ChatSearchResults`: add `alternatives: list[ChatSearchMatchItem] = Field(default_factory=list)`, `relaxations: list[RelaxationSuggestion] = Field(default_factory=list)`, `comparison: ChatComparisonBlock | None = None`, `assistant_message: str | None = None`, `active_criteria: SearchCriteria | None = None`, `turn_operation: str | None = None`.
- Frontend `ChatWidget.tsx`:
  - Persist `{ turns, activeCriteria, shownJobIds, lastResponse }` in `window.sessionStorage` under `empreganoix:chat-session:v1` inside `useEffect` (SSR-safe).
  - Render active filter chips (`×`) + `"Nova pesquisa"` button in `ChatPanel.tsx`.
  - Render `assistant_message`, `comparison` table/cards, `relaxations` clickable chips, and `alternatives` section in `ChatResultsList.tsx` / `ChatThread.tsx`.
  - Enrich `ChatResultItem.tsx` compactly with up to 2–3 extracted highlight chips (e.g. key benefits / contract / no-experience) while keeping mobile-first card height small.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Salary comparison for `"Qual paga melhor?"` | New regexes in `followup.py` | `services/search/salary.py` (`parse_salary_evidence`) | Already handles BRL, `k`/`mil`, ranges, `"A combinar"` |
| Published/non-expired filter for `shown_job_ids` | Custom `status == 'published'` query | `crud/jobs.py` (`_published_filters`) | Guarantees `expires_at > now()` (`INT-AI-03`) |
| City validation in `previous_criteria` / `refine` | Custom city list | `services/cities.py` (`resolve_city`) | Single source of truth for the 4-city whitelist |
| String similarity in Python fallback | Custom edit-distance implementation | `difflib.SequenceMatcher` + 3-gram set Jaccard | Stdlib, already used in `duplicate_detection.py` |
| Postgres accent-insensitive trigram | New migration | Existing `pg_trgm` + `unaccent` + `idx_jobs_search_trgm` from `0001_initial_jobs.py` | Already installed in Neon/Postgres schema |

---

## Common Pitfalls

### Pitfall 1: Leave-One-Out Diagnosis Running Only on City-Filtered Candidates
**What happens:** User searches `"Desenvolvedor em Nova Odessa"` (`cities=["Nova Odessa"]`). `list_published_candidates(cities=["Nova Odessa"])` returns 0 matching jobs. If relaxation tests run only on that list, `"Incluir outras cidades"` will report `0`!
**How to avoid:** Whenever `exact_total == 0` and `criteria.cities` is non-empty, fetch `list_published_candidates(session, cities=None)` once for the relaxation & alternatives check.

### Pitfall 2: Stale `shown_job_ids` Exposing Expired or Unpublished Jobs
**What happens:** A user keeps a tab open for hours or across an admin unpublish/expiry sweep, then asks `"Qual paga melhor?"`. Using cached job objects from `sessionStorage` would violate `INT-AI-03`.
**How to avoid:** Always re-query `shown_job_ids` from Postgres via `_published_filters` + `Job.id.in_(shown_job_ids)` in `crud/jobs.py`, and never trust client-supplied job attributes.

### Pitfall 3: `pg_trgm` Failing in Non-Postgres Unit Tests
**What happens:** Calling `func.similarity(...)` or `func.word_similarity(...)` directly in SQL breaks if a test uses SQLite or mocks `session`.
**How to avoid:** Guard `pg_trgm` SQL calls by dialect check (`session.bind.dialect.name == "postgresql"`) or keep `pg_trgm` optional in `crud/jobs.py` with the pure-Python trigram + `SequenceMatcher` fallback in `matcher.py` always available.

### Pitfall 4: Next.js SSR Hydration Mismatch with `sessionStorage`
**What happens:** Reading `window.sessionStorage` during initial `useState(...)` render causes hydration mismatch warnings in Next.js 16.
**How to avoid:** Initialize state with empty defaults and hydrate from `sessionStorage` inside a `useEffect` on mount.

### Pitfall 5: Contact Leakage in Follow-Up Answers (`D-10`, `SEC-01`)
**What happens:** User asks `"Qual o WhatsApp da primeira vaga?"` or `"Como faço para me candidatar?"`.
**How to avoid:** Follow-up handlers operate on `JobPublic` (or `Job` without ever reading `contact_email`/`contact_phone`) and always respond with modal instructions + `?vaga=<id>` links.

---

## Code Examples

### 1. Re-querying `shown_job_ids` Preserving Display Order (`crud/jobs.py`)
```python
async def list_published_by_ids(
    session: AsyncSession,
    job_ids: list[uuid.UUID],
) -> list[Job]:
    """Re-fetch still-published, non-expired jobs by ID, preserving requested order."""
    if not job_ids:
        return []
    filters = _published_filters()
    stmt = select(Job).where(*filters, Job.id.in_(job_ids))
    rows = list((await session.scalars(stmt)).all())
    by_id = {row.id: row for row in rows}
    return [by_id[jid] for jid in job_ids if jid in by_id]
```

### 2. Pure-Python Trigram + `SequenceMatcher` Fallback (`services/search/matcher.py`)
```python
from difflib import SequenceMatcher

def _trigrams(text: str) -> set[str]:
    padded = f"  {text} "
    return {padded[i : i + 3] for i in range(max(0, len(padded) - 2))}

def fuzzy_similarity(query_norm: str, target_norm: str) -> float:
    if not query_norm or not target_norm:
        return 0.0
    q_tri, t_tri = _trigrams(query_norm), _trigrams(target_norm)
    union = q_tri | t_tri
    jaccard = (len(q_tri & t_tri) / len(union)) if union else 0.0
    seq = SequenceMatcher(None, query_norm, target_norm).ratio()
    return 0.65 * jaccard + 0.35 * seq
```

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Active published jobs remain `<= 500` rows at a time, so fetching `cities=None` when `exact_total == 0` for leave-one-out diagnosis is `< 15ms`. | Pattern 3 | If active jobs grow 10x, replace full-pool leave-one-out with targeted SQL `COUNT(*)` queries per relaxation. |

---

## Open Questions

1. **Duplicate `list_published_candidates` definition in `backend/app/crud/jobs.py`:**
   - What we know: `list_published_candidates` appears at both line 114 and line 213 of `backend/app/crud/jobs.py` `[VERIFIED: backend/app/crud/jobs.py]`.
   - Recommendation: Clean up the duplicate definition while adding `list_published_by_ids` in `crud/jobs.py` so there is a single authoritative candidate query.

---

## Validation Architecture

`workflow.nyquist_validation` is `true` in `.planning/config.json`.

### Test Framework
| Property | Value |
|----------|-------|
| Backend Framework | `pytest 9.1.1` + `pytest-asyncio` (`asyncio_mode = "auto"`) `[VERIFIED: backend/pyproject.toml]` |
| Backend Quick Run | `cd backend && pytest tests/test_intent_*.py tests/test_search_*.py -q` |
| Backend API Integration | `cd backend && pytest tests/test_chat_search_api.py -q` |
| Frontend Framework | `vitest 2.1.9` `[VERIFIED: frontend/package.json]` |
| Frontend Quick Run | `cd frontend && npm run test:chat` (and `npm run test`) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| USR-AI-04 | Equivalent synonyms (`exact`) vs related roles (`approximate`) vs typo/fuzzy similarity (`pg_trgm` / Python fallback) | unit | `cd backend && pytest tests/test_search_matcher.py -q` | ✅ (extend) |
| USR-AI-06 | Turn classification (`new_search`/`refine`/`remove_filter`/`reset`/`followup_question`), deterministic merge, chip removal bypass | unit | `cd backend && pytest tests/test_intent_memory.py tests/test_intent_mapper.py -q` | ❌ Wave 0 (`test_intent_memory.py`) |
| USR-AI-07 | Leave-one-out relaxation with real counts (`> 0`), no silent filter drop, zero-total alternatives | unit + API | `cd backend && pytest tests/test_search_relaxation.py tests/test_chat_search_api.py -q` | ❌ Wave 0 (`test_search_relaxation.py`) |
| USR-AI-08 | Deterministic pt-BR grounded `assistant_message`, real IDs only, compact `ChatResultItem` | unit + API | `cd backend && pytest tests/test_search_responder.py tests/test_chat_search_api.py -q` | ❌ Wave 0 (`test_search_responder.py`) |
| USR-AI-09 | Follow-up Q&A (`best_salary`, `most_benefits`, `no_experience`, `subfilter`, `ordinal`, `how_to_apply`, `compare`), `INT-AI-03` expired job exclusion, no contact leak | unit + API | `cd backend && pytest tests/test_search_followup.py tests/test_chat_search_api.py -q` | ❌ Wave 0 (`test_search_followup.py`) |
| D-03/D-04/D-16 | Frontend `sessionStorage` helpers, filter chips, relaxation state updates, comparison & card rendering | unit (Vitest) | `cd frontend && npm run test` | ✅ (extend `lib/chatApply.test.ts` + add `lib/chatSession.test.ts`) |

### Sampling Rate
- **Per task commit:** `cd backend && pytest tests/test_intent_*.py tests/test_search_*.py -q` (`< 1s`) and `cd frontend && npm run test` (`< 2s`).
- **Per wave merge:** Full backend unit + chat API tests + `cd frontend && npm run lint && npm run test`.
- **Phase gate:** All backend + frontend suites green and `cd frontend && npm run build` clean before verification.

### Wave 0 Gaps
- [ ] `backend/tests/test_intent_memory.py` — covers `new_search`, `refine`, `remove_filter`, `reset`, additive city merge, and `previous_criteria` sanitization.
- [ ] `backend/tests/test_search_relaxation.py` — covers leave-one-out diagnostics, `count > 0` filtering, and `exact == 0 & approximate == 0` alternatives.
- [ ] `backend/tests/test_search_followup.py` — covers `best_salary`, `most_benefits`, `no_experience`, `subfilter`, ordinal lookup, `compare`, `"A combinar"` transparency, and contact non-disclosure.
- [ ] `backend/tests/test_search_responder.py` — covers deterministic pt-BR `assistant_message` templates for exact, approximate-only, zero-results, and follow-up outcomes.
- [ ] `frontend/lib/chatSession.test.ts` — covers `sessionStorage` persistence/isolation/reset and active filter chip removal helpers.

---

## Security Domain

`security_enforcement` is enabled.

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Public anonymous search by design |
| V3 Session Management | yes | Client-side `sessionStorage` isolated per browser tab (cleared on tab close, D-04); server remains stateless |
| V4 Access Control | yes | `shown_job_ids` re-validated against `_published_filters` (`published` + `expires_at > now()`, `INT-AI-03`); `JobPublic` never exposes `contact_email`/`contact_phone` (`D-10`) |
| V5 Input Validation | yes | `ChatSearchRequest` validates `previous_criteria` (`SearchCriteria` with `extra="forbid"`), caps `shown_job_ids` (`max_length=50`) with UUID validation, and uses `<CONSULTA_BUSCA>` delimiters (`SEC-01`) |
| V6 Cryptography | no | No secrets/tokens handled in public search flow |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Tampered `previous_criteria` / `criteria_override` from client | Tampering | Server validates via strict Pydantic `SearchCriteria` (`extra="forbid"`) and re-enforces 4-city whitelist via `resolve_city` |
| Probing unpublished/expired job IDs via `shown_job_ids` | Information Disclosure / Broken Access Control | `list_published_by_ids` always applies `_published_filters` (`status == 'published'` and `expires_at > now()`) |
| Contact harvesting via `"Como me candidatar?"` / follow-up prompts | Information Disclosure | Follow-up handlers never read or serialize `contact_email`/`contact_phone`; always redirect to `?vaga=<id>` modal (`D-10`) |
| Prompt injection in multi-turn NL messages | Elevation of Privilege / Tampering | `<CONSULTA_BUSCA>` delimiters + `sanitize_untrusted`; LLM only outputs structured delta/intent, never SQL or final text |
| Groq quota exhaustion via UI chip/pagination clicks | Denial of Service | Chip removals (`×`), relaxation clicks, `"Nova pesquisa"`, and follow-up Q&A bypass or minimize Groq calls (`GROQ-04`) + `@limiter.limit(chat_search_limit)` |

---

## Sources

### Primary (HIGH confidence — verified in codebase)
- `.planning/phases/43-search-enhancement-memory-no-results/43-CONTEXT.md`
- `.planning/REQUIREMENTS.md` & `.planning/phases/42-user-conversational-search-fundamental/42-RESEARCH.md`
- `backend/app/schemas/chat.py`, `backend/app/schemas/job.py`, `backend/app/models/job.py`
- `backend/app/api/v1/public.py`, `backend/app/crud/jobs.py`
- `backend/app/services/intent/schema.py`, `backend/app/services/intent/client.py`
- `backend/app/services/search/config.py`, `backend/app/services/search/matcher.py`, `backend/app/services/search/ranker.py`
- `backend/app/services/duplicate_detection.py`
- `backend/alembic/versions/0001_initial_jobs.py`, `backend/alembic/versions/0003_search_text_requirements.py`
- `frontend/lib/api.ts`, `frontend/components/board/chat/ChatWidget.tsx`, `ChatPanel.tsx`, `ChatResultsList.tsx`, `ChatResultItem.tsx`
- `backend/pyproject.toml`, `frontend/package.json`

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new dependencies; verified in `pyproject.toml`, `package.json`, and Alembic `0001_initial_jobs.py`.
- Architecture: HIGH — all Phase 42 integration seams and `pg_trgm`/`unaccent` extensions directly verified in codebase.
- Validation & Security: HIGH — existing pytest/Vitest runners executed and verified green; ASVS/STRIDE controls mapped to Phase 43 surfaces.

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (30 days; stable internal architecture)
