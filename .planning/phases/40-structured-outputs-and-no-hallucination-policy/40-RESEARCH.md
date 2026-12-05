# Phase 40: Structured Outputs and No-Hallucination Policy - Research

**Researched:** 2026-12-05
**Domain:** Backend extraction pipeline hardening (FastAPI/Pydantic/Groq strict JSON schema) — salary normalization + semantic validation + no-hallucination enforcement
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Normalização salarial (ADM-AI-07 recorte)

- **D-01:** **Saída canônica em texto.** Normalizar `salary` para formato padrão legível no próprio campo texto (ex.: "R$ 2.500,00", "R$ 2.000,00 a R$ 3.000,00", "A combinar"). Não criar campos numéricos/estruturados novos de salário nesta fase.
- **D-02:** **Salário ambíguo = normaliza + needs_review.** Casos como "até 2 mil", "a partir de R$ 1.800", "2k + comissão", "ganhos de até..." recebem normalização best-effort para texto canônico, mas a vaga é marcada `needs_review` com motivo explícito de ambiguidade salarial.
- **D-03:** **Escopo ADM-AI-07 limitado a salário na Fase 40.** Não expandir para normalização de cargos, siglas de benefícios (VT/VR/VA) ou camada completa de equivalências nesta fase. A implementação deve evitar acoplamento que impeça evolução futura, mas sem entregar essas normalizações agora.
- **D-04:** **Preservar original no metadado de extração/proveniência.** Quando houver normalização salarial, guardar o valor original em metadado de extração/proveniência (auditoria/rastreabilidade), sem poluir o contrato público. Não depender de novo campo público/admin visível; `source_snippet`/texto original continuam como evidência de apoio.

#### Política de não-alucinação (ADM-AI-05)

- **D-05:** **Manifestação por regras + motivos (sem UI nova de confiança).** Manter modelo simples: campos não ancorados viram `null`/limpos/descartados/`needs_review` com motivos claros e acionáveis. Não criar sistema de confiança/proveniência por campo na UI admin nesta fase.
- **D-06:** **Inferência não explícita não é persistida como fato.** Campos inferidos sem evidência explícita no texto (ex.: senioridade, regime CLT/PJ, categoria, modalidade) não devem ser salvos como confirmados. Ficam ausentes (`null`) ou geram motivo/needs_review conforme criticidade; nunca apresentados como confirmados pelo anunciante.
- **D-07:** **Evidência mínima = grounding literal no trecho-fonte.** Para campos críticos (título, cidade, contatos, salário), a confirmação exige ancoragem no texto-fonte (match literal/normalizado equivalente conforme regra de grounding). Resolução de tensão com normalização salarial: primeiro comprovar evidência do salário no texto original (grounding), depois aplicar normalização canônica; a normalização é transformação pós-grounding, não invenção.
- **D-08:** **Ausente vs ambíguo tratados de forma diferente.** Ausente vira `null` (ou default já definido como "A combinar" para salário ausente, conforme regra existente) com motivo quando útil. Ambíguo/inconsistente vira `needs_review` com razão específica. Nunca inventar valor.

#### Validação semântica antes de persistir (ADM-AI-06)

- **D-09:** **Contato inválido: limpar e aplicar D-05.** E-mail malformado ou telefone sem dígitos suficientes é tratado como contato inválido (`null`/limpo). Se restar outro contato válido, o fluxo segue (salvar/needs_review conforme demais regras). Se não restar nenhum contato válido, a vaga é descartada (regra D-05).
- **D-10:** **Salário: parse + plausibilidade.** Validar salários reconhecíveis (valor fixo, faixa, "a combinar") e sinalizar valores incoerentes (negativo, lixo, faixa invertida, "R$ 0" suspeito). Ambíguo/incoerente não deve ser salvo como confirmado silenciosamente; usar normalização best-effort + `needs_review` quando houver evidência, ou motivo claro.
- **D-11:** **Enums/whitelist: preservar raw útil + needs_review fora do contrato.** Valores fora de enum/whitelist suportado não são coagidos silenciosamente para valor "parecido". Preservar raw quando útil e marcar `needs_review` com motivo claro. Padrão já existente para cidade deve ser mantido.
- **D-12:** **Validação semântica centralizada no pipeline.** Concentrar normalização/validação semântica em camada/módulo central chamado pelo extractor antes da persistência (reutilizável por job runner/endpoint de extração). Usar Pydantic/helpers/bibliotecas já presentes no projeto; evitar regra espalhada.

