# Phase 41: Admin Experience and Duplicate Detection - Research

**Researched:** 2026-12-05
**Domain:** FastAPI + SQLAlchemy async admin workflow / deterministic duplicate detection / Next.js admin review UX
**Confidence:** MEDIUM

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
### Momento e escopo da detecAA�o (ADM-AI-08)
- **D-01:** Detectar duplicidade no momento da extraAA�o ao salvar (nA�o sA3 na abertura da fila). A detecAA�o DB-wide roda quando o lote/vaga Ac persistida no fluxo de extraAA�o, para o admin jA� ver o aviso na revisA�o.
- **D-02:** Comparar contra vagas `published` nA�o expiradas + `pending` + `needs_review`. Ignorar `expired`, `invalid` e descartadas. Janela padrA�o de 30 dias (configurA�vel por env). Base de tempo padrA�o: criaAA�o/publicaAA�o recente conforme campo existente mais confiA�vel (definiAA�o exata fica a critAcrio da implementaAA�o, mas deve respeitar a janela).
- **D-03:** Quando houver possA-vel duplicata contra vaga existente no banco, **salvar como `needs_review`** com evidA�ncia (nA�o descartar automaticamente). Isso cumpre ADM-AI-08 ("nA�o automaticamente descartadas") e mantAcm consistA�ncia com D-05/D-16.
- **D-04:** A evidA�ncia persistida deve incluir IDs das candidatas, tipo (`exata`/`possA-vel`), campos que bateram e score/motivo curto explicA�vel. A duplicata A3bvia dentro do mesmo texto continua seguindo D-15 da Fase 39 (sinalizada/descartada com motivo), sem comparaAA�o DB-wide.

### Como o admin resolve duplicatas
- **D-05:** UI de revisA�o: badge "PossA-vel duplicata" + bloco expansA-vel no item (ReviewQueue) com motivo, campos/score e resumo das candidatas (tA-tulo, empresa, cidade, status, data) + link pA�blico quando a vaga candidata estiver publicada. Sem criar nova tela complexa.
- **D-06:** Manter aAA�es atuais da fila: **Editar**, **Aprovar**, **Excluir**. NA�o adicionar "Ignorar duplicata", nA�o adicionar merge. Aprovar/editar/excluir continuam sendo a decisA�o do admin; a evidA�ncia Ac informativa.
- **D-07:** ComparaAA�o prA�tica para admin: resumo inline + link pA�blico (`/job/{id}`) quando publicado; para nA�o publicada, mostrar status/identificaAA�o resumida. NA�o exigir modal de comparaAA�o lado a lado nesta fase.

### CritAcrio exato vs similar (determinA-stico)
- **D-08:** **Duplicata exata** = tA-tulo normalizado + cidade canA'nica + (telefone normalizado OU e-mail normalizado) batendo com candidata existente no escopo de D-02. ComparaAA�o determinA-stica, usando normalizaAA�es jA� existentes quando possA-vel.
- **D-09:** **PossA-vel duplicata** = heurA-stica determinA-stica por pontuaAA�o, conservadora, com motivos/campos batidos explicA�veis (ex.: contato igual + cidade; tA-tulo muito parecido + cidade; empresa+cargo+cidade prA3ximos). Sem IA para decidir duplicidade. Vagas semelhantes nA�o sA�o descartadas automaticamente.
- **D-10:** Usar apenas campos existentes no schema/fluxo atual: tA-tulo, empresa, cidade, salA�rio, `contact_email`, `contact_phone`, `activities/requirements/benefits` e metadados existentes. NA�o criar coluna nova para "link candidatura"; "descriAA�o" Ac tratada pelos campos textuais existentes.
- **D-11:** Sensibilidade conservadora: preferir perder alguns duplicados a gerar falso positivo. O motivo exibido deve permitir decisA�o humana rA�pida.

