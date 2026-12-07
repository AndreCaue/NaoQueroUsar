---
phase: 41
slug: admin-experience-and-duplicate-detection
status: validated
nyquist_compliant: true
wave_0_complete: true
created: 2026-12-05
validated: 2026-12-06
---

# Phase 41 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 (backend) |
| **Config file** | `backend/pyproject.toml` (`[tool.pytest.ini_options]`, asyncio_mode=auto) |
| **Quick run command** | `cd backend && python -m pytest -q tests/test_duplicate_detection.py` |
| **Full suite command** | `cd backend && python -m pytest -q` |
| **Estimated runtime** | ~30 seconds (quick) / longer for DB-backed suites on Neon test DB |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest -q tests/test_duplicate_detection.py`
- **After every plan wave:** Run `cd backend && python -m pytest -q tests/test_duplicate_detection.py tests/test_extraction_job_runner.py -k "duplicate or needs_review_reason or merge_missing_target_preserves_manual_link_reason_when_duplicate_detected or retry_failed_batch_only" tests/test_admin_jobs.py -k "duplicate or needs_review_reason or list_pending or approve or jobpublic_has_no_review_evidence_field"`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 120 seconds (DB-backed Neon tests)

---

## Per-task Verification Map

| task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 41-01-01 | 01 | 1 | ADM-AI-08 | T-41-01 | Duplicate evidence exposed only on admin schemas/endpoints | unit | `cd backend && python -m pytest -q tests/test_duplicate_detection.py -k "schema_contract or exact"` | ✅ | ✅ green |
| 41-01-02 | 01 | 1 | ADM-AI-08 | T-41-02 | Deterministic normalized matching only; no SQL string interpolation | unit | `cd backend && python -m pytest -q tests/test_duplicate_detection.py -k "possible"` | ✅ | ✅ green |
| 41-01-03 | 01 | 1 | ADM-AI-08 | T-41-03 | Scope/window/status filters prevent stale/invalid matches | unit (fake session, deterministic) | `cd backend && python -m pytest -q tests/test_duplicate_detection.py -k "scope"` | ✅ | ✅ green |
| 41-02-01 | 02 | 2 | ADM-AI-09 | T-41-04 | Admin-only visibility preserved (`require_admin`), no public leak | integration | `cd backend && python -m pytest -q tests/test_admin_jobs.py -k "duplicate or needs_review_reason or jobpublic_has_no_review_evidence_field"` | ✅ | ✅ green |
| 41-02-02 | 02 | 2 | ADM-AI-09 | T-41-04 | Approve/edit/delete semantics unchanged; no auto-publish/merge/bulk | integration | `cd backend && python -m pytest -q tests/test_admin_jobs.py -k "approve or list_pending"` | ✅ | ✅ green |
| 41-02-03 | 02 | 2 | ADM-AI-08 | T-41-01 | D-15 same-input dedupe unchanged (no DB-wide discard) | unit | `cd backend && python -m pytest -q tests/test_extractor.py -k dedupe_same_input` | ✅ | ✅ green |
| 41-04-01 | 04 | 1 | ADM-AI-08 | T-41-04-01 | Exact/possible duplicate evidence persists as JSON-safe JSONB (real DB path) | integration (DB) | `cd backend && python -m pytest -q tests/test_duplicate_detection.py -k "persists_real_jsonb"` | ✅ | ✅ green |
| 41-04-02 | 04 | 1 | ADM-AI-08 | T-41-04-01 | merge_missing_target preserves manual-link reason when duplicate evidence exists | integration (DB) | `cd backend && python -m pytest -q tests/test_extraction_job_runner.py -k "merge_missing_target_preserves_manual_link_reason_when_duplicate_detected"` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `backend/tests/test_duplicate_detection.py` — exists (10 tests: schema/exact/possible/scope/no-mutation + 2 DB-backed JSONB persistence regressions)
- [x] `backend/tests/test_admin_jobs.py` — duplicate/reason/count coverage present (admin list evidence/counts + JobPublic non-exposure + approve/list semantics)
- [x] `backend/tests/test_extraction_job_runner.py` — duplicate/needs_review reason merge and merge-missing-target regressions present
- [x] Pytest config present (`backend/pyproject.toml`, `asyncio_mode=auto`); DB fixtures in `backend/tests/conftest.py`

*Existing infrastructure covers phase requirements; Wave 0 artifacts were created during plan execution.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| ReviewQueue badge/expandable duplicate evidence is clear on mobile and pt-BR | ADM-AI-09 | Visual/layout clarity | Open `/admin/review`, inspect a needs_review duplicate item at mobile width; confirm badge, motivo, campos/score, candidate summary, and published link render without overflow. |
| Paste/extraction screen shows useful counters without clutter | ADM-AI-09 | UX judgment | Run extraction on paste screen; confirm identified/processed/valid/needs_review/duplicates/errors are visible and understandable. |

*All non-visual phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 120s (DB-backed Neon tests)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved (2026-12-06, automated audit pass)

## Validation Audit 2026-12-06

| Metric | Count |
|--------|-------|
| Gaps found | 5 |
| Resolved | 5 |
| Escalated | 0 |

### Evidence

- Targeted Phase 41 command (after fixes): `cd backend && python -m pytest -q tests/test_duplicate_detection.py tests/test_extraction_job_runner.py -k "duplicate or needs_review_reason or merge_missing_target_preserves_manual_link_reason_when_duplicate_detected or retry_failed_batch_only" tests/test_admin_jobs.py -k "duplicate or needs_review_reason or list_pending or approve or jobpublic_has_no_review_evidence_field"` → **26 passed, 37 deselected, 4 warnings in 362.89s**.
- Quick command: `cd backend && python -m pytest -q tests/test_duplicate_detection.py` → **10 passed** (includes DB-backed JSONB regressions).
- D-15 guard: `cd backend && python -m pytest -q tests/test_extractor.py -k dedupe_same_input` → **1 passed**.

### Notes

- Initial audit found the test DB (`TEST_DATABASE_URL`, Neon `ep-plain-sunset...`) behind schema (at 0010) and migrated it to `0013_job_review_evidence_duplicate_counts` (stamped 0011/0012 where objects already existed, then upgraded to 0013). The main `DATABASE_URL` was also upgraded to 0013 earlier in the same audit.
- The two Plan 04 DB-backed tests (`test_exact_duplicate_evidence_persists_real_jsonb`, `test_possible_duplicate_evidence_persists_real_jsonb`) initially failed with `KeyError: 'duplicate'` because they stored raw evidence as `review_evidence`; they were corrected to use the actual `JobReviewEvidence` wrapper shape (`{"reasons":[...],"missing_fields":[],"duplicate": evidence}`) to match runner/schema contract. Re-run passed.
- No new product-code gaps found; existing Phase 41 code/tests cover ADM-AI-08/ADM-AI-09 automated behaviors.
