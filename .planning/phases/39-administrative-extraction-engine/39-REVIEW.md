---
phase: 39-administrative-extraction-engine
reviewed: 2026-12-04T00:00:00Z
depth: standard
files_reviewed: 21
files_reviewed_list:
  - backend/.env.example
  - backend/alembic/env.py
  - backend/alembic/versions/0011_extraction_jobs.py
  - backend/app/api/v1/extract.py
  - backend/app/core/config.py
  - backend/app/crud/extraction_jobs.py
  - backend/app/models/__init__.py
  - backend/app/models/extraction_job.py
  - backend/app/schemas/extract.py
  - backend/app/services/extraction/chunking.py
  - backend/app/services/extraction/extractor.py
  - backend/app/services/extraction/job_runner.py
  - backend/app/services/extraction/preprocessing.py
  - backend/tests/conftest.py
  - backend/tests/test_extract_api.py
  - backend/tests/test_extraction_core.py
  - backend/tests/test_extraction_job_runner.py
  - backend/tests/test_extraction_preprocessing.py
  - backend/tests/test_extractor.py
  - frontend/app/admin/paste/ExtractForm.tsx
  - frontend/lib/api.ts
findings:
  critical: 1
  warning: 4
  info: 2
  total: 7
status: issues_found
---

# Phase 39: Code Review Report

**Reviewed:** 2026-12-04T00:00:00Z
**Depth:** standard
**Files Reviewed:** 21
**Status:** issues_found

## Summary

Reviewed the Phase 39 async extraction engine changes (models/migration, async job CRUD, per-batch runner, admin API, preprocessing/chunking/extractor changes, and admin paste UI). The main control-plane shape is present (admin-only endpoints, per-batch persistence, cap/cancel/retry/stale-reclaim plumbing, no raw-text logging found in changed code). The highest-risk issue is that D-14 "complemento da vaga anterior" is not actually merged into the previous saved job record; it creates a new saved job from merged fields. There are also concurrency/orphaning gaps that can violate sequential job processing or leave queued/running work stuck until manual intervention.

## Critical Issues

### CR-01: D-14 complement merge creates a duplicate job instead of updating the previous job

**File:** `backend/app/services/extraction/extractor.py:679-697`, `backend/app/services/extraction/job_runner.py:241-341`, `backend/app/crud/extraction_jobs.py:470-489`
**Issue:** When a batch is classified as an explicit complement (D-14), the extractor replaces `kept` with a merged `JobCandidate` (`merged = _merge_complement_candidate(...)`; `kept = [(merged, only_outcome)]`). The runner then converts every `kept` candidate into a new row and persists it with `bulk_create_pending(...)`. There is no path to update an existing `Job` row, and `last_candidate_context` stores only candidate fields (no saved job ID). As a result, "merge into the previous vacancy record" becomes "insert another vacancy record", duplicating the previous job and leaving the original incomplete record in place.
**Fix:**
```python
# Persist merge target identity alongside context (batch/job state)
last_candidate_context = {
    "job_id": str(created_ids[-1]),
    **_candidate_to_context(kept_for_persistence[-1][0]),
}

# In runner: when extractor reports a D-14 merge against previous context/job,
# update the existing job row instead of bulk_create_pending() insert.
if result.merge_target_job_id and result.merged_fields:
    await update_job_fields(session, result.merge_target_job_id, result.merged_fields)
    # do not append a new row
else:
    created_jobs = await bulk_create_pending(session, rows)
```
Also make the extractor/runner contract explicit (`merged_previous_job_id` / `merge_applied`) so the runner can distinguish "create new" from "update previous". Add a regression test that a complement batch updates the original job and does not increase saved job count.

## Warnings

### WR-01: Duplicate runners can process the same job in parallel, violating D-02 sequential batches

**File:** `backend/app/services/extraction/job_runner.py:123-148`, `backend/app/services/extraction/job_runner.py:193-199`, `backend/app/services/extraction/job_runner.py:378-387`, `backend/app/api/v1/extract.py:192-195`, `backend/app/api/v1/extract.py:256-257`
**Issue:** The start guard only blocks when there is an *active non-stale running batch*. Between batches the previous batch is already committed as `ok/failed` and the next batch has not been claimed yet; the runner also sleeps before claiming the next batch. A second runner started by create/retry can pass the guard during this window and claim a queued batch while the first runner is sleeping, after which the first runner can wake up and claim another queued batch. Atomic batch claim prevents double-processing one batch, but not parallel processing of different batches in the same job.
**Fix:**
```python
# Example: per-job runner lease (DB-side guard)
claimed = await session.execute(
    update(ExtractionJob)
    .where(ExtractionJob.id == job_id, ExtractionJob.runner_token.is_(None))
    .values(runner_token=token, runner_started_at=now, status=ExtractionJobStatus.running)
)
if claimed.rowcount != 1:
    return
# Re-check lease before each claim/after sleep; clear lease on exit.
```
Alternatively use a Postgres advisory lock keyed by `job_id`, or require `claim_next_batch` to fail if another batch is running/claimed by a different runner lease.

