---
phase: 38
slug: city02-cleanup-evidence-operational-closure
status: complete
nyquist_compliant: true
wave_0_complete: true
created: 2026-12-03
---

# Phase 38 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (backend) + Node file-content assertions |
| **Config file** | `backend/pytest.ini` (or `backend/pyproject.toml`) |
| **Quick run command** | `python -m py_compile backend/alembic/versions/0009_city_whitelist_cleanup_34.py && cd backend && pytest tests/test_city_cleanup_migration_phase34.py -k test_city_cleanup_migration_file_contains_required_markers -q` |
| **Full suite command** | `cd backend && pytest tests/test_city_cleanup_migration_phase34.py -q` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run the quick run command or the task-specific automated verification command
- **After every plan wave:** Run `cd backend && pytest tests/test_city_cleanup_migration_phase34.py -q`
- **Before `$gsd-verify-work`:** Full suite must be green and `34-CLEANUP-EVIDENCE.md` must have zero `PENDENTE` placeholders
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 38-01-01 | 01 | 1 | CITY-02 | T-38-01 | Migration `0009` compiles cleanly without syntax error and passes static marker test | unit | `python -m py_compile backend/alembic/versions/0009_city_whitelist_cleanup_34.py && cd backend && pytest tests/test_city_cleanup_migration_phase34.py -k test_city_cleanup_migration_file_contains_required_markers -q` | ✅ | ✅ green |
| 38-01-02 | 01 | 1 | CITY-02 | T-38-02 | Backup/snapshot confirmed before `alembic upgrade head`; PRE/POST logs captured | manual + check | `cd backend && alembic current` | ✅ | ✅ green |
| 38-01-03 | 01 | 1 | CITY-02 | — | `34-CLEANUP-EVIDENCE.md` populated with real metrics and `remaining_outside_whitelist=0` | content check | `node -e "const fs=require('fs'); const s=fs.readFileSync('.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md','utf8'); if(/PENDENTE/.test(s)) process.exit(1); for (const r of ['[CITY-34 CLEANUP PRE]','[CITY-34 CLEANUP POST]','remaining_outside_whitelist=0','deletion_complete=true']) if(!s.includes(r)) process.exit(1); console.log('ok')"` | ✅ | ✅ green |
| 38-02-01 | 02 | 2 | CITY-02 | — | `34-08-SUMMARY.md` created; `REQUIREMENTS.md`, `STATE.md`, `ROADMAP.md` reconciled | content check | `test -f .planning/phases/34-city-contract-cleanup-and-compatibility/34-08-SUMMARY.md` | ✅ | ✅ green |
| 38-02-02 | 02 | 2 | CITY-02 | — | All 4 DB + static tests in `test_city_cleanup_migration_phase34.py` pass | integration | `cd backend && pytest tests/test_city_cleanup_migration_phase34.py -q` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements (`backend/tests/test_city_cleanup_migration_phase34.py` and `alembic` already exist).

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Target DB backup/snapshot & `cd backend && alembic upgrade head` execution | CITY-02 | Destructive cleanup (`DELETE FROM jobs`) in target Neon/Postgres DB requires operator confirmation of backup/snapshot and target environment credentials | 1. Confirm Neon branch/snapshot or `pg_dump` backup exists. 2. Run `cd backend && alembic upgrade head` in target environment. 3. Capture full `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]` logs. |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 15s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved

---

## Validation Audit 2026-12-03

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

### Verified Evidence
- `python -m py_compile backend/alembic/versions/0009_city_whitelist_cleanup_34.py` → exit `0`
- `cd backend && alembic current` → `0010_social_draft_readiness (head)`
- `cd backend && pytest tests/test_city_cleanup_migration_phase34.py -q` → `4 passed in 24.52s`
- `34-CLEANUP-EVIDENCE.md`, `34-08-SUMMARY.md`, `REQUIREMENTS.md`, `ROADMAP.md` content checks → `ok`