### Painel e fluxo admin (ADM-AI-09)
- **D-12:** Resumo mA-nimo A�til nos dois pontos: tela de paste/extraAA�o (job/lotes) e ReviewQueue. Reaproveitar contadores existentes (progresso, lotes, erros, salvas, descartadas, divergA�ncias) e adicionar visibilidade de duplicidades sinalizadas/incompletas onde couber; na revisA�o, mostrar contadores por status e sinalizaAA�o de duplicata por item. Sem dashboard novo.
- **D-13:** SemA�ntica de aAA�es preservada: **Aprovar = confirmar/publicar** (somente quando vA�lido). **Excluir = rejeitar/remover** da fila (hard delete atual). "ConfirmaAA�o" Ac coberta pelo fluxo atual de aprovar/salvar ediAA�o; nA�o criar status/workflow paralelo.
- **D-14:** Evidenciar `needs_review_reason`/motivos no card da fila de revisA�o, com destaque para duplicidade e campos faltantes. EdiAA�o individual continua no modal existente.
- **D-15:** AAA�es apenas individuais (sem seleAA�o/aprovaAA�o/exclusA�o em lote). Preservar fluxo admin atual quando jA� satisfaz; nA�o publicar automaticamente informaAA�o ambA-gua ou invA�lida.

### OpenCode's Discretion
- Formato exato de persistA�ncia da evidA�ncia de duplicidade (JSON em coluna, tabela auxiliar ou reaproveitamento de `needs_review_reason` + metadado), desde que rastreA�vel e sem migraAA�o desnecessA�ria arriscada.
- FA3rmula/limiar exato da heurA-stica de pontuaAA�o, desde que determinA-stica, conservadora e explicA�vel.
- Campo temporal usado na janela de 30 dias (`created_at`/`published_at`/outro existente) e indexaAA�o necessA�ria para nA�o degradar a extraAA�o.
- Texto pt-BR exato dos badges/motivos/contadores, mantendo clareza operacional.
- Como exibir contadores no paste/review sem poluir a UI mobile.

### Deferred Ideas (OUT OF SCOPE)
- Merge/mesclagem de vaga duplicada com vaga existente (nA�o solicitado pelo requisito; maior risco).
- Status rastreA�vel de "rejeitado" separado de hard delete (mudanAa de modelo/fluxo).
- AAA�o em lote na revisA�o (aprovar/excluir/confirmar mA�ltiplos).
- Nova coluna estruturada para "link candidatura" (schema/migraAA�o/extraAA�o/UI).
- Modal de comparaAA�o lado a lado completa.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ADM-AI-08 | Identifica vagas duplicadas considerando cargo/empresa/cidade/contatos/descriAA�o/salA�rio/link candidatura/similaridade textual/perA-odo de publicaAA�o; determinA-stico para exatas e similaridade para possA-veis; nA�o depende exclusivamente da IA; apresenta possA-veis duplicidades ao admin para revisA�o; vagas semelhantes nA�o sA�o automaticamente descartadas. | Save-time deterministic detector in extraction persist path (D-01..D-04, D-08..D-11): exact rule by normalized title+city+contact; conservative scored possible-duplicate rule over existing fields (title/company/city/contacts/salary/textual fields/30-day window). Evidence persisted and surfaced in ReviewQueue for human decision; no AI, no auto-discard, no merge. |
| ADM-AI-09 | Admin visualiza contagens (identificadas/processadas/vA�lidas/possA-veis duplicidades/incompletas/campos que necessitam revisA�o/lotes com erros/progresso); permite ediAA�o individual/aprovaAA�o/rejeiAA�o/confirmaAA�o; preserva fluxo atual quando jA� satisfaz; nA�o publica automaticamente informaAA�es ambA-guas ou invA�lidas. | Reuse existing counters in ExtractForm + extraction job status (`saved_pending`, `saved_needs_review`, `discarded_count`, batch errors/progress, cap/warnings). Add per-status/duplicate/incomplete visibility in ReviewQueue via admin list response counts/flags and per-item reasons. Preserve existing Approve/Edit/Excluir semantics (approve publishes valid review item; delete hard-removes). |
</phase_requirements>

