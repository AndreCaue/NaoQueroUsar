---
phase: 42-user-conversational-search-fundamental
plan: 01
subsystem: backend-intent
tags: [intent, groq, pydantic, mapper, pt-br]
requires: []
provides:
  - Additive `SearchCriteria`, `CriterionMode`, `SalaryOp`, `BenefitCode`, `SalaryCriteria`, `GroupCriteria`, `ExperienceCriteria` in `intent/schema.py`
  - Updated `INTENT_JSON_SCHEMA` and pt-BR `SYSTEM_PROMPT` in `intent/client.py`
  - Deterministic multi-city OR, salary operator, mode/exclusion, benefit, and experience mapping in `intent/mapper.py`
  - Updated `_is_effectively_empty` in `intent/parser.py`
affects: [42-02, 42-03, 42-04]
tech-stack:
  added: []
  patterns: [additive-pydantic-contracts, strict-json-schema, deterministic-server-mapping]
key-files:
  created: []
  modified:
    - backend/app/services/intent/schema.py
    - backend/app/services/intent/client.py
    - backend/app/services/intent/mapper.py
    - backend/app/services/intent/parser.py
    - backend/app/services/intent/__init__.py
    - backend/tests/test_intent_schema.py
    - backend/tests/test_intent_client.py
    - backend/tests/test_intent_mapper.py
    - backend/tests/test_intent_parser.py
key-decisions:
  - Kept `AppliedParams.q`, `city`, `sort` intact while adding `cities` and `criteria: SearchCriteria | None`
  - Reused `cities.resolve_city` and `extraction/semantic.py` salary helpers without duplicating regexes
  - Kept `applied_params.q` clean of structured `contract_type`/`work_mode`/`seniority` tokens
metrics:
  completed: "2026-12-06"
  tests-passed: 33
---

# Phase 42 Plan 01: Intent Schema, Groq Client & Deterministic Mapper Summary

Evolved the NL intent extraction and deterministic mapping pipeline to support multi-criteria pt-BR search (`USR-AI-01`, `USR-AI-02`) with zero LLM-generated SQL and full backward compatibility.

## What Was Built
- **`backend/app/services/intent/schema.py` & `__init__.py`**: Added `CriterionMode`, `SalaryOp`, `BenefitCode`, `SalaryCriteria`, `GroupCriteria`, `ExperienceCriteria`, `SearchCriteria`, and additive fields on `IntentLLMOutput`, `UnderstoodIntent`, and `AppliedParams` (`cities`, `criteria`), all with `extra="forbid"`.
- **`backend/app/services/intent/client.py`**: Updated `SYSTEM_PROMPT` and `INTENT_JSON_SCHEMA` (preserving `<CONSULTA_BUSCA>` prompt-injection guard, `additionalProperties: False`, and full `required` arrays).
- **`backend/app/services/intent/mapper.py` & `parser.py`**: Implemented deterministic multi-city OR resolution (`Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré`), strict `>` vs `>=` salary operator detection via `semantic.py`, `required`/`preferred`/`excluded` classification, normalized benefit codes (`vt`, `vr`, `va`, `plano_saude`, `odonto`), `no_experience` detection, and soft textual signals.

## Verification
- `cd backend; pytest tests/test_intent_schema.py tests/test_intent_client.py tests/test_intent_mapper.py tests/test_intent_parser.py -q` → **33 passed in 0.32s**.
