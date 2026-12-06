---
phase: 42
slug: user-conversational-search-fundamental
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-06
---

# Phase 42 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework (Backend)** | `pytest 9.1.1` + `pytest-asyncio` (`asyncio_mode = "auto"`) |
| **Config file (Backend)** | `backend/pyproject.toml` |
| **Framework (Frontend)** | `vitest 2.1.9` |
| **Config file (Frontend)** | `frontend/vitest.config.ts` |
| **Quick run command** | `cd backend && pytest tests/test_intent_mapper.py tests/test_intent_schema.py tests/test_intent_client.py -q` |
| **Full suite command** | `cd backend && pytest tests/test_intent_*.py tests/test_search_*.py tests/test_chat_search_api.py -q && cd ../frontend && npm run test:chat` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run quick unit suite (`pytest tests/test_intent_*.py tests/test_search_*.py -q` or `cd frontend && npm run test:chat`) — `< 2s`
- **After every plan wave:** Run full backend unit + API chat suite + `cd frontend && npm run test:chat` + `npm run lint`
- **Before `$gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 42-01-01 | 01 | 1 | USR-AI-01, USR-AI-02 | T-42-01 | LLM output `extra="forbid"`, `<CONSULTA_BUSCA>` wrapping, backend whitelist & operators | unit | `cd backend && pytest tests/test_intent_schema.py tests/test_intent_client.py tests/test_intent_parser.py tests/test_intent_mapper.py -q` | ✅ | ⬜ pending |
| 42-02-01 | 02 | 1 | USR-AI-02, USR-AI-03 | T-42-02 | Conservative salary parse, zero LLM SQL, parameterized queries | unit | `cd backend && pytest tests/test_search_salary.py -q` | ❌ W0 | ⬜ pending |
| 42-02-02 | 02 | 1 | USR-AI-04 | T-42-02 | Deterministic normalization, abbreviations, synonym families | unit | `cd backend && pytest tests/test_search_matcher.py -q` | ❌ W0 | ⬜ pending |
| 42-02-03 | 02 | 1 | USR-AI-05 | T-42-03 | Two-bucket gate (`exact` vs `approximate`), unknown never in `exact`, layered ranking | unit | `cd backend && pytest tests/test_search_ranker.py -q` | ❌ W0 | ⬜ pending |
| 42-03-01 | 03 | 2 | USR-AI-03, INT-AI-03 | T-42-03, T-42-04 | `JobPublic` omits contact fields; `published` + `expires_at > now()` only; rate limit | integration | `cd backend && pytest tests/test_chat_search_api.py -q` | ✅ | ⬜ pending |
| 42-04-01 | 04 | 2 | D-13, D-14 | T-42-03 | Render interpretation + `exact` / `approximate` buckets without contact leak | unit | `cd frontend && npm run test:chat` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_search_salary.py` — stubs for conservative salary parsing (`> X` vs `>= X`, `3 mil`/`2.5k`, range, `A combinar` = unknown)
- [ ] `backend/tests/test_search_matcher.py` — stubs for deterministic normalization, abbreviations (`VT`/`VR`/`VA`/`CLT`/`PJ`), and critical synonym families (`caixa`/`atendente`, `React`/`frontend`, `estoque`/`logística`, `primeiro emprego`/`sem experiência`)
- [ ] `backend/tests/test_search_ranker.py` — stubs for two-bucket gate (`exact` vs `approximate`), unknown salary/attributes never in `exact`, layered ranking + recency tie-break
- [ ] Fix pre-existing stale test `backend/tests/test_intent_parser.py::test_extract_and_map_intent_maps_coherent_candidate_deterministically` (`SP` -> `not_in_whitelist` instead of `conflict_resolved`) and update legacy `SAO_PAULO` constant in `backend/tests/test_chat_search_api.py`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Mobile-first visual layout of two-bucket chat results (`Correspondências exatas` + `Aproximadas / dados não confirmados`) | D-14 | Visual layout and mobile viewport ergonomics require human inspection | Open chat widget on 375px viewport, search `"vaga pagando mais de 3 mil em Americana"`, verify interpretation pill + two sections render cleanly without horizontal overflow |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
