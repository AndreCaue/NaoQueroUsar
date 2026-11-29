# Phase 35: Salary Default Normalization - Research

**Researched:** 2026-11-29
**Domain:** Brownfield backend write-boundary normalization (FastAPI/Pydantic v2/SQLAlchemy) + admin UI behavior verification
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
### Semântica de atualização parcial (admin PUT/update)
- **D-01:** `salary` omitido no payload de `PUT /admin/jobs/{id}` (campo ausente via `exclude_unset`) **não muta** o valor atual no banco.
- **D-02:** `salary` enviado explicitamente como `null`, `""` ou string somente com espaços em branco **normaliza para `"A combinar"`** em escritas tocadas.
- **D-03:** O admin **não pode limpar** salário para `null` em vaga tocada; ação de limpar resulta em `"A combinar"`.
- **D-04:** Valor de `salary` explícito não vazio com espaços nas bordas deve receber **trim** e preservar o conteúdo significativo. (Decisão do usuário: preferir trim em vez de preservar whitespace sujo; compatível com SALR-02 ao preservar o valor informado.)

### Revisar/aprovar sem edição
- **D-05:** `PATCH /admin/jobs/{id}/approve` sem edição de campos: se `salary` estiver `null`/vazio/só espaços, **normalizar para `"A combinar"`** durante a ação de revisão/aprovação.
- **D-06:** Se `salary` já for explícito não vazio no approve sem edição, **preservar como está** (sem mutação/trim desnecessário).
- **D-07:** Boundaries de normalização em fluxos admin atuais: **`PUT /admin/jobs/{id}`** e **`PATCH /admin/jobs/{id}/approve`**. Novos endpoints de escrita de Job devem seguir a mesma regra de normalização.

### Legado não tocado na UI
- **D-08:** Sem backfill em DB. Vagas legadas não tocadas com `salary` null/vazio continuam com estado armazenado atual; UI pública (cards/detalhe/chat) e UI admin (fila/revisão/detalhes) **mantêm comportamento atual** (ocultar/não mostrar salário ou vazio), sem fallback de apresentação.
- **D-09:** Qualquer fallback visual `"A combinar"` seria apenas apresentação e **nunca deve persistir** no banco automaticamente; respeitar "sem backfill em vagas existentes não tocadas".
- **D-10:** No diálogo de edição admin, ao abrir vaga legada com `salary` null, o campo vem **vazio**. Se o admin salvar sem preencher, a escrita normaliza para `"A combinar"` conforme SALR-02.

### OpenCode's Discretion
- Forma exata de centralizar a normalização (helper/schema/service/crud) desde que aplicada nos boundaries definidos e coberta por testes.
- Mensagem/shape de erro interno não visível ao usuário, desde que comportamento externo permaneça claro e compatível.
- Estratégia de testes (unitários de schema/extractor/crud + integração API) e organização de fixtures.
- Se normalização em approve deve ocorrer por helper compartilhado com update/extraction, desde que não crie mutações fora do escopo.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SALR-01 | Na extração de novas vagas, salário ausente/vazio/em branco é normalizado para `"A combinar"`. | Extraction write boundary traced: `extractor._process_row` produces candidate salary, `api/v1/extract.py` builds persisted rows, `crud.bulk_create_pending` persists. Normalize salary in extractor post-grounding/clip (or a shared helper called there) so every extracted row persisted has a non-empty salary default. |
| SALR-02 | Ao editar/salvar/revisar vaga no admin, salário ausente/vazio/em branco é normalizado para `"A combinar"`; valores explícitos não vazios são preservados; sem backfill em vagas existentes não tocadas. | Admin write boundaries traced: `PUT /admin/jobs/{id}` uses `JobUpdate` + `crud.update_job(exclude_unset=True)`; `PATCH /admin/jobs/{id}/approve` uses `crud.approve_job`. Normalize explicit blank/null/whitespace in JobUpdate while preserving omitted-field semantics; normalize missing/blank salary during approve only when needed. No migration/backfill. |
</phase_requirements>

## Project Constraints (from AGENTS.md)

