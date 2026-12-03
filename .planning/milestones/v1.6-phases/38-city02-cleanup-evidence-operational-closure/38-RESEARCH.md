# Phase 38: CITY-02 Cleanup Evidence & Operational Closure — Research

**Researched:** 2026-12-03
**Domain:** Operational database cleanup (Alembic + PostgreSQL/Neon), audit evidence capture, and GSD phase/milestone reconciliation
**Confidence:** HIGH (all findings directly observed in repository files and tool execution)

---

## User Constraints

No `38-CONTEXT.md` exists for Phase 38. Constraints come from `.planning/ROADMAP.md` (Phase 38 & Phase 34), `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CONTEXT.md` (D-01..D-04, D-08, D-18..D-22), and `AGENTS.md`:

- **Target requirement:** `CITY-02` — Vagas existentes fora da nova whitelist (`Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré`) são removidas pelo caminho mais simples e seguro (operação determinística, com awareness de FKs/cascatas), com evidência auditável de contagem/critério.
- **No fabrication (D-18 / D-21 / D-22):** Agent must NOT fabricate target-environment counts, timestamps, operator names, or environment labels. Real execution in the target environment (`checkpoint:human-action`) is required.
- **Deterministic migration only (D-01):** Cleanup runs via `backend/alembic/versions/0009_city_whitelist_cleanup_34.py` (`cd backend && alembic upgrade head`), never ad-hoc manual SQL.
- **All statuses & FK cascades (D-03 / D-04 / D-08):** Deletes all rows outside the 4-city whitelist across all statuses (`published`, `pending`, `needs_review`, `invalid`), including `city='Remoto'` and `city IS NULL`. Cascades on `social_posts.job_id` and `social_media_assets.job_id` (`ON DELETE CASCADE`, with `social_post_logs` cascading via `social_posts`) are accepted and inventoried pre-delete.
- **Irreversible operation:** `downgrade()` in `0009_city_whitelist_cleanup_34.py` is a no-op; backup/snapshot must be confirmed before execution.

---

## Project Constraints (from AGENTS.md)

- **Backend:** FastAPI (Python), SQLAlchemy 2.1.4 (async), Alembic 1.20.0, `asyncpg` 0.32.0, Neon (Postgres).
- **Frontend:** Next.js 16 (`16.4.6`) + Tailwind CSS v4 + dark mode.
- **Idioma/Locale:** Português (Brasil), datas e textos em pt-BR.
- **Workflow enforcement:** All repo edits must stay within GSD workflow; do not fabricate test/verification results.

---

## Summary

Phase 38 closes the sole unsatisfied requirement (`CITY-02`) from `.planning/v1.6-MILESTONE-AUDIT.md` (which scored 8/9 requirements, `status: gaps_found`). Code and tests for the 4-city whitelist (`CITY-01`, `CITY-03`) are complete, but the operational cleanup (`0009_city_whitelist_cleanup_34.py`) has not been executed with captured real-environment evidence in `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md`, and `34-08-PLAN.md` has no `34-08-SUMMARY.md`.

**Critical pre-execution discovery in the current working tree:**
1. **`backend/alembic/versions/0009_city_whitelist_cleanup_34.py` currently has a `SyntaxError` and uncommitted edits!**
   - `git status --short` shows `M backend/alembic/versions/0009_city_whitelist_cleanup_34.py` and `M backend/tests/test_city_cleanup_migration_phase34.py`.
   - Line 195 of `0009_city_whitelist_cleanup_34.py` has a stray trailing hyphen: `+ ("true" if remaining_outside == 0 else "false")-`.
   - Running `python -m py_compile backend/alembic/versions/0009_city_whitelist_cleanup_34.py` fails with `SyntaxError: invalid syntax` on line 196.
   - Running `alembic current` also fails with the exact same `SyntaxError` when Alembic loads `0009_city_whitelist_cleanup_34.py`.
2. **`backend/tests/test_city_cleanup_migration_phase34.py` currently fails all 4 tests:**
   - `test_city_cleanup_migration_file_contains_required_markers` (line 229) asserts `"DELETE FROM jobs WHERE city NOT IN" in content`, which fails because the uncommitted refactor in `0009` changed the SQL to multi-line `DELETE FROM jobs\n        WHERE (city IS NULL OR city NOT IN :whitelist)`.
   - The 3 DB-backed tests fail against the currently configured `backend/.env` database with `asyncpg.exceptions.UndefinedColumnError: column jobs.social_prefill_failures does not exist` because migration `0010_social_draft_readiness` (`down_revision = "0009_city_whitelist_cleanup_34"`) has not been applied yet (and cannot be applied until `0009` syntax is fixed).

