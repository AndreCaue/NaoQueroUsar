---
phase: 42-user-conversational-search-fundamental
plan: 03
subsystem: backend-api
tags: [fastapi, crud, chat-search, two-bucket, pydantic]
requires: [42-01, 42-02]
provides:
  - Multi-city `_published_filters` and `list_published_candidates` in `crud/jobs.py`
  - Additive `MatchMetadata`, `ChatSearchMatchItem`, and bucketed `ChatSearchResults` in `schemas/chat.py`
  - DB-grounded two-bucket `POST /api/v1/public/chat-search` in `api/v1/public.py`
affects: [42-04]
tech-stack:
  added: []
  patterns: [db-grounded-candidate-ranking, additive-api-response]
key-files:
  created: []
  modified:
    - backend/app/crud/jobs.py
    - backend/app/crud/__init__.py
    - backend/app/schemas/chat.py
    - backend/app/api/v1/public.py
    - backend/tests/test_chat_search_api.py
key-decisions:
  - Shared `_published_filters` enforces `status == 'published'` and `expires_at > now()` with optional `Job.city.in_(cities)`
  - Preserved `items: list[JobPublic]`, `page`, `limit`, `total` while additively returning `exact_items`, `approximate_items`, `exact_total`, `approximate_total`
  - Updated legacy `SAO_PAULO` constant in `test_chat_search_api.py` to `AMERICANA` / `SANTA_BARBARA`
metrics:
  completed: "2026-12-06"
  tests-passed: 44
---

# Phase 42 Plan 03: Backend Chat-Search API & DB Grounding Summary

Wired the validated `SearchCriteria` and deterministic `search` engine into `crud/jobs.py`, `schemas/chat.py`, and `POST /api/v1/public/chat-search`.

## What Was Built
- **`backend/app/crud/jobs.py` & `__init__.py`**: Extended `_published_filters` to accept `cities: list[str] | None` (`Job.city.in_(cities)`) and added `list_published_candidates(session, cities=..., sort=..., max_candidates=500)`.
- **`backend/app/schemas/chat.py`**: Added `MatchMetadata`, `ChatSearchMatchItem`, and additive `exact_items`, `approximate_items`, `exact_total`, `approximate_total` on `ChatSearchResults` wrapping `JobPublic` (zero contact fields).
- **`backend/app/api/v1/public.py`**: Updated `_is_effectively_no_params` and `chat_search` to fetch published candidates via `list_published_candidates`, rank via `rank_search_results`, and slice the combined `[exact..., approximate...]` stream for pagination.
- **`backend/tests/test_chat_search_api.py`**: Replaced legacy `SAO_PAULO` constant with `AMERICANA`/`SANTA_BARBARA` and added `test_chat_search_phase42_two_buckets_salary_and_exclusions_mocked`.

## Verification
- `cd backend; pytest tests/test_intent_schema.py tests/test_intent_client.py tests/test_intent_mapper.py tests/test_intent_parser.py tests/test_search_salary.py tests/test_search_matcher.py tests/test_search_ranker.py -q` → **43 passed in 0.42s**.
- `cd backend; pytest tests/test_chat_search_api.py -k "mocked" -q` → **1 passed in 0.25s** (DB-backed tests in `test_chat_search_api.py` skipped/not run against live Postgres in this environment).
