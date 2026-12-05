---
phase: 39-administrative-extraction-engine
reviewed: 2026-12-04T00:00:00Z
depth: standard
files_reviewed: 12
files_reviewed_list:
  - backend/alembic/versions/0012_extraction_job_runner_lease.py
  - backend/app/api/v1/extract.py
  - backend/app/crud/extraction_jobs.py
  - backend/app/crud/jobs.py
  - backend/app/models/extraction_job.py
  - backend/app/services/extraction/extractor.py
  - backend/app/services/extraction/job_runner.py
  - backend/tests/conftest.py
  - backend/tests/test_extract_api.py
  - backend/tests/test_extraction_job_runner.py
  - backend/tests/test_extractor.py
  - frontend/app/admin/paste/ExtractForm.tsx
findings:
  critical: 2
  warning: 2
  info: 0
  total: 4
status: issues_found
---

# Phase 39: Code Review Report

**Reviewed:** 2026-12-04T00:00:00Z
**Depth:** standard
**Files Reviewed:** 12
**Status:** issues_found

## Summary

Review focused on the Phase 39 gap-closure changes: D-14 complement merge in place, runner lease/orphan resume/persist-failure stop, and polling in-flight guard. The main control-flow additions are present (lease acquire/renew/release, orphan resume guard, persist-failure terminal stop, frontend in-flight polling guard), but the D-14 fallback paths contain a runtime `NameError` and the merge logic can overwrite existing job fields, violating the stated "never overwrite" invariant.

## Critical Issues

### CR-01: D-14 fallback paths crash with `NameError` (`CandidateOutcome` not imported)

**File:** `backend/app/services/extraction/job_runner.py:38`, `backend/app/services/extraction/job_runner.py:351`, `backend/app/services/extraction/job_runner.py:416`
**Issue:** `run_extraction_job()` assigns `CandidateOutcome.save_needs_review` in the D-14 "missing target" and "merge target not found" fallback paths, but `CandidateOutcome` is never imported. When either fallback path runs (exactly the cases D-14 is supposed to make safe), the runner raises `NameError` after extraction/persist work has started, leaving the batch/job in an inconsistent recovery state instead of producing the manual-review fallback row.
**Fix:**
```python
from app.services.extraction.extractor import (
    CandidateOutcome,
    _merge_complement_candidate,
    extract_single_batch,
)
```

### CR-02: D-14 in-memory merge overwrites existing non-empty fields

**File:** `backend/app/services/extraction/job_runner.py:368-398`, `backend/app/crud/jobs.py:194-204`
**Issue:** The defensive merge only preserves the previous value when the complement is empty (`prev_present and comp empty -> keep prev`). If both previous and complement values are non-empty but different, no update is recorded and `merged_candidate` keeps the complement value; `apply_complement_merge()` then unconditionally writes those 7 fields to the existing job. This violates D-14's "fill only missing fields, never overwrite" rule and can replace previously saved data (e.g., salary/benefits/company/contact) with a different complement value. The same risk exists if `previous_candidate` cannot be reconstructed but `previous_job_id` is present: the code skips defensive merge and applies the complement candidate directly.
**Fix:**
```python
for field in (
    "salary",
    "benefits",
    "activities",
    "requirements",
    "company",
    "contact_email",
    "contact_phone",
):
    prev_value = getattr(previous_candidate, field)
    comp_value = getattr(merged_candidate, field)
    prev_missing = prev_value is None or (isinstance(prev_value, str) and not prev_value.strip())
    comp_present = comp_value is not None and (not isinstance(comp_value, str) or comp_value.strip())

    # D-14: never overwrite existing value; only fill missing.
    if prev_present := (not prev_missing):
        updates[field] = prev_value
    elif comp_present:
        updates[field] = comp_value

# Apply only when we have a safe previous context; otherwise force manual review.
```

Also consider making `apply_complement_merge()` defensive (only update columns that are currently NULL/empty) so the DB layer cannot overwrite an existing value even if caller logic regresses.

## Warnings

### WR-01: Stale-lease cleanup is missing, delaying orphan resume after crash

**File:** `backend/app/crud/extraction_jobs.py:579-615`, `backend/app/api/v1/extract.py:221-229`
**Issue:** `reclaim_stale_running()` marks stale running batches as failed/finalizes, but it does not clear `runner_lease_token` / `runner_lease_expires_at`. The status endpoint only auto-resumes orphaned work when there is no active lease (`not lease_active`). If a runner crashes hard (no `finally` lease release), reclaim can make the batch retryable/queued state visible but the old unexpired lease blocks auto-resume until TTL expiry (default 300s), reducing the effectiveness of orphan recovery.
**Fix:**
```python
# when stale running batches are reclaimed (or stuck running with no running batches),
# clear lease if it is expired or belongs to a dead runner context.
job.runner_lease_token = None
job.runner_lease_expires_at = None
job.updated_at = now
```

A safer variant is to clear only when `job.runner_lease_expires_at <= now` or when the reclaimed batch was stale and no active non-stale running batch remains.

### WR-02: Poll in-flight guard prevents overlap but stale responses can overwrite newer same-job state

**File:** `frontend/app/admin/paste/ExtractForm.tsx:62-133`, `frontend/app/admin/paste/ExtractForm.tsx:161-189`
**Issue:** `pollInFlightRef` avoids concurrent poll requests, but a poll started before a user action (retry/cancel) can resolve after that action and overwrite `job` with older data because responses are accepted whenever `jobRef.current?.id === jobId`. This can briefly regress status/counters/buttons after retry or cancel. `startPolling()` also does not reset `pollInFlightRef`, so state depends on older requests completing.
**Fix:**
```ts
const pollRequestSeq = useRef(0);

const startPolling = (jobId: string, authToken: string) => {
  stopPolling();
  pollInFlightRef.current = false;
  const seq = ++pollRequestSeq.current;
  setPolling(true);
  pollTimerRef.current = setInterval(async () => {
    if (pollInFlightRef.current) return;
    pollInFlightRef.current = true;
    try {
      const next = await getExtractionJob(authToken, jobId);
      if (seq !== pollRequestSeq.current || jobRef.current?.id !== jobId) return;
      setJob(next);
      jobRef.current = next;
      if (isTerminal(next.status)) stopPolling();
    } finally {
      if (seq === pollRequestSeq.current) pollInFlightRef.current = false;
    }
  }, 2000);
};

// bump/invalidate seq in stopPolling/handleRetryBatch/handleCancel as needed
```

## Info

No info-level findings.

---

_Reviewed: 2026-12-04T00:00:00Z_
_Reviewer: OpenCode (gsd-code-reviewer)_
_Depth: standard_