Therefore, Phase 38 planning MUST include a **Wave 1 pre-flight code/test fix** (fixing the syntax error in `0009_city_whitelist_cleanup_34.py`, aligning the static assertion in `test_city_cleanup_migration_phase34.py`, and committing the clean migration/test state) **before** the **human-action operational checkpoint** (`cd backend && alembic upgrade head` in the target environment + evidence capture in `34-CLEANUP-EVIDENCE.md`), followed by **Wave 2 artifact reconciliation & re-verification**.

---

## Current State & Phase 34 Gap Analysis

### 1. v1.6 Milestone Audit (`.planning/v1.6-MILESTONE-AUDIT.md`)
- **Audited:** `2026-12-02T23:15:00Z`, `status: gaps_found`, score `8/9` requirements.
- **Blocking gap:** `CITY-02` (`unsatisfied`). `34-VERIFICATION.md` truth #3 is `? UNCERTAIN` (`status: human_needed`, score `3/4`).
- **Process debt noted:** `34-08-PLAN.md` exists without `34-08-SUMMARY.md`.
- **Related tech debt noted:** Local test DB schema drift (`jobs.social_prefill_failures` missing) blocked Phase 37 backend regression reruns (`test_admin_jobs.py`, `test_extractor.py`, `test_extract_api.py`, `test_social_draft_prefill.py`, `test_social_publish_pipeline.py`).

### 2. Phase 34 Handoff Artifacts
- **`.planning/phases/34-city-contract-cleanup-and-compatibility/34-08-PLAN.md`:**
  - `gap_closure: true`, `autonomous: false`.
  - Task 1 (harden `34-CLEANUP-EVIDENCE.md`, `STATE.md`, `ROADMAP.md` handoff visibility) was applied to those files, but Task 2 (`checkpoint:human-action` to run `alembic upgrade head` and fill real evidence) was never completed, so `34-08-SUMMARY.md` was never created.
- **`.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md`:**
  - Contains the complete runbook, checklist, and `PENDENTE` placeholders for:
    - `Ambiente`, `Timestamp (UTC)`, `Operador`
    - `Contagens por city,status (fora da whitelist)` table
    - `Total jobs fora da whitelist`, `Contagem Remoto (separada, D-08)`, `social_posts impactados`, `social_media_assets impactados`
    - Post-cleanup inventory: `Jobs restantes fora da whitelist` (expected `0`), `Cidades distintas restantes fora da whitelist` (expected `(vazio)`), `Deleção completa` (expected `true`), `Timestamp pós-execução (UTC)`, `Ambiente`
    - `## Execution Record`: `Status: PENDENTE - aguardando execução em ambiente alvo`, `Evidence captured by: PENDENTE`, `Reviewed by: PENDENTE`
    - Captured `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]` log blocks.

### 3. Alembic Migrations & Local Environment
- **Alembic chain (`backend/alembic/versions/`):**
  - `0008_instagram_publish_reconciliation` -> `0009_city_whitelist_cleanup_34` -> `0010_social_draft_readiness` (current `head`).
- **Config (`backend/alembic.ini` & `backend/alembic/env.py`):**
  - `alembic.ini` leaves `sqlalchemy.url` empty; `env.py` injects `settings.DATABASE_URL` from `app.core.config.get_settings()` and runs async migrations via `async_engine_from_config(..., poolclass=pool.NullPool, connect_args={"statement_cache_size": 0})` (PgBouncer/Neon compatible).
- **Environment presence:**
  - `backend/.env` exists (`Test-Path backend/.env` = `True`); root `.env` does not exist (`False`); `backend/alembic.ini` exists (`True`).
  - `backend/tests/conftest.py` resolves `TEST_DATABASE_URL` (env, then `backend/.env`), falling back to `DATABASE_URL` (env, then `backend/.env`). Because `pytest` connected to Postgres and hit `UndefinedColumnError: column jobs.social_prefill_failures does not exist`, `backend/.env` currently points to a live Postgres database at revision `< 0010`.
