---
phase: 39
slug: administrative-extraction-engine
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-04
---

# Phase 39 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 + pytest-asyncio (backend, `asyncio_mode=auto`) |
| **Config file** | `backend/pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `cd backend && pytest tests/test_extraction_core.py tests/test_extractor.py -q` |
| **Full suite command** | `cd backend && pytest -q` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && pytest tests/test_extraction_core.py tests/test_extractor.py -q`
- **After every plan wave:** Run `cd backend && pytest tests/test_extraction_core.py tests/test_extractor.py tests/test_extract_api.py tests/test_extraction_job_runner.py tests/test_extraction_preprocessing.py -q`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 39-01-01 | 01 | 1 | ADM-AI-01 | V4/V5 | Admin-only job endpoints; input caps/rate-limit guards | integration | `cd backend && pytest tests/test_extract_api.py -q` | ❌ W0 | ⬜ pending |
| 39-01-02 | 01 | 1 | ADM-AI-01 | V5 | Token-budget chunking preserves content; no broken contact/salary blocks | unit | `cd backend && pytest tests/test_extraction_core.py -q` | ✅ (extend) | ⬜ pending |
| 39-02-01 | 02 | 2 | ADM-AI-01 | V4/V8 | Per-batch incremental persistence; no raw-text leak in logs/errors | integration | `cd backend && pytest tests/test_extraction_job_runner.py -q` | ❌ W0 | ⬜ pending |
| 39-02-02 | 02 | 2 | ADM-AI-01 | V5 | Cancel stops next batches; retry reprocesses only failed batch (state guards) | integration | `cd backend && pytest tests/test_extraction_job_runner.py -q` | ❌ W0 | ⬜ pending |
| 39-03-01 | 03 | 2 | ADM-AI-02 | V5 | Multi-job split; same vacancy in multiple cities = one record per city; no info mixing | unit/service | `cd backend && pytest tests/test_extractor.py -q` | ✅ (extend) | ⬜ pending |
| 39-03-02 | 03 | 2 | ADM-AI-02 | V5 | Same-input duplicate/no-job/ambiguous routed to discard/needs_review with pt-BR reason | unit/service | `cd backend && pytest tests/test_extractor.py -q` | ✅ (extend) | ⬜ pending |
| 39-04-01 | 04 | 1 | ADM-AI-03 | V5 | WhatsApp preprocessing strips obvious noise, preserves relevant content, dedupes obvious repeats | unit | `cd backend && pytest tests/test_extraction_preprocessing.py -q` | ❌ W0 | ⬜ pending |
| 39-04-02 | 04 | 2 | ADM-AI-03 | V8 | Original text preserved; normalized copy stored/used for extraction with traceability | integration | `cd backend && pytest tests/test_extraction_job_runner.py -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

*Note: Task IDs/plan mapping are provisional; planner must align this map with actual PLAN.md task IDs.*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_extract_api.py` — async job endpoints (create/status/cancel/retry), auth, pt-BR errors (ADM-AI-01)
- [ ] `backend/tests/test_extraction_job_runner.py` — per-batch persistence, retry, cancel, sequential pacing seam (ADM-AI-01/03)
- [ ] `backend/tests/test_extraction_preprocessing.py` — conservative cleanup/dedupe/canonicalization (ADM-AI-03)
- [ ] `backend/tests/conftest.py` fixtures for extraction job/batch tables cleanup (if new tables added)
- [ ] Frontend test setup absent — admin panel polling/progress UI verified by manual smoke unless plan adds Vitest scope

*If none: "Existing infrastructure covers all phase requirements."*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Admin paste page shows per-batch panel with polling, cancel, retry actions | ADM-AI-01 | No frontend automated test harness in repo | Open `/admin/paste`, submit large multi-vacancy text, confirm batch list/status/progress updates, cancel job, retry failed batch |
| Progress indicators and pt-BR error messages are understandable | ADM-AI-01 | UX/copy validation | Trigger success/failure/cancel states and confirm pt-BR messages and actionable guidance |

*If none: "All phase behaviors have automated verification."*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