#### Contrato de saída/erro do LLM (ADM-AI-06)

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

### Deferred Ideas (OUT OF SCOPE)

- **ADM-AI-07 completo (cargos/benefícios/siglas/cidade centralizados)** — ampliar além de salário em fase futura, com cuidado para não transformar cargos semelhantes em equivalentes.
- **Proveniência/confiança por campo na UI admin** — usuário escolheu regras+motivos nesta fase; UI de proveniência por campo fica para evolução futura.
- **Validação/normalização de novos enums (modalidade, regime, senioridade etc.)** — só quando esses campos entrarem no contrato/schema com produto definido (evitar inferência).
- **Rastreio detalhado por campo persistido** — além dos motivos agregados, apenas se houver necessidade operacional real.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ADM-AI-05 | Política de não-alucinação: nunca inventar salários/benefícios/empresas/contatos/requisitos/localizações/regime; ausente vira `null`/estado equivalente; diferenciar confirmado/normalizado/ambíguo/ausente; associar campos críticos a trechos do texto quando possível; inferências marcadas como inferências (nunca confirmadas). | Reforça pipeline existente: grounding literal (`grounding.py`) já cobre crítica; D-07 ordena grounding→normalização; D-09 adiciona validação de formato de contato (além de grounding); D-06/D-08 tratados por razões/needs_review; D-16 mantém motivos agregados. |
| ADM-AI-06 | Structured Outputs e validação: JSON Schema Structured Outputs Groq strict; schema centralizado, validação runtime, tipagem consistente, tratamento de respostas inválidas, tentativas limitadas de recuperação, validação monetária/contatos/enums/campos desconhecidos; usar libs já presentes; validar semanticamente antes da persistência mesmo com JSON estruturalmente correto. | Já existe strict schema + Pydantic + 1 repair (`client.py`/`schema.py`). Phase 40 mantém schema simples (D-14), centraliza semântica em módulo novo (`services/extraction/semantic.py`) chamado por `extractor._process_row` antes de persistir, e cobre contato/salário/enum/campo-desconhecido nas regras pós-parse. D-13/D-15 mapeados em client/runner. |
| ADM-AI-07 (recorte salário) | Normalização salarial: normalizar salário para formato canônico legível preservando evidência/original quando necessário. (Recorte de fase: só salário; sem cargos/benefícios/siglas/cidade ampla.) | Novo normalizador salarial determinístico (texto canônico D-01), ambiguidade => needs_review (D-02), original preservado em metadado de extração/proveniência interno (D-04), sem novos campos públicos. |
</phase_requirements>

## Summary

Phase 40 is a **hardening pass on an existing extraction pipeline**, not a new pipeline. The codebase already has the right backbone: Groq strict JSON Schema (`schema.py` + `client.py` with `strict: true`), Pydantic runtime validation, one repair retry, model fallback, delimiter anti-injection, literal grounding (`grounding.py`), D-05/D-06 row classification, and per-batch async persistence (`job_runner.py`). [VERIFIED: codebase read of `backend/app/services/extraction/{schema,client,grounding,extractor,phones}.py`, `backend/app/api/v1/extract.py`, `backend/app/services/extraction/job_runner.py`]

The gap to close for ADM-AI-05/06/07 (salary slice) is concentrated in four places: (1) salary is currently only clipped/grounded/defaulted to `"A combinar"` with no canonical normalization or ambiguity handling; (2) contact validation is grounding-only (format-invalid email/phone strings can survive if literally present in source); (3) semantic/business validation is spread inside `extractor._process_row` rather than a central reusable module (D-12); (4) "0 valid jobs with text present" and "invalid JSON/schema after repair" need explicit pt-BR batch-level outcomes aligned to D-13/D-15. [VERIFIED: codebase read — `_process_row` in `extractor.py` lines ~334-461; `client.py` repair raises `ExtractionAPIError`; `job_runner.py` marks batch ok/failed with no "nenhuma vaga válida" warning]