- **Uncommitted working tree changes:**
  - `backend/alembic/versions/0009_city_whitelist_cleanup_34.py`: refactored from `op.execute("DELETE FROM jobs WHERE city NOT IN (...)")` to `_execute_whitelist_query` using `bindparam("whitelist", expanding=True)` and `OUTSIDE_WHITELIST = "(city IS NULL OR city NOT IN :whitelist)"`, plus UTF-8 BOM `\ufeff` and stray `-` on line 195 causing `SyntaxError`.
  - `backend/tests/test_city_cleanup_migration_phase34.py`: added 2 regression tests (`test_city_cleanup_preserves_all_four_whitelisted_cities_including_santa_barbara`, `test_city_cleanup_migration_style_queries_with_expanding_param`) and updated `test_city_cleanup_migration_file_contains_required_markers`, but left `assert "DELETE FROM jobs WHERE city NOT IN" in content` (line 229) which does not match the multi-line SQL in `0009`.
  - `frontend/lib/chatComposer.contract.test.ts`: untracked (`??`) in working tree.

---

## Architecture Patterns & Operational Procedure

### Step 1: Pre-flight Code & Test Fix (Autonomous)
Before any target-environment migration can run:
1. Fix `backend/alembic/versions/0009_city_whitelist_cleanup_34.py`:
   - Remove the stray `-` on line 195 (`+ ("true" if remaining_outside == 0 else "false")`).
   - Optionally strip the leading UTF-8 BOM (`\ufeff`) and extra leading blank line before the docstring for clean Python formatting.
   - Verify `python -m py_compile backend/alembic/versions/0009_city_whitelist_cleanup_34.py` exits `0`.
2. Fix `backend/tests/test_city_cleanup_migration_phase34.py`:
   - Update `test_city_cleanup_migration_file_contains_required_markers` (line 229) to assert the actual multi-line SQL pattern (e.g., `"DELETE FROM jobs"` and `"city NOT IN :whitelist"` / `OUTSIDE_WHITELIST`).
   - Verify `pytest backend/tests/test_city_cleanup_migration_phase34.py -k test_city_cleanup_migration_file_contains_required_markers` passes.
   - Note: The 3 DB-backed tests in `test_city_cleanup_migration_phase34.py` will continue to fail until `0010_social_draft_readiness` is applied to the test DB (which happens when `alembic upgrade head` runs).

