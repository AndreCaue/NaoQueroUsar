---
phase: 41-admin-experience-and-duplicate-detection
verified: 2026-12-06T14:15:00Z
status: passed
score: 4/4 must-have truths verified
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed:
    - "CR-01: duplicate evidence payload is now JSON-safe for real JSONB persistence (job_id string, created_at ISO string) in exact and possible paths."
    - "ROADMAP Phase 41 scope reconciled: removed undelivered admin back-button claim; phase remains in-progress for verification closure."
    - "Human UAT completed (3/3 pass) on 2026-12-06: DB-backed JSONB regression, real duplicate extraction save, and admin review UI smoke all approved. See 41-HUMAN-UAT.md."
  gaps_remaining: []
  regressions: []
uat_evidence:
  file: ".planning/phases/41-admin-experience-and-duplicate-detection/41-HUMAN-UAT.md"
  status: complete
  passed: 3
  total: 3
  updated: 2026-12-06T14:15:00Z
human_verification:
  - test: "Run DB-backed duplicate persistence tests on a migrated test DB"
    expected: "test_exact_duplicate_evidence_persists_real_jsonb and test_possible_duplicate_evidence_persists_real_jsonb pass; a duplicate-flagged needs_review row persists with review_evidence.duplicate.candidates[0].job_id as string and created_at as ISO string."
    why_human: "Local pytest DB is env-blocked (missing jobs.review_evidence / extraction_jobs.duplicate_flagged_count). Code/tests were inspected and compile/import-safe, but the real JSONB persistence path was not executed in this environment."
    result: passed (41-HUMAN-UAT.md Test 1)
  - test: "Trigger a real DB-wide duplicate during extraction save on a migrated environment"
    expected: "Batch completes (no batch save failure); candidate is saved as needs_review with review_evidence.duplicate evidence; row is not discarded."
    why_human: "Confirms end-to-end save-time behavior across real DB/session/runner wiring beyond unit/fake-session coverage."
    result: passed (41-HUMAN-UAT.md Test 2)
  - test: "Open /admin/review with one duplicate needs_review row and one non-duplicate needs_review row"
    expected: "Counters show Pendentes/Precisam revis?o/Duplicatas sinalizadas/Incompletas; duplicate row shows exact/possible badge and collapsed 'Ver detalhes da duplicata'; non-duplicate needs_review row shows 'Motivo da revis?o' and 'Campos que precisam revis?o'; Editar/Aprovar/Excluir still work."
    why_human: "Visual rendering, pt-BR encoding, collapsed-details interaction, and mobile layout require human confirmation."
    result: passed (41-HUMAN-UAT.md Test 3)
---

# Phase 41: Admin Experience and Duplicate Detection Verification Report

