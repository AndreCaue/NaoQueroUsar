# Phase 44 - ADM-AI-04 Coverage Audit

**Requirement:** ADM-AI-04 — Extração estruturada completa + avaliação de alterações de schema
**Audited:** 2026-12-06
**Scope:** Evidence-backed field-group audit against existing implementation (Phases 39/40) and DB schema. No DB columns added.

## Decision framing

ADM-AI-04 requires extracting relevant attributes **compatible with the existing data model**, separating structured info from complementary observations, and **evaluating** which attributes already exist vs. which schema changes are needed. It explicitly says **"não adicionar colunas indiscriminadamente ao banco"**.

This audit therefore classifies each attribute as:
- **covered** — first-class extraction + persistence + validation/normalization exists.
- **partial (safe)** — representable in existing text/JSON/provenance fields without schema change; limited structure.
- **gap** — not representable safely without a schema/product decision.

## Evidence sources (code)

- Extraction schema/prompt contract: `backend/app/services/extraction/schema.py` (`EXTRACTION_JSON_SCHEMA` = 9 fields: title, company, activities, requirements, salary, benefits, city, contact_email, contact_phone; `JobCandidate` adds `source_snippet`, `raw_city`, `salary_original`).
- LLM instruction: `backend/app/services/extraction/client.py` (`SYSTEM_PROMPT` asks for those 9 fields only; "não invente campos; contatos exatamente como escritos; city com o nome da cidade como escrito"; strict JSON schema response format).
- Extraction/validation/normalization: `backend/app/services/extraction/extractor.py` (grounding-first, D-05 discard only missing title / no valid contact, D-06 city whitelist/needs_review, salary grounding then normalization, invalid-email cleanup, missing_fields/reasons, review_evidence provenance).
- Semantic normalization: `backend/app/services/extraction/semantic.py` (`normalize_salary_text`, `validate_contact_email`).
- Grounding anti-hallucination: `backend/app/services/extraction/grounding.py` (`is_grounded`).
- Preprocess/chunking (ADM-AI-03): `backend/app/services/extraction/preprocessing.py`, `backend/app/services/extraction/chunking.py`.
- Job model (persistence): `backend/app/models/job.py` (columns: title, company, activities, requirements, salary, benefits, city, contact_email, contact_phone, status, search_text, source_snippet, social_prefill_failures, review_evidence JSONB, timestamps/expires_at; checks: `title_not_blank`, `at_least_one_contact`).
- Admin/public schema exposure: `backend/app/schemas/job.py` (`JobAdmin` exposes contact + `source_snippet` + `review_evidence`; `JobPublic` keeps contact-free contract; `JobUpdate` normalizes/validates salary/city/contacts).
- Migrations: `0001_initial_jobs.py` (core columns/checks/indexes), `0002_jobs_source_snippet.py`, `0013_job_review_evidence_duplicate_counts.py` (`jobs.review_evidence` JSONB).
- Phase evidence: `39-VERIFICATION.md` (passed 10/10, ADM-AI-01..03 satisfied), `40-VERIFICATION.md` (passed 5/5, ADM-AI-05..07 satisfied).

## Field-group audit

