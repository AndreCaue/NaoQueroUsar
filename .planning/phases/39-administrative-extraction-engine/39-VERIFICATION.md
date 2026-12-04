---
phase: 39-administrative-extraction-engine
verified: 2026-12-04T00:00:00Z
status: gaps_found
score: 8/10 must-haves verified
gaps:
  - truth: "D-14 complement with clear reference merges into the previous vacancy record (same input) without creating a duplicate job"
    status: failed
    reason: "Extractor merges complement fields into a candidate object, but runner always inserts a new Job row via bulk_create_pending and never updates the previous saved job. last_candidate_context stores only candidate fields (no saved job ID), so there is no merge target identity to update."
    artifacts:
      - path: "backend/app/services/extraction/extractor.py"
        issue: "On marker+previous_candidate match it replaces kept with merged candidate only (lines ~679-686); no merge target job id/merge_applied contract."
      - path: "backend/app/services/extraction/job_runner.py"
        issue: "Converts kept candidates to rows and always calls bulk_create_pending (lines ~239-287); persists only _candidate_to_context (lines ~299-301), no previous job ID/update path."
      - path: "backend/app/crud/extraction_jobs.py"
        issue: "No API/helper to update an existing job with merged complement fields; only create/list/retry/cancel/discard helpers."
    missing:
      - "Persist merge target identity (saved job_id) alongside last_candidate_context when a batch saves a mergeable previous job."
      - "Return an explicit merge contract from extractor/runner (e.g. merge_target_job_id + merged fields / merge_applied)."
      - "When complement merge applies, UPDATE the existing Job row and do not insert a duplicate row; keep aggregate counts/idempotency correct."
      - "Regression test: complement batch updates original job fields and does not increase saved job count."
  - truth: "Async extraction jobs process sequentially per job and queued jobs are not left orphaned after runner start/crash windows"
    status: partial
    reason: "Batch claim is atomic and stale-running reclaim exists, but a second runner can start during inter-batch window and process another queued batch in parallel (no per-job runner lease/lock). Also queued jobs with no active running batch are not auto-resumed after task/start/claim failures; some failure paths log/return without job-level recoverable state."
    artifacts:
      - path: "backend/app/services/extraction/job_runner.py"
        issue: "Start guard only checks active non-stale running batch (lines ~140-148); inter-batch sleep/claim window allows duplicate runners; some exceptions only log/rollback and continue/return."
      - path: "backend/app/api/v1/extract.py"
        issue: "Creates background task on create/retry only; status endpoint loads job but does not resume orphaned queued jobs with pending batches."
    missing:
      - "Per-job runner lease/advisory lock (or equivalent DB guard) enforced across batch boundaries."
      - "Recovery/resume path for queued jobs with no active running batch (status-time or startup sweep) with duplicate-runner guard."
      - "On unrecoverable batch-persist failures, mark job/batch with explicit pt-BR recoverable error and stop unsafe loop."
human_verification:
  - test: "Submit a large real WhatsApp paste in /admin/paste and observe async job lifecycle"
    expected: "Job is created immediately, batches progress by polling, saved counts increase, cancel/retry controls work, and UI remains responsive."
    why_human: "Real browser polling, auth/session UX, and perceived responsiveness cannot be fully proven by static checks."
  - test: "Force a complement scenario across batches (job A saved, next batch is explicit 'mesma vaga ...' with missing field)"
    expected: "After fix, original job is updated (e.g. salary/benefits filled) and no duplicate pending job is created."
    why_human: "Current code fails this by design; once fixed, needs end-to-end confirmation against real admin flow."
---

# Phase 39: Administrative Extraction Engine Verification Report