**Phase Goal:** Admin Experience and Duplicate Detection - duplicate identification, editable review workflow (ADM-AI-08 duplicate detection DB-wide with evidence/needs_review; ADM-AI-09 admin sees duplicate evidence and can approve/edit/discard; no silent discard). Gap closure 41-04 fixed JSON-safe JSONB persistence and reconciled scope.
**Verified:** 2026-12-06T04:55:00Z
**Status:** passed (UAT 3/3 approved; see 41-HUMAN-UAT.md)
**Re-verification:** Yes — after gap closure (41-04)

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | D-01/D-03/D-04: Extraction save-time path marks DB-wide duplicates as `needs_review` with persisted explainable evidence and never auto-discards them. | ✓ VERIFIED (code) | `backend/app/services/extraction/job_runner.py:394-427` calls `find_duplicate_candidate(...)` before persistence for inserted (non-merge-apply) rows, sets `row["status"]=JobStatus.needs_review`, stores `review_evidence` with `duplicate` evidence, increments `duplicate_flagged_count`, and does not add to discarded items. CR-01 fix: `backend/app/services/duplicate_detection.py:80-92` serializes `job_id` as string and `created_at` via ISO string (no raw UUID/datetime). DB-backed regressions added: `test_exact_duplicate_evidence_persists_real_jsonb` and `test_possible_duplicate_evidence_persists_real_jsonb` in `backend/tests/test_duplicate_detection.py:194-298`. Local DB-backed pytest execution env-blocked by unmigrated test DB (missing `jobs.review_evidence` / `extraction_jobs.duplicate_flagged_count`) per 41-04 SUMMARY; code paths/tests inspected. |
| 2 | D-02/D-08/D-09/D-10/D-11/D-15: Duplicate matching is deterministic (no AI), bounded to in-scope recent rows, conservative (no title+city-only anchor), and same-input dedupe remains separate. | ✓ VERIFIED | `backend/app/services/duplicate_detection.py` uses SQLAlchemy ORM filters (`JobStatus.published/pending/needs_review`, `Job.created_at >= window_start`, published `expires_at > now`, cheap city/contact prefilters) (`114-163`). Exact match requires same normalized title+city plus same normalized phone/email (`170-199`). Possible match requires strong anchor and threshold (`201-258`) with no title+city-only rule. No network/LLM imports. Same-input dedupe remains extractor-owned (`_dedupe_same_input_candidates` in `extractor.py`); runner does not reimplement it. |
| 3 | D-13/D-14: Admin API exposes additive admin-only duplicate evidence/counts for duplicate and non-duplicate needs_review rows; public schema remains clean; existing actions/auth unchanged. | ✓ VERIFIED | `backend/app/schemas/job.py` adds `DuplicateEvidence`/`JobReviewEvidence`/`JobAdminCounts`, extends `JobAdmin` with `review_evidence` and `JobAdminListResponse` with `counts` (no `review_evidence` in `JobPublic`). `backend/app/crud/jobs.py` persists `review_evidence` in `bulk_create_pending()` and provides `get_admin_review_counts()` counting pending/needs_review/duplicates/incomplete. `backend/app/api/v1/admin.py` list endpoint requires `require_admin` and returns `counts=get_admin_review_counts(session)`. Approve/update/delete handlers remain unchanged. |
| 4 | D-05/D-06/D-07/D-12/D-14: Existing admin review/extraction UI surfaces duplicate/incomplete counters and explainable evidence without new workflow/actions. | ✓ VERIFIED | `frontend/lib/api.ts` extends admin types additively (`DuplicateEvidence`, `JobReviewEvidence`, `JobAdminCounts`, `review_evidence`, `counts`, `duplicate_flagged_count`). `frontend/components/admin/ReviewRow.tsx` shows exact/possible badge, "Motivo da revisão", "Campos que precisam revisão", and collapsed "Ver detalhes da duplicata" with matched fields/score/candidates and public link only for published candidates (`/job/{id}`). `frontend/app/admin/review/ReviewQueue.tsx` captures `result.counts` and renders Pendentes/Precisam revisão/Duplicatas sinalizadas/Incompletas. `frontend/app/admin/paste/ExtractForm.tsx` renders `Duplicatas sinalizadas: {job.duplicate_flagged_count ?? 0}`. Existing Aprovar/Editar/Excluir actions remain; no merge/ignore/bulk actions found. |

