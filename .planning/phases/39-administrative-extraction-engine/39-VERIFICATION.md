---
phase: 39-administrative-extraction-engine
verified: 2026-12-04T20:45:00Z
status: gaps_found
score: 9/10 must-haves verified
re_verification:
  previous_status: gaps_found
  previous_score: 8/10
  gaps_closed:
    - "D-14 complement with clear reference merges into the previous vacancy record in place (no duplicate job row) on the normal merge path; merge target job_id is persisted in batch context."
    - "Runner has a per-job DB lease across batch boundaries, status endpoint resumes orphaned queued jobs only when no active lease/running batch, unrecoverable persist failure stops the loop with explicit pt-BR error, and admin polling has an in-flight guard."
  gaps_remaining:
    - "D-14 safe-fallback branches crash with NameError because CandidateOutcome is not imported in job_runner.py (breaks missing-target/not-found fallback)."
  regressions: []
gaps:
  - truth: "D-14 complement handling is safe for fallback cases (missing merge target / merge target not found) without crashing the runner or creating unsafe duplicate merged saves"
    status: failed
    reason: "Normal D-14 merge-in-place path is fixed and covered by passing test, but both safety fallback branches reference CandidateOutcome without importing it. If triggered, runner raises NameError outside the persistence try/except and can leave the job/batch in an inconsistent state instead of recording a manual-review fallback."
    artifacts:
      - path: "backend/app/services/extraction/job_runner.py"
        issue: "Uses CandidateOutcome.save_needs_review at fallback branches (~lines 350, 416) but import list only includes extract_single_batch and _merge_complement_candidate (no CandidateOutcome)."
      - path: "backend/tests/test_extraction_job_runner.py"
        issue: "Covers normal merge-in-place (`test_d14_complement_updates_previous_saved_job_without_duplicate`) but no test covers missing-target or target-not-found fallback paths."
    missing:
      - "Import CandidateOutcome in backend/app/services/extraction/job_runner.py."
      - "Add regression tests for D-14 fallback: previous_candidate/job_id missing-target case and apply_complement_merge returning None (manual-review fallback, no duplicate, no crash)."
      - "Optional hardening: make apply_complement_merge update only missing/empty DB fields to enforce D-14 'never overwrite' at DB layer."
human_verification:
  - test: "Submit a large real WhatsApp paste in /admin/paste and observe async job lifecycle"
    expected: "Job is created immediately, batches progress by polling, saved/discarded counters update, cancel/retry work, cap warning is shown when hit, and UI remains responsive."
    why_human: "Real browser polling, auth/session UX, and perceived responsiveness cannot be fully proven by static checks."
  - test: "Run a real D-14 complement across batches (batch 1 saves incomplete vacancy, batch 2 is explicit 'mesma vaga ...' filling missing fields)"
    expected: "Original saved job is updated in place (missing fields filled), no duplicate pending job appears in review queue, and batch/job counters do not double-count."
    why_human: "End-to-end admin flow confirms persisted DB outcome and review-queue effect beyond unit tests."
---

# Phase 39: Administrative Extraction Engine Verification Report