**Primary recommendation:** Add a pure, testable `backend/app/services/extraction/semantic.py` (central validator/normalizer) called by `extractor._process_row` after grounding and before persistence decisions; keep schema strict/simple; implement conservative salary parsing/normalization (text-only canonical) + ambiguity reasons; add email format validation reusing existing libs; surface D-15 "nenhuma vaga válida identificada" as batch/job warning (pt-BR) while keeping batch outcome non-failing.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| LLM structured extraction (shape guarantee) | API / Backend (Groq client) | — | `client.py` owns strict schema call + repair/fallback; external provider boundary. |
| Anti-hallucination grounding (evidence anchor) | API / Backend (extraction service) | — | Deterministic text check against source chunk; must run server-side before persistence. |
| Salary normalization (canonical text) | API / Backend (extraction service) | — | Business rule/normalization; deterministic, post-grounding (D-07). |
| Semantic validation (contacts/salary/enum plausibility) | API / Backend (extraction service) | — | Must gate persistence; cannot rely on LLM or frontend. |
| Persistence / batch state / alerts | API / Backend (DB + job runner + CRUD) | — | Transactions, batch status, warning/error messages, provenance context. |
| Admin progress/alerts display | Frontend (Next.js client) | API / Backend | Frontend only renders existing job/batch/discarded contracts; no new confidence UI (D-05). |
| Public board rendering of salary | Frontend | — | Already displays `salary` text as-is; no contract change needed (D-01). |

## Standard Stack

### Core (already in project — reuse, do not add)

| Library | Version (project) | Purpose | Why Standard | Confidence |
|---------|-------------------|---------|--------------|------------|
| Pydantic | 2.12.5 (installed per `requirements.txt` / env) | Schema validation, typed models, field normalization hooks | Already used for LLM output, API schemas, job update validation; supports strict runtime validation. [VERIFIED: codebase + `.venv`/requirements] | HIGH |
| Groq Python SDK (`groq`) | 1.1.2 (installed) | Strict Structured Outputs chat completions | Already integrated with `response_format json_schema strict`; handles Groq API errors/retry surface. [VERIFIED: codebase + requirements] | HIGH |
| FastAPI | 0.135.3 (installed) | Admin extraction API | Existing endpoint/orchestration surface. [VERIFIED: codebase] | HIGH |
| SQLAlchemy async + asyncpg | 2.0.x / asyncpg (project) | Persistence for jobs/extraction jobs/batches | Existing transactional write path. [VERIFIED: codebase] | HIGH |
| pytest / pytest-asyncio | project test stack | Unit/API tests | Existing extraction tests use it. [VERIFIED: `backend/tests/test_extractor.py`, `test_extract_api.py`] | HIGH |

### Supporting (existing helpers to reuse)

| Library/Module | Version | Purpose | When to Use | Confidence |
|---------|---------|---------|-------------|------------|
| `app.services.extraction.grounding.normalize_for_grounding/is_grounded` | internal | Literal/normalized evidence anchor | Before accepting/normalizing critical fields (D-07). [VERIFIED: codebase] | HIGH |
| `app.services.extraction.phones.normalize_phone` | internal | Deterministic pt-BR phone normalization to E.164 | Contact format/validity check (D-09). [VERIFIED: codebase] | HIGH |
| `email-validator` (via Pydantic ecosystem) / Pydantic `EmailStr` pattern | already present in project deps | Email format validation reference | D-09 email validity; prefer deterministic check consistent with existing project usage (`schemas/job.py` imports EmailStr/validation patterns exist in project). [VERIFIED: `backend/app/schemas/job.py` uses Pydantic validation; dep present in stack] | MEDIUM |
| `re` / `unicodedata` (stdlib) | stdlib | Salary parsing/normalization tokens | Deterministic canonicalization, no new dep. [VERIFIED: stdlib] | HIGH |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Hand-rolled conservative salary parser (stdlib `re`) | New parsing lib (price-parser/money libs) | New dep + locale edge mismatch + overkill for pt-BR salary text slice; forbidden by "use libs already present / avoid new deps" spirit. |
| Central `semantic.py` pure functions | More logic inside `_process_row` | Faster now but violates D-12 and makes ADM-AI-07 evolution harder / harder to test. |
| JSON Schema enum/regex for business rules | Keep strict shape-only schema (chosen) | Schema-level business constraints increase brittle Groq strict failures and reduce recoverability (D-14). |
| New DB columns for salary provenance | Reuse extraction-job JSON context (`last_candidate_context`) + in-memory candidate field | DB column is stronger audit trail but needs migration and risks contract drift; D-04/D-16 allow internal metadata and do not require per-row persisted provenance system. |

