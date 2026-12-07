---
phase: 42-user-conversational-search-fundamental
plan: 02
subsystem: backend-search
tags: [search, salary, matcher, ranker, deterministic, pt-br]
requires: [42-01]
provides:
  - Versioned `RANKING_WEIGHTS`, `SYNONYM_FAMILIES`, and field-targeted patterns in `search/config.py`
  - Conservative `parse_salary_evidence` and operator-strict `evaluate_salary_criterion` in `search/salary.py`
  - Two-bucket `evaluate_job_match` (`exact` | `approximate` | `excluded`) in `search/matcher.py`
  - Layered deterministic `rank_search_results` in `search/ranker.py`
affects: [42-03]
tech-stack:
  added: []
  patterns: [pure-python-search-engine, two-bucket-matching, layered-deterministic-ranking]
key-files:
  created:
    - backend/app/services/search/__init__.py
    - backend/app/services/search/config.py
    - backend/app/services/search/salary.py
    - backend/app/services/search/matcher.py
    - backend/app/services/search/ranker.py
    - backend/tests/test_search_salary.py
    - backend/tests/test_search_matcher.py
    - backend/tests/test_search_ranker.py
  modified: []
key-decisions:
  - Reused `extraction/semantic.py` salary helpers with decimal-dot `k`/`mil` handling (`2.5k`)
  - Negation-before-positive guard for `no_experience` so `"não exige experiência"` never false-positives on `"experiência"`
  - Unknown required/excluded criteria route to `approximate`; confirmed violations route to `excluded`; zero percentage scores
metrics:
  completed: "2026-12-06"
  tests-passed: 10
---

# Phase 42 Plan 02: Deterministic Two-Bucket Search & Layered Ranker Summary

Built the pure-Python deterministic search engine (`backend/app/services/search/`) with zero DB or LLM dependencies and sub-second Wave 0 unit test coverage.

## What Was Built
- **`backend/app/services/search/config.py`**: Versioned `RANKING_WEIGHTS`, controlled `SYNONYM_FAMILIES` (`caixa`/`atendente`, `react`/`frontend`, `estoque`/`logistica`, `auxiliar administrativo`, `primeiro emprego`/`sem experiencia`), and field-targeted regex tables.
- **`backend/app/services/search/salary.py`**: Conservative `parse_salary_evidence` (reusing `extraction/semantic.py`) and strict `>` vs `>=` / `<` vs `<=` `evaluate_salary_criterion`.
- **`backend/app/services/search/matcher.py`**: Field-targeted `evaluate_job_match` classifying jobs into `exact`, `approximate`, or `excluded` with auditable pt-BR `reasons_ptbr`.
- **`backend/app/services/search/ranker.py` & `__init__.py`**: Layered `rank_search_results` with recency + `id` tie-breaking (`recentes` / `antigas`).

## Verification
- `cd backend; pytest tests/test_search_salary.py tests/test_search_matcher.py tests/test_search_ranker.py -q` → **10 passed in 0.20s**.