**Phase Goal:** Administrative Extraction Engine - LLM character limit removal, multi-extraction, message preprocessing
**Verified:** 2026-12-04T00:00:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Large texts are accepted with high configurable safeguards (no low 256KB cap) and Groq pacing config preserved. | ✓ VERIFIED | `backend/app/core/config.py` sets `EXTRACT_MAX_TEXT_BYTES=5_242_880`, `EXTRACT_MAX_JOBS=500`, `EXTRACT_MAX_BATCHES=200`, `EXTRACT_CHUNK_DELAY_SECONDS=2.5`, `EXTRACT_CHUNK_MAX_TOKENS=3500`. `extract_jobs` validates against configurable byte cap; legacy chunk loop still sleeps `EXTRACT_CHUNK_DELAY_SECONDS`. |
| 2 | Admin extraction is persisted as async job with per-batch status/progress, poll/cancel/retry endpoints. | ✓ VERIFIED | Models/enums exist in `backend/app/models/extraction_job.py`; migration `0011_extraction_jobs.py` creates `extraction_jobs`, `extraction_job_batches`, `extraction_discarded_items`. API exposes `POST /admin/extractions` (+ `/extract` alias), `GET /admin/extractions/{job_id}`, cancel, retry batch (`backend/app/api/v1/extract.py`) and launches runner via `asyncio.create_task`. |
| 3 | Original text is stored integrally; normalized text is stored and used for extraction traceability. | ✓ VERIFIED | `ExtractionJob.original_text` and `normalized_text` persisted (`extraction_job.py`); create path stores both (`crud/extraction_jobs.py#create_extraction_job_with_batches`); runner reads `batch.normalized_text` for extraction. |
| 4 | WhatsApp preprocessing is conservative: original preserved, normalized copy cleaned/deduped/canonicalized. | ✓ VERIFIED | `backend/app/services/extraction/preprocessing.py` provides `preprocess_whatsapp_text`/`PreprocessResult`; uses `normalize_phone`. Unit tests passed: `tests/test_extraction_preprocessing.py` + core/extractor suite (`109 passed`). |
| 5 | Chunking is token-budgeted, prefers natural boundaries, lossless, and protects contact/salary/URL/phone/email tokens. | ✓ VERIFIED | `backend/app/services/extraction/chunking.py` implements `chunk_text`/protected-span logic; `tests/test_extraction_core.py` passed in targeted run. |
| 6 | Multi-vacancy extraction splits independent vacancies and same vacancy across supported cities into one record per city; same-input duplicates signaled; ambiguous/incomplete -> needs_review. | ✓ VERIFIED | `extractor.py` has `_expand_candidates_by_city`, `_dedupe_same_input_candidates`, D-05/D-16 handling in `_process_row`; targeted tests passed (`test_expand_candidates_by_city_splits_supported_cities`, duplicate/needs_review cases). |
| 7 | D-14 complement merges into previous vacancy record only with clear reference; unmatched complement becomes needs_review/manual linkage. | ✗ FAILED | Candidate-level merge exists (`_merge_complement_candidate`, `_classify_complement_without_target`) and extractor swaps kept candidate (extractor lines ~679-694). **But persistence does not update previous job:** runner always creates new rows via `bulk_create_pending` (job_runner lines ~286-288) and stores only context fields, no saved job ID (lines ~299-301). No update/merge-target path found in runner/crud. This creates duplicate jobs instead of merging previous record. |
| 8 | Cap-hit is job-scoped/cumulative, emits pt-BR warning/guidance, does not insert rows beyond capacity, and marks remaining queued batches. | ✓ VERIFIED | Extractor enforces `max_jobs_remaining`/cap warning (`extractor.py` ~701-739). Runner passes cumulative remaining, slices rows to remaining, marks remaining queued batches cancelled for cap with pt-BR warning (`job_runner.py` ~274-337; `crud/extraction_jobs.py#mark_remaining_queued_batches_cancelled_for_cap`). |
| 9 | Discarded items are persisted and exposed per job/batch with reason+snippet. | ✓ VERIFIED | `ExtractionDiscardedItem` model + migration table present; runner calls `replace_batch_discarded_items`; API serializes discarded items in job/batch responses; schema includes `ExtractionDiscardedItemResponse`. |
| 10 | Async job runner is safe for per-batch persistence/retry/cancel/stale-running recovery. | ⚠️ PARTIAL | Atomic batch claim, stale-running reclaim, retry reset, aggregate recompute, and cancel checks exist (`crud/extraction_jobs.py`, `job_runner.py`). Gaps remain: no per-job runner lease across batch boundary (parallel runner window), no queued-orphan resume path, some failure paths only log/return after rollback (review-confirmed by code inspection). |