**Installation:** None required (no new packages).

**Version verification:** Existing stack verified from installed project deps (`groq==1.1.2`, `pydantic==2.12.5`, FastAPI present). No new packages proposed. [VERIFIED: local environment/read]

## Architecture Patterns

### Recommended Project Structure (delta for this phase)

```
backend/app/services/extraction/
├── schema.py          # strict LLM shape only (keep simple, D-14)
├── client.py          # Groq strict call + 1 repair + fallback (D-13)
├── grounding.py       # literal/normalized evidence anchor (D-07)
├── phones.py          # phone normalization (reuse)
├── preprocessing.py   # existing
├── semantic.py        # NEW: centralized semantic normalization/validation (D-12)
├── extractor.py       # orchestrates: grounding -> semantic -> classify/discard/review
└── job_runner.py      # batch persistence/status/warnings (D-13/D-15 surfaced)
```

### Pattern 1: Grounding first, normalization second (D-07)
**What:** For each critical field, confirm evidence in source chunk (literal/normalized-equivalent) before accepting/normalizing. Salary is grounded as evidence, then normalized canonically; normalization never "creates" salary.
**When to use:** All critical fields (title, city, contacts, salary). Especially salary.
**Example:**
```python
# Source: codebase pattern (extractor.py + grounding.py) [VERIFIED: codebase]
haystack = normalize_for_grounding(chunk)
raw_salary = (row.salary or "").strip()
salary_grounded = bool(raw_salary) and is_grounded(raw_salary, haystack)
if not raw_salary:
    salary_out = SalaryNormalization(canonical="A combinar", ambiguous=False, reason=None, original=None)
elif not salary_grounded:
    # D-07/D-05: ungrounded critical value is not accepted as fact
    salary_out = SalaryNormalization(canonical="A combinar", ambiguous=False,
                                     reason="campo 'salary' não confere com o texto-fonte", original=raw_salary)
else:
    salary_out = normalize_salary_text(raw_salary)  # D-01/D-02/D-10, post-grounding
```

### Pattern 2: Central semantic validation module (D-12)
**What:** One module exposes pure functions returning structured decisions (value + reasons + flags), no DB/HTTP. `extractor` consumes decisions.
**When to use:** Every extracted row before persistence.
**Example:**
```python
# Proposed shape (discretion) [ASSUMED design, constrained by D-12/D-16]
@dataclass
class SalaryNormalization:
    canonical: str                 # text-only (D-01)
    original: str | None           # preserved when transformed/ambiguous (D-04)
    ambiguous: bool                # drives needs_review (D-02/D-08/D-10)
    reason: str | None             # pt-BR actionable reason

def normalize_salary_text(raw: str) -> SalaryNormalization: ...
def validate_contact_email(raw: str | None) -> str | None: ...  # None when invalid (D-09)
def is_plausible_salary(canonical: str) -> tuple[bool, str | None]: ...
```

### Pattern 3: Outcome taxonomy (D-05/D-08/D-09)
**What:** Map each defect to one of: `discard row`, `clear field + needs_review reason`, `normalize + keep`, `normalize + needs_review reason`. Only missing/ungrounded title or no valid contact discards row.
**When to use:** Contact invalidity, salary ambiguity, out-of-whitelist city, ungrounded minor fields.
**Example:**
```python
# D-09 [VERIFIED decision]
email = validate_contact_email(grounded_email)  # invalid => None
phone = normalize_phone(raw_phone)               # invalid/insufficient => None
if email is None and phone is None:
    return None, CandidateOutcome.discard, "sem contato válido"
```

### Pattern 4: Batch-level contract for LLM/output failures (D-13/D-15)
**What:** Schema-invalid after one repair => `ExtractionAPIError` (pt-BR) => runner marks batch failed; other batches continue. Zero valid jobs but text present => batch `ok` with warning "Nenhuma vaga válida identificada neste lote." and discarded reasons preserved.
**When to use:** `client.py` repair exhaustion; `job_runner.py` post-extraction result handling.
**Example:**
```python
# D-15 handling in job_runner after extraction (proposed) [ASSUMED placement]
if not rows and result.discarded:
    batch_warning = (batch_warning or "Nenhuma vaga válida identificada neste lote.")
```