## Summary

Phase 41 is a focused brownfield extension of the existing async extraction + admin review flow. The codebase already has the key seams: `backend/app/services/extraction/extractor.py` classifies extracted rows (including same-input dedupe D-15 and needs_review outcomes), `backend/app/services/extraction/job_runner.py` persists kept rows in per-batch DB transactions via `bulk_create_pending`, and the admin review UI (`ReviewQueue.tsx`, `EditJobDialog.tsx`, `ExtractForm.tsx`) already supports review tabs, per-item actions, and extraction-job counters.

The main gap for ADM-AI-08 is that duplicate detection is currently only "same input text" (`_dedupe_same_input_candidates` discards obvious in-batch duplicates) and there is no DB-wide comparison against existing jobs. The main gap for ADM-AI-09 is visibility: jobs saved as `needs_review` do not carry persisted human-readable reasons/evidence on the `jobs` row, and the admin list UI does not show duplicate/missing-field signals or queue-level summary counts.

**Primary recommendation:** Add a deterministic `duplicate_detection` service used by the extraction runner at save time, persist explainable review evidence on `jobs` (additive JSONB column + additive schema fields), and extend existing admin list/UI contracts to surface duplicate/incomplete signals without new workflow states or new screens.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| DB-wide duplicate matching (exact + possible) | API / Backend (service layer) | Database / Storage (query/index) | D-08/D-09 require deterministic comparison against existing DB rows; logic belongs in backend service, DB provides filtered candidate lookup. |
| Persisting duplicate/review evidence | Database / Storage | API / Backend | Evidence must survive to review UI (D-04/D-14); additive column + schema exposure is storage/API responsibility. |
| Extraction-time duplicate classification | API / Backend (job_runner/extractor integration) | — | D-01/D-03 require save-time detection in extraction persist flow, not UI-time. |
| Admin counters and duplicate signals | Frontend (admin UI) | API / Backend (list/status payloads) | ADM-AI-09 visibility is UI, but it needs backend-provided counts/evidence fields. |
| Approve/edit/delete semantics | API / Backend | Frontend | D-13 preserves existing endpoints/behavior; frontend only keeps current actions. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard | Confidence |
|---------|---------|---------|--------------|------------|
| FastAPI | 0.143.0 (project stack) | Admin/extraction HTTP API | Existing project backend; routes/schemas already in place. | HIGH |
| SQLAlchemy (async) | 2.1.4 (project stack) | Job queries/inserts/migrations-aligned ORM | Existing models/CRUD use mapped declarative + AsyncSession. | HIGH |
| Alembic | 1.20.0 (project stack) | Additive schema migration | Existing migration chain up to `0012_extraction_job_runner_lease.py`. | HIGH |
| PostgreSQL / Neon | managed (project stack) | Jobs persistence/query window | Existing source of truth; supports JSONB/additive indexes. | HIGH |
| Pydantic v2 | 2.14.1 (project stack) | API/schema validation | Existing request/response models and `model_validate`. | HIGH |
| Next.js App Router + React | 16.4.0 / 19.3.0 (project stack) | Admin pages/UI | Existing admin screens are Next.js client components. | HIGH |
| Tailwind CSS | 4.3.3 (project stack) | UI styling | Existing admin UI styling system. | HIGH |

### Supporting
| Library | Version | Purpose | When to Use | Confidence |
|---------|---------|---------|-------------|------------|
| pytest / pytest-asyncio | 9.1.1 / project-installed | Backend unit/integration tests | Deterministic duplicate rules, CRUD/admin schema, runner behavior. | MEDIUM |
| Vitest (declared) | 5.0.4 (stack doc) | Frontend unit tests | Only if repo has existing frontend test config; otherwise verify manually. | LOW |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Deterministic Python scoring | pg_trgm/fuzzy SQL similarity | Better fuzzy ranking, but adds extension/migration/ops risk and is unnecessary for conservative D-09 heuristic on small volume. |
| JSONB evidence on `jobs` | Separate `job_review_evidence` table | Table is cleaner long-term, but more migration/joins/CRUD for a small v1.7 admin-only need; JSONB is sufficient and additive. |
| Save-time detection in runner | List-time detection in admin GET | List-time avoids migration but violates D-01 and recomputes repeatedly; stale/inconsistent with persisted review state. |

