---
phase: 41-admin-experience-and-duplicate-detection
reviewed: 2026-12-06T00:00:00Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - backend/app/services/duplicate_detection.py
  - backend/app/services/extraction/job_runner.py
  - backend/tests/test_duplicate_detection.py
  - backend/tests/test_extraction_job_runner.py
findings:
  critical: 0
  warning: 3
  info: 2
  total: 5
status: issues_found
---

# Phase 41: Code Review Report

**Reviewed:** 2026-12-06T00:00:00Z
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found

## Summary

Reviewed the Phase 41 gap-closure files at standard depth, focusing on the two stated fixes: JSON-safe duplicate evidence persistence (`duplicate_detection.py`) and merge-missing-target duplicate/manual-link merge handling (`job_runner.py`), plus the DB-backed regressions.

The JSON-safety fix is correctly implemented: `_candidate_payload` stringifies `job_id` and `created_at` (`backend/app/services/duplicate_detection.py:80-92`), and the new DB-backed tests confirm JSONB persistence for both exact and possible evidence (`backend/tests/test_duplicate_detection.py:194-298`). The merge-missing-target manual-link + duplicate merge path is also covered by a regression test (`backend/tests/test_extraction_job_runner.py:1140-1242`).

No critical/security defects were found in the reviewed scope. The main gaps are: one contract bug that can raise outside duplicate-detection's safe fallback on mixed tz datetimes, one sibling "merge target not found" fallback path that still drops duplicate detection, and one SQL prefilter assumption that can miss phone-format-mismatched duplicates.

## Warnings

### WR-01: Duplicate detection can raise outside its safe no-match fallback

**File:** `backend/app/services/duplicate_detection.py:66-77`, `backend/app/services/duplicate_detection.py:155-162`
**Issue:** `find_duplicate_candidate` advertises/implements a safe no-match fallback only around the DB query (`try/except` at 155-159). The defensive scope filter is applied after that block (`rows = [row for row in rows if _is_in_scope(...)]` at 162). `_is_in_scope` compares `created_at < window_start` and `expires_at <= now` directly (70-77). If any row carries a naive datetime while `now` is tz-aware (or vice versa), Python raises `TypeError: can't compare offset-naive and offset-aware datetimes`. That exception escapes `find_duplicate_candidate` and fails the batch in the runner instead of treating duplicate lookup as no-match. This breaks the function's "never raise on normal no-match/lookup issues" contract and can turn a recoverable lookup issue into a failed extraction batch.
**Fix:**
```python
def _is_in_scope(row: Job, *, now: datetime, window_start: datetime) -> bool:
    status = row.status
    if status not in _IN_SCOPE_STATUSES:
        return False
    created_at = getattr(row, "created_at", None)
    if created_at is None:
        return False
    try:
        if created_at < window_start:
            return False
    except TypeError:
        return False
    if status == JobStatus.published:
        expires_at = getattr(row, "expires_at", None)
        if expires_at is None:
            return False
        try:
            if expires_at <= now:
                return False
        except TypeError:
            return False
    return True

# And/or extend the safe fallback to cover post-query filtering/scoring:
try:
    rows = list((await session.scalars(stmt)).all())
except Exception:
    return None

try:
    rows = [row for row in rows if _is_in_scope(row, now=now, window_start=window_start)]
    # ... scoring loop ...
    return best_possible
except Exception:
    return None
```

### WR-02: "Target id exists but DB row missing" fallback drops duplicate detection

