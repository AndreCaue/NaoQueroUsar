---
phase: 39-administrative-extraction-engine
plan: 02
subsystem: api
tags: [python, fastapi, extraction, preprocessing, chunking, whatsapp]

# Dependency graph
requires:
  - phase: 39-administrative-extraction-engine
    provides: Phase 39 context/contracts for conservative preprocessing and token-budget chunking (D-07..D-12)
provides:
  - Conservative WhatsApp preprocessing with immutable original + normalized copy
  - Deterministic noise removal, dedupe, and canonicalization for LLM input
  - Lossless chunking that prefers natural boundaries and protects phone/url/email spans
affects: [39-03, 39-04, extraction-pipeline]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Traceable preprocessing: preserve original_text and emit normalized_text only for LLM copy"
    - "Protected-span chunking: never split phone/url/email tokens across chunk boundaries"

key-files:
  created:
    - backend/app/services/extraction/preprocessing.py
    - backend/tests/test_extraction_preprocessing.py
  modified:
    - backend/app/services/extraction/chunking.py
    - backend/tests/test_extraction_core.py

key-decisions:
  - "Kept preprocessing pure/deterministic and token-aware so URL/email/phone canonicalization does not mutate original text"
  - "Treated separator-only lines (---/===/***) as natural chunk boundaries and merged chunk items across protected spans"

patterns-established:
  - "PreprocessResult carries original_text, normalized_text, removed_noise_lines, deduped_blocks for auditability"
  - "Chunk expansion merges protected spans before packing to keep contact tokens atomic"

requirements-completed: [ADM-AI-01, ADM-AI-03]

# Metrics
duration: 8min
completed: 2026-12-04
---

# Phase 39 Plan 02: Preprocessing and Chunking Summary

**Deterministic WhatsApp preprocessing and lossless protected-span chunking that produce a safe normalized LLM copy without mutating the original paste.**

## Performance

- **Duration:** 8 min
- **Started:** 2026-12-04T19:17:00-03:00
- **Completed:** 2026-12-04T16:25:37-03:00
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Added `preprocess_whatsapp_text` returning immutable `original_text` plus a conservative `normalized_text` for extraction.
- Implemented WhatsApp noise stripping, obvious duplicate-block dedupe, and canonicalization of phones/URLs/emails in the normalized copy only.
- Extended chunking to prefer blank-line/separator boundaries while keeping chunks lossless and never splitting protected phone/url/email tokens.

## Task Commits

Each task was committed atomically:

1. **Task 1: Create preprocessing tests (ADM-AI-03 contract)** - `50156aa` (test)
2. **Task 2: Implement preprocessing module and natural-boundary chunking** - `f312ab9` (feat)

**Plan metadata:** recorded in this summary commit (docs handled by orchestrator/state owner)

_Note: TDD tasks may have multiple commits (test -> feat -> refactor)_

## Files Created/Modified
- `backend/app/services/extraction/preprocessing.py` - Conservative preprocessing result/model and WhatsApp normalization pipeline.
- `backend/app/services/extraction/chunking.py` - Token-budget chunker with separator boundaries and protected-span-safe splitting.
- `backend/tests/test_extraction_preprocessing.py` - Unit coverage for original-vs-normalized text, dedupe, emoji/marker handling, and canonicalization.
- `backend/tests/test_extraction_core.py` - Regression coverage for separator-boundary chunking and protected contact token integrity.

## Decisions Made
- Used token-aware protection for URLs/emails/phone candidates before markdown unwrap so canonical contact data is preserved.
- Kept chunking deterministic and lossless; protected tokens remain atomic even when a small budget forces oversized chunks.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Avoided PowerShell UTF-8 BOM in new test file**
- **Found during:** Task 1 (Create preprocessing tests)
- **Issue:** Initial PowerShell `Set-Content -Encoding UTF8` created a UTF-8 BOM that broke the plan's AST parse check.
- **Fix:** Stripped the BOM and kept file content UTF-8 without BOM.
- **Files modified:** backend/tests/test_extraction_preprocessing.py
- **Verification:** `python -m py_compile tests/test_extraction_preprocessing.py` and AST parse check passed.
- **Committed in:** 50156aa (part of task commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Fix was limited to file encoding hygiene; no scope creep and no behavior change to plan requirements.

## Authentication Gates

None.

## Threat Flags

None - no new network endpoints, auth paths, file access patterns, or schema changes beyond planned deterministic text-processing logic.

## Known Stubs

None.

## Issues Encountered
- Parallel agents committed other phase 39 plan work in the same worktree during execution; I staged only plan 39-02 files and did not modify STATE.md or ROADMAP.md.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Preprocessing and chunking primitives are ready for the extraction pipeline to consume (`preprocess_whatsapp_text`, `chunk_text`).
- Plan 39-03/39-04 can rely on normalized-copy canonicalization and protected-span chunk safety.

## Self-Check: PASSED

- FOUND: `.planning/phases/39-administrative-extraction-engine/39-02-SUMMARY.md`
- FOUND: `backend/app/services/extraction/preprocessing.py`
- FOUND: `backend/tests/test_extraction_preprocessing.py`
- FOUND commit: `50156aa`
- FOUND commit: `f312ab9`

---
*Phase: 39-administrative-extraction-engine*
*Completed: 2026-12-04*
