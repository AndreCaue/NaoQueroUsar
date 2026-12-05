---
phase: 39-administrative-extraction-engine
verified: 2026-12-05T02:18:30Z
status: passed
score: 10/10 must-haves verified
re_verification:
  previous_status: gaps_found
  previous_score: 9/10
  gaps_closed:
    - "D-14 fallback when merge target context has no job_id records a manual-review needs_review row (no crash, no duplicate merged save) and batch completes safely."
    - "D-14 fallback when apply_complement_merge cannot find the target job row records a manual-review needs_review row (no crash, no duplicate merged save) and batch completes safely."
    - "apply_complement_merge never overwrites an existing non-empty DB field with complement data (DB-layer D-14 never-overwrite guard)."
  gaps_remaining: []
  regressions: []
gaps: []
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
**Verified:** 2026-12-05T02:18:30Z
**Status:** passed
**Re-verification:** Yes — after gap closure plan 39-08

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Large texts are accepted with high configurable safeguards (no low 256KB cap) and Groq pacing config preserved. | ✓ VERIFIED | `backend/app/core/config.py`: `EXTRACT_MAX_TEXT_BYTES=5_242_880`, `EXTRACT_MAX_JOBS=500`, `EXTRACT_MAX_BATCHES=200`, `EXTRACT_STALE_RUNNING_SECONDS=300`, `EXTRACT_CHUNK_DELAY_SECONDS=2.5`, `EXTRACT_CHUNK_MAX_TOKENS=3500`. |
| 2 | Admin extraction is persisted as async job with per-batch status/progress and poll/cancel/retry endpoints. | ✓ VERIFIED | Extraction job/batch/discarded models+migration, admin endpoints, async runner task wiring. |
| 3 | Original text is stored integrally; normalized text is stored/used for traceability. | ✓ VERIFIED | `original_text`/`normalized_text` persisted on job; batch `input_text` preserved; runner consumes batch text. |
| 4 | WhatsApp preprocessing is conservative (original preserved; normalized copy cleaned/deduped/canonicalized). | ✓ VERIFIED | `backend/app/services/extraction/preprocessing.py` (`PreprocessResult`, `preprocess_whatsapp_text`). |
| 5 | Chunking is token-budgeted, lossless, prefers natural boundaries, protects contact/salary/URL/phone/email tokens. | ✓ VERIFIED | `backend/app/services/extraction/chunking.py` protected-span chunking. |
| 6 | Multi-vacancy extraction splits independent vacancies and same vacancy across supported cities; same-input duplicates signaled; ambiguous/incomplete -> needs_review. | ✓ VERIFIED | `extractor.py` city expansion, same-input dedupe, D-14 marker handling, D-05/D-16 needs_review/discard paths. |
| 7 | D-14 complement with clear reference merges into previous vacancy record in place (no duplicate). | ✓ VERIFIED | Normal merge-in-place path uses persisted merge target context/job_id and updates existing job; regression `test_d14_complement_updates_previous_saved_job_without_duplicate` passes. |
| 8 | D-14 fallback cases are safe (no crash, no unsafe duplicate merged save). | ✓ VERIFIED | `job_runner.py` imports `CandidateOutcome` and both fallback branches persist one manual-review `needs_review` row with warning. Regressions pass: `test_d14_missing_merge_target_falls_back_to_manual_review_without_crash`, `test_d14_merge_target_not_found_falls_back_to_manual_review_without_crash`. |
| 9 | Cap-hit is job-scoped/cumulative, emits pt-BR warning/guidance, does not insert rows beyond capacity, and marks remaining queued batches. | ✓ VERIFIED | Extractor cap metadata + runner remaining-cap enforcement/cancel-remaining path. |
| 10 | Async runner is robust: per-job lease prevents duplicate runners, orphaned queued jobs resume safely, unrecoverable persist failure stops safely, polling avoids overlap. | ✓ VERIFIED | Lease acquire/renew/release, status-time orphan resume guard, unrecoverable persist failure terminal stop, frontend `pollInFlightRef` guard. |