- **Brownfield GSD workflow:** changes must be planned/executed through GSD; research should produce plan-ready evidence, not ad-hoc edits. [VERIFIED: AGENTS.md]
- **Stack fixed:** Next.js 16 App Router + Tailwind v4 frontend; FastAPI + Pydantic v2 + SQLAlchemy 2.x async backend; Neon Postgres; Groq extraction; Cloudflare Turnstile; Vercel/Railway/Render deploy. No new runtime dependency needed for this phase. [VERIFIED: AGENTS.md, pyproject.toml]
- **Core value/frictionless public flow:** salary normalization must not add public friction or change legacy public display behavior for untouched rows. [VERIFIED: AGENTS.md, CONTEXT.md D-08/D-09]
- **Admin-only operation:** write boundaries are admin/extraction flows; keep auth/guards unchanged. [VERIFIED: AGENTS.md, backend/app/api/v1/admin.py]
- **pt-BR:** user-facing/admin-facing errors remain pt-BR where applicable; this phase expects no new user-facing error text unless necessary. [VERIFIED: AGENTS.md]
- **TDD/test discipline by repo convention:** project config has `workflow.nyquist_validation=true`; phase should include automated verification mapping and Wave 0 gaps. [VERIFIED: .planning/config.json]

## Summary

Phase 35 is a small, high-risk-for-regressions normalization phase: every *touched* job write must persist a meaningful salary string (`"A combinar"` for missing/blank/whitespace) while *untouched* legacy rows remain byte-for-byte semantically unchanged in DB. The codebase already has clear write boundaries: extraction rows are assembled in `backend/app/api/v1/extract.py` and persisted by `backend/app/crud/jobs.py::bulk_create_pending`; admin edits go through `JobUpdate` validation and `crud.update_job` with `exclude_unset=True`; approvals go through `crud.approve_job`.

The main subtlety is **not** adding a dependency or schema migration; it is preserving partial-update semantics. D-01 requires omitted salary in PUT to not mutate. D-02/D-03 require explicit null/blank/whitespace to normalize to `"A combinar"`. Pydantic v2 behavior verified locally (Python 3.x, Pydantic 2.11.10 installed in backend env): a `field_validator(..., mode="before")` is **not** called for omitted fields, is called for explicit `null`, and omitted fields are absent from `model_fields_set`. This makes a before-validator or an explicit `model_fields_set` guard safe for D-01. A model-after validator using `model_fields_set` is also safe and very explicit.

**Primary recommendation:** Centralize normalization in a tiny shared helper (e.g., `normalize_salary` returning `str`) used at three boundaries: extractor post-grounding/clip (SALR-01), JobUpdate normalization only when salary is present in `model_fields_set` (SALR-02/D-01-D-04), and `approve_job` only when current salary is missing/blank (SALR-02/D-05-D-06). Do not add DB backfill, do not add presentation fallback, and do not mutate non-empty salary on approve.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Salary normalization rule (`null/blank/whitespace -> "A combinar"`, trim non-empty) | API / Backend domain logic | — | Business rule must be enforced at write boundaries before persistence; frontend cannot be authoritative. [VERIFIED: CONTEXT.md, backend schemas/crud/extractor] |
| Partial-update semantics (`exclude_unset`) | API / Backend schema+CRUD | — | `JobUpdate` and `update_job` own partial update contract; D-01 is a persistence contract, not UI. [VERIFIED: backend/app/schemas/job.py, backend/app/crud/jobs.py] |
| Approve-without-edit normalization | API / Backend CRUD/endpoint | — | `approve_job` is single approval write boundary; endpoint has no salary input. [VERIFIED: backend/app/crud/jobs.py, backend/app/api/v1/admin.py] |
| Legacy display (no fallback) | Frontend UI | — | Public/admin components already hide missing salary; D-08/D-09 keep this behavior. [VERIFIED: JobCard.tsx, JobDetailDialog.tsx, ChatResultItem.tsx, ReviewRow.tsx, EditJobDialog.tsx] |
| Verification | Test suite (pytest) | — | No DB migration/runtime infra change; pytest covers schema/extractor/API/crud behavior. [VERIFIED: backend/pyproject.toml] |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard | Confidence |
|---------|---------|---------|--------------|------------|
| Python | >=3.11 (project requires) | Backend runtime | Project baseline; async SQLAlchemy/FastAPI stack. [VERIFIED: backend/pyproject.toml] | HIGH |
| FastAPI | 0.143.0 | Admin/extract HTTP boundaries | Existing endpoints are write boundaries for SALR-02. [VERIFIED: backend/pyproject.toml, admin.py, extract.py] | HIGH |
| Pydantic | 2.14.1 (declared), 2.11.10 installed in env | Input normalization/validation | `JobUpdate` is the natural place to enforce D-01-D-04. Behavior verified locally. [VERIFIED: pyproject.toml, local `python -c "import pydantic; print(pydantic.__version__)"`, field_validator probe] | HIGH |
| SQLAlchemy | 2.1.4 async | ORM persistence | `Job.salary` is nullable `String(80)`; CRUD writes happen through ORM models. [VERIFIED: pyproject.toml, models/job.py, crud/jobs.py] | HIGH |
| pytest / pytest-asyncio | 9.1.1 / >=1.0.0,<2.0.0 | Automated tests | Existing backend tests use pytest-asyncio/async tests. [VERIFIED: pyproject.toml, tests/] | HIGH |