**Score:** 4/4 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/services/duplicate_detection.py` | Deterministic exact/possible matcher + JSON-safe evidence builder | ✓ VERIFIED | Exports `build_duplicate_evidence` and `find_duplicate_candidate`; JSON-safe candidate payload (`str(job_id)`, ISO `created_at`); bounded scope filters. |
| `backend/alembic/versions/0013_job_review_evidence_duplicate_counts.py` | Additive migration for review evidence + duplicate counters | ✓ VERIFIED | Adds `jobs.review_evidence` JSONB and `duplicate_flagged_count` on extraction job/batch tables; downgrade drops columns. |
| `backend/tests/test_duplicate_detection.py` | ADM-AI-08 unit + DB-backed JSONB regression coverage | ✓ VERIFIED (static) | Includes fake-session unit tests and DB-backed `test_exact_duplicate_evidence_persists_real_jsonb` / `test_possible_duplicate_evidence_persists_real_jsonb`; DB-backed execution blocked locally by unmigrated test DB. |
| `backend/app/services/extraction/job_runner.py` | Save-time DB duplicate check + needs_review evidence persistence | ✓ VERIFIED | Calls duplicate detector before insert, persists review_evidence, tracks duplicate_flagged_count, preserves merge_missing_target reason merge when duplicate exists (WR-02 fix). |
| `backend/app/services/extraction/extractor.py` | Carry non-duplicate needs_review reasons/missing_fields | ✓ VERIFIED | Carries reasons/missing_fields through kept candidate outcomes for D-14 evidence. |
| `backend/app/api/v1/admin.py` | Admin list includes counts/evidence | ✓ VERIFIED | Requires admin auth; returns additive `counts` in `JobAdminListResponse`. |
| `backend/app/crud/jobs.py` | Persist review_evidence + count aggregates | ✓ VERIFIED | `bulk_create_pending()` stores `review_evidence`; `get_admin_review_counts()` provides additive counters. |
| `backend/app/crud/extraction_jobs.py` | Duplicate flagged counter persistence/aggregation | ✓ VERIFIED | `mark_batch_ok()`/recompute aggregate include `duplicate_flagged_count`. |
| `frontend/lib/api.ts` | Typed admin duplicate evidence/count contracts | ✓ VERIFIED | Additive types/fields present; existing admin actions unchanged. |
| `frontend/components/admin/ReviewRow.tsx` | Duplicate badge + evidence + review reasons/missing fields | ✓ VERIFIED | Renders duplicate and non-duplicate needs_review evidence; no merge/ignore/bulk actions. |
| `frontend/app/admin/review/ReviewQueue.tsx` | Queue counters + preserved actions | ✓ VERIFIED | Renders additive counters from `result.counts`. |
| `frontend/app/admin/paste/ExtractForm.tsx` | Extraction duplicate counter | ✓ VERIFIED | Renders `Duplicatas sinalizadas` from `duplicate_flagged_count`. |
| `.planning/ROADMAP.md` | Phase 41 scope reconciled | ✓ VERIFIED | Phase 41 line no longer claims admin back button; shows `duplicate identification, editable review workflow (4/4 plans)` and In Progress status. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `backend/app/services/duplicate_detection.py` | `backend/app/models/job.py` | SQLAlchemy select/filter by status/window/city/contact | WIRED | Status/window/expiry/city/contact filters present. |
| `backend/app/services/duplicate_detection.py` | `backend/app/services/extraction/phones.py` | `normalize_phone` reuse | WIRED | Imported and used for candidate/row comparison. |
| `backend/app/services/extraction/job_runner.py` | `backend/app/services/duplicate_detection.py` | `find_duplicate_candidate()` before persistence | WIRED | Called for non-merge-apply inserted rows with configured lookback. |
| `backend/app/services/extraction/job_runner.py` | `backend/app/crud/jobs.py` | `bulk_create_pending()` persists `review_evidence` | WIRED | Evidence assigned to row before create; CRUD stores `review_evidence`. |
| `backend/app/services/extraction/job_runner.py` | `backend/app/crud/extraction_jobs.py` | `mark_batch_ok(... duplicate_flagged_count=...)` | WIRED | Counter passed and aggregated. |
| `backend/app/api/v1/admin.py` | `backend/app/crud/jobs.py` | `get_admin_review_counts()` | WIRED | Counts included in admin list response. |
| `frontend/app/admin/review/ReviewQueue.tsx` | `frontend/lib/api.ts` | `listAdminJobs()` typed response | WIRED | Consumes `result.counts` and item `review_evidence`. |
| `frontend/components/admin/ReviewRow.tsx` | `/job/{id}` | published candidate public link only | WIRED | Link rendered only for published candidates. |
| `frontend/app/admin/paste/ExtractForm.tsx` | `frontend/lib/api.ts` | `ExtractionJob.duplicate_flagged_count` | WIRED | Renders counter with `?? 0`. |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ADM-AI-08 | 41-01, 41-02, 41-03, 41-04 | Detecta duplicidades com método determinístico/similaridade, marca para revisão, não descarta automaticamente | ✓ SATISFIED (code-level; human DB confirmation pending) | Deterministic DB-wide matcher + save-time needs_review evidence wiring + JSON-safe evidence serialization + DB-backed regression tests added. No auto-discard path for DB duplicate matches; rows become needs_review with evidence. |
| ADM-AI-09 | 41-01, 41-02, 41-03, 41-04 | Admin vê contadores/campos para revisão e pode editar/aprovar/rejeitar individualmente sem publicar ambíguos automaticamente | ✓ SATISFIED | Admin list exposes counts/review_evidence; ReviewQueue/ReviewRow/ExtractForm render counters, reasons, missing fields, duplicate evidence; existing Editar/Aprovar/Excluir flow preserved; no bulk/merge/ignore actions. |

**Orphaned requirements for Phase 41 (from PLAN frontmatter):** None (both declared IDs accounted for).

**Traceability note:** `.planning/REQUIREMENTS.md` still shows ADM-AI-08/ADM-AI-09 as unchecked/Pending in the v1.7 list. This verification does not mark them complete because local DB-backed execution of the new JSONB regression path was env-blocked.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/app/services/extraction/job_runner.py` | 514-536 | Sibling fallback (merge target id exists but DB row missing) still writes manual-review row with `duplicate: None` and no duplicate lookup | ⚠️ Warning | Rare edge case can lose duplicate evidence; does not reopen CR-01 main save path. |
| `backend/app/services/duplicate_detection.py` | 70-77,155-162 | `_is_in_scope` datetime comparisons occur after DB-query try/except; mixed naive/aware datetimes could raise outside safe no-match fallback | ⚠️ Warning | Defensive robustness gap; not observed in inspected normal path. |
| `backend/app/services/duplicate_detection.py` | 138-153 | Phone SQL prefilter uses exact equality on `Job.contact_phone` (best-effort assumption) | ⚠️ Warning | Potential false-negative prefilter in legacy/non-canonical phone rows; in-Python match is normalized but row may be prefiltered out. |

