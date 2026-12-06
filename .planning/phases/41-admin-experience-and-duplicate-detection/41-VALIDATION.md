---
phase: 41
slug: admin-experience-and-duplicate-detection
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-05
---

# Phase 41 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (backend, existing project standard) |
| **Config file** | `backend/pyproject.toml` / pytest defaults (confirm locally) |
| **Quick run command** | `cd backend && pytest -q tests/test_duplicate_detection.py` |
| **Full suite command** | `cd backend && pytest -q` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && pytest -q tests/test_duplicate_detection.py`
- **After every plan wave:** Run `cd backend && pytest -q`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-task Verification Map

| task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 41-01-01 | 01 | 1 | ADM-AI-08 | T-41-01 | Duplicate evidence exposed only on admin schemas/endpoints | unit | `cd backend && pytest -q tests/test_duplicate_detection.py -k exact` | ❌ W0 | ⬜ pending |
| 41-01-02 | 01 | 1 | ADM-AI-08 | T-41-02 | Deterministic normalized matching only; no SQL string interpolation | unit | `cd backend && pytest -q tests/test_duplicate_detection.py -k possible` | ❌ W0 | ⬜ pending |
| 41-01-03 | 01 | 1 | ADM-AI-08 | T-41-03 | Scope/window/status filters prevent stale/invalid matches | integration | `cd backend && pytest -q tests/test_duplicate_detection.py -k scope` | ❌ W0 | ⬜ pending |
| 41-02-01 | 02 | 2 | ADM-AI-09 | T-41-04 | Admin-only visibility preserved (`require_admin`), no public leak | integration | `cd backend && pytest -q tests/test_admin_jobs.py -k duplicate` | ❌ W0 | ⬜ pending |
| 41-02-02 | 02 | 2 | ADM-AI-09 | T-41-04 | Approve/edit/delete semantics unchanged; no auto-publish/merge/bulk | integration | `cd backend && pytest -q tests/test_admin_jobs.py -k approve` | ✅ (extend) | ⬜ pending |
| 41-02-03 | 02 | 2 | ADM-AI-08 | T-41-01 | D-15 same-input dedupe unchanged (no DB-wide discard) | unit | `cd backend && pytest -q tests/test_extractor.py -k dedupe_same_input` | ✅ (extend) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_duplicate_detection.py` — stubs/cases for ADM-AI-08 exact/possible/scope/no-auto-discard
- [ ] `backend/tests/test_admin_jobs.py` (or existing equivalent) — ADM-AI-09 admin payload/counts/evidence visibility
- [ ] `backend/tests/test_extraction_job_runner.py` (or existing equivalent) — save-time duplicate marking in runner
- [ ] Confirm existing pytest config/fixtures run locally (no new framework install expected)

*If none: "Existing infrastructure covers all phase requirements."*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| ReviewQueue badge/expandable duplicate evidence is clear on mobile and pt-BR | ADM-AI-09 | Visual/layout clarity | Open `/admin/review`, inspect a needs_review duplicate item at mobile width; confirm badge, motivo, campos/score, candidate summary, and published link render without overflow. |
| Paste/extraction screen shows useful counters without clutter | ADM-AI-09 | UX judgment | Run extraction on paste screen; confirm identified/processed/valid/needs_review/duplicates/errors are visible and understandable. |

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
