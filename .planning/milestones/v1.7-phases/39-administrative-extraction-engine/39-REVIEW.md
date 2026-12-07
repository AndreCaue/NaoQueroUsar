---
phase: 39-administrative-extraction-engine
reviewed: 2026-12-05T02:18:30Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - backend/app/services/extraction/job_runner.py
  - backend/app/crud/jobs.py
  - backend/tests/test_extraction_job_runner.py
findings:
  critical: 0
  warning: 2
  info: 0
  total: 2
status: issues_found
---

# Phase 39: Code Review Report (39-08 recheck)

**Reviewed:** 2026-12-05T02:18:30Z
**Depth:** standard
**Files Reviewed:** 3 (39-08 gap-closure delta)
**Status:** issues_found

## Summary

Recheck of the 39-08 gap-closure changes. The two critical findings from the prior 39 review (CR-01 NameError in D-14 fallback branches, CR-02 complement merge overwriting non-empty fields) are resolved by this plan. Two pre-existing warnings from the prior review remain out of scope for 39-08.

## Resolved (from prior 39 review)

### CR-01: D-14 fallback paths crash with `NameError` (`CandidateOutcome` not imported) — RESOLVED
- **Evidence:** `backend/app/services/extraction/job_runner.py` now imports `CandidateOutcome` (`from app.services.extraction.extractor import extract_single_batch, _merge_complement_candidate, CandidateOutcome`).
- **Regression tests:** `test_d14_missing_merge_target_falls_back_to_manual_review_without_crash`, `test_d14_merge_target_not_found_falls_back_to_manual_review_without_crash` (both pass).

### CR-02: D-14 merge could overwrite existing non-empty fields — RESOLVED
- **Evidence:** `backend/app/crud/jobs.py` `apply_complement_merge` now loads the row and applies updates only when `_present(new_val) and _missing(cur_val)`; it treats `"A combinar"` as a missing placeholder and never overwrites real non-empty values or status/publish fields.
- **Regression test:** `test_d14_merge_does_not_overwrite_existing_nonempty_fields` (passes); existing `test_d14_complement_updates_previous_saved_job_without_duplicate` still passes.

## Remaining Warnings (pre-existing, out of 39-08 scope)

### WR-01: Stale-lease cleanup is missing, delaying orphan resume after crash
**File:** `backend/app/crud/extraction_jobs.py`, `backend/app/api/v1/extract.py`
**Issue:** `reclaim_stale_running()` does not clear `runner_lease_token` / `runner_lease_expires_at`; a hard crash can leave an unexpired lease blocking auto-resume until TTL expiry.
**Recommendation:** Clear lease when stale running work is reclaimed and no active non-stale running batch remains (or when lease is expired).

### WR-02: Poll in-flight guard prevents overlap but stale responses can overwrite newer same-job state
**File:** `frontend/app/admin/paste/ExtractForm.tsx`
**Issue:** A poll response started before retry/cancel can overwrite newer job state; `startPolling()` does not reset `pollInFlightRef`.
**Recommendation:** Add poll request sequence guard and reset/invalidate in-flight state on start/stop/retry/cancel.

## Info

No info-level findings.

---

_Reviewed: 2026-12-05T02:18:30Z_
_Reviewer: OpenCode (manual orchestrator recheck, 39-08 delta)_
_Depth: standard_