**Phase Goal:** Administrative Extraction Engine - LLM character limit removal, multi-extraction, message preprocessing
**Verified:** 2026-12-04T20:45:00Z
**Status:** gaps_found
**Re-verification:** Yes — after gap closure (plans 39-06, 39-07)

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Large texts are accepted with high configurable safeguards (no low 256KB cap) and Groq pacing config preserved. | ✓ VERIFIED | `backend/app/core/config.py`: `EXTRACT_MAX_TEXT_BYTES=5_242_880`, `EXTRACT_MAX_JOBS=500`, `EXTRACT_MAX_BATCHES=200`, `EXTRACT_STALE_RUNNING_SECONDS=300`, `EXTRACT_CHUNK_DELAY_SECONDS=2.5`, `EXTRACT_CHUNK_MAX_TOKENS=3500`. API enforces byte cap (`extract.py`). |
| 2 | Admin extraction is persisted as async job with per-batch status/progress and poll/cancel/retry endpoints. | ✓ VERIFIED | Models `ExtractionJob/ExtractionJobBatch/ExtractionDiscardedItem` + migration `0011_extraction_jobs.py`; API endpoints `POST /admin/extractions` (`/extract` alias), `GET /admin/extractions/{job_id}`, cancel, retry batch in `backend/app/api/v1/extract.py`; runner launched via `asyncio.create_task`. |
| 3 | Original text is stored integrally; normalized text is stored/used for traceability. | ✓ VERIFIED | `extraction_job.py` stores `original_text`/`normalized_text`; batch stores `input_text`; create path persists both (`crud/extraction_jobs.py#create_extraction_job_with_batches`); runner extracts from `batch.input_text`. |
| 4 | WhatsApp preprocessing is conservative (original preserved; normalized copy cleaned/deduped/canonicalized). | ✓ VERIFIED | `backend/app/services/extraction/preprocessing.py` exports `PreprocessResult` + `preprocess_whatsapp_text`; uses `normalize_phone`; Phase 39 summaries record preprocessing tests created/passed. |
| 5 | Chunking is token-budgeted, lossless, prefers natural boundaries, protects contact/salary/URL/phone/email tokens. | ✓ VERIFIED | `backend/app/services/extraction/chunking.py` implements protected-span token-budget chunking; Phase 39 summaries record chunking regression coverage. |
| 6 | Multi-vacancy extraction splits independent vacancies and same vacancy across supported cities; same-input duplicates signaled; ambiguous/incomplete -> needs_review. | ✓ VERIFIED | `extractor.py` implements `_expand_candidates_by_city`, `_dedupe_same_input_candidates`, D-14 marker handling, and D-05/D-16 needs_review/discard paths; 39-03 summary recorded targeted extractor tests passing. |
| 7 | D-14 complement with clear reference merges into previous vacancy record in place (no duplicate). | ✓ VERIFIED | `extractor.py` sets `merge_previous_applied=True` only on clear marker+previous merge (`~679-687`). `job_runner.py` loads persisted `previous_job_id` from `last_candidate_context`, applies `apply_complement_merge(...)` for merge case, does not bulk-insert duplicate, stores `job_id` in context, and zeros saved counters for merge-applied batch (`~261-470`). Regression test passed: `test_d14_complement_updates_previous_saved_job_without_duplicate` (targeted run). |
| 8 | D-14 fallback cases are safe (no crash, no unsafe duplicate merged save). | ✗ FAILED | `job_runner.py` fallback branches for missing merge target / missing updated row set `CandidateOutcome.save_needs_review` but `CandidateOutcome` is not imported (`import` at top only includes `extract_single_batch, _merge_complement_candidate`; references at ~350 and ~416). This would raise `NameError` before safe persistence handling in those fallback paths. |
| 9 | Cap-hit is job-scoped/cumulative, emits pt-BR warning/guidance, does not insert rows beyond capacity, and marks remaining queued batches. | ✓ VERIFIED | `extractor.py` computes cap/warning and slices overflow; `job_runner.py` computes remaining from saved totals, cancels remaining queued batches for cap (`mark_remaining_queued_batches_cancelled_for_cap`) and finalizes with warning. 39-04/07 runner tests include cap coverage. |
| 10 | Async runner is robust: per-job lease prevents duplicate runners, orphaned queued jobs resume safely, unrecoverable persist failure stops safely, polling avoids overlap. | ✓ VERIFIED | Lease fields/migration present (`extraction_job.py`, `0012_extraction_job_runner_lease.py`); CRUD lease acquire/renew/release (`crud/extraction_jobs.py`). Runner acquires lease, renews before claim/after persist, releases in finally, and on unrecoverable persist failure marks batch failed with `Falha ao salvar resultado do lote. Reprocesse o lote.` then returns/stops (`job_runner.py`). Status endpoint resumes only when queued + no running + not cancelled + no active lease (`api/v1/extract.py`). Frontend polling uses `pollInFlightRef` guard (`ExtractForm.tsx`). Targeted tests passed: runner lease/unrecoverable-persist (4 passed incl. existing related cases) and API status resume/no-resume (2 passed). |

