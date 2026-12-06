---
phase: 41-admin-experience-and-duplicate-detection
reviewed: 2026-12-06T00:00:00Z
depth: standard
files_reviewed: 18
files_reviewed_list:
  - backend/alembic/versions/0013_job_review_evidence_duplicate_counts.py
  - backend/app/api/v1/admin.py
  - backend/app/core/config.py
  - backend/app/crud/extraction_jobs.py
  - backend/app/crud/jobs.py
  - backend/app/models/extraction_job.py
  - backend/app/models/job.py
  - backend/app/schemas/extract.py
  - backend/app/schemas/job.py
  - backend/app/services/duplicate_detection.py
  - backend/app/services/extraction/extractor.py
  - backend/app/services/extraction/job_runner.py
  - backend/tests/test_admin_jobs.py
  - backend/tests/test_duplicate_detection.py
  - backend/tests/test_extraction_job_runner.py
  - frontend/app/admin/paste/ExtractForm.tsx
  - frontend/app/admin/review/ReviewQueue.tsx
  - frontend/components/admin/ReviewRow.tsx
  - frontend/lib/api.ts
findings:
  critical: 1
  warning: 2
  info: 2
  total: 5
status: issues_found
---

# Phase 41: Admin Experience and Duplicate Detection — Code Review Report

**Reviewed:** 2026-12-06
**Depth:** standard
**Files Reviewed:** 18
**Status:** issues_found

## Summary

Reviewed the phase 41 diff scope (migration, admin review schema/API/CRUD, duplicate detection service, extraction runner wiring, admin UI counters/evidence rendering, and related tests). The main functional risk is in duplicate-evidence persistence: detected duplicates are stored as JSONB payloads containing non-JSON-native Python objects, which can break batch save when a duplicate is found. There are also user-visible text corruption issues in pt-BR manual-linkage reasons and one evidence-consistency gap in the merge-missing-target fallback path.

## Critical Issues

### CR-01: Duplicate evidence payload is not JSONB-serializable (UUID/datetime objects)

**File:** `backend/app/services/duplicate_detection.py:80-91`, consumed by `backend/app/services/extraction/job_runner.py:398-423`
**Issue:** `_candidate_payload()` returns raw Python objects (`job_id=row.id` UUID, `created_at` datetime). `find_duplicate_candidate()` stores these candidate dicts inside `review_evidence`, and `job_runner` assigns that structure to `row["review_evidence"]` before `bulk_create_pending()` flushes to the JSONB column (`jobs.review_evidence`). SQLAlchemy/JSON serializers typically cannot dump `UUID`/`datetime` values, so a real duplicate match can raise during persistence. The runner catches the error and marks the batch as failed (`"Falha ao salvar resultado do lote..."`), meaning duplicate detection can cause save failure exactly on the cases it is supposed to flag.
**Fix:**
```python
def _candidate_payload(row: Job) -> dict[str, Any]:
    status = row.status.value if hasattr(row.status, "value") else str(row.status)
    created_at = getattr(row, "created_at", None)
    return {
        "job_id": str(row.id),
        "status": status,
        "title": row.title,
        "company": getattr(row, "company", None),
        "city": getattr(row, "city", None),
        "created_at": created_at.isoformat() if created_at is not None else None,
        "public_url": f"/job/{row.id}" if status == JobStatus.published.value else None,
    }
```

Also add an integration-style persistence test that saves a row with duplicate evidence through the real session/JSONB path (not only fake sessions).

## Warnings

### WR-01: Corrupted pt-BR reason strings (mojibake) leak into admin evidence/tests

**File:** `backend/app/services/extraction/job_runner.py:348-355`, `backend/app/services/extraction/job_runner.py:510`; mirrored in `backend/tests/test_extraction_job_runner.py:720` and `backend/tests/test_admin_jobs.py:774-782,814`
**Issue:** Manual-linkage fallback messages contain corrupted characters (`"n?o"`, `"seguran?a"`, `"t?tulo"`, `"j?"`, `"B?rbara"`, `"Sumar?"`). The same garbled text appears in tests, which locks in broken admin-visible copy. There is also inconsistency inside the runner: line 353 uses an ASCII-safe variant while lines 348/510 use the corrupted variant, so different paths can persist different messages.
**Fix:**
```python
reason = (
    "Complemento detectado, mas o alvo anterior não foi localizado com segurança; "
    "revisar manualmente."
)
```

Use one shared constant for the message (runner + tests) and replace corrupted literals with proper UTF-8 pt-BR text.

### WR-02: Manual-linkage reason is dropped from persisted evidence when duplicate is also detected

**File:** `backend/app/services/extraction/job_runner.py:345-453`
**Issue:** For the `merge_missing_target` fallback, the code first adds the manual-linkage reason to `kept_entries`/row internal fields (lines 345-352). Duplicate detection may then run and persist `review_evidence` with duplicate reasons. In the post-duplicate `merge_missing_target` branch, when `review_evidence` already exists, the code keeps duplicate evidence but only rewrites `kept_entries[0]`; it does not merge the manual-linkage reason/missing fields into `row0["review_evidence"]`. The persisted evidence can therefore omit the "alvo anterior não localizado" reason even though this fallback path was taken.
**Fix:**
```python
else:
    row0["status"] = JobStatus.needs_review
    merged_reasons = _dedupe_strings([
        *list((row0.get("review_evidence") or {}).get("reasons") or []),
        *kept_entries[0][2],
    ])
    merged_missing = _dedupe_strings([
        *list((row0.get("review_evidence") or {}).get("missing_fields") or []),
        *kept_entries[0][3],
    ])
    row0["review_evidence"]["reasons"] = merged_reasons
    row0["review_evidence"]["missing_fields"] = merged_missing
    kept_entries[0] = (kept_entries[0][0], CandidateOutcome.save_needs_review, merged_reasons, merged_missing)
```

Add a regression test for "merge missing target + duplicate detected" asserting both reasons are persisted.

## Info

### IN-01: Duplicate row/index matching uses dict equality lookup

**File:** `backend/app/services/extraction/job_runner.py:396-427`
**Issue:** The loop updates `kept_entries` with `idx = rows.index(row)`. This is O(n) per row and relies on dict equality rather than the current zipped item. It works with the current structure but is fragile if row dicts become equal in content.
**Fix:** iterate with indices (`for idx, (row, (candidate, outcome, reasons, missing_fields)) in enumerate(zip(rows, kept_entries))`) and update `kept_entries[idx]` directly.

### IN-02: Duplicate detection swallows all DB/runtime errors as "no match"

**File:** `backend/app/services/duplicate_detection.py:152-158`
**Issue:** `find_duplicate_candidate()` catches broad `Exception` and returns `None` ("safe no-match fallback"). This avoids breaking extraction, but it can also hide real query/serialization/operator bugs and silently disable duplicate flagging.
**Fix:** narrow expected exceptions (or log unexpected exceptions with context before returning `None`) so operational bugs are observable while normal no-match cases remain safe.

---

_Reviewed: 2026-12-06_
_Reviewer: OpenCode (gsd-code-reviewer)_
_Depth: standard_