### Anti-Patterns to Avoid
- **Normalizing before grounding:** would "launder" hallucinated salary into canonical fact (violates D-07).
- **Putting business semantics into JSON Schema strict:** brittle rejections / repair loops (violates D-14).
- **Coercing unknown city to nearest supported city:** silent data corruption (violates D-11 / existing D-06 rule).
- **Adding numeric salary columns / public contract fields:** scope creep (violates D-01/D-04).
- **Spreading salary/contact rules across extractor + runner + API:** violates D-12 and causes drift (runner currently duplicates "A combinar" default).
- **Failing whole job on one bad batch / on zero-valid batch:** violates D-13/D-15.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON shape guarantee from LLM | bespoke JSON parser/heuristics as primary gate | Groq `json_schema` strict + Pydantic `model_validate_json` (existing) | Strict mode gives structural guarantee; Pydantic gives typed validation. [VERIFIED: client.py/schema.py] |
| Phone validity/normalization | ad-hoc digit stripping in extractor | `phones.normalize_phone` (existing) | Already handles BR DDD/length/+55 rules and returns None safely. [VERIFIED: phones.py] |
| Grounding text match | naive `in` on raw strings | `normalize_for_grounding` + `is_grounded` (existing) | Handles accents/case/punctuation; idempotent. [VERIFIED: grounding.py] |
| Email basic format check | complex custom RFC parser | small deterministic validator aligned with project/Pydantic (`EmailStr` semantics) | Sufficient for D-09; avoid over-accepting garbage. [VERIFIED: project uses Pydantic/email-validator] |
| Batch/job state transitions | ad-hoc SQL in endpoint | existing `crud/extraction_jobs.py` + `job_runner.py` transitions | Already encodes retry/cancel/cap/stale-lease semantics. [VERIFIED: codebase] |

**Key insight:** This phase's risk is semantic correctness (false positives/false negatives in validation), not transport/framework plumbing. Keep plumbing unchanged; add small deterministic rules.

## Common Pitfalls

### Pitfall 1: Normalization invents evidence (D-07 violation)
**What goes wrong:** Salary "R$ 2.500" accepted because normalizer can parse it, even though value was not grounded in source.
**Why it happens:** Normalizer wired before/without grounding check.
**How to avoid:** Gate on `is_grounded(raw_salary, haystack)` first; only then normalize. Keep ungrounded salary as cleared + reason (or discard path per field criticality) consistent with existing behavior.
**Warning signs:** Tests where source lacks salary but candidate gets canonical salary.

### Pitfall 2: Ambiguous salary silently becomes confirmed
**What goes wrong:** "até 2 mil / a partir de / 2k + comissão" saved as clean salary with no needs_review.
**Why it happens:** Parser extracts number and drops qualifier.
**How to avoid:** Detect qualifier tokens (`até`, `a partir`, `acima de`, `+ comissão`, `variável`, `por dia/semana` when ambiguous context) => `ambiguous=True`, reason, still return best-effort canonical text (D-02).
**Warning signs:** No `needs_review` reason containing "ambiguidade salarial".

### Pitfall 3: Contact "present but invalid" bypasses D-09
**What goes wrong:** `foo@bar` or `11999` passes grounding (literal appears) and is persisted.
**Why it happens:** Current code checks grounding only; no format validation.
**How to avoid:** After grounding, validate email format and phone via `normalize_phone`; invalid => `None`; if both None => discard "sem contato válido" (D-05/D-09).
**Warning signs:** Persisted job with unusable contact that existed in text.

### Pitfall 4: Schema made too strict (D-14 violation)
**What goes wrong:** Groq strict schema rejects valid-ish outputs (enum/format) causing more batch failures.
**Why it happens:** Moving business rules into JSON Schema.
**How to avoid:** Keep schema shape-only (types/nullability/required/additionalProperties false) as today; do business rules in `semantic.py`.
**Warning signs:** Rise in "Resposta do LLM inválida..." batch failures on normal inputs.

### Pitfall 5: Runner/extractor drift on salary default
**What goes wrong:** One path writes `"A combinar"`, other writes `None`/raw.
**Why it happens:** Salary default duplicated in `extractor._process_row` and `job_runner.py`.
**How to avoid:** Single source of truth in semantic normalizer; runner should consume normalized candidate value (or reuse same helper) and not re-decide.
**Warning signs:** Inconsistent salary for same case across code paths.