**Score:** 9/10 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/models/extraction_job.py` | Job/batch/discarded-item models + lease fields | ✓ VERIFIED | Includes status enums, original/normalized/input text, cap/cancel/warning, `last_candidate_context`, discarded-item rows, `runner_lease_token`/`runner_lease_expires_at`. |
| `backend/alembic/versions/0011_extraction_jobs.py` | Extraction job tables migration | ✓ VERIFIED | Creates extraction job/batch/discarded-item tables and enums. |
| `backend/alembic/versions/0012_extraction_job_runner_lease.py` | Runner lease migration | ✓ VERIFIED | Adds/drops `runner_lease_token` and `runner_lease_expires_at` on `extraction_jobs`. |
| `backend/app/schemas/extract.py` | Async job/batch/discarded response contracts | ✓ VERIFIED | Exposes job/batch/discarded-item response schemas with cap/cancel/warning fields. |
| `backend/app/core/config.py` | High configurable extraction safeguards | ✓ VERIFIED | 5MB text cap, 500 jobs, 200 batches, stale-run seconds, pacing/chunk settings present. |
| `backend/app/services/extraction/preprocessing.py` | Conservative WA preprocessing | ✓ VERIFIED | Preserves original + normalized copy; canonicalization/cleanup implemented. |
| `backend/app/services/extraction/chunking.py` | Lossless protected-span chunking | ✓ VERIFIED | Token-budget chunking with protected contact/URL/email handling. |
| `backend/app/services/extraction/extractor.py` | Per-batch extraction + D-13/D-14/D-15/D-16 + cap metadata | ✓ VERIFIED | `extract_single_batch` returns `merge_previous_applied`; D-14 merge only on explicit marker+previous context. |
| `backend/app/crud/extraction_jobs.py` | Job/batch CRUD + lease helpers + stale reclaim | ✓ VERIFIED | Atomic claim, retry reset, finalize/recompute, discarded item persistence, lease acquire/renew/release, stale reclaim. |
| `backend/app/crud/jobs.py` | In-place complement merge helper | ✓ VERIFIED | `apply_complement_merge(...)` updates existing job fields by id and refreshes row; no status mutation. |
| `backend/app/services/extraction/job_runner.py` | Lease-guarded sequential runner with D-14 merge-in-place | ⚠️ PARTIAL | Main merge-in-place/lease/resume-stop logic present; unsafe NameError in D-14 fallback branches. |
| `backend/app/api/v1/extract.py` | Admin async extraction endpoints + orphan resume | ✓ VERIFIED | Create/status/cancel/retry + alias; status-time orphan resume guarded by lease/cancel/running checks. |
| `frontend/lib/api.ts` | Typed async extraction job client | ✓ VERIFIED | Provides create/get/cancel/retry extraction job API calls (per 39-05 summary/codebase wiring). |
| `frontend/app/admin/paste/ExtractForm.tsx` | Polling per-batch admin panel with in-flight guard | ✓ VERIFIED | `pollInFlightRef` prevents overlap; 2s polling; cancel/retry/discarded/cap UI present. |
| `backend/tests/test_extraction_job_runner.py` | Runner regression coverage | ⚠️ PARTIAL | Includes D-14 merge-in-place and lease/persist-failure regressions (pass), but missing D-14 fallback-path coverage. |
| `backend/tests/test_extract_api.py` | API regression coverage | ✓ VERIFIED | Includes orphan resume and active-lease no-resume regressions (pass). |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `frontend/app/admin/paste/ExtractForm.tsx` | `frontend/lib/api.ts` | create/get/cancel/retry + polling | WIRED | Uses typed client functions; guarded polling interval. |
| `frontend/lib/api.ts` | `/api/v1/admin/extractions*` | Bearer-auth fetch calls | WIRED | Async job contract used by admin paste flow. |
| `backend/app/api/v1/extract.py` | `backend/app/services/extraction/job_runner.py` | `asyncio.create_task(run_extraction_job(...))` | WIRED | Create/retry and safe orphan-resume trigger runner. |
| `backend/app/api/v1/extract.py` | `backend/app/crud/extraction_jobs.py` | `reclaim_stale_running` / batch+lease checks | WIRED | Status endpoint reclaims stale runs and guards resume. |
| `backend/app/services/extraction/job_runner.py` | `backend/app/crud/extraction_jobs.py` | lease acquire/renew/release + batch state helpers | WIRED | Lease and batch lifecycle are DB-backed. |
| `backend/app/services/extraction/job_runner.py` | `backend/app/services/extraction/extractor.py` | `extract_single_batch(...)` | WIRED | Per-batch extraction with merge context/cap inputs. |
| `backend/app/services/extraction/job_runner.py` | `backend/app/crud/jobs.py` | `apply_complement_merge` / `bulk_create_pending` | WIRED | Merge path updates existing job; normal path inserts rows. |
| `backend/app/services/extraction/job_runner.py` | D-14 fallback safety path | `CandidateOutcome` fallback classification | NOT_WIRED | NameError risk: symbol referenced but not imported. |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ADM-AI-01 | 39-01, 39-02, 39-04, 39-05, 39-07 | Large-volume input, token-aware batching, incremental processing with concurrency control, preserved original text, progress/cancel/retry | ✓ SATISFIED | Async jobs/batches persisted; polling/cancel/retry endpoints + UI; 5MB safeguard/chunking; original+normalized stored; lease/resume/persist-stop hardening present and targeted tests pass. |
| ADM-AI-02 | 39-03, 39-04, 39-06 | Multi-vacancy extraction, split/merge/duplicate/ambiguous handling, no mixing | ⚠️ BLOCKED | Core split/dedupe/needs_review + normal D-14 merge-in-place verified. Blocked by D-14 fallback NameError (`CandidateOutcome` missing import) which breaks safe fallback behavior. |
| ADM-AI-03 | 39-02, 39-03, 39-04 | WhatsApp preprocessing/noise handling; preserve original; normalize safely | ✓ SATISFIED | Preprocessing + protected-span chunking + normalized-copy extraction path implemented with preserved original. |

**Orphaned requirements for Phase 39:** None found by plan/frontmatter cross-reference (plans declare ADM-AI-01/02/03 only). REQUIREMENTS.md traceability table remains templated/pending globally, but no additional Phase 39 IDs were declared.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/app/services/extraction/job_runner.py` | 36-40, 350, 416 | Missing import for referenced symbol (`CandidateOutcome`) in fallback branches | 🛑 Blocker | D-14 fallback path can crash runner with NameError; safe manual-review fallback is not actually safe. |
| `backend/app/services/extraction/job_runner.py` | 369-409 | Defensive merge leaves both-non-empty differing values as-is (relies on extractor merge) | ⚠️ Warning | Potential overwrite risk only in unexpected/non-normal states; extractor currently prevents normal overwrite. |
| `backend/app/crud/jobs.py` | 194-210 | `apply_complement_merge` updates all merge fields unconditionally | ⚠️ Warning | DB-layer cannot defend against accidental empty/overwriting values if caller contract regresses. |
| `backend/app/crud/extraction_jobs.py` | 607-615 | Stale-running reclaim does not clear expired runner lease token/expiry | ⚠️ Warning | Orphan auto-resume may be delayed until lease expiry (review finding; not a correctness break of normal lease guard). |

