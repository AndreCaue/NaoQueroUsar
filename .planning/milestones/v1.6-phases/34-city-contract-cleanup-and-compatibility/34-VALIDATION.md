---
phase: 34
slug: city-contract-cleanup-and-compatibility
status: draft
nyquist_compliant: false
wave_0_complete: true
created: 2026-11-29
---

# Phase 34 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Backend: pytest (+ pytest-asyncio); Frontend: Vitest |
| **Config file** | `backend/pyproject.toml` (`[tool.pytest.ini_options]`), `frontend/package.json` scripts |
| **Quick run command** | `cd backend && pytest tests/test_extractor.py tests/test_intent_mapper.py tests/test_public_search.py tests/test_admin_jobs.py -q` |
| **Full suite command** | `cd backend && pytest -q` and `cd frontend && npm test` |
| **Estimated runtime** | ~120 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && pytest tests/test_extractor.py tests/test_intent_mapper.py tests/test_public_search.py tests/test_admin_jobs.py -q`
- **After every plan wave:** Run `cd backend && pytest -q` and `cd frontend && npm test`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 120 seconds

---

## Per-task Verification Map

| task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 34-TBD-01 | TBD | 1 | CITY-01 | V5 | Only 4 canonical cities resolve; unknown/old/ambiguous inputs are not silently coerced | unit | `cd backend && pytest tests/test_extractor.py tests/test_intent_mapper.py -q` | ✅ (needs update) | ⬜ pending |
| 34-TBD-02 | TBD | 1 | CITY-01 | V5 | Frontend options/order/aliases and filter parsing accept only 4 cities in fixed pt-BR alpha order | unit | `cd frontend && npm test -- lib/cities.test.ts` | ✅ (needs update) | ⬜ pending |
| 34-TBD-03 | TBD | 1 | CITY-01 | V4/V5 | Admin/public filters and schemas enforce same 4-city contract; old public URL city ignored with 200 | integration/unit | `cd backend && pytest tests/test_admin_jobs.py tests/test_public_search.py tests/test_public_api.py -q` | ✅ (needs update) | ⬜ pending |
| 34-TBD-04 | TBD | 1 | CITY-02 | V5 | Deterministic Alembic cleanup removes out-of-whitelist jobs in all statuses with auditable pre/post counts and FK impact evidence | integration | `cd backend && pytest tests/test_city_cleanup_migration_phase34.py -q` | ❌ W0 | ⬜ pending |
| 34-TBD-05 | TBD | 1 | CITY-03 | V5 | Extractor marks Remoto/out-of-whitelist as needs_review with specific pt-BR reason; no coercion | unit | `cd backend && pytest tests/test_extractor.py tests/test_extraction_core.py -q` | ✅ (needs update) | ⬜ pending |
| 34-TBD-06 | TBD | 1 | CITY-03 | V5 | Intent/chat never applies Remoto as city; clear limitation/status; supported-city guidance lists only 4 cities | integration/unit | `cd backend && pytest tests/test_intent_mapper.py tests/test_public_api.py tests/test_public_search.py -q` | ✅ (needs update/add cases) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `backend/tests/test_city_contract_phase34.py` — parity/contract assertions for canonical table, extractor/intent/frontend alignment, no `SBO`, Remoto not supported (planned in 34-01 Task 3, Wave 1)
- [ ] `backend/tests/test_city_cleanup_migration_phase34.py` — CITY-02 evidence/counts/FK impact behavior on test DB/migration harness (planned in 34-02 Task 2)
- [x] `frontend/lib/filters.test.ts` updates — D-14 old city URL ignored/no 400 and D-13 fixed 4-city order (planned in 34-01 Task 2)
- [x] Test fixtures update pass — replace old hardcoded cities in `backend/tests/conftest.py`, `backend/scripts/seed*.py`, frontend tests, and extraction fixtures (planned in 34-01 Task 1/2)

*Phase-specific contract/cleanup tests and fixture updates are planned across 34-01/34-02; execution will create/update the listed files.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Migration log/evidence readability in deploy runner | CITY-02 | Runner log visibility varies by environment | Run migration in target env; confirm pre/post summary appears in logs and `34-CLEANUP-EVIDENCE.md` is generated/updated with aggregate counts only |

*All other phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
