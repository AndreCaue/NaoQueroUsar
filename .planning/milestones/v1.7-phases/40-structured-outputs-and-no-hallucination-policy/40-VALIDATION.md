---
phase: 40
slug: structured-outputs-and-no-hallucination-policy
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-05
---

# Phase 40 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 + pytest-asyncio |
| **Config file** | `backend/pyproject.toml` / project pytest config |
| **Quick run command** | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py -q` |
| **Full suite command** | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py tests/test_extract_api.py tests/test_extraction_job_runner.py -q` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py -q`
- **After every plan wave:** Run `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py tests/test_extract_api.py tests/test_extraction_job_runner.py -q`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 40-01-01 | 01 | 1 | ADM-AI-05 | — | Ungrounded critical field is never persisted as fact; absent stays null/default, ambiguous becomes needs_review with reason | unit | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py -k "grounded or ungrounded or needs_review" -q` | ✅ extend | ⬜ pending |
| 40-01-02 | 01 | 1 | ADM-AI-05 | — | Invalid email/phone is cleaned; row discarded only when no valid contact remains (D-05) | unit | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py -k "contact or email or phone" -q` | ✅ extend | ⬜ pending |
| 40-01-03 | 01 | 1 | ADM-AI-07 | — | Salary normalized to canonical text after grounding; ambiguous salary => best-effort + needs_review; original preserved in extraction/provenance metadata | unit | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_core.py -k "salary" -q` | ❌ W0 | ⬜ pending |
| 40-02-01 | 02 | 1 | ADM-AI-06 | — | Schema remains strict/simple (shape/types/required/additionalProperties); semantic rules stay in post-parse validation | unit | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extraction_core.py -k "schema or ExtractedJobRaw" -q` | ✅ | ⬜ pending |
| 40-02-02 | 02 | 2 | ADM-AI-06 | — | Invalid JSON/schema after limited repair => batch fails with actionable pt-BR error; completed batches preserved | integration | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extractor.py tests/test_extraction_job_runner.py -k "invalid or schema or repair" -q` | ✅ extend | ⬜ pending |
| 40-02-03 | 02 | 2 | ADM-AI-06 | — | 0 valid jobs with text present => batch OK with alert, no invented job; aggregated reasons preserved | integration | `cd backend && .\.venv\Scripts\python.exe -m pytest tests/test_extraction_job_runner.py tests/test_extract_api.py -k "zero_valid or alerta or no_valid" -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_extractor.py` — add salary normalization/ambiguity/plausibility + contact-format-invalid + grounded-then-normalized salary cases (ADM-AI-05/07)
- [ ] `backend/tests/test_extraction_core.py` — add semantic normalizer unit cases (salary parsing matrix) if pure module extracted (ADM-AI-07)
- [ ] `backend/tests/test_extraction_job_runner.py` — add D-15 “0 valid jobs with text present => batch OK with alert, no invented job” case (ADM-AI-06)
- [ ] `backend/tests/test_extract_api.py` — only if API-visible warning contract changes (likely not needed)

*Existing infrastructure covers framework/install; gaps are test cases, not infra.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Admin paste UI shows clear pt-BR reasons/alerts for rejected/ambiguous salary/contact cases | ADM-AI-05/06 | UI copy/placement is visual; backend reasons are automated | In admin paste flow, submit a batch containing ambiguous salary and invalid contact; confirm alert/reason text is actionable pt-BR and no invented values appear |

*All phase behaviors have automated verification; manual item is UI clarity smoke only.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
