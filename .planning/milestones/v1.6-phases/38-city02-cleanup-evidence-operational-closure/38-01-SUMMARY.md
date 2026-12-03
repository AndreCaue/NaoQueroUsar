---
phase: 38-city02-cleanup-evidence-operational-closure
plan: 01
subsystem: database
tags: [alembic, city-cleanup, city-02, operational-evidence]
requires:
  - CITY-02
provides:
  - Clean 0009_city_whitelist_cleanup_34 migration + aligned static marker test
  - Target-environment alembic upgrade head execution to 0010_social_draft_readiness (head)
  - Complete 34-CLEANUP-EVIDENCE.md with zero PENDENTE placeholders
completed: 2026-12-03
---

# Phase 38 Plan 01: Pre-flight Fix, Target DB Cleanup & Evidence Capture Summary

## What Was Done

1. **Task 1 — Pre-flight SyntaxError & static marker test alignment:**
   - Removed the stray trailing `-` on line 195 of `backend/alembic/versions/0009_city_whitelist_cleanup_34.py` and trimmed the leading blank line.
   - Verified `python -m py_compile backend/alembic/versions/0009_city_whitelist_cleanup_34.py` exits with code `0`.
   - Updated `test_city_cleanup_migration_file_contains_required_markers` in `backend/tests/test_city_cleanup_migration_phase34.py` to assert `DELETE FROM jobs`, `city NOT IN :whitelist`, and `OUTSIDE_WHITELIST` (`1 passed, 3 deselected`).

2. **Task 2 — Target-environment `alembic upgrade head` execution (Operator checkpoint):**
   - Operator (`AndreC`) executed `cd backend && alembic upgrade head` against Neon Postgres (`ep-super-resonance-bd0daq99-pooler.c-8.us-east-2.aws.neon.tech` via `backend/.env`), advancing from `0008_instagram_publish_reconciliation` through `0009_city_whitelist_cleanup_34` to `0010_social_draft_readiness (head)`.
   - Confirmed via `alembic current` -> `0010_social_draft_readiness (head)`.

3. **Task 3 — Populated `34-CLEANUP-EVIDENCE.md`:**
   - Recorded verbatim `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]` logs:
     - `total_outside_whitelist=30` (`remoto_count=1`)
     - `social_posts_impacted=4`, `social_media_assets_impacted=3`
     - `remaining_outside_whitelist=0`, `remaining_distinct_outside_whitelist=[]`, `deletion_complete=true`
   - Verified zero `PENDENTE` placeholders remain (`node` verification script exited `0` with `ok`).