### Supporting
| Library | Version | Purpose | When to Use | Confidence |
|---------|---------|---------|-------------|------------|
| None | — | — | No new library needed. Use existing Pydantic validators/helpers and pytest. | HIGH |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Shared helper + boundary application | DB trigger/migration default | Trigger/default would risk hidden writes/backfill semantics and is harder to align with D-01/D-06/D-08. Rejected. [VERIFIED: D-08, models/job.py has no salary trigger] |
| Normalize in JobUpdate + approve_job + extractor | Normalize only in CRUD bulk/update | CRUD-only misses extraction pre-persist representation and makes it harder to test extractor contract; extractor already owns field grounding/clipping. Prefer boundary normalization at extractor for SALR-01. [VERIFIED: extractor.py, extract.py] |
| `model_fields_set`-aware normalization | Always-normalize field default | Always-normalize would break D-01 by mutating omitted salary. Rejected. [VERIFIED: D-01, Pydantic probe] |

**Installation:**
```bash
# No new packages required.
```

**Version verification:** Verified locally in repo environment: `python -c "import pydantic; print(pydantic.__version__)"` => `2.11.10`; backend `pyproject.toml` declares `pydantic==2.14.1`. Planner should use APIs compatible with Pydantic v2. [VERIFIED: local command, backend/pyproject.toml]

## Architecture Patterns

### Recommended Project Structure
```text
backend/app/
├── schemas/job.py                 # JobUpdate salary normalization (D-01..D-04)
├── crud/jobs.py                   # approve_job/update_job write boundaries
├── api/v1/admin.py                # admin endpoints (no contract change expected)
├── api/v1/extract.py              # extraction persistence boundary
└── services/extraction/extractor.py # SALR-01 normalization during candidate build

backend/tests/
├── test_extractor.py              # unit: extraction salary normalization
├── test_extract_api.py            # API: persisted extraction rows
├── test_admin_jobs.py             # API: PUT/approve salary semantics
└── (optional new) test_job_salary_normalization.py
```

### Pattern 1: Boundary normalization with explicit `model_fields_set` guard
**What:** Normalize salary only when the field is explicitly present in `JobUpdate`.
**When to use:** `PUT /admin/jobs/{id}` / any admin partial update schema for Job.
**Example:**
```python
# Source: backend/app/schemas/job.py (current pattern) + local Pydantic 2.11.10 probe [VERIFIED]
@field_validator("salary", mode="before")
@classmethod
def _normalize_salary(cls, value: str | None) -> str:
    if value is None:
        return "A combinar"
    stripped = str(value).strip()
    return stripped or "A combinar"
```

**Critical note:** Pydantic 2.11.10 probe showed before-validator is NOT called for omitted fields; called for explicit `None` and explicit values. That preserves D-01 while satisfying D-02/D-03. Planner should still add regression tests for omitted salary. [VERIFIED: local python probe]

### Pattern 2: Approve-only normalization without unnecessary mutation
**What:** On approve, normalize only missing/blank/whitespace salary to `"A combinar"`; do not trim or rewrite an already non-empty salary.
**When to use:** `crud.approve_job` / approve endpoint.
**Example:**
```python
# Source: backend/app/crud/jobs.py (current approve shape) [VERIFIED]
if not (job.salary and job.salary.strip()):
    job.salary = "A combinar"
job.status = JobStatus.published
job.expires_at = datetime.now(timezone.utc) + PUBLISHED_TTL
await session.flush()
```

**Why this matches D-06:** non-empty salary, even with odd spacing, is preserved on approve-without-edit. [ASSUMED: "explicit non-empty" includes already-stored whitespace-padded values; D-06 states "preserve as-is (no unnecessary mutation/trim)"]