**Installation:**
```bash
# No new packages required; use existing backend/frontend dependencies.
```

**Version verification:** Not re-verified via registry/web in this session (no external version check performed). Versions above reflect project stack docs and in-repo conventions. [ASSUMED]

## Architecture Patterns

### System Architecture Diagram

```text
Admin paste text
  -> POST /api/v1/admin/extractions
  -> extraction_job + batches (existing)
  -> job_runner.process batch
       -> extract_single_batch() (existing grounding/classification/D-15 same-input)
       -> duplicate_detection.check_db_candidates(candidate, db)  [NEW, D-01/D-02/D-08/D-09]
       -> classify final outcome:
            exact/possible DB duplicate => needs_review + evidence (D-03/D-04)
            otherwise keep extractor outcome
       -> bulk_create_pending() persists Job(status, source_snippet, review_evidence) [EXTENDED]
  -> admin review UI polls extraction job status + loads /admin/jobs?status=...
       -> ReviewQueue shows counters + badge + expandable duplicate evidence (D-05/D-12/D-14)
       -> Admin edits/approves/deletes via existing endpoints (D-06/D-13/D-15)
```

### Recommended Project Structure
```text
backend/app/
├── services/
│   ├── extraction/
│   │   ├── extractor.py          # keep D-15 same-input dedupe; no DB access
│   │   └── job_runner.py         # save-time integration point for DB-wide duplicate check
│   └── duplicate_detection.py    # NEW: normalization + exact/possible matching + evidence builder
├── crud/
│   └── jobs.py                   # extend create/list payload helpers for evidence/counts
├── schemas/
│   ├── job.py                    # expose review reasons/evidence summary fields to admin
│   └── extract.py                # optional: expose duplicate counters in extraction summary/job response
├── models/
│   └── job.py                    # additive JSONB evidence/reasons field(s)
└── db/migrations/versions/
    └── 0013_*.py                 # additive nullable column (+ optional index)

frontend/
├── app/admin/paste/ExtractForm.tsx   # show duplicate/incomplete visibility in extraction summary
├── app/admin/review/ReviewQueue.tsx  # counters + render duplicate/incomplete signals
├── components/admin/ReviewRow.tsx    # badge + expandable evidence block
└── lib/api.ts                        # typed admin job/evidence/count fields
```

### Pattern 1: Save-Time DB Duplicate Check (Runner Seam)
**What:** Run duplicate detection for each candidate that survived extraction/same-input dedupe, before `bulk_create_pending()`.
**When to use:** ADM-AI-08 (D-01..D-04).
**Example:**
```python
# Source: codebase pattern from backend/app/services/extraction/job_runner.py
for candidate, outcome in result.kept:
    match = await find_duplicate_candidate(session, candidate, settings)  # NEW service
    status = outcome_to_status(outcome)
    review_evidence = None
    if match is not None:
        status = JobStatus.needs_review
        review_evidence = match.to_evidence()
    rows.append({... "status": status, "review_evidence": review_evidence ...})
created_jobs = await bulk_create_pending(session, rows)
```

### Pattern 2: Deterministic Evidence Object (Explainable, No AI)
**What:** Persist a small JSON object/list that the UI can render without recomputing.
**When to use:** D-03, D-04, D-09, D-14.
**Example:**
```json
{
  "kind": "duplicate",
  "duplicate_type": "possible",
  "score": 0.82,
  "matched_fields": ["contact_phone", "city", "title"],
  "reason": "Mesmo telefone e cidade; título muito parecido",
  "candidates": [
    {
      "job_id": "uuid",
      "status": "published",
      "title": "...",
      "company": "...",
      "city": "Americana",
      "created_at": "2026-12-01T...",
      "public_url": "/job/uuid"
    }
  ]
}
```