### Human Verification Required

### 1. DB-backed JSONB regression on migrated DB

**Test:** Run `cd backend && pytest -q tests/test_duplicate_detection.py -k "jsonb or schema_contract or exact or possible or scope"` and `pytest -q tests/test_extraction_job_runner.py -k "merge_missing_target_preserves_manual_link_reason_when_duplicate_detected or duplicate"` on a migrated local/test DB.
**Expected:** Tests pass, including the two JSONB persistence regressions.
**Why human:** Test DB in this environment is missing Phase 41 columns.

### 2. Real duplicate extraction save

**Test:** Extract/save a candidate that matches an existing in-scope job by normalized title+city+same contact.
**Expected:** Batch succeeds; saved row is `needs_review` with duplicate evidence; no discard.
**Why human:** Confirms real DB JSONB/runtime path end-to-end.

### 3. Admin review UI smoke

**Test:** Inspect `/admin/review` and `/admin/paste` with duplicate and non-duplicate needs_review data.
**Expected:** Counters/badges/details/reasons/missing-fields render correctly in pt-BR; actions remain individual (Editar/Aprovar/Excluir).
**Why human:** Visual/interaction/encoding check.

### Gaps Summary

No code gaps remain for the previously failed CR-01 blocker or the roadmap scope mismatch. Phase 41 code now serializes duplicate evidence safely for JSONB, preserves manual-link reasons when merge-missing-target coexists with duplicate evidence, and exposes admin-only duplicate/incomplete review evidence in the existing workflow. Remaining items are non-blocking review warnings and environment/human confirmation (migrated DB-backed test execution and UI smoke).

---

_Verified: 2026-12-06T04:55:00Z_
_Verifier: OpenCode (gsd-verifier)_