### Pattern 3: Extractor normalization after grounding/clip
**What:** After minor-field grounding and clipping, coerce salary missing/blank to `"A combinar"`.
**When to use:** `services/extraction/extractor.py::_process_row` / candidate construction.
**Example:**
```python
# Source: backend/app/services/extraction/extractor.py [VERIFIED]
minor["salary"] = _clip(minor["salary"], SALARY_MAX, "salary", needs_review_reasons)
if not minor["salary"] or not minor["salary"].strip():
    minor["salary"] = "A combinar"
```

**Nuance:** An ungrounded salary currently becomes `None` and adds a needs_review reason. With normalization, it will become `"A combinar"`. This satisfies SALR-01 but may leave a slightly odd review reason (`campo 'salary' não confere com o texto-fonte`). Planner should decide: keep reason (more transparent) or drop/adjust only for salary normalization case (cleaner). Recommend keeping needs_review only if another reason exists; or add a targeted test capturing chosen behavior. [ASSUMED: product accepts "A combinar" with possible needs_review reason; requirement states normalization outcome, not reason text]

### Anti-Patterns to Avoid
- **DB backfill/migration for legacy salary:** violates D-08. [VERIFIED: CONTEXT.md]
- **Presentation fallback that writes back:** violates D-09. [VERIFIED: CONTEXT.md]
- **Normalizing omitted PUT salary:** violates D-01 and can corrupt untouched fields. [VERIFIED: CONTEXT.md]
- **Trimming/mutating non-empty salary on approve:** violates D-06. [VERIFIED: CONTEXT.md]
- **Duplicating ad-hoc normalization in many endpoints without tests:** drift risk; D-07 requires future job write endpoints follow same rule. [VERIFIED: CONTEXT.md, PITFALLS research]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Partial update semantics | Custom dict diffing logic | Pydantic `model_fields_set` + `model_dump(exclude_unset=True)` | Already used and proven in this codebase; easy to regress. [VERIFIED: crud.update_job, JobUpdate] |
| Input coercion framework | New validation library | Pydantic v2 field/model validators | Built-in, already in stack. [VERIFIED: pyproject.toml] |
| Legacy data cleanup | Migration/backfill scripts | No-op for untouched rows | Explicitly out of scope and risky. [VERIFIED: D-08] |

**Key insight:** This phase is a contract-hardening change, not a data migration. The smallest safe fix is centralized normalization at write boundaries with regression tests.

## Runtime State Inventory

> Not applicable — Phase 35 is code/config behavior change, not rename/refactor/migration.

## Common Pitfalls

### Pitfall 1: Omitted salary gets normalized accidentally
**What goes wrong:** `PUT /admin/jobs/{id}` without salary mutates stored salary to `"A combinar"`.
**Why it happens:** Validator normalizes default `None` as if it was explicit.
**How to avoid:** Gate normalization on `salary` being in `model_fields_set` or rely on proven before-validator behavior; add API test for omitted salary preserving existing value. [VERIFIED: D-01, local Pydantic probe]
**Warning signs:** Update payloads touching other fields change salary unexpectedly.

### Pitfall 2: Approve mutates already-good salary
**What goes wrong:** Approve trims or rewrites non-empty salary, creating noisy updates or violating D-06.
**Why it happens:** Shared helper reused blindly with trim behavior.
**How to avoid:** Approve path should only fill missing/blank/whitespace; preserve explicit non-empty as-is. [VERIFIED: D-05/D-06]
**Warning signs:** Approve changes `" R$ 3.000 "` or other non-empty value.

### Pitfall 3: Extraction still persists null salary in edge cases
**What goes wrong:** Ungrounded or missing salary becomes `None`, `bulk_create_pending` stores null.
**Why it happens:** Normalization only added in schema/admin, not extractor.
**How to avoid:** Normalize in extractor after grounding/clip before candidate creation; add extractor/API tests for missing salary. [VERIFIED: extractor.py, bulk_create_pending]
**Warning signs:** Newly extracted jobs show hidden salary in public/admin.

### Pitfall 4: Approve route not covered
**What goes wrong:** PUT normalizes but approve leaves null salary.
**Why it happens:** `approve_job` currently only touches status/expires_at.
**How to avoid:** Add explicit approve normalization + tests for approve-without-edit. [VERIFIED: crud.approve_job, D-05]
**Warning signs:** Pending/needs_review legacy-null jobs approved without edit still have null salary.