### Pattern 3: Admin Visibility as Additive Payload Fields
**What:** Extend existing list/status responses instead of building a new dashboard.
**When to use:** ADM-AI-09 (D-12, D-14).
**Example:**
```typescript
// Source: codebase pattern from frontend/lib/api.ts + ReviewQueue.tsx
export interface JobAdmin {
  // ...existing fields
  review_reasons?: string[] | null;
  duplicate_evidence?: DuplicateEvidence | null;
}

export interface JobAdminListResponse {
  items: JobAdmin[];
  page: number; limit: number; total: number;
  counts?: { pending: number; needs_review: number; duplicates: number; incomplete: number };
}
```

### Anti-Patterns to Avoid
- **Detecting duplicates only in frontend/list endpoint:** violates D-01 and creates inconsistent state.
- **Auto-discarding DB-wide duplicates:** violates D-03/ADM-AI-08.
- **Using LLM for duplicate decision:** violates D-09 and increases nondeterminism/cost.
- **New parallel status workflow (`rejected/duplicate`)**: violates D-13 and ripples through existing filters/actions.
- **Fuzzy SQL extension as first move:** unnecessary complexity for current scale; keep deterministic and explainable.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Phone normalization | New ad-hoc phone parser | Existing `app.services.extraction.phones.normalize_phone` | Already handles BR formats/+55/WhatsApp noise and is used by extractor. |
| City normalization/canonicalization | New city map in UI only | Existing extractor city normalization (`normalize_city`, `ALLOWED_CITIES`) | Preserves D-09/D-10 city contract and avoids drift. |
| Review queue actions/state machine | New approve/reject endpoints or statuses | Existing `approve_job` / `update_job` / `delete_job` + ReviewQueue actions | D-06/D-13 require preserving current flow. |
| Migration framework | Manual SQL scripts outside Alembic | Alembic revision in `backend/alembic/versions` | Project already uses Alembic chain. |

**Key insight:** This phase is mostly orchestration/visibility. Reuse existing extraction and admin primitives; add one small deterministic service and one additive persistence field.

## Common Pitfalls

### Pitfall 1: Confusing same-input dedupe with DB-wide duplicates
**What goes wrong:** Reusing D-15 discard behavior for DB matches, which auto-removes legitimate candidates.
**Why it happens:** Both are called "duplicata" in code/comments.
**How to avoid:** Keep `_dedupe_same_input_candidates()` as-is (same text only). DB-wide matches produce `needs_review + evidence`, never discard.
**Warning signs:** New code path discards on DB match; no duplicate evidence appears in ReviewQueue.

### Pitfall 2: Evidence not persisted on Job rows
**What goes wrong:** Runner computes reasons but only extraction discarded items are stored; admin queue cannot show why a `needs_review` job was flagged.
**Why it happens:** Current `Job` model has no reason/evidence field; extractor reasons are transient.
**How to avoid:** Add additive `Job.review_evidence`/`review_reasons` field and plumb through `bulk_create_pending`, schemas, and API responses.
**Warning signs:** ReviewQueue has badge logic but no data; extraction job shows discards but needs_review cards are silent.

### Pitfall 3: False positives from weak heuristics
**What goes wrong:** Common titles ("Auxiliar Administrativo") across same city get flagged as duplicates.
**Why it happens:** Scoring overweights title/city and ignores contact/company/time window.
**How to avoid:** Conservative scoring (D-11): require strong anchor (same normalized phone/email) or multiple corroborating fields; keep threshold high; include explainable matched fields.
**Warning signs:** Many published/pending jobs flagged with low-signal reasons.