| Group | ADM-AI-04 attribute | Extracted (prompt/schema/service) | Persisted (model/column/JSON/notes) | Validation / normalization | Status | Notes / safe representation |
|---|---|---|---|---|---|---|
| Identificação | Cargo / título | `schema.py` `title` (required); prompt asks for vagas; `extractor._process_row` reads `row.title` | `jobs.title` (String 200, NOT NULL, `title_not_blank`) | Grounded in source (`is_grounded`); empty/ungrounded => discard; clipped to 200 with needs_review reason | **covered** | Core field. |
| Identificação | Empresa | `company` (nullable) in schema/prompt extraction | `jobs.company` (String 150) | Grounded-or-cleared (`_ground_or_clear`); clipped to 150 | **covered** | Absent => null. |
| Identificação | Categoria profissional / área de atuação | Not in schema/prompt | No column | No deterministic classifier | **gap (safe defer)** | Can remain in `activities/requirements/source_snippet` text; adding enum/category needs product taxonomy + anti-hallucination rules (ADM-AI-05 forbids inferred-as-confirmed). |
| Identificação | Número de vagas | Not in schema/prompt | No column | None | **gap (safe defer)** | Rare in source; not in existing model. Safe as source text only. |
| Identificação | Senioridade | Not in schema/prompt | No column | None | **gap (safe defer)** | Inference risk; ADM-AI-05/40 D-06 prohibits persisting ungrounded inference as fact. |
| Localização | Cidade | `city` (required) in schema/prompt | `jobs.city` (String 80, NOT NULL) | Canonical whitelist normalization (`normalize_city`, `CITY_MAP`), supported-city expansion (D-13), remote/unknown => raw preserved + `needs_review` (D-06), grounding check | **covered** | Product contract is 4 supported cities; outside contract becomes needs_review, not coerced. |
| Localização | Estado | Not in schema/prompt | No column | None | **gap (safe defer)** | Current product scope is fixed city whitelist; state can be implied by canonical city. No schema change justified now. |
| Localização | Bairro / região | Not in schema/prompt | No column | None | **partial (safe)** | When present in source, may be preserved inside `source_snippet` and/or free text fields; not structured/searchable. |
| Localização | Modalidade (presencial/remoto/híbrido) | Not in schema/prompt | No column | "Remoto" only handled via city contract (`_is_remote_city_variant` => needs_review/out-of-whitelist path) | **gap (safe defer)** | No dedicated field; adding would require enum + grounding rules; avoid inferred modality. |
| Remuneração | Salário (texto) | `salary` (nullable) in schema/prompt | `jobs.salary` (String 80) | Grounded first; `normalize_salary_text` canonical pt-BR/range/"A combinar"; ambiguous/implausible => needs_review reason; original preserved as `JobCandidate.salary_original` provenance (internal) and absent DB column by design (D-04 Phase 40) | **covered** | Best supported remuneration representation in existing model. |
| Remuneração | Salário mínimo/máximo | Not structured | No columns | Semantic parser can recognize ranges but persists canonical range text only | **partial (safe)** | Range preserved in canonical text (`R$ X a R$ Y`); no numeric min/max columns. |
| Remuneração | Moeda / periodicidade | Not structured | No columns | Currency symbol normalized to `R$` textual form when recognized | **partial (safe)** | Only BRL textual normalization exists; periodicity not structured. |
| Remuneração | Fixo/comissão/variável / salário a combinar / não informado | Partially by text semantics | `salary` text | `A combinar` default when absent/ungrounded/invalid; ambiguous commission/ganhos => best-effort + needs_review | **partial (safe)** | "A combinar"/não informado covered. Commission/variable not structured. |
| Contratuais | Tipo (CLT, PJ, Estágio, Temporário, Aprendiz, Freelancer, Outros) | Not in schema/prompt | No column | No validator | **gap (safe defer)** | High inference risk from informal text; ADM-AI-05 prohibits invented/ungrounded confirmation. Can appear in `activities/requirements/source_snippet`. |
| Benefícios | VT/VR/VA, convênios, cesta básica, seguro, bonificações, outros | `benefits` (nullable) text in schema/prompt | `jobs.benefits` (String 255) | Grounded-or-cleared; clipped to 255 with needs_review; no itemized normalization (ADM-AI-07 complete deferred) | **partial (safe)** | Captured as free text when grounded. No structured item extraction/normalization. |
| Requisitos | Escolaridade, experiência, conhecimentos técnicos, certificados, idiomas, CNH, disponibilidade, competências, obrigatórios/desejáveis | `requirements` (nullable) text in schema/prompt | `jobs.requirements` (Text) | Grounded-or-cleared; missing becomes null; no taxonomy split | **partial (safe)** | Captured as free text; no structured subfields. |
| Operacionais | Responsabilidades/atividades | `activities` (nullable) text in schema/prompt | `jobs.activities` (Text) | Grounded-or-cleared | **covered (textual)** | Main operational description field. |
| Operacionais | Jornada, horário entrada/saída, escala, turno, dias de trabalho | Not structured | No columns | None | **partial (safe)** | May be present in `activities/requirements/source_snippet`; not structured. |
| Operacionais | Data limite candidatura / instruções de candidatura | Not structured | No columns | None | **partial (safe)** | Deadline/instructions may remain in source snippet/text; no dedicated field. |
| Contatos | E-mail | `contact_email` (nullable) in schema/prompt | `jobs.contact_email` (String 254) + DB check at least one contact | Grounded; invalid format cleared with reason (`validate_contact_email`); empty normalized to null; D-05 discard if no valid contact remains | **covered** |  |
| Contatos | Telefone/WhatsApp | `contact_phone` (nullable) in schema/prompt | `jobs.contact_phone` (String 30) + DB check | Digits extracted, BR normalization to +55 when valid, grounded, invalid/short discarded; stored canonical | **covered (phone/WhatsApp number)** | No separate WhatsApp boolean/field; number serves both cases safely. |
| Contatos | Site / link de candidatura | Not in schema/prompt | No column | None (links may be preserved in source snippet during preprocess; not extracted as field) | **gap (safe defer)** | Useful future field, but adding column requires validation/sanitization/public-surface decision. |
| Contatos | Nome/contato recrutador para candidatura | Not in schema/prompt | No column | None | **gap (safe defer)** | PII sensitivity + no existing field; keep in source text only unless product approves. |