**Score:** 10/10 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/services/extraction/job_runner.py` | D-14 merge + safe fallback branches + lease-guarded runner | ✓ VERIFIED | Imports `CandidateOutcome`; missing-target and missing-row fallbacks record manual-review needs_review without crash/duplicate merged save. |
| `backend/app/crud/jobs.py` | Conservative in-place complement merge helper | ✓ VERIFIED | `apply_complement_merge` fills only missing/empty fields (`"A combinar"` treated as missing), never overwrites existing non-empty fields, never touches status/publish fields. |
| `backend/tests/test_extraction_job_runner.py` | D-14 merge/fallback regressions | ✓ VERIFIED | Covers normal merge, missing merge target context, missing merge target row, and non-overwrite guard. |
| `backend/app/api/v1/extract.py` | Admin async extraction endpoints + orphan resume | ✓ VERIFIED | Create/status/cancel/retry + alias; guarded orphan resume. |
| `frontend/app/admin/paste/ExtractForm.tsx` | Polling per-batch admin panel with in-flight guard | ✓ VERIFIED | In-flight polling guard and admin controls present. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `backend/app/services/extraction/job_runner.py` | `backend/app/services/extraction/extractor.py` | `extract_single_batch` + `CandidateOutcome` | ✓ WIRED | Merge/fallback outcomes classified without NameError. |
| `backend/app/services/extraction/job_runner.py` | `backend/app/crud/jobs.py` | `apply_complement_merge` / `bulk_create_pending` | ✓ WIRED | Merge path updates in place; missing-row fallback inserts one needs_review row. |
| `backend/app/api/v1/extract.py` | `backend/app/services/extraction/job_runner.py` | `asyncio.create_task(run_extraction_job(...))` | ✓ WIRED | Create/retry/status-resume trigger runner safely. |
| `frontend/app/admin/paste/ExtractForm.tsx` | `frontend/lib/api.ts` | create/get/cancel/retry + polling | ✓ WIRED | Admin panel drives async job lifecycle. |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ADM-AI-01 | 39-01,02,04,05,07,08 (closure context) | Large-volume input, token-aware batching, incremental processing with concurrency control, preserved original text, progress/cancel/retry | ✓ SATISFIED | Async jobs/batches, safeguards, polling/cancel/retry, lease/resume/persist-stop hardening; regression suites pass. |
| ADM-AI-02 | 39-03,04,06,08 | Multi-vacancy extraction, split/merge/duplicate/ambiguous handling, no mixing | ✓ SATISFIED | D-14 merge-in-place + safe fallbacks + non-overwrite guard verified by targeted regressions. |
| ADM-AI-03 | 39-02,03,04 | WhatsApp preprocessing/noise handling; preserve original; normalize safely | ✓ SATISFIED | Preprocessing + protected-span chunking + normalized-copy extraction path. |

**Orphaned requirements for Phase 39:** None found.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/app/crud/extraction_jobs.py` | - | Stale-lease cleanup does not clear expired runner lease token/expiry (WR-01) | ⚠ Warning | Orphan auto-resume may be delayed until lease expiry after hard crash; no data corruption. |
| `frontend/app/admin/paste/ExtractForm.tsx` | - | Stale poll response can overwrite newer same-job state (WR-02) | ⚠ Warning | Brief UI state regression possible after retry/cancel; in-flight overlap guard exists. |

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

No blocking gaps remain. Plan 39-08 closed the D-14 fallback NameError and added DB-layer never-overwrite hardening with regression coverage. Two non-blocking warnings (WR-01 lease cleanup on hard crash, WR-02 stale poll response overwrite) remain from the 39 review and are outside 39-08 scope.

### Verification Evidence

- `pytest tests/test_extraction_job_runner.py -k "d14" -q` → 4 passed, 11 deselected
- `pytest tests/test_extraction_job_runner.py -q` → 15 passed, 6 warnings
- `pytest tests/test_extractor.py tests/test_extract_api.py -q` → 83 passed

---

_Verified: 2026-12-05T02:18:30Z_
_Verifier: OpenCode (gsd-executor inline, gap-closure recheck)_
