---
phase: 43-search-enhancement-memory-no-results
plan: 02
subsystem: search-relaxation-followup-api
tags: [fastapi, pydantic, pt-br, relaxation, followup-qa, chat-search]

# Dependency graph
requires:
  - phase: 43-search-enhancement-memory-no-results
    provides: TurnOperation, extract_and_merge_intent, sanitize_criteria, list_published_by_ids, score_published_trigrams
provides:
  - Leave-one-out relaxation diagnostics (diagnose_no_results) and separated alternatives (collect_zero_result_alternatives)
  - Deterministic follow-up Q&A, sub-filtering, ordinal lookup, and 2-3 job comparison (handle_followup_question)
  - Deterministic pt-BR grounded assistant_message generator (build_assistant_message)
  - Additive ChatSearchRequest/ChatSearchResults schemas and POST /api/v1/public/chat-search Phase 43 orchestration
affects: [43-03, frontend-chat-ui]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Leave-one-out single-criterion relaxation against real published candidates (returning only result_count > 0)"
    - "Zero-LLM deterministic follow-up Q&A and 2-3 job comparison over re-queried active published IDs (INT-AI-03)"
    - "Groq bypass on action='apply_criteria' and action='reset' (GROQ-04)"

key-files:
  created:
    - backend/app/services/search/relaxation.py
    - backend/app/services/search/followup.py
    - backend/app/services/search/responder.py
    - backend/tests/test_search_relaxation.py
    - backend/tests/test_search_followup.py
    - backend/tests/test_search_responder.py
  modified:
    - backend/app/services/search/__init__.py
    - backend/app/schemas/chat.py
    - backend/app/api/v1/public.py
    - backend/tests/test_chat_search_api.py

key-decisions:
  - "Allow empty message in ChatSearchRequest when action='apply_criteria' or 'reset' while enforcing non-empty message on action='search'"
  - "Map ChatSearchResults.alternatives separately from exact_items/approximate_items when exact_total == 0 and approximate_total == 0"

patterns-established:
  - "Follow-up handlers never read contact_email or contact_phone and direct application questions to ?vaga=<id> modal"
  - "All assistant_message responses are generated deterministically from real DB counts and attributes"

requirements-completed: [USR-AI-06, USR-AI-07, USR-AI-08, USR-AI-09]

# Metrics
duration: 5min
completed: 2026-12-07
---

# Phase 43 Plan 02: No-Results Relaxation, Follow-Up Q&A & Chat-Search Wiring Summary

**Leave-one-out relaxation diagnostics, deterministic pt-BR grounded responder, follow-up Q&A/comparisons over active published IDs, and additive `/public/chat-search` orchestration**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-07T02:05:39Z
- **Completed:** 2026-12-07T02:10:40Z
- **Tasks:** 3
- **Files modified:** 10

## Accomplishments
- Implemented `backend/app/services/search/relaxation.py` (`diagnose_no_results`, `collect_zero_result_alternatives`) to evaluate single-criterion relaxations against real published jobs, return only `result_count > 0` suggestions, and separate zero-result alternatives.
- Implemented `backend/app/services/search/followup.py` (`handle_followup_question`) supporting `how_to_apply`, `compare` (2-3 jobs with `"Não informado"` transparency), `ordinal_attribute`, `best_salary`, `most_benefits`, `no_experience`, and `subfilter` without ever accessing `contact_email` or `contact_phone`.
- Implemented `backend/app/services/search/responder.py` (`build_assistant_message`) for deterministic pt-BR messages across exact, approximate-only, zero-result, and reset outcomes with zero extra Groq calls.
- Extended `backend/app/schemas/chat.py` and `backend/app/api/v1/public.py` with `previous_criteria`, `shown_job_ids` (max 50), `action` (`search` / `apply_criteria` / `reset`), `criteria_override`, `alternatives`, `relaxations`, `comparison`, `assistant_message`, `active_criteria`, and `turn_operation`.

## Task Commits

Each task was committed atomically:

1. **Task 1: Implement leave-one-out no-results diagnosis, alternatives, and Wave 0 relaxation tests** - `4ef3b03` (feat)
2. **Task 2: Implement deterministic follow-up Q&A, grounded pt-BR responder, and Wave 0 tests** - `ca04bb5` (feat)
3. **Task 3: Wire additive schemas and /public/chat-search orchestration with API integration tests** - `6ecb55f` (feat)

**Plan metadata:** pending docs commit

## Files Created/Modified
- `backend/app/services/search/relaxation.py` - Leave-one-out relaxation diagnostics and zero-result alternatives
- `backend/app/services/search/followup.py` - Deterministic follow-up Q&A, sub-filtering, ordinal lookup, and comparison
- `backend/app/services/search/responder.py` - Deterministic pt-BR grounded `assistant_message` generator
- `backend/app/services/search/__init__.py` - Exported new search services
- `backend/app/schemas/chat.py` - Additive Phase 43 request/response schemas (`RelaxationSuggestion`, `ChatComparisonItem`, `ChatComparisonBlock`)
- `backend/app/api/v1/public.py` - Phase 43 orchestration in `POST /api/v1/public/chat-search`
- `backend/tests/test_search_relaxation.py` - Wave 0 unit tests for relaxation & alternatives (3 passed)
- `backend/tests/test_search_followup.py` - Wave 0 unit tests for follow-up Q&A & contact non-disclosure (6 passed)
- `backend/tests/test_search_responder.py` - Wave 0 unit tests for deterministic pt-BR templates (4 passed)
- `backend/tests/test_chat_search_api.py` - Added 4 Phase 43 integration tests (`-k phase43`, 4 passed)

## Decisions Made
- `ChatSearchRequest` defaults `message` to `""` and validates non-empty `message` via `@model_validator` only when `action == "search"`, allowing `action="apply_criteria"` and `action="reset"` payloads to omit `message` cleanly while preserving 422 rejection on blank search messages.

## Deviations from Plan

None - plan executed as written.

## Issues Encountered
- In `test_search_relaxation.py`, `GroupCriteria.required` uses OR semantics within the group (as designed in `matcher.py`), so the multi-benefit test case was adjusted to test `benefits.required=["vr"]` + `salary` to verify independent single-criterion relaxation counts cleanly.
- Older Phase 42 tests in `test_chat_search_api.py` (which monkeypatch `extract_and_map_intent` and assert Phase 42's 4-key `results` dict) remain untouched outside Phase 43 scope; all 4 new Phase 43 tests in `test_chat_search_api.py` and all 68 tests across `test_intent_*.py` and `test_search_*.py` pass.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Backend Phase 43 API contract and deterministic services are complete and ready for Plan 43-03 (frontend `sessionStorage` memory, removable filter chips, relaxation buttons, comparison block, and `ChatResultItem` enrichment).

## Self-Check: PASSED

---
*Phase: 43-search-enhancement-memory-no-results*
*Completed: 2026-12-07*