### Pitfall 6: 0-valid batch treated as failure or silent empty success
**What goes wrong:** Batch fails (bad UX) or succeeds with no alert (admin confused).
**Why it happens:** Missing D-15 branch.
**How to avoid:** If text present and no valid jobs saved/kept, mark batch ok + warning "Nenhuma vaga válida identificada neste lote." + keep discarded reasons.
**Warning signs:** Empty result with no actionable message.

### Pitfall 7: Provenance leaks into public/admin contracts or breaks schema
**What goes wrong:** New field appears in API response or breaks existing Pydantic model parsing.
**Why it happens:** Added to `Job`/`JobPublic`/`JobAdmin` or to strict LLM schema.
**How to avoid:** Keep provenance internal: `JobCandidate` optional field and/or `ExtractionJobBatch.last_candidate_context` JSON only. No `jobs` table column, no public schema change. [VERIFIED: D-04/D-05]
**Warning signs:** Frontend type mismatch or migration added unnecessarily.

## Code Examples

### Existing strict Groq call (keep) 
```python
# Source: backend/app/services/extraction/client.py [VERIFIED: codebase]
response_format = {
    "type": "json_schema",
    "json_schema": {"name": SCHEMA_NAME, "strict": True, "schema": EXTRACTION_JSON_SCHEMA},
}
# one repair attempt on ValidationError, then:
raise ExtractionAPIError("Resposta do LLM inválida mesmo após correção.", model=model)
```

### Existing grounding gate (reuse, D-07)
```python
# Source: backend/app/services/extraction/grounding.py [VERIFIED: codebase]
normalized_needle = normalize_for_grounding(needle)
if not normalized_needle:
    return False
return normalized_needle in haystack_normalized
```

### Salary normalization contract (recommended, D-01/D-02/D-04/D-10)
```python
# Source: recommended for backend/app/services/extraction/semantic.py [ASSUMED design]
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class SalaryNormalization:
    canonical: str
    original: str | None
    ambiguous: bool
    reason: str | None

_AMBIGUOUS_MARKERS = ("ate ", "a partir", "acima de", "comissao", "variavel", "ganhos", "+")
_MONEY_RE = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?")

def normalize_salary_text(raw: str) -> SalaryNormalization:
    original = (raw or "").strip()
    low = original.lower()
    if not original or low in {"a combinar", "nao informado", "não informado"}:
        return SalaryNormalization("A combinar", None, False, None)
    # parse numbers/ranges conservatively -> canonical "R$ 1.800,00" / range / "A combinar"
    # if qualifier/range-open/comissao -> ambiguous=True, reason="salário ambíguo: ..."
    ...
```