### Pitfall 4: N+1 queries / slow extraction batches
**What goes wrong:** Duplicate check queries full table per candidate.
**Why it happens:** Simple implementation loops naive `SELECT *`.
**How to avoid:** Filter by D-02 statuses + 30-day window + cheap prefilters (same city and/or same contact/title token) before scoring; add index on `created_at` (and optionally partial/status index) if needed.
**Warning signs:** Extraction job latency grows with DB size.

### Pitfall 5: Breaking existing admin contracts
**What goes wrong:** Frontend type changes or response shape changes break ReviewQueue/ExtractForm.
**Why it happens:** `JobAdminListResponse`/`JobAdmin` are hand-typed in `frontend/lib/api.ts` and consumed directly.
**How to avoid:** Make new fields optional/additive; preserve existing fields and action endpoints.
**Warning signs:** TypeScript errors in `api.ts`/ReviewQueue, or admin list rendering blank.

### Pitfall 6: Approving ambiguous duplicates automatically
**What goes wrong:** UI or backend treats duplicate flag as informational but still allows accidental bulk/auto publish.
**Why it happens:** Confusing ADM-AI-09 "confirmar" with automation.
**How to avoid:** Keep explicit individual Approve action only; no auto-publish path; preserve current approval endpoint behavior.
**Warning signs:** Any new code publishes needs_review duplicates without admin click.

## Code Examples

Verified patterns from local codebase:

### Existing save-time insertion seam (extend here)
```python
# Source: backend/app/services/extraction/job_runner.py
for candidate, _outcome in result.kept:
    rows.append({
        "title": candidate.title,
        # ...existing fields...
        "status": _outcome.value,  # currently mapped later to JobStatus
        "source_snippet": candidate.source_snippet,
    })
created_jobs = await bulk_create_pending(session, rows)
```

### Existing same-input dedupe (keep, no DB-wide)
```python
# Source: backend/app/services/extraction/extractor.py
def _dedupe_same_input_candidates(kept):
    # same-input only; conservative; marks discarded with reason
    # "vaga duplicada no mesmo texto (sinalizada para revisão manual)"
```

### Existing review queue data shape (extend additively)
```ts
// Source: frontend/lib/api.ts
export interface JobAdmin {
  id: string; title: string; company: string | null; /* ... */
  source_snippet: string | null;
  created_at: string; updated_at: string; expires_at: string;
}

export interface JobAdminListResponse {
  items: JobAdmin[]; page: number; limit: number; total: number;
}
```

