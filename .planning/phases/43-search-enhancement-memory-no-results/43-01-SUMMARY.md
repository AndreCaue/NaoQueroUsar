---
phase: 43-search-enhancement-memory-no-results
plan: 01
subsystem: intent-memory-and-search
tags: [fastapi, pydantic, groq, pg_trgm, fuzzy-search, conversational-memory]

# Dependency graph
requires:
  - phase: 42-user-conversational-search-fundamental
    provides: SearchCriteria, IntentContract, two-bucket matcher, and layered ranker
provides:
  - Stateless turn classification (TurnOperation) and deterministic delta merge (memory.py)
  - Compact <FILTROS_ATIVOS> context injection in Groq intent client
  - Split EQUIVALENT_SYNONYM_GROUPS (exact) vs RELATED_ROLE_FAMILIES & fuzzy_similarity (approximate)
  - list_published_by_ids and dialect-safe score_published_trigrams in crud/jobs.py
affects: [43-02, 43-03, public-chat-search]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Stateless client-carried SearchCriteria validated via extra='forbid' and 4-city whitelist"
    - "Padded 3-gram Jaccard + SequenceMatcher pure-Python fallback for dialect-independent fuzzy search"

key-files:
  created:
    - backend/app/services/intent/memory.py
    - backend/tests/test_intent_memory.py
  modified:
    - backend/app/services/intent/schema.py
    - backend/app/services/intent/client.py
    - backend/app/services/intent/parser.py
    - backend/app/services/search/config.py
    - backend/app/services/search/matcher.py
    - backend/app/services/search/ranker.py
    - backend/app/crud/jobs.py
    - backend/tests/test_search_matcher.py

key-decisions:
  - "Use pg_trgm-style padded 3-grams (f'  {s} ') combined with difflib.SequenceMatcher in fuzzy_similarity so typo tolerance works identically without Postgres extensions"
  - "Keep extract_and_map_intent backward-compatible while adding extract_and_merge_intent for multi-turn flows"

patterns-established:
  - "Turn memory: classify turn_operation + delta via Groq, merge deterministically in memory.py"
  - "Role matching: exact -> tokens -> equivalent (exact bucket) -> related (approximate) -> fuzzy (approximate)"

requirements-completed: [USR-AI-04, USR-AI-06]

# Metrics
duration: 7min
completed: 2026-12-07
---

# Phase 43 Plan 01: Stateless Turn Memory & Hybrid Search Evolution Summary

**Stateless multi-turn intent memory with deterministic delta merge and equivalence/relation/fuzzy hybrid job matching**

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-07T01:58:28Z
- **Completed:** 2026-12-07T02:05:10Z
- **Tasks:** 2
- **Files modified:** 10

## Accomplishments
- Added `TurnOperation` (`new_search`, `refine`, `remove_filter`, `reset`, `followup_question`) and backward-compatible `remove_targets`/`cities_append` fields to `IntentLLMOutput` and `INTENT_JSON_SCHEMA` strict mode.
- Built `backend/app/services/intent/memory.py` with `sanitize_criteria`, `summarize_active_filters`, `merge_turn_criteria`, and `contract_with_merged_criteria`, plus `extract_and_merge_intent` in `parser.py` and compact `<FILTROS_ATIVOS>` context in `client.py`.
- Split `SYNONYM_FAMILIES` in `search/config.py` (`CONFIG_VERSION = "43.1"`) into `EQUIVALENT_SYNONYM_GROUPS` (eligible for `exact`) and `RELATED_ROLE_FAMILIES` (routed to `approximate`), and added pure-Python `fuzzy_similarity` + ranker weights (`q_equivalent`, `q_related`, `q_fuzzy`).
- Removed the duplicate `list_published_candidates` definition in `crud/jobs.py` and added `list_published_by_ids` (order-preserving, `_published_filters()` enforced) and dialect-safe `score_published_trigrams`.

## Task Commits

Each task was committed atomically:

1. **Task 1: Implement stateless turn classification, deterministic delta merge, and Wave 0 memory tests** - `bc5e494` (feat)
2. **Task 2: Evolve hybrid search (equivalence vs relation vs pg_trgm/fuzzy fallback) and add list_published_by_ids** - `99ed7d8` (feat)

**Plan metadata:** pending docs commit

## Files Created/Modified
- `backend/app/services/intent/schema.py` - Added `TurnOperation` enum and `turn_operation`, `remove_targets`, `cities_append` on `IntentLLMOutput`
- `backend/app/services/intent/client.py` - Added rule 9, strict schema fields, and `<FILTROS_ATIVOS>` compact context in `build_messages`
- `backend/app/services/intent/memory.py` - Stateless turn memory sanitization, active-filter summary, and deterministic delta merge
- `backend/app/services/intent/parser.py` - Added `active_filters` forwarding and `extract_and_merge_intent`
- `backend/app/services/search/config.py` - Bumped `CONFIG_VERSION` to `"43.1"`, split equivalent vs related groups, added new `RANKING_WEIGHTS`
- `backend/app/services/search/matcher.py` - Added `fuzzy_similarity`, `equivalent`/`related`/`fuzzy` branches in `_match_q` and `evaluate_job_match`
- `backend/app/services/search/ranker.py` - Scored `q_equivalent`, `q_related`, `q_fuzzy` and forwarded `trigram_scores`
- `backend/app/crud/jobs.py` - Removed duplicate `list_published_candidates`, added `list_published_by_ids` and `score_published_trigrams`
- `backend/tests/test_intent_memory.py` - Wave 0 unit tests for turn operations, delta merge, city whitelist sanitization, and schema strictness
- `backend/tests/test_search_matcher.py` - Updated synonym bucket assertions and added fuzzy/short-query unit tests

## Decisions Made
- Used pg_trgm-style padded 3-grams (`f"  {s} "`) with `difflib.SequenceMatcher` in `fuzzy_similarity` so typo tolerance (e.g., `"admistrativo"` -> `"Auxiliar Administrativo"`) meets thresholds deterministically without requiring Postgres extensions in unit tests.
- Preserved `extract_and_map_intent` unchanged for existing callers while introducing `extract_and_merge_intent` for multi-turn orchestration.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Running the unrelated Phase 42 integration suite `backend/tests/test_chat_search_api.py` showed 7 pre-existing failures due to Phase 42 `exact_items`/`criteria` contract drift in older test assertions; all 38 plan verification tests (`test_intent_memory.py`, `test_intent_mapper.py`, `test_intent_client.py`, `test_search_matcher.py`, `test_search_ranker.py`) and `test_intent_parser.py` + `test_search_salary.py` (8 tests) passed.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Ready for Plan 43-02 (no-results leave-one-out diagnostics, grounded pt-BR templates, follow-up QA/comparison over `list_published_by_ids`, and `POST /public/chat-search` wiring).

## Self-Check: PASSED

---
*Phase: 43-search-enhancement-memory-no-results*
*Completed: 2026-12-07*