## Cross-cutting evaluation (ADM-AI-04 requirements)

| ADM-AI-04 requirement | Evidence | Status |
|---|---|---|
| Extrai atributos relevantes compatíveis com modelo de dados existente | Schema/model persist 9 core attributes aligned to existing Job model; extractor maps/validates them | **covered (for existing model)** |
| Cada vaga independente gera registro estruturado | Phase 39 D-13/D-14/D-16, multi-vacancy extraction; verified in 39-VERIFICATION | **covered** |
| Informações compartilhadas associadas somente quando relação clara | Phase 39 D-14 merge only with clear reference + safe fallback; 39-VERIFICATION gap closure | **covered** |
| Nunca mistura informações de vagas diferentes | 39-VERIFICATION truths 6/8/9; dedupe/merge guards | **covered** |
| Informações estruturadas separadas de observações complementares | Structured fields in Job columns; complementary/provenance in `source_snippet`, `review_evidence.reasons/missing_fields/duplicate`, internal `salary_original`/`raw_city` in candidate context; not mixed into public payload except intended fields | **partial (safe)** |
| Não adicionar colunas indiscriminadamente; avaliar alterações necessárias | This audit; no migration added | **covered by this phase (evaluation complete)** |

## Schema evaluation decision (recommended)

**Recommended closure (no new columns now):** Mark ADM-AI-04 as *satisfied for the existing v1.7 data model / safe-representation scope*, with documented gaps for attributes that would require schema/product decisions.

Rationale:
1. Existing first-class model covers the operational core used by board/admin/public flow: title, company, activities, requirements, salary, benefits, city, contact_email, contact_phone, source_snippet, status/review evidence.
2. Phase 39/40 already enforce the hard constraints from ADM-AI-04 context: multi-vacancy extraction, no mixing, grounding/no-hallucination, normalization, structured JSON schema, semantic validation.
3. Missing attributes are mostly either (a) inference-risky (seniority, contract type, modality, category) or (b) would require new schema/API/UI/product contracts (structured salary components, schedule fields, application link, recruiter identity, address breakdown).
4. Adding columns now would be indiscriminate relative to current product surfaces and would create ungrounded/inferred data risk.

## Explicit gaps (if product wants future schema evolution)

No gaps require immediate DB migration for v1.7 closure. Future schema candidates (only with product decision + migration-safe plan):
- `application_link` / `contact_site` (URL, validated, explicit public/admin exposure rules)
- `contract_type` (enum, grounded-only)
- `work_modality` (enum, grounded-only; must not conflict with city whitelist contract)
- structured salary fields (`salary_min`, `salary_max`, `salary_period`, `salary_currency`) only if a real filter/ranking need appears
- structured schedule fields only if admin/public UX needs them

These are **not** approved by this audit; they are documented options.

## Closure recommendation for Task 2 (human decision)

- **Option A (recommended):** Accept audit and mark ADM-AI-04 complete as "covered for existing schema + safe representations; no indiscriminate columns". Update REQUIREMENTS traceability to Phase 44 with evidence from 39/40/44.
- **Option B:** Treat missing structured attributes (contract/modality/salary components/links/schedule taxonomy) as product gaps and create Phase 44 follow-up plan(s) for schema/API/UI changes (migration-safe, grounded-only).

Task 2 requires human confirmation of A or B.
