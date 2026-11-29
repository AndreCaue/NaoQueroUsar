---
phase: 35-salary-default-normalization
verified: 2026-11-29T20:35:00Z
status: passed
score: 7/7 must-haves verified
---

# Phase 35: Salary Default Normalization Verification Report

**Phase Goal:** New or touched job records never persist missing salary; they normalize to "A combinar" without mutating untouched legacy records.
**Verified:** 2026-11-29
**Status:** passed

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Extraction produces job with salary missing/null/empty/whitespace -> persisted/reviewed salary is "A combinar". | ✓ VERIFIED | `extractor._process_row` normalizes salary after clip (`salary_value.strip() ... else "A combinar"`); `extract.py` defensively normalizes before persistence; tests `test_missing_salary_normalized_to_a_combinar`, `test_blank_or_whitespace_salary_normalized_to_a_combinar`, `test_extract_normalizes_missing_salary_to_a_combinar` pass. |
| 2 | Admin PUT with explicit salary null/empty/whitespace persists "A combinar". | ✓ VERIFIED | `JobUpdate._normalize_salary` field validator (mode before) returns "A combinar" for None/blank/whitespace; `test_update_salary_null_blank_whitespace_normalizes_to_a_combinar` passes. |
| 3 | Admin PUT omitting salary (exclude_unset/absent) keeps stored salary unchanged. | ✓ VERIFIED | Validator only runs on provided field; `update_job` uses `model_dump(exclude_unset=True)`; `test_update_salary_omitted_does_not_mutate` passes. |
| 4 | Admin PUT with explicit non-empty salary with surrounding whitespace persists trimmed meaningful content. | ✓ VERIFIED | `_normalize_salary` returns `stripped`; `test_update_salary_trims_non_empty` passes. |
| 5 | Admin approve without edit normalizes missing/blank/whitespace salary to "A combinar". | ✓ VERIFIED | `approve_job` checks `current_salary is None or not str(current_salary).strip()` and sets "A combinar"; `test_approve_normalizes_missing_blank_salary` passes. |
| 6 | Admin approve without edit preserves explicit non-empty salary as-is (no unnecessary trim/mutation). | ✓ VERIFIED | `approve_job` does not trim non-empty salary; `test_approve_preserves_explicit_non_empty_salary` passes with stored `"  R$ 4.000  "`. |
| 7 | Existing jobs not touched by extraction/edit/save/review keep current salary values with no backfill migration. | ✓ VERIFIED | No alembic migration added; no frontend/backfill changes; git diff for phase contains only schema/crud/extractor/extract API/tests/docs. |

**Score:** 7/7 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/schemas/job.py` | JobUpdate salary normalization for explicit values while preserving omitted-field semantics | ✓ EXISTS + SUBSTANTIVE | Contains `_normalize_salary` with `@field_validator("salary", mode="before")` returning `"A combinar"` for null/blank/whitespace. |
| `backend/app/crud/jobs.py` | approve_job normalizes missing/blank/whitespace salary without mutating non-empty salary | ✓ EXISTS + SUBSTANTIVE | `approve_job` sets `job.salary = "A combinar"` only for missing/blank/whitespace. |
| `backend/app/services/extraction/extractor.py` | Extraction write boundary normalizes missing/blank/whitespace salary to A combinar | ✓ EXISTS + SUBSTANTIVE | Normalizes after clip; blank minor fields treated as absent before grounding. |
| `backend/tests/test_admin_jobs.py` | SALR-02 admin boundary regression coverage | ✓ EXISTS + SUBSTANTIVE | Contains all 5 named salary/approve tests. |
| `backend/tests/test_extractor.py` | SALR-01 extraction normalization coverage | ✓ EXISTS + SUBSTANTIVE | Contains all 4 named salary normalization tests. |
| `backend/tests/test_extract_api.py` | Extraction endpoint persisted-row salary normalization coverage | ✓ EXISTS + SUBSTANTIVE | Contains `test_extract_normalizes_missing_salary_to_a_combinar`. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `backend/app/schemas/job.py` | `backend/app/crud/jobs.py` | `JobUpdate.model_fields_set + update_job exclude_unset` | ✓ WIRED | `update_job` uses `payload.model_dump(exclude_unset=True)`; validator preserves omitted semantics. |
| `backend/app/api/v1/admin.py` | `backend/app/crud/jobs.py` | PATCH approve endpoint calls approve_job | ✓ WIRED | `await approve_job(session, job)` present in approve endpoint. |
| `backend/app/services/extraction/extractor.py` | `backend/app/api/v1/extract.py` | candidate.salary persisted through bulk_create_pending | ✓ WIRED | `extract.py` builds rows with normalized salary and calls `bulk_create_pending`. |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| SALR-01 | 35-01-PLAN.md | Na extração de novas vagas, salário ausente/vazio/em branco é normalizado para "A combinar". | ✓ SATISFIED | Extractor + extract API normalization; extractor/extract API tests pass. |
| SALR-02 | 35-01-PLAN.md | Ao editar/salvar/revisar vaga no admin, salário ausente/vazio/em branco é normalizado para "A combinar"; valores explícitos não vazios são preservados; sem backfill em vagas existentes não tocadas. | ✓ SATISFIED | JobUpdate validator, approve_job normalization/preservation, admin tests pass; no migration/backfill. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| None | - | - | - | No blocker/warning anti-patterns found in changed scope. |

### Human Verification Required

None. Salary normalization behavior is covered by automated integration/unit tests and code inspection.

### Gaps Summary

No gaps found. All must-haves verified, plan verification commands passed, and regression suites passed.

## Verification Commands

- `cd backend && pytest tests/test_admin_jobs.py -k "salary or approve_normalizes_missing_blank_salary or approve_preserves_explicit_non_empty_salary" -q` → 9 passed
- `cd backend && pytest tests/test_extractor.py tests/test_extract_api.py -k "salary or combinar" -q` → 6 passed
- `cd backend && pytest tests/test_admin_jobs.py tests/test_extractor.py tests/test_extract_api.py -q` → 108 passed
- `cd backend && pytest tests/test_extractor.py tests/test_extraction_core.py tests/test_intent_mapper.py tests/test_public_api.py tests/test_public_search.py tests/test_admin_jobs.py tests/test_city_contract_phase34.py -q` → 167 passed (regression gate)
- `cd frontend && npm test -- --run lib/cities.test.ts lib/filters.test.ts` → 11 passed (regression gate)

_Verified: 2026-11-29_
_Verifier: Inline execute-phase verification (gsd-verifier fallback)_