### Pitfall 5: Tests monkeypatching extract_jobs miss boundary
**What goes wrong:** Test fakes bypass extractor normalization and give false confidence.
**Why it happens:** `test_extract_api.py` monkeypatches `extract_jobs`.
**How to avoid:** Add at least one real extractor unit test and one API/integration path that exercises persisted value; keep monkeypatched tests as contract tests but don't rely on them for normalization. [VERIFIED: backend/tests/test_extract_api.py]

## Code Examples

Verified patterns from codebase:

### JobUpdate currently has no salary normalizer
```python
# Source: backend/app/schemas/job.py [VERIFIED]
salary: str | None = Field(default=None, max_length=80)
...
@model_validator(mode="after")
def _at_least_one_contact(self) -> "JobUpdate":
    ...
```

### Admin update uses exclude_unset
```python
# Source: backend/app/crud/jobs.py [VERIFIED]
def update_job(session, job, payload):
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(job, k, v)
    await session.flush()
    return job
```

### Approve currently does not touch salary
```python
# Source: backend/app/crud/jobs.py [VERIFIED]
async def approve_job(session: AsyncSession, job: Job) -> Job:
    job.status = JobStatus.published
    job.expires_at = datetime.now(timezone.utc) + PUBLISHED_TTL
    await session.flush()
    return job
```

### Extraction persists salary from extractor candidate
```python
# Source: backend/app/api/v1/extract.py [VERIFIED]
rows.append({
    ...
    "salary": candidate.salary,
    ...
})
...
await bulk_create_pending(session, rows)
```