### Existing admin list endpoint (natural place for counts)
```python
# Source: backend/app/api/v1/admin.py
@router.get("/jobs", response_model=JobAdminListResponse)
async def list_jobs(...):
    items, total = await list_by_status(...)
    return JobAdminListResponse(items=[JobAdmin.model_validate(j) for j in items], page=page, limit=limit, total=total)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Same-text duplicate only (D-15, Phase 39) | Same-text dedupe + DB-wide duplicate review signal (Phase 41) | v1.7 Phase 41 | Prevents repeated publication of already-known jobs without auto-discarding ambiguous cases. |
| needs_review status with little/no persisted reason | needs_review with explainable evidence/reasons | v1.7 Phase 41 | Admin can decide quickly (ADM-AI-09/D-14). |
| Extraction counters focused on saved/discarded/errors | Extraction + review counters include duplicate/incomplete visibility | v1.7 Phase 41 | Operational clarity for admin. |

**Deprecated/outdated:**
- Treating "duplicate" as only in-memory same-input discard: incomplete for ADM-AI-08 DB-wide requirement.

## Open Questions

1. **Where to persist duplicate evidence with minimal risk?**
   - What we know: `Job` has no reason/evidence field; D-14 wants reasons visible; D-04 needs IDs/type/matched fields/score/reason. [VERIFIED: codebase]
   - What's unclear: single JSONB column vs dedicated table vs overloading `source_snippet` (bad).
   - Recommendation: additive nullable `JSONB` column on `jobs` (e.g. `review_metadata` containing `reasons` + `duplicate`) via one Alembic migration; expose typed fields in admin schema. This is traceable and low-risk.

2. **Which time field defines the 30-day window (D-02)?**
   - What we know: `Job` has `created_at`, `updated_at`, `expires_at`; no `published_at`. Published jobs remain active until expiry. [VERIFIED: codebase]
   - What's unclear: whether "publicação recente" should mean created or approved time.
   - Recommendation: use `created_at` as default window anchor (exists for all statuses, deterministic). Make window days configurable by env (`DUPLICATE_LOOKBACK_DAYS=30`).

3. **How to count "duplicidades sinalizadas/incompletas" efficiently?**
   - What we know: ReviewQueue currently knows counts per tab by calling list endpoint per status; list endpoint returns total only. [VERIFIED: codebase]
   - What's unclear: cheapest way without heavy aggregate queries on every render.
   - Recommendation: extend `GET /admin/jobs` response with additive `counts` computed by simple SQL COUNT filters for current scope (status totals + flagged counts). Keep payload small.

4. **Should extraction-job status API expose duplicate counters explicitly?**
   - What we know: `ExtractionJob` tracks saved_pending/saved_needs_review/discarded_count; ExtractForm renders these. [VERIFIED: codebase]
   - What's unclear: whether "duplicidades sinalizadas" must be a first-class extraction-job counter or can be derived from needs_review reasons.
   - Recommendation: minimally add `duplicate_flagged_count` (or similar) to extraction job aggregates if cheap; otherwise show "marcadas para revisão (possíveis duplicatas/incompletas)" using existing counters plus reason breakdown from batch/job details. Prefer additive counter for clarity.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Backend tests/runtime | ✓ | 3.14.3 (`python --version`) | — |
| Node.js | Frontend build/tests | ✓ | v24.14.1 (`node --version`) | — |
| npm | Frontend package scripts | ✓ | 11.12.1 (`npm --version`) | — |
| PostgreSQL/Neon DB connection | Migration/runtime verification | Unknown | — | Use unit tests with mocks/sqlite-style harness only if project supports; otherwise rely on code-level tests and manual migration check in deploy env |
| Groq API | Extraction LLM calls | Not required for this phase logic | — | Duplicate detection is deterministic/local (D-09) |

**Missing dependencies with no fallback:**
- None identified for planning/implementation. Runtime DB credentials may be needed for end-to-end verification. [ASSUMED]

**Missing dependencies with fallback:**
- No local DB connectivity verified in this session; unit tests can cover deterministic matcher and schema mapping.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (backend, project stack) |
| Config file | `backend/pyproject.toml` or `backend/pytest.ini` (not inspected in this session) |
| Quick run command | `cd backend && pytest -q tests/test_duplicate_detection.py` |
| Full suite command | `cd backend && pytest -q` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ADM-AI-08 | Exact duplicate (normalized title+city+phone/email) marks new extraction as needs_review with evidence; no auto-discard | unit/integration | `cd backend && pytest -q tests/test_duplicate_detection.py -k exact` | ❌ Wave 0 |
| ADM-AI-08 | Possible duplicate (conservative score) marks needs_review with explainable score/fields/candidates; no AI path | unit | `cd backend && pytest -q tests/test_duplicate_detection.py -k possible` | ❌ Wave 0 |
| ADM-AI-08 | D-02 scope respected (published non-expired + pending + needs_review; ignores expired/invalid; 30-day window) | unit/integration | `cd backend && pytest -q tests/test_duplicate_detection.py -k scope` | ❌ Wave 0 |
| ADM-AI-08 | D-15 same-input dedupe behavior unchanged (same text only) | unit | `cd backend && pytest -q tests/test_extractor.py -k dedupe_same_input` | ✅ (extend if needed) |
| ADM-AI-09 | Admin jobs API exposes review reasons/duplicate evidence/counts for review UI | integration | `cd backend && pytest -q tests/test_admin_jobs.py -k duplicate` | ❌ Wave 0 |
| ADM-AI-09 | Approve/edit/delete semantics preserved (no merge/ignore action, no auto-publish) | integration | `cd backend && pytest -q tests/test_admin_jobs.py -k approve` | ✅ (extend) |

### Sampling Rate
- **Per task commit:** `cd backend && pytest -q tests/test_duplicate_detection.py`
- **Per wave merge:** `cd backend && pytest -q`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_duplicate_detection.py` — covers ADM-AI-08 exact/possible/scope/no-auto-discard
- [ ] `backend/tests/test_admin_jobs.py` (or existing equivalent) — covers ADM-AI-09 admin payload/counts/evidence visibility
- [ ] `backend/tests/test_extraction_job_runner.py` (or existing equivalent) — covers save-time duplicate marking in runner
- [ ] Framework install: none expected (pytest already project standard) [ASSUMED]

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes (existing) | Keep `require_admin` on all admin/extraction endpoints; no new public endpoints. |
| V3 Session Management | yes (existing) | Preserve existing JWT bearer flow/sessionStorage handling; no auth changes. |
| V4 Access Control | yes | Duplicate evidence/candidate summaries exposed only on admin endpoints (`JobAdmin*`), never on public job schemas. |
| V5 Input Validation | yes | Validate/normalize compared fields deterministically; keep Pydantic schemas strict; no raw SQL string interpolation. |
| V6 Cryptography | no | No new crypto/token/storage of secrets; use existing config/env patterns only. |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Leaking contact or admin-only evidence in public responses | Information Disclosure | Keep evidence fields on `JobAdmin`/admin responses only; do not add to `JobPublic`. |
| SQL injection in duplicate lookup filters | Tampering | Use SQLAlchemy ORM/parameterized queries only. |
| Noisy/forged admin actions | Elevation of Privilege / Tampering | Preserve `require_admin`; keep individual actions and no bulk endpoint. |
| ReDoS/slow matching on large text | Denial of Service | Deterministic normalization + bounded comparisons (no catastrophic regex, limit candidate set by window/status/city/contact). |