### Email format validation (D-09, reuse project style)
```python
# Source: pattern aligned with project Pydantic/email validation usage [VERIFIED pattern direction]
import re
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

def validate_contact_email(value: str | None) -> str | None:
    v = (value or "").strip()
    if not v:
        return None
    return v if _EMAIL_RE.fullmatch(v) else None
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Prompt-only JSON "please return JSON" | Structured Outputs / `json_schema` strict + Pydantic re-validation | already adopted in codebase (Phase 2/39) | Structural conformance guaranteed at decode layer; semantic rules still required. [VERIFIED: client.py] |
| Scattered field checks in orchestrator | Central semantic validation module called pre-persistence | Phase 40 target | Testable, reusable, prevents drift (D-12). |
| Salary = clip + default "A combinar" | Salary = grounding evidence -> canonical text normalization -> ambiguity reason | Phase 40 target | Meets ADM-AI-07 slice without schema/DB expansion. |

**Deprecated/outdated:**
- Relying on LLM to decide truth/normalization: disallowed by project guardrail ("LLM extrai parâmetros; regras de negócio são determinísticas"). [VERIFIED: 39-CONTEXT/STATE decisions]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The best internal place for D-04 salary original provenance (no migration/public field) is `JobCandidate` optional field + `ExtractionJobBatch.last_candidate_context` JSON (and/or discard reason text), not a `jobs` DB column. | Architecture/Code Examples | Low-medium: provenance may be less queryable than a column, but satisfies D-04/D-16 and avoids contract/migration risk; can be promoted later. |
| A2 | Email validity can use a simple deterministic format check consistent with existing project validation (Pydantic/email-validator semantics) rather than adding a new validator dependency. | Standard Stack/Don't Hand-Roll | Low: false negatives/positives on edge emails; mitigated by conservative rule and D-09 fallback (clear invalid). |
| A3 | "Nenhuma vaga válida identificada neste lote." should be surfaced as batch/job `warning_message` (and batch remains ok/partial per existing aggregate semantics) to satisfy D-15 without inventing a new status. | Architecture/Batch contract | Low: copy/placement may differ; admin still sees actionable alert. Planner should pin exact message/field. |
| A4 | Ambiguity markers list (`até`, `a partir`, `acima de`, `+ comissão`, `variável`, `ganhos`) is sufficient conservative heuristic for D-02/D-10 initial slice. | Code Examples | Medium: some ambiguous phrasing missed => treated as confirmed; mitigate with conservative tests and needs_review on unknown/unparseable numeric forms. |

**If any of A1/A3/A4 are wrong:** adjust in plan with no scope expansion (still salary-only, no public contract change).

## Open Questions (RESOLVED)

1. **Where exactly to persist D-04 salary original (no migration)?**
   - RESOLVED: Store `salary_original` on the internal extraction candidate (`JobCandidate.salary_original`) and include it in extraction-job `last_candidate_context` JSON (and merge context where applicable). No DB migration, no public/admin schema field. Also include original in aggregated needs_review reason text when normalized/ambiguous (e.g., "sal?rio amb?guo ... (original: 'at? 2 mil')") so the admin sees it without contract change. Satisfies D-04/D-16 conservatively.

2. **How to represent "normalized but ambiguous" in text (D-01/D-02)?**
   - RESOLVED: Use conservative canonical text forms only (no numeric/structured salary fields): keep/normalize to readable BRL text such as `"A combinar"`, `"R$ 2.000,00"`, `"R$ 2.000,00 a R$ 3.000,00"`, `"A partir de R$ 1.800,00"`, `"At? R$ 2.000,00"`, or `"R$ 2.000,00 + comiss?o"` depending on grounded evidence. Any ambiguous/open-ended/composite case is best-effort normalized AND marked `needs_review` with an explicit pt-BR reason that includes the original when useful. Never persist ambiguous salary as silently confirmed.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python + project venv deps | backend tests/runtime | ✓ | Python project env (`.venv` present) | — |
| Groq API (external) | live extraction | ✓ (code path) | API key required at runtime (`GROQ_API_KEY`) | Tests mock client; endpoint returns 503 when key missing (existing) |
| Postgres/Neon | persistence | ✓ (project configured) | project config | — |
| Node/Next toolchain | frontend build (no planned FE logic change) | ✓ | project | — |

**Missing dependencies with no fallback:** None identified.
**Missing dependencies with fallback:** `GROQ_API_KEY` absent => extraction unavailable (already handled with 503). [VERIFIED: extract.py]

## Validation Architecture

> `workflow.nyquist_validation` is enabled in `.planning/config.json` (key present, `true`).

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio (backend) |
| Config file | `backend/pyproject.toml` / pytest config in project |
| Quick run command | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py -q` |
| Full suite command | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py tests/test_extract_api.py tests/test_extraction_job_runner.py -q` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ADM-AI-05 | Ungrounded salary/contact not accepted as fact; invalid contact cleared and row discarded only when no valid contact remains; absent vs ambiguous handled differently | unit | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py -k "grounded or contact or salary" -q` | ✅ (extend) |
| ADM-AI-05 | No inferred non-explicit field persisted as confirmed (regression guard on existing fields) | unit | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py -k "ungrounded or needs_review" -q` | ✅ (extend) |
| ADM-AI-06 | Invalid JSON/schema after repair => batch failure pt-BR actionable; 0 valid jobs with text => batch ok with alert; semantic validation runs before persistence | unit/integration | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_job_runner.py tests/test_extract_api.py -k "invalid or zero_valid or alerta or schema" -q` | ✅ (extend) |
| ADM-AI-06 | Schema remains strict/simple (shape/types/required/additionalProperties) | unit | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extraction_core.py -k "schema or ExtractedJobRaw" -q` | ✅ |
| ADM-AI-07 (salary slice) | Canonical text normalization (fixed/range/a combinar), ambiguous => needs_review+reason, preserves original in provenance metadata, no numeric public field | unit | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py -k "salary" -q` | ❌ Wave 0 (salary cases) |

