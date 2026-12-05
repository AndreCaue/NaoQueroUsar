---
phase: 40-structured-outputs-and-no-hallucination-policy
reviewed: 2026-12-05T16:45:27Z
depth: standard
files_reviewed: 8
files_reviewed_list:
  - backend/app/services/extraction/semantic.py
  - backend/app/services/extraction/schema.py
  - backend/app/services/extraction/extractor.py
  - backend/app/services/extraction/job_runner.py
  - backend/tests/test_extraction_core.py
  - backend/tests/test_extractor.py
  - backend/tests/test_extraction_job_runner.py
  - backend/tests/test_extract_api.py
status: issues_found
findings:
  critical: 0
  warning: 2
  info: 0
  total: 2
---

# Phase 40: Code Review Report

**Reviewed:** 2026-12-05T16:45:27Z
**Depth:** standard
**Files Reviewed:** 8
**Status:** issues_found

## Summary

Reviewed the Phase 40 extraction-hardening changes (new `semantic.py`, extractor/runner integration, schema provenance field, and the four phase test files). The core D-07 grounding-then-normalize flow, D-09 invalid-contact cleanup, D-13 batch isolation, and D-15 zero-valid-batch alert are present and covered by targeted tests. Two logic/contract issues were found in the new normalization/aggregation behavior.

## Warnings

### WR-01: Legacy multi-chunk aggregation can surface a spurious D-15 warning and hide a real cap warning

**Files:** `backend/app/services/extraction/extractor.py:624`, `backend/app/services/extraction/extractor.py:768-771`

**Issue:** `extract_single_batch()` correctly emits the D-15 warning when a batch yields zero kept rows (`warning_message = "Nenhuma vaga válida identificada neste lote..."`, lines 768-771). But `extract_jobs()` aggregates per-chunk results with `warning_message = warning_message or batch_result.warning_message` (line 624) and never recomputes the aggregate warning. This leaks a per-chunk D-15 warning into the overall result when any chunk is zero-valid but other chunks produce valid rows. In the worse case it also hides a later cap warning: chunk 1 -> zero-valid (D-15 set), chunk 2 -> cap reached (cap warning + `cap_reached=True`), final result keeps D-15 while `cap_reached` is true and `kept` contains valid rows. That gives the admin a contradictory "nenhuma vaga válida" message and suppresses the actionable cap-limit message.

**Evidence:**
- Per-chunk D-15 assignment: `backend/app/services/extraction/extractor.py:768-771`.
- Aggregate propagation keeps first warning: `backend/app/services/extraction/extractor.py:624`.
- Aggregate return exposes the poisoned warning: `backend/app/services/extraction/extractor.py:645`.

**Fix:**
```python
# in extract_jobs(), do not propagate per-batch D-15 during aggregation;
# keep cap/other actionable warnings, then compute aggregate D-15 at the end.
for index, chunk in enumerate(chunks):
    ...
    batch_result = await extract_single_batch(...)
    ...
    cap_reached = cap_reached or batch_result.cap_reached
    if batch_result.warning_message and batch_result.cap_reached:
        warning_message = batch_result.warning_message
    elif batch_result.warning_message and warning_message is None and not (
        batch_result.warning_message.startswith("Nenhuma vaga válida identificada")
    ):
        warning_message = batch_result.warning_message
    ...

if not warning_message and len(all_kept) == 0 and text.strip():
    warning_message = (
        "Nenhuma vaga válida identificada neste lote. "
        "Confira os motivos dos descartes e o texto original."
    )
```

Also add a regression test covering "chunk 1 zero-valid + chunk 2 valid => no D-15 overall warning" and "chunk 1 zero-valid + chunk 2 cap => cap warning preserved".

### WR-02: Ambiguous salary normalization fabricates "+ comissão" for non-commission complements

**Files:** `backend/app/services/extraction/semantic.py:204-206`, `backend/app/services/extraction/semantic.py:125-129`

**Issue:** `_has_ambiguity_marker()` treats any `+` with digits as ambiguous (line 128-129), which is safely conservative. But `_best_effort_ambiguous_text()` converts any ambiguous `+` case to `f"{amt_text} + comissão"` unless an earlier branch returns (lines 204-206), even when the source said `+ VT`, `+ benefícios`, or another non-commission complement. That invents the label `comissão` in the normalized `salary` value, conflicting with ADM-AI-05 ("nunca inventar...") for the displayed canonical field. The row is marked `needs_review` and `salary_original` is preserved, which limits impact, but the persisted/displayed normalized value is still fabricated.

**Evidence:**
- Ambiguity trigger includes generic `+`: `backend/app/services/extraction/semantic.py:128-129`.
- Normalization emits `+ comissão` for generic `+`: `backend/app/services/extraction/semantic.py:204-206`.

**Fix:**
```python
if amt_text and ("comissao" in folded or "comissão" in folded):
    return f"{amt_text} + comissão"
if amt_text and "+" in raw:
    # preserve ambiguity without inventing the complement type
    return f"{amt_text} + complemento"
```

Add a regression case such as `"2.500 + VT"` => canonical contains the amount but does **not** contain `comissão` (and still returns `needs_review=True`, `ambiguous=True`, original preserved).

## Verification Notes

- Phase 40 code commits reviewed: `fc16bed`, `231e8d3`, `a7706af`, `7e72b5b`, `3d4e5da`, `8270f2a`, `19e37ca`, `92babcb`.
- Scope confirmed to the 8 files listed in frontmatter; docs/planning files were not treated as product defects.
- No critical security or data-loss issue identified in the reviewed changes.

---
*Reviewed: 2026-12-05T16:45:27Z*
*Reviewer: OpenCode (gsd-code-reviewer)*
*Depth: standard*