## Sources

### Primary (HIGH confidence)
- `.planning/phases/41-admin-experience-and-duplicate-detection/41-CONTEXT.md` - locked decisions D-01..D-15
- `.planning/REQUIREMENTS.md` - ADM-AI-08 / ADM-AI-09 requirement contracts
- `.planning/ROADMAP.md` - Phase 41 scope and dependencies
- `backend/app/services/extraction/extractor.py` - existing classification, same-input dedupe D-15, normalization helpers
- `backend/app/services/extraction/job_runner.py` - save-time persistence seam and extraction job counters
- `backend/app/models/job.py` - job fields/status/timestamps (`created_at` available; no evidence field)
- `backend/app/crud/jobs.py` - bulk create/list/update/approve/delete patterns
- `backend/app/api/v1/admin.py` - admin list/detail/approve/edit/delete contracts
- `backend/app/schemas/job.py` and `backend/app/schemas/extract.py` - response shapes to extend
- `frontend/app/admin/review/ReviewQueue.tsx` - current review queue UX/counters/actions
- `frontend/components/admin/ReviewRow.tsx` - current card rendering/actions
- `frontend/app/admin/paste/ExtractForm.tsx` - extraction operational counters/progress UI
- `frontend/lib/api.ts` - admin typed contracts
- `backend/alembic/versions/0011_extraction_jobs.py` and `0012_extraction_job_runner_lease.py` - migration conventions

### Secondary (MEDIUM confidence)
- `.planning/STATE.md` - milestone state/context (contains some historical inconsistencies; scope cross-checked against roadmap/requirements/context)

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - verified from in-repo code and project stack docs
- Architecture: HIGH - integration points verified directly in code
- Pitfalls: MEDIUM - derived from codebase patterns and phase constraints; some operational assumptions (DB perf/index need) unmeasured

**Research date:** 2026-12-05
**Valid until:** 2026-12-19 (stable internal codebase patterns; recheck if extraction/admin models changed)