### Human Verification Required

### 1. Async admin extraction UX

**Test:** In `/admin/paste`, submit a large multi-message paste and observe the job panel.
**Expected:** Immediate job creation, per-batch progress via polling, cancel/retry actions work, discarded/cap messages visible, no stuck UI.
**Why human:** Browser/session UX and perceived responsiveness are not provable by static code inspection.

### 2. D-14 end-to-end persistence

**Test:** Run an extraction where batch 1 saves an incomplete vacancy and batch 2 is an explicit complement ("mesma vaga ...") filling missing fields.
**Expected:** Original saved job is updated in place; no duplicate pending job created; counters not inflated.
**Why human:** Confirms real admin flow + DB/review-queue outcome end-to-end.

### Gaps Summary

The two previously reported gaps are substantially closed: D-14 normal merge now updates the existing saved job in place (no duplicate) with persisted merge target context, and runner robustness improved with a DB lease, orphan resume guard, safe persist-failure stop, and frontend polling in-flight guard. However, Phase 39 is not fully closed because the new D-14 fallback safety branches contain a real `CandidateOutcome` NameError (missing import). That defect breaks the promised manual-review fallback for missing merge-target cases and can crash the runner on that path.

---

_Verified: 2026-12-04T20:45:00Z_
_Verifier: Claude (gsd-verifier)_