**Score:** 8/10 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/models/extraction_job.py` | Job/batch/discarded-item models + enums | ✓ VERIFIED | Substantive model definitions (195 lines); includes status enums, original/normalized text, cap/cancel/warning, batch `last_candidate_context`, discarded item row. |
| `backend/alembic/versions/0011_extraction_jobs.py` | Migration for extraction job tables | ✓ VERIFIED | Creates all 3 tables/indexes/FKs; drops in downgrade. |
| `backend/app/schemas/extract.py` | Async job/batch/discarded response schemas | ✓ VERIFIED | `ExtractionJobResponse`, `ExtractionBatchResponse`, `ExtractionDiscardedItemResponse` include status/cap/cancel/warning/discarded items. |
| `backend/app/core/config.py` | High configurable extraction safeguards | ✓ VERIFIED | 5MB text cap, 500 jobs, 200 batches, stale-running seconds, chunk delay/token settings present. |
| `backend/app/services/extraction/preprocessing.py` | Conservative WA preprocessing | ✓ VERIFIED | `PreprocessResult` + `preprocess_whatsapp_text`; preserves original/normalized separation. |
| `backend/app/services/extraction/chunking.py` | Lossless token-budget chunking with protected spans | ✓ VERIFIED | `chunk_text` present; unit/core tests pass. |
| `backend/app/services/extraction/extractor.py` | Per-batch extraction + D-13/D-14/D-15/D-16 + cap metadata | ⚠️ PARTIAL | `extract_single_batch` exists and implements most rules; D-14 merge result is not persistence-aware (no target job id/update contract). |
| `backend/app/crud/extraction_jobs.py` | Job/batch CRUD/state transitions | ⚠️ PARTIAL | Rich CRUD/state machine exists (create/claim/reclaim/retry/recompute/finalize/discard items). Missing previous-job merge/update helper. |
| `backend/app/services/extraction/job_runner.py` | Sequential per-batch runner with cancel/retry/cap handling | ⚠️ PARTIAL | Per-batch sessions, atomic claim, cap/cancel/stale reclaim, discard persistence present; but D-14 persistence merge missing and runner-lease/resume hardening gaps remain. |
| `backend/app/api/v1/extract.py` | Admin async extraction endpoints + alias | ✓ VERIFIED | Create/status/cancel/retry endpoints; `/extract` alias returns `ExtractionJobResponse` (intentional contract break documented in docstring). |
| `frontend/lib/api.ts` | Typed extraction job client | ✓ VERIFIED | `ExtractionJob` types + create/get/cancel/retry functions call `/api/v1/admin/extractions...`. |
| `frontend/app/admin/paste/ExtractForm.tsx` | Polling per-batch admin panel | ✓ VERIFIED | Polls every 2000ms, renders batch statuses/counts/errors/discarded items, cancel/retry actions, cap warning. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `frontend/app/admin/paste/ExtractForm.tsx` | `frontend/lib/api.ts` | create/get/cancel/retry calls + polling | WIRED | Calls `createExtractionJob/getExtractionJob/cancelExtractionJob/retryExtractionBatch`; starts interval polling. |
| `frontend/lib/api.ts` | `/api/v1/admin/extractions*` | fetch with Bearer token | WIRED | All four functions target admin extraction endpoints. |
| `backend/app/api/v1/extract.py` | `backend/app/services/extraction/job_runner.py` | `asyncio.create_task(run_extraction_job(...))` | WIRED | Triggered on create and retry-batch endpoints. |
| `backend/app/services/extraction/job_runner.py` | `backend/app/services/extraction/extractor.py` | `extract_single_batch(...)` | WIRED | Called per batch with `previous_candidate` context and remaining cap. |
| `backend/app/services/extraction/job_runner.py` | `backend/app/crud/jobs.py` | `bulk_create_pending(...)` | WIRED | Persists batch rows as pending/needs_review jobs. |
| `backend/app/services/extraction/job_runner.py` | previous saved job (D-14 merge target) | update existing job row | NOT_WIRED | No previous job ID is loaded/persisted and no update call exists; merge becomes insert-only. |
| `backend/app/services/extraction/extractor.py` | `backend/app/services/extraction/grounding.py` | `is_grounded(...)` | WIRED | Used for title/company/salary/benefits/contacts grounding decisions. |
| `backend/app/services/extraction/preprocessing.py` | `backend/app/services/extraction/phones.py` | `normalize_phone(...)` | WIRED | Canonicalizes phone tokens in normalized copy. |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ADM-AI-01 | 39-01, 39-02, 39-04, 39-05 | Large-volume input, token-aware batching, incremental processing with concurrency control, preserved original text, progress/cancel/retry | ✓ SATISFIED (with operational caveats) | 5MB configurable cap + chunking; async job/batch persistence; polling/cancel/retry UI+API; original_text stored. Caveats: runner lease/resume hardening gaps (not core contract, but affects robustness). |
| ADM-AI-02 | 39-03, 39-04 | Multi-vacancy identification/classification; independent records; no mixing; complement/duplicate/ambiguous handling | ✗ BLOCKED | Multi-vacancy/city-split/dedupe/needs_review rules implemented and tested. **Blocker:** D-14 complement "merge into previous vacancy record" not persisted as update; code creates duplicate job row. |
| ADM-AI-03 | 39-02, 39-03, 39-04 | WhatsApp preprocessing/noise handling; preserve original; normalize safely | ✓ SATISFIED | Preprocessing module + tests; chunking protects tokens; extractor consumes normalized batch text while job stores original. |

**Orphaned requirements for Phase 39:** None found (REQUIREMENTS.md traceability table is still templated/pending, but declared phase requirement IDs in plans are only ADM-AI-01/02/03 and all are accounted for).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/app/services/extraction/extractor.py` | 729-739 | Inconsistent pt-BR accenting (`extracao` / `ate`) in cap warning | ℹ️ Info | Minor UX/text inconsistency; meaning remains clear. |
| `backend/app/services/extraction/job_runner.py` | 141-148, 221-238, 346-362 | Duplicate-runner window / failure paths that log-return after rollback | ⚠️ Warning | Can violate strict sequential-per-job expectation or leave orphaned queued/running work until manual action/reclaim. |
| `frontend/app/admin/paste/ExtractForm.tsx` | 104-128 | `setInterval` async polling without in-flight guard | ⚠️ Warning | Overlapping status requests possible on slow network; stale response race risk. |