### WR-02: Queued/running jobs can be orphaned after runner start/claim persistence failures

**File:** `backend/app/services/extraction/job_runner.py:144-160`, `backend/app/services/extraction/job_runner.py:221-238`, `backend/app/services/extraction/job_runner.py:346-362`
**Issue:** Several failure paths log and return/continue without surfacing a job-level error. If the start guard or claim query fails, the runner returns and leaves the job queued with no running batch and no error message. If marking a failed batch (or persisting a successful batch's failure fallback) cannot be committed, the code rolls back and continues; the claimed batch may remain `running` in DB until stale reclaim marks it interrupted. In that state the loop can continue claiming other queued batches, while the orphaned running batch blocks clean completion until timeout/reclaim.
**Fix:**
```python
except Exception:
    await session.rollback()
    logger.exception("...")
    try:
        async with async_session_factory() as recovery:
            await mark_batch_failed(recovery, job_id, batch.id,
                error_message_ptbr="Processamento interrompido; reprocesse o lote.")
            await recompute_job_aggregates(recovery, job_id)
            await finalize_extraction_job(recovery, job_id)
            await recovery.commit()
    except Exception:
        logger.exception("recovery failed for job %s batch %s", job_id, batch.id)
        return  # stop loop; rely on stale reclaim instead of spinning
```
For start/claim guard failures, set a job-level pt-BR error (or a recoverable "reprocessar" state) before returning.

### WR-03: No resume path for jobs left `queued` after process crash/restart

**File:** `backend/app/api/v1/extract.py:192-195`, `backend/app/api/v1/extract.py:197-213`, `backend/app/api/v1/extract.py:230-257`
**Issue:** Job creation enqueues processing with `asyncio.create_task(run_extraction_job(job.id))` only after create/retry. The status endpoint performs stale-running reclaim but never restarts a queued job that has no active running batch. If the process exits before the task starts, or crashes while batches are still queued, the job can remain queued indefinitely with no admin action besides retrying a failed batch (which may not exist).
**Fix:**
```python
# In GET status (or a dedicated resume action) after reclaim:
if job.status in {ExtractionJobStatus.queued, ExtractionJobStatus.running}:
    has_active = any(b.status == ExtractionBatchStatus.running for b in batches)
    has_queued = any(b.status == ExtractionBatchStatus.queued for b in batches)
    if has_queued and not has_active:
        asyncio.create_task(run_extraction_job(job_id))
```
Guard with the same runner-lease/lock as WR-01. Consider a startup sweep for queued/stale jobs.

### WR-04: Status polling can issue overlapping requests under slow network

**File:** `frontend/app/admin/paste/ExtractForm.tsx:104-128`
**Issue:** `startPolling` uses `setInterval` with an async callback. If `getExtractionJob` takes longer than 2s, multiple requests can be in flight at once. This creates avoidable load and out-of-order state updates (an older response can arrive after a newer one).
**Fix:**
```ts
const inFlight = useRef(false);
const pollOnce = async () => {
  if (inFlight.current) return;
  inFlight.current = true;
  try {
    const next = await getExtractionJob(authToken, jobId);
    if (jobRef.current?.id !== jobId) return;
    setJob(next);
    jobRef.current = next;
    if (isTerminal(next.status)) { stopPolling(); return; }
  } finally {
    inFlight.current = false;
  }
};
pollTimerRef.current = setInterval(pollOnce, 2000);
```
Or use recursive `setTimeout` scheduled after each completed poll.

## Info

### IN-01: Cap warning text is inconsistent (`extracao` vs `extração`)

**File:** `backend/app/services/extraction/extractor.py:728-739`
**Issue:** The cap warning emitted by the extractor uses `extracao` (missing accent) while the runner, CRUD, and schema use `extração`. This leaks a small pt-BR quality inconsistency into batch/job warning messages.
**Fix:**
```python
warning_message = (
    f"Limite de {settings.EXTRACT_MAX_JOBS} vagas por extração atingido. "
    "As vagas até o limite foram mantidas e o texto original foi preservado. "
    "Divida o texto restante em uma nova extração ou ajuste EXTRACT_MAX_JOBS."
)
```

### IN-02: Polling keeps "Cancelar job" actionable after cancellation was requested

**File:** `backend/app/api/v1/extract.py:215-228`, `backend/app/crud/extraction_jobs.py:288-322`, `frontend/app/admin/paste/ExtractForm.tsx:217-270`
**Issue:** Cancel sets `cancel_requested=true` but may leave status `running` while the current batch finishes (by design). The UI enables cancel whenever status is active (`canCancel = !!job && activeJob`) and does not reflect `cancel_requested`, so users can click cancel repeatedly with no visible "cancelamento solicitado" state.
**Fix:**
```ts
const canCancel = !!job && isActive(job.status) && !job.cancel_requested;
// Also render a small status badge: "Cancelamento solicitado..."
```
Optionally make the cancel endpoint return/keep a clear pt-BR message when cancel is already requested.

---

_Reviewed: 2026-12-04T00:00:00Z_
_Reviewer: OpenCode (gsd-code-reviewer)_
_Depth: standard_