### Step 2: Target Environment Execution & Evidence Capture (`checkpoint:human-action`, Blocking)
1. **Verify target database:** Confirm which database `DATABASE_URL` in the target environment (or `backend/.env` if running against staging/prod) points to. Never run against production without explicit operator confirmation.
2. **Backup/Snapshot:** Confirm a Neon branch/snapshot or `pg_dump` backup exists prior to running `alembic upgrade head` (mandatory because `0009`'s `downgrade()` is a no-op).
3. **Inspect current revision (read-only):**
   ```bash
   cd backend && alembic current
   ```
4. **Execute migration:**
   ```bash
   cd backend && alembic upgrade head
   ```
   This applies `0009_city_whitelist_cleanup_34` (emitting `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]`) and `0010_social_draft_readiness` (adding `jobs.social_prefill_failures`, etc.).
5. **Capture evidence in `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md`:**
   - Paste full `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]` log blocks.
   - Replace all `PENDENTE` fields with real observed values:
     - `Ambiente`, `Timestamp (UTC)`, `Operador`
     - `Contagens por city,status (fora da whitelist)` table
     - `Total jobs fora da whitelist`, `Contagem Remoto (separada, D-08)`, `social_posts impactados`, `social_media_assets impactados`
     - Post-cleanup: `Jobs restantes fora da whitelist` = `0`, `Cidades distintas restantes fora da whitelist` = `(vazio)` / `[]`, `Deleção completa` = `true`, `Timestamp pós-execução (UTC)`, `Ambiente`
     - `## Execution Record`: `Status`, `Evidence captured by`, `Reviewed by`
     - Check off all 7 items in `Checklist (operador)`.

### Step 3: Post-Cleanup Automated Verification & Planning Reconciliation (Autonomous)
1. **Re-run DB-backed tests** (now that `0009` and `0010` are applied):
   - `cd backend && pytest tests/test_city_cleanup_migration_phase34.py -q`
   - Optionally re-run Phase 37's previously schema-blocked backend suites (`tests/test_admin_jobs.py`, `tests/test_extractor.py`, `tests/test_extract_api.py`, `tests/test_social_draft_prefill.py`, `tests/test_social_publish_pipeline.py`).
2. **Reconcile Phase 34 handoff & planning artifacts:**
   - Create `.planning/phases/34-city-contract-cleanup-and-compatibility/34-08-SUMMARY.md` (or record its closure in Phase 38 summary/reconciliation) referencing the real execution evidence in `34-CLEANUP-EVIDENCE.md`.
   - Update `.planning/REQUIREMENTS.md`: mark `- [x] **CITY-02**` and set traceability `| CITY-02 | Phase 38 | Complete |`.
   - Update `.planning/STATE.md` and `.planning/ROADMAP.md` to close the Phase 34 CITY-02 operational handoff blocker and mark Phase 38 complete.
3. **Re-verification / Audit:**
   - Produce `38-VERIFICATION.md` confirming all 4 success criteria with objective evidence, and run `/gsd-audit-milestone` to verify v1.6 reaches `passed` (9/9 requirements).

---

## Common Pitfalls

1. **Running `alembic upgrade head` before fixing line 195 of `0009_city_whitelist_cleanup_34.py`:**
   - Guaranteed `SyntaxError` on `alembic current` or `alembic upgrade head`. Must fix and `py_compile` first.
2. **Fabricating evidence or running against the wrong DB:**
   - `backend/.env` is used by both `alembic` (via `app.core.config.get_settings()`) and `pytest` (via `conftest.py`). Operator must explicitly verify whether `backend/.env` points to local dev, staging, or production Neon before executing.
3. **Forgetting `0010_social_draft_readiness` also runs on `alembic upgrade head`:**
   - `0010` is `head` (depends on `0009`). Running `alembic upgrade head` will run both `0009` and `0010` if the target DB is at `0008` or earlier. That is expected and also resolves the `jobs.social_prefill_failures` schema drift in local/test DBs.
4. **Assuming `34-CLEANUP-EVIDENCE.md` is complete if only log blocks are pasted:**
   - Success Criterion 2 and `34-08-PLAN.md` require all `PENDENTE` fields (including `Ambiente`, `Timestamp (UTC)`, `Operador`, tables, `remaining_outside_whitelist=0`, and `Execution Record`) to be filled.
5. **Leaving `34-08-PLAN.md` without a `SUMMARY.md`:**
   - `v1.6-MILESTONE-AUDIT.md` explicitly flagged `34-08-PLAN.md` missing `34-08-SUMMARY.md` as process debt; Success Criterion 3 requires reconciling this handoff.

---

## Validation Architecture

| Success Criterion | Verification Method | Exact Command / Check | Expected Result |
|---|---|---|---|
| **Pre-flight:** `0009` migration & static test valid | Automated (syntax + pytest) | `python -m py_compile backend/alembic/versions/0009_city_whitelist_cleanup_34.py && cd backend && pytest tests/test_city_cleanup_migration_phase34.py -k test_city_cleanup_migration_file_contains_required_markers -q` | Exit 0; `1 passed` |
| **SC 1:** `alembic upgrade head` executed in target env with backup/snapshot, producing PRE/POST logs | Human-action + log inspection | Operator confirms backup/snapshot, runs `cd backend && alembic upgrade head`, then `cd backend && alembic current` | Logs contain `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]` with `deletion_complete=true`; `alembic current` shows `0010_social_draft_readiness (head)` |
| **SC 2:** `34-CLEANUP-EVIDENCE.md` filled with real values & `remaining_outside_whitelist=0` | Automated content check | `node -e "const fs=require('fs'); const s=fs.readFileSync('.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md','utf8'); if(/PENDENTE/.test(s)) { console.error('STILL HAS PENDENTE'); process.exit(1); } for (const r of ['[CITY-34 CLEANUP PRE]','[CITY-34 CLEANUP POST]','remaining_outside_whitelist=0','deletion_complete=true']) { if(!s.includes(r)) { console.error('MISSING',r); process.exit(1); } } console.log('ok')"` | Prints `ok` (zero `PENDENTE` remaining, real PRE/POST markers present, `remaining_outside_whitelist=0`) |
| **SC 3:** Phase 34 handoff (`34-08-SUMMARY.md`) & planning traceability (`REQUIREMENTS.md`, `STATE.md`, `ROADMAP.md`) reconciled | Automated file/content check | Verify `.planning/phases/34-city-contract-cleanup-and-compatibility/34-08-SUMMARY.md` exists; `REQUIREMENTS.md` has `- [x] **CITY-02**` and `CITY-02 | Phase 38 | Complete`; `STATE.md` & `ROADMAP.md` reflect closure | All files updated consistently without contradictions |
| **SC 4:** Targeted re-verification/audit confirms CITY-02 satisfied | Automated test + GSD verification | `cd backend && pytest tests/test_city_cleanup_migration_phase34.py -q` + `38-VERIFICATION.md` + `/gsd-audit-milestone` | `4 passed` in `test_city_cleanup_migration_phase34.py`; `38-VERIFICATION.md` `passed`; milestone audit `9/9` requirements satisfied |