**File:** `backend/app/services/extraction/job_runner.py:514-536` (compare to `backend/app/services/extraction/job_runner.py:394-427`, `backend/app/services/extraction/job_runner.py:431-472`)
**Issue:** The gap-closure fix preserves duplicate evidence for the `merge_missing_target` case (no `previous_job_id`, merge_apply is false), but the sibling fallback where a target id exists and `apply_complement_merge(...)` returns `None` still inserts a manual-review row with `review_evidence.duplicate` hardcoded to `None` and never calls `find_duplicate_candidate`. Because this path is gated by `merge_apply` being true, the duplicate-detection block at 394-427 is skipped. Result: when the merge target row is missing, the system records the manual-link reason but silently loses duplicate evidence, and the two "merge target not found" scenarios behave inconsistently. The existing test `test_d14_merge_target_not_found_falls_back_to_manual_review_without_crash` (`backend/tests/test_extraction_job_runner.py:724-813`) covers the crash/manual-link case but not this duplicate interaction.
**Fix:**
```python
if updated_merge_job is None:
    # Safe fallback: target id known but row missing => manual review.
    # Keep duplicate detection + manual-link reason (same as merge_missing_target path).
    fallback_candidate = merged_candidate
    fallback_reasons = _dedupe_strings(kept_entries[0][2])
    fallback_missing = _dedupe_strings(kept_entries[0][3])
    duplicate_evidence = await find_duplicate_candidate(
        session,
        candidate=fallback_candidate,
        lookback_days=settings.DUPLICATE_LOOKBACK_DAYS,
    )
    if duplicate_evidence is not None and str(duplicate_evidence.get("reason") or "").strip():
        fallback_reasons = _dedupe_strings([*fallback_reasons, str(duplicate_evidence["reason"])])
    fallback_reasons = _dedupe_strings([
        *fallback_reasons,
        "Complemento detectado, mas o alvo anterior não foi localizado com segurança; revisar manualmente.",
    ])
    fallback_row = {
        # ...existing fields...
        "status": JobStatus.needs_review,
        "review_evidence": {
            "reasons": fallback_reasons,
            "missing_fields": fallback_missing,
            "duplicate": duplicate_evidence,
        },
    }
    # keep counters/kept_for_persistence aligned with fallback_reasons
```

### WR-03: Phone SQL prefilter is mandatory but assumes canonical stored format

**File:** `backend/app/services/duplicate_detection.py:138-153`
**Issue:** The phone prefilter is added as a required `OR` anchor (`filters.append(or_(*prefilter))`), but it matches with exact string equality (`Job.contact_phone == cand_phone`). The candidate phone is normalized, while the in-Python comparison also normalizes both sides (172-175). If any stored job row has a non-canonical phone format (legacy/manual edit/import), and no other prefilter anchor matches (city/email), the row is excluded by SQL before the normalized Python comparison runs. The comment says "Cheap prefilters are best-effort" but the current composition makes them mandatory, which can cause false-negative duplicate detection.
**Fix:**
```python
# Keep prefilters best-effort: only use anchors that are safe as SQL narrowing hints.
# Phone format drift is possible, so avoid hard SQL equality on phone unless paired
# with a canonical storage guarantee.
prefilter = []
if cand_city:
    prefilter.append(Job.city == cand_city)
if cand_email:
    prefilter.append(func.lower(Job.contact_email) == cand_email)
# Option A (safest): omit phone from SQL prefilter and rely on city/email + Python check.
# Option B: keep phone only when you also store/guarantee canonical phone format.
if prefilter:
    filters.append(or_(*prefilter))
```

## Info

### IN-01: `result.kept`/`kept_for_persistence` snapshot happens before duplicate mutation

**File:** `backend/app/services/extraction/job_runner.py:381-392`, `backend/app/services/extraction/job_runner.py:544`
**Issue:** `result.kept` is rebuilt at line 381 and copied into `kept_for_persistence` at 391 before duplicate detection mutates statuses/reasons in `kept_entries` (396-427). For the non-merge path, `kept_for_persistence` is replaced again at 544 with post-duplicate `kept_entries`, making the earlier snapshot dead. This is harmless today but makes the authoritative state harder to follow during future changes to the merge/duplicate flow.
**Fix:**
```python
# Build rows from kept_entries, run duplicate detection, then snapshot once:
result.kept = [(c, o, list(r), list(m)) for c, o, r, m in kept_entries]
# ... duplicate detection / merge-missing-target adjustments ...
kept_for_persistence = list(result.kept)  # or assign after final mutations only
```

### IN-02: Regression coverage misses the "target id exists but DB row missing" + duplicate case

**File:** `backend/tests/test_extraction_job_runner.py:724-813`
**Issue:** The suite covers merge-missing-target (no target id) with duplicate evidence (`test_merge_missing_target_preserves_manual_link_reason_when_duplicate_detected`, 1140-1242) and covers target-not-found fallback without duplicate interaction (724-813). There is no test for "target id present, apply_complement_merge returns None, duplicate also detected", which is the exact sibling case of WR-02.
**Fix:**
```python
# Add a test similar to test_d14_merge_target_not_found_falls_back_to_manual_review_without_crash
# but monkeypatch find_duplicate_candidate to return possible/exact evidence and assert:
# - fallback row is needs_review
# - review_evidence["duplicate"] is present
# - reasons contain both manual-link reason and duplicate reason
# - batch counters remain saved_needs_review == 1
```

---

_Reviewed: 2026-12-06T00:00:00Z_
_Reviewer: OpenCode (gsd-code-reviewer)_
_Depth: standard_
