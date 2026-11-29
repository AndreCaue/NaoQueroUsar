---
phase: 35
slug: salary-default-normalization
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-11-29
---

# Phase 35 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 + pytest-asyncio (asyncio_mode=auto) |
| **Config file** | `backend/pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `cd backend && pytest tests/test_extractor.py tests/test_admin_jobs.py tests/test_extract_api.py -k salary -q` |
| **Full suite command** | `cd backend && pytest -q` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && pytest tests/test_extractor.py tests/test_admin_jobs.py tests/test_extract_api.py -k salary -q`
- **After every plan wave:** Run `cd backend && pytest tests/test_extractor.py tests/test_admin_jobs.py tests/test_extract_api.py -q`
- **Before `/gsd-verify-work`:** Full suite must be green (`cd backend && pytest -q`)
- **Max feedback latency:** 30 seconds

---

## Per-task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 35-01-01 | 01 | 1 | SALR-01 | V5 | Extraction normalizes missing/null/empty/whitespace salary to `"A combinar"` at write boundary; no backfill | unit | `cd backend && pytest tests/test_extractor.py -k "salary and (missing or blank or whitespace or combinar)" -q` | ❌ W0 | ⬜ pending |
| 35-01-02 | 01 | 1 | SALR-01 | V5 | Extraction preserves explicit non-empty salary; trims surrounding whitespace per D-04 where applicable | unit | `cd backend && pytest tests/test_extractor.py -k "salary and preserve" -q` | ❌ W0 | ⬜ pending |
| 35-02-01 | 02 | 1 | SALR-02 | V4/V5 | PUT omits salary (`exclude_unset`) → current DB value unchanged (D-01) | integration | `cd backend && pytest tests/test_admin_jobs.py -k "salary and omit" -q` | ❌ W0 | ⬜ pending |
| 35-02-02 | 02 | 1 | SALR-02 | V5 | PUT explicit null/`""`/whitespace normalizes to `"A combinar"` (D-02/D-03) | integration | `cd backend && pytest tests/test_admin_jobs.py -k "salary and (null or blank or whitespace or clear)" -q` | ❌ W0 | ⬜ pending |
| 35-02-03 | 02 | 1 | SALR-02 | V5 | PUT explicit non-empty salary with surrounding whitespace trimmed; meaningful content preserved (D-04) | integration | `cd backend && pytest tests/test_admin_jobs.py -k "salary and trim" -q` | ❌ W0 | ⬜ pending |
| 35-03-01 | 03 | 1 | SALR-02 | V4/V5 | Approve-without-edit normalizes missing/blank/whitespace salary to `"A combinar"` (D-05) | integration | `cd backend && pytest tests/test_admin_jobs.py -k "approve and salary" -q` | ❌ W0 | ⬜ pending |
| 35-03-02 | 03 | 1 | SALR-02 | V5 | Approve-without-edit preserves explicit non-empty salary as-is, no unnecessary mutation/trim (D-06) | integration | `cd backend && pytest tests/test_admin_jobs.py -k "approve and salary and preserve" -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

*Note: Task IDs are planning placeholders; planner should align actual task IDs/waves to this map and update if plan shape changes.*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_admin_jobs.py` — add SALR-02 cases: PUT omit salary (D-01), PUT null/blank/whitespace normalize (D-02/D-03), PUT trim preserve (D-04), approve normalize missing/blank/whitespace (D-05), approve preserve explicit non-empty (D-06).
- [ ] `backend/tests/test_extractor.py` — add SALR-01 cases: missing/null/empty/whitespace salary normalizes to `"A combinar"`; explicit non-empty salary preserved/trimmed as appropriate.
- [ ] `backend/tests/test_extract_api.py` — add persisted-row assertion through extraction endpoint showing normalized salary; existing monkeypatched `extract_jobs` tests are insufficient alone for SALR-01 boundary.

*Existing infrastructure covers framework/config; gaps are phase-specific test cases only.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Legacy untouched job with null salary still shows no salary/fallback in public/admin UI | SALR-02 / D-08/D-09 | Visual confirmation that no presentation fallback was introduced | Open an untouched legacy job with null salary in public card/detail/chat and admin review/edit; confirm salary is hidden/empty, not `"A combinar"` displayed from fallback. |

*All core write-boundary behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
