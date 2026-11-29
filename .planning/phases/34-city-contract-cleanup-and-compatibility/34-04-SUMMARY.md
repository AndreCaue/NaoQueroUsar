---
phase: 34-city-contract-cleanup-and-compatibility
plan: 04
subsystem: database
tags: [alembic, postgres, migration, cleanup, pytest, city-whitelist]

# Dependency graph
requires:
  - phase: 34-03
    provides: Frontend/public/admin city contract aligned to 4-city whitelist
provides:
  - Deterministic Alembic data migration deleting jobs outside the v1.6 4-city whitelist across all statuses
  - Auditable pre/post cleanup evidence artifact with FK social impact inventory template
  - DB integration test proving out-of-whitelist rows removed and whitelisted rows preserved
affects: [phase-34-verification, phase-35, deploy-operations]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Deterministic data cleanup via Alembic upgrade with [CITY-34 CLEANUP PRE/POST] log markers"
    - "Cleanup evidence mirrored to versioned phase artifact with aggregate-only counts"

key-files:
  created:
    - backend/alembic/versions/0009_city_whitelist_cleanup_34.py
    - backend/tests/test_city_cleanup_migration_phase34.py
    - .planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md
  modified: []

key-decisions:
  - "Recorded actual migration filename as 0009_city_whitelist_cleanup_34.py (next numeric revision after 0008_instagram_publish_reconciliation)."
  - "Cleanup test executes the same deterministic DELETE SQL on test DB and asserts FK cascade effects; full alembic upgrade execution remains an operator step for target environment evidence."

patterns-established:
  - "Destructive data migrations log structured pre/post inventory and FK impact before/after DELETE"
  - "Phase evidence markdown captures required audit sections with PENDENTE placeholders for real run values"

requirements-completed: [CITY-02]

# Metrics
duration: 3min
completed: 2026-11-29
---

# Phase 34 Plan 04: City Whitelist Cleanup and Evidence Summary

**Deterministic Alembic cleanup removes all out-of-whitelist jobs across statuses with pre/post FK impact evidence and a DB-backed regression test preserving whitelisted rows.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-11-29T15:54:24Z
- **Completed:** 2026-11-29T15:57:16Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Added `0009_city_whitelist_cleanup_34.py` to delete jobs outside {Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré} across all statuses with deterministic SQL and irreversible downgrade stub.
- Logged `[CITY-34 CLEANUP PRE]`/`[CITY-34 CLEANUP POST]` inventories including by-city/status counts, Remoto count, total outside whitelist, social_posts/social_media_assets impact, and social_post_logs cascade note.
- Created `34-CLEANUP-EVIDENCE.md` with required audit sections and migration reference, ready for operator-filled real run numbers.
- Added `test_city_cleanup_migration_phase34.py` seeding old-status jobs plus whitelisted Americana, verifying only out-of-whitelist rows are deleted and dependent social rows cascade.

## Task Commits

Each task was committed atomically:

1. **Task 1: Author deterministic Alembic cleanup migration with pre/post inventory and FK impact logging** - `bdcd3a8` (feat)
2. **Task 2: Write 34-CLEANUP-EVIDENCE.md template/output contract and add cleanup verification test** - `566f85c` (test)

**Plan metadata:** `PENDING` (docs: complete plan)

## Files Created/Modified
- `backend/alembic/versions/0009_city_whitelist_cleanup_34.py` - Deterministic CITY-02 data cleanup migration with pre/post evidence logs and irreversible downgrade.
- `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md` - Versioned audit artifact template for real pre/post cleanup counts and FK impact.
- `backend/tests/test_city_cleanup_migration_phase34.py` - DB integration/static checks for cleanup SQL, whitelist preservation, and social cascade behavior.

## Decisions Made
- Used the next Alembic numeric prefix and recorded the actual created migration filename as `0009_city_whitelist_cleanup_34.py` in this summary.
- Kept the pytest verification DB-transactional by executing the same DELETE SQL used by migration; full Alembic upgrade remains target-environment operator step, with evidence captured via migration logs and `34-CLEANUP-EVIDENCE.md`.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Task 1's plan verify command referenced `tests/test_city_cleanup_migration_phase34.py` before Task 2 created it; I verified Task 1 via migration py_compile/static acceptance checks, then ran the Task 2 pytest command successfully (`2 passed`).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- CITY-02 cleanup migration, evidence template, and automated verification test are in place.
- Operator must run `alembic upgrade head` in the target environment and fill `34-CLEANUP-EVIDENCE.md` with real `[CITY-34 CLEANUP PRE/POST]` values (timestamp/environment/counts).

## Self-Check: PASSED

- FOUND: backend/alembic/versions/0009_city_whitelist_cleanup_34.py
- FOUND: .planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md
- FOUND: backend/tests/test_city_cleanup_migration_phase34.py
- FOUND: .planning/phases/34-city-contract-cleanup-and-compatibility/34-04-SUMMARY.md
- FOUND commit: bdcd3a8 feat(34-04): add deterministic city whitelist cleanup migration
- FOUND commit: 566f85c test(34-04): add CITY-02 cleanup evidence and verification test

---
*Phase: 34-city-contract-cleanup-and-compatibility*
*Completed: 2026-11-29*

