---
status: complete
phase: 41-admin-experience-and-duplicate-detection
source: [41-VERIFICATION.md]
started: 2026-12-06T00:00:00Z
updated: 2026-12-06T14:15:00Z
---

## Current Test
<!-- OVERWRITE each test - shows where we are -->

[testing complete]

## Tests

### 1. DB-backed JSONB regression on migrated DB
expected: On a migrated local/test DB, `cd backend && pytest -q tests/test_duplicate_detection.py -k "jsonb or schema_contract or exact or possible or scope"` and `pytest -q tests/test_extraction_job_runner.py -k "merge_missing_target_preserves_manual_link_reason_when_duplicate_detected or duplicate"` pass, including exact/possible JSONB persistence regressions.
result: pass

### 2. Real duplicate extraction save
expected: On a migrated environment, extracting/saving a candidate matching an existing in-scope job (same normalized title+city+contact) succeeds; row is saved as `needs_review` with `review_evidence.duplicate`; no discard and no batch-save failure.
result: pass

### 3. Admin review UI smoke
expected: In `/admin/review` and `/admin/paste`, duplicate and non-duplicate `needs_review` rows show correct counters/badges/details/reasons/missing-fields in pt-BR; only Editar/Aprovar/Excluir actions are available.
result: pass

## Summary

total: 3
passed: 3
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none yet]