### Human Verification Required

### 1. Async admin extraction UX

**Test:** In `/admin/paste`, submit a large multi-message paste and watch the job panel.
**Expected:** Immediate job creation, per-batch status/count updates via polling, cancel/retry actions work, saved/discarded/cap messaging visible.
**Why human:** Browser behavior, perceived responsiveness, and real polling/session UX.

### 2. D-14 complement end-to-end persistence (after fix)

**Test:** Create extraction where batch 1 saves an incomplete vacancy, batch 2 is an explicit complement ("mesma vaga...") filling missing fields.
**Expected:** Original saved job is updated in place; no duplicate job record/count inflation.
**Why human:** Requires validating DB effect and admin review queue outcome in a real run.

### Gaps Summary

Phase 39 delivers most of the engine: async job persistence, batch polling/cancel/retry, preprocessing/chunking, multi-vacancy splitting, discard traceability, and cap handling are present and wired. The blocking gap is D-14 complement persistence: the code merges complement data at candidate level but inserts a new job row instead of updating the previous saved vacancy, which contradicts the phase decision and can duplicate records. Secondary robustness gaps remain around runner lease/resume semantics (parallel runner window and queued orphan recovery), but they do not outweigh the confirmed D-14 persistence defect.

---

_Verified: 2026-12-04T00:00:00Z_
_Verifier: Claude (gsd-verifier)_