### Sampling Rate
- **Per task commit:** `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py -q`
- **Per wave merge:** `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py tests/test_extract_api.py tests/test_extraction_job_runner.py -q`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_extractor.py` — add salary normalization/ambiguity/plausibility + contact-format-invalid + zero-valid-alert cases (ADM-AI-05/06/07)
- [ ] `backend/tests/test_extraction_core.py` — add semantic normalizer unit cases (if module extracted as pure functions) for salary parsing matrix
- [ ] `backend/tests/test_extraction_job_runner.py` — add D-15 batch warning/no-invented-job persistence case
- [ ] `backend/tests/test_extract_api.py` — only if API-visible warning contract changes (likely not needed)

*(Framework already exists; gaps are test cases, not infra.)*

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (not changed) | Existing admin JWT guard on `/admin/*` |
| V3 Session Management | no | Existing JWT/session model |
| V4 Access Control | yes (existing boundary) | Keep extraction endpoints admin-only (`require_admin`) [VERIFIED: extract.py] |
| V5 Input Validation | yes | Strict JSON schema + Pydantic + deterministic semantic validation + grounding before persistence |
| V6 Cryptography | no | No crypto changes |

### Known Threat Patterns for This Phase

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Prompt injection via pasted text | Tampering / Elevation | Existing delimiter wrapping + neutralization; keep LLM output untrusted (EXTR-08/T-02-04). [VERIFIED: client.py] |
| LLM hallucinated field values | Tampering / Info integrity | Grounding literal/normalized evidence before accept; semantic validation; discard/needs_review rules. [VERIFIED: grounding.py/extractor.py] |
| Invalid contact persisted (phishing/usability) | Tampering | Format validation + grounding + D-05 discard when no valid contact. |
| Malformed/oversized LLM or input causing unsafe persistence | DoS / Integrity | Existing size caps, bounded retries, strict schema, clip limits, batch isolation. [VERIFIED: extractor/client/config] |

## Sources

### Primary (HIGH confidence)
- `backend/app/services/extraction/schema.py` — strict JSON schema, Pydantic models, delimiter constants [VERIFIED: codebase]
- `backend/app/services/extraction/client.py` — strict response_format, 1 repair, model fallback, 429 handling, prompt delimiters [VERIFIED: codebase]
- `backend/app/services/extraction/grounding.py` — normalized literal grounding [VERIFIED: codebase]
- `backend/app/services/extraction/extractor.py` — row processing, D-05/D-06, salary default/clipping, discard reasons [VERIFIED: codebase]
- `backend/app/services/extraction/phones.py` — phone normalization [VERIFIED: codebase]
- `backend/app/services/extraction/job_runner.py` — batch persistence, cap/failure handling, salary default duplication [VERIFIED: codebase]
- `backend/app/api/v1/extract.py` — admin endpoints, 413/503/422 behavior, async job contract [VERIFIED: codebase]
- `backend/app/schemas/extract.py`, `backend/app/models/job.py`, `backend/app/models/extraction_job.py`, `backend/app/crud/jobs.py` — contracts/persistence surfaces [VERIFIED: codebase]
- `backend/tests/test_extractor.py`, `test_extraction_core.py`, `test_extract_api.py`, `test_extraction_job_runner.py` — existing test patterns/coverage [VERIFIED: codebase]
- `.planning/phases/40-structured-outputs-and-no-hallucination-policy/40-CONTEXT.md` — locked decisions D-01..D-16 [VERIFIED: file]

### Secondary (MEDIUM confidence)
- `.planning/REQUIREMENTS.md` ADM-AI-05/06/07 definitions — requirement wording/scope [VERIFIED: file]
- Project stack notes (`.planning/research/STACK.md`) for library versions/context [VERIFIED: file; versions may drift from installed]

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - existing repo stack; no new dependencies
- Architecture: HIGH - grounded in current extraction code and locked D-01..D-16
- Pitfalls: HIGH - directly derived from current code gaps vs locked decisions

**Research date:** 2026-12-05
**Valid until:** 2026-12-19 (stable internal codebase patterns; recheck if extraction pipeline files changed)