### Frontend edit dialog sends empty salary as null
```ts
// Source: frontend/app/admin/review/EditJobDialog.tsx [VERIFIED]
salary: job?.salary ?? "",
...
salary: form.salary.trim() || null,
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Salary may be null/blank in extracted or touched jobs | Missing/blank/whitespace salary normalized to `"A combinar"` on touched write boundaries | Phase 35 | Reduces incomplete job cards and aligns with v1.6 SALR requirements. [VERIFIED: REQUIREMENTS.md, CONTEXT.md] |
| Approve only changes status/expires_at | Approve also normalizes missing/blank salary without touching non-empty salary | Phase 35 | Closes SALR-02 gap for review/approve flow. [VERIFIED: D-05/D-06, approve_job code] |

**Deprecated/outdated:**
- Implicit "leave salary null on touch" behavior: replaced by explicit normalization on touched writes. [VERIFIED: CONTEXT.md D-02/D-03/D-05]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | For D-06, "explicit non-empty salary ... preserve as-is (no unnecessary mutation/trim)" includes already-stored values with surrounding whitespace; approve should not trim them. | Architecture Patterns / approve | Low; could cause unexpected diffs if planner trims on approve, but D-06 explicitly says no trim. |
| A2 | If extraction previously marked salary as ungrounded/needs_review and normalization fills `"A combinar"`, keeping the needs_review reason is acceptable unless product prefers cleaner reason text. | Architecture Patterns / extractor | Low; may affect test expectations or review UX text detail, but requirement outcome is satisfied. |
| A3 | No other runtime job-write endpoint exists outside extract/admin update/admin approve; future endpoints are guarded by D-07 note. | Write boundaries | Medium if a hidden write path exists; planner should quickly grep before implementation. |

## Open Questions (RESOLVED)

1. **How to handle ungrounded-salary needs_review reason when SALR-01 fills `"A combinar"`?**
   - What we know: extractor currently clears ungrounded minor fields to `None` and appends `campo 'salary' não confere com o texto-fonte` [VERIFIED: extractor.py].
   - What's unclear: after normalizing to `"A combinar"`, should that reason remain?
   - Recommendation: preserve needs_review status when other reasons exist; for salary-only ungrounded case, either keep reason with explicit test or suppress only that reason and document behavior. Prefer simplest deterministic behavior and lock with tests.
   - **RESOLVED:** Keep the outcome deterministic and assert it explicitly in tests. SALR-01 normalization fills missing/blank/ungrounded salary to `"A combinar"` at the extractor write boundary; if normalization changes a needs_review/ungrounded-salary case, tests must lock the chosen behavior (acceptable to remain `save_needs_review` when other needs_review reasons exist). No separate salary-only reason-suppression logic is required unless tests/implementation adopt it explicitly. [Aligned with 35-01-PLAN.md Task 2]

2. **Should normalization helper live in schemas, crud, or a small domain util?**
   - What we know: D-07 allows discretion; boundaries are schema/update, crud/approve, extractor/extraction. [VERIFIED: CONTEXT.md]
   - What's unclear: best location to avoid circular imports.
   - Recommendation: small pure helper in a neutral module (e.g., `app/services/salary.py` or `app/schemas/job.py` local function) imported by schema/crud/extractor as needed; avoid importing FastAPI/router modules.
   - **RESOLVED:** Apply boundary-local normalization at each write boundary: `JobUpdate` salary field validator in `backend/app/schemas/job.py`, inline missing/blank guard in `backend/app/crud/jobs.py::approve_job`, and inline normalization in `backend/app/services/extraction/extractor.py` after clipping/grounding. No new shared utility module required for Phase 35; future write endpoints must follow the same rule (D-07). [Aligned with 35-01-PLAN.md Tasks 1-2]

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Backend tests/runtime | ✓ | 3.x (pyproject requires >=3.11) | — |
| Pydantic | Schema normalization | ✓ | 2.11.10 installed / 2.14.1 declared | — |
| pytest | Backend test runs | ✓ | 9.1.1 declared | — |
| Node/npm | Frontend tests/build (not required by core fix) | ✓ (assumed typical dev env) | Unknown | Run backend-only tests for phase unless touching frontend tests |

**Missing dependencies with no fallback:**
- None identified for this phase.

**Missing dependencies with fallback:**
- Frontend test tooling not required if no frontend behavior change; existing frontend components already satisfy D-08/D-10. [VERIFIED: component inspection]

## Validation Architecture

> `workflow.nyquist_validation` is `true` in `.planning/config.json` (key present). Section included. [VERIFIED: .planning/config.json]

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 + pytest-asyncio (asyncio_mode=auto) |
| Config file | `backend/pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `cd backend && pytest tests/test_extractor.py tests/test_admin_jobs.py tests/test_extract_api.py -q` |
| Full suite command | `cd backend && pytest -q` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SALR-01 | Extraction missing/null/empty/whitespace salary persists as `"A combinar"` | unit/integration | `cd backend && pytest tests/test_extractor.py -k salary -q` | ✅ `test_extractor.py` exists; ❌ salary-default cases Wave 0 |
| SALR-01 | Extraction explicit non-empty salary preserved (trim if desired by D-04 where applicable in extractor flow) | unit | `cd backend && pytest tests/test_extractor.py -k salary -q` | ✅ file exists; ❌ specific case Wave 0 |
| SALR-02 | PUT omitting salary does not mutate (D-01/exclude_unset) | integration/API | `cd backend && pytest tests/test_admin_jobs.py -k salary -q` | ✅ `test_admin_jobs.py` exists; ❌ case Wave 0 |
| SALR-02 | PUT explicit null/empty/whitespace normalizes to `"A combinar"` (D-02/D-03) | integration/API | `cd backend && pytest tests/test_admin_jobs.py -k salary -q` | ✅ file exists; ❌ case Wave 0 |
| SALR-02 | PUT explicit non-empty salary with surrounding whitespace trimmed/preserved meaningfully (D-04) | integration/API | `cd backend && pytest tests/test_admin_jobs.py -k salary -q` | ✅ file exists; ❌ case Wave 0 |
| SALR-02 | Approve-without-edit normalizes missing/blank/whitespace salary to `"A combinar"` (D-05) | integration/API | `cd backend && pytest tests/test_admin_jobs.py -k approve -q` | ✅ file exists; ❌ case Wave 0 |
| SALR-02 | Approve-without-edit preserves explicit non-empty salary as-is (D-06) | integration/API | `cd backend && pytest tests/test_admin_jobs.py -k approve -q` | ✅ file exists; ❌ case Wave 0 |
| SALR-02 | Untouched legacy jobs not mutated by unrelated reads/approve? (only touched write boundaries mutate) | integration/API | `cd backend && pytest tests/test_admin_jobs.py -k salary -q` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && pytest tests/test_extractor.py tests/test_admin_jobs.py tests/test_extract_api.py -k salary -q` (or targeted new test names)
- **Per wave merge:** `cd backend && pytest tests/test_extractor.py tests/test_admin_jobs.py tests/test_extract_api.py -q`
- **Phase gate:** Full backend suite green before `/gsd-verify-work`; if frontend files touched, run relevant frontend tests/lint.

### Wave 0 Gaps
- [ ] `backend/tests/test_admin_jobs.py` — add SALR-02 cases for PUT omit/explicit null/blank/whitespace/trim and approve normalization/preserve.
- [ ] `backend/tests/test_extractor.py` — add SALR-01 cases for missing/blank/whitespace salary normalization and non-empty preservation.
- [ ] `backend/tests/test_extract_api.py` — optionally add persisted-row assertion showing normalized salary through extraction endpoint; existing monkeypatched tests may remain but are insufficient alone.
- [ ] Shared helper location test import (if new module created) — no framework install needed.

## Security Domain

> `security_enforcement` is not explicitly false in config; include minimal applicable ASVS mapping. [VERIFIED: .planning/config.json has no security_enforcement=false]

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (no auth change) | Existing `require_admin`/JWT guards unchanged. [VERIFIED: admin.py] |
| V3 Session Management | no | No session/token change. |
| V4 Access Control | yes (boundary is admin-only) | Keep `require_admin` on PUT/approve endpoints; do not expose new unauth write path. [VERIFIED: admin.py] |
| V5 Input Validation | yes | Pydantic schema validation/normalization; preserve max_length=80 and `exclude_unset` semantics. [VERIFIED: schemas/job.py] |
| V6 Cryptography | no | No crypto/secrets changes. |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Mass assignment / unintended field overwrite on partial update | Tampering | Keep `exclude_unset=True`; normalize only when field present; regression test omitted salary. [VERIFIED: D-01, crud.update_job] |
| Invalid/empty data causing inconsistent display or downstream template oddities | Tampering / Information quality | Normalize at write boundaries; preserve non-empty values; test extraction/admin paths. [VERIFIED: SALR-01/SALR-02] |

## Sources

### Primary (HIGH confidence)
- `.planning/phases/35-salary-default-normalization/35-CONTEXT.md` - locked decisions D-01..D-10, discretion, deferred ideas. [VERIFIED: read]
- `.planning/REQUIREMENTS.md` - SALR-01/SALR-02 requirement text. [VERIFIED: read]
- `.planning/ROADMAP.md` - Phase 35 goal/success criteria/research flags. [VERIFIED: read]
- `.planning/STATE.md` - v1.6 flags, salary exclude_unset/partial-update concern. [VERIFIED: read]
- `backend/app/schemas/job.py` - current JobUpdate salary field and validators. [VERIFIED: read]
- `backend/app/crud/jobs.py` - `update_job`, `approve_job`, `bulk_create_pending`. [VERIFIED: read]
- `backend/app/api/v1/admin.py` - PUT/approve endpoints and transaction shape. [VERIFIED: read]
- `backend/app/api/v1/extract.py` - extraction persistence boundary. [VERIFIED: read]
- `backend/app/services/extraction/extractor.py` - salary clipping/grounding/needs_review behavior. [VERIFIED: read]
- `backend/app/services/extraction/schema.py` - extraction salary nullable string. [VERIFIED: read]
- `backend/app/models/job.py` - `salary` nullable String(80). [VERIFIED: read]
- `frontend/lib/api.ts`, `frontend/app/admin/review/EditJobDialog.tsx`, public/admin components - current UI salary behavior. [VERIFIED: read/grep]
- `backend/pyproject.toml`, `.planning/config.json` - test/config/runtime constraints. [VERIFIED: read]
- Local runtime probe: `python -c "import pydantic; print(pydantic.__version__)"` => `2.11.10`; field_validator(before) omitted/present behavior probe. [VERIFIED: local command]

### Secondary (MEDIUM confidence)
- `.planning/research/PITFALLS.md`, `STACK.md`, `ARCHITECTURE.md`, `SUMMARY.md` - prior milestone research context; useful but not phase-specific source of truth. [VERIFIED: read; marked secondary because pre-phase]

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - existing repo stack, no new deps.
- Architecture: HIGH - write boundaries verified in code; Pydantic omit/present behavior verified locally.
- Pitfalls: HIGH - directly derived from code paths and locked decisions.

**Research date:** 2026-11-29
**Valid until:** 2026-12-29 (stable internal codebase patterns; recheck if JobUpdate/approve/extractor contracts change)
