---
phase: 43
slug: search-enhancement-memory-no-results
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-06
---

# Phase 43 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Backend: `pytest 9.1.1` + `pytest-asyncio` (`asyncio_mode = "auto"`); Frontend: `vitest 2.1.9` |
| **Config file** | `backend/pyproject.toml`, `frontend/vitest.config.mts` |
| **Quick run command** | `cd backend && pytest tests/test_intent_*.py tests/test_search_*.py -q` / `cd frontend && npm run test` |
| **Full suite command** | `cd backend && pytest tests/test_intent_*.py tests/test_search_*.py tests/test_chat_search_api.py -q` & `cd frontend && npm run lint && npm run test` |
| **Estimated runtime** | ~3 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && pytest tests/test_intent_*.py tests/test_search_*.py -q` (`< 1s`) and/or `cd frontend && npm run test` (`< 2s`)
- **After every plan wave:** Run full backend chat/search/API suite + `cd frontend && npm run lint && npm run test`
- **Before `$gsd-verify-work`:** Full suite must be green + `cd frontend && npm run build` clean
- **Max feedback latency:** 5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 43-01-01 | 01 | 1 | USR-AI-06 | T-43-01 | `previous_criteria` validated via `SearchCriteria(extra="forbid")` + 4-city whitelist | unit | `cd backend && pytest tests/test_intent_memory.py tests/test_intent_mapper.py -q` | ❌ W0 | ⬜ pending |
| 43-01-02 | 01 | 1 | USR-AI-04 | — | Equivalent synonyms (`exact`) vs related roles (`approximate`) vs fuzzy fallback | unit | `cd backend && pytest tests/test_search_matcher.py -q` | ✅ (extend) | ⬜ pending |
| 43-02-01 | 02 | 2 | USR-AI-07 | — | Leave-one-out relaxation returns only `result_count > 0`, never silently drops filters | unit | `cd backend && pytest tests/test_search_relaxation.py -q` | ❌ W0 | ⬜ pending |
| 43-02-02 | 02 | 2 | USR-AI-08, USR-AI-09 | T-43-02, T-43-03 | `shown_job_ids` filtered by `_published_filters`; contacts never leaked | unit + API | `cd backend && pytest tests/test_search_responder.py tests/test_search_followup.py tests/test_chat_search_api.py -q` | ❌ W0 | ⬜ pending |
| 43-03-01 | 03 | 3 | D-03, D-04, D-16 | T-43-04 | Tab-isolated `sessionStorage`; chips/relaxation bypass Groq | unit | `cd frontend && npm run test` | ❌ W0 (`chatSession.test.ts`) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_intent_memory.py` — covers `new_search`, `refine`, `remove_filter`, `reset`, additive city merge, and `previous_criteria` sanitization.
- [ ] `backend/tests/test_search_relaxation.py` — covers leave-one-out diagnostics, `count > 0` filtering, and `exact == 0 & approximate == 0` alternatives.
- [ ] `backend/tests/test_search_followup.py` — covers `best_salary`, `most_benefits`, `no_experience`, `subfilter`, ordinal lookup, `compare`, `"A combinar"` transparency, and contact non-disclosure.
- [ ] `backend/tests/test_search_responder.py` — covers deterministic pt-BR `assistant_message` templates for exact, approximate-only, zero-results, and follow-up outcomes.
- [ ] `frontend/lib/chatSession.test.ts` — covers `sessionStorage` persistence/isolation/reset and active filter chip removal helpers.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Visual layout of filter chips, relaxation chips, comparison block, and `ChatResultItem` on mobile viewport | D-03, D-06, D-11, D-16 | Responsive visual density & dark-mode purple theme contrast | Open board on 375px mobile viewport, run multi-turn search, no-results query, and comparison query; verify no overflow or broken wrapping |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
