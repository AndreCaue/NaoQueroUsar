---
phase: 01-phase-01
plan: 01
subsystem: infra
tags: [nextjs, tailwind, fastapi, sqlalchemy, groq, turnstile, jwt, neon]
requires: []
provides:
  - Verified frontend dark-mode foundation (Next.js 16.4.6, Tailwind 4.3.3, dark CSS vars)
  - Verified backend async stack markers (FastAPI/SQLAlchemy 2.x model/indexes, config env)
  - Verified extraction/auth/turnstile/expiry building blocks exist in codebase
affects: [01-phase-01, phase-02, phase-03]
tech-stack:
  added: []
  patterns:
    - Dark mode via html.dark + CSS variables in globals.css
    - SQLAlchemy 2.x mapped columns with explicit indexes
key-files:
  created:
    - .env.example
  modified:
    - frontend/app/layout.tsx
    - frontend/app/globals.css
    - backend/app/models/job.py
    - .gitignore
key-decisions:
  - "Kept existing mature v1.6+ schema/contracts; did not rewrite Job model or city whitelist to stale greenfield plan spec"
  - "Added only safe foundational fixes: dark class/CSS vars, ix_jobs_city, root env reference"
patterns-established:
  - "Verification-first execution: confirm existing implementation before changing mature code"
duration: ~20min
completed: 2026-12-03
---

# Phase 01: Plan 01 Summary

**Verified foundational infra on mature EmpregaNoix codebase; applied safe dark-mode/env/index fixes without regressing v1.6 contracts.**

## Performance

- **Duration:** ~20 min
- **Tasks:** 8/8 executed (verification + targeted fixes)
- **Files modified:** 5

## Accomplishments

- Confirmed Next.js 16.4.6 + Tailwind 4.3.3 frontend stack; added `className="dark"` and required dark theme CSS variables in `frontend/app/globals.css`.
- Confirmed backend async foundation: SQLAlchemy 2.x `Job` model, async config, Alembic migrations, Groq extraction pipeline, Turnstile verification service, JWT admin auth, and expiry sweep mechanisms.
- Added missing `ix_jobs_city` index, created root `.env.example`, and ensured root `.env` is ignored.

## Task Commits

1. **Task 1: Verify Next.js 16 + Tailwind CSS 4.3.3 Configuration** - `4da156b` (feat)
2. **Task 2: Verify FastAPI + SQLAlchemy 2.1.4 + asyncpg Configuration** - `234f0c3` (fix)
3. **Task 3: Verify Groq LLM Extraction Pipeline** - no code changes (verified; `pytest backend/tests/test_extractor.py -q` => 64 passed)
4. **Task 4: Verify Cloudflare Turnstile Integration** - no code changes (verified existing Turnstile verifier + reveal/login flows)
5. **Task 5: Verify Admin JWT Authentication** - no code changes (verified JWT/bcrypt/protected-route patterns)
6. **Task 6: Verify 14-Day Hard Delete Expiry System** - no code changes (verified; `pytest backend/tests/test_expiry_sweep_integration.py -q` => 1 passed)
7. **Task 7: Verify pt-BR Locale and Number Formatting** - no code changes (verified existing city/locale behavior; deviations recorded)
8. **Task 8: Verify Deploy Configuration (.env, Vercel, Railway/Render)** - `785ec54` (chore)

## Files Created/Modified

- `frontend/app/layout.tsx` - Added `dark` class on `<html>`.
- `frontend/app/globals.css` - Added Tailwind import and required theme CSS variables.
- `backend/app/models/job.py` - Added `ix_jobs_city` index.
- `.env.example` - Added root deployment env reference with required keys.
- `.gitignore` - Ignored root `.env`.
- `.planning/phases/01-phase-01/01-PLAN-SUMMARY.md` - Plan execution summary.

## Decisions Made

- Treated plan as verification contract against a mature codebase; avoided destructive rewrites to match stale greenfield acceptance criteria.
- Preserved current v1.6 city contract (Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré) and existing Job schema, documenting plan conflicts as deviations.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Frontend layout/CSS missing required dark-mode markers**
- **Found during:** Task 1
- **Issue:** `frontend/app/layout.tsx` lacked `className="dark"` and `globals.css` lacked required CSS variables.
- **Fix:** Added dark class and theme CSS variables; added Tailwind v4 import.
- **Files modified:** `frontend/app/layout.tsx`, `frontend/app/globals.css`
- **Commit:** `4da156b`

**2. [Rule 2 - Missing critical] Jobs model missing city index**
- **Found during:** Task 2
- **Issue:** `ix_jobs_city` not declared in model `__table_args__`.
- **Fix:** Added `Index("ix_jobs_city", "city")`.
- **Files modified:** `backend/app/models/job.py`
- **Commit:** `234f0c3`

**3. [Rule 3 - Blocking] Root env reference missing / .env ignore gap**
- **Found during:** Task 8
- **Issue:** Root `.env.example` absent and `.gitignore` did not ignore root `.env`.
- **Fix:** Created root `.env.example`; added `.env` to `.gitignore`.
- **Files modified:** `.env.example`, `.gitignore`
- **Commit:** `785ec54`

### Plan/Codebase Mismatches (Not auto-fixed)

- **Task 1:** Plan expects `frontend/src/app/layout.tsx`, `tailwind.config.ts`, and TS 7.0.2 in tsconfig; actual repo uses `frontend/app/layout.tsx`, Tailwind v4 CSS-first (no tailwind.config.ts), and TypeScript `5.9.2` in package.json. Did not force TS major upgrade.
- **Task 2:** Plan D-19 expects large Job field set/status enum and `ix_jobs_modality`; current mature model differs. Did not rewrite schema/migrations.
- **Task 4:** Plan references `frontend/components/admin/paste.tsx`, `frontend/components/public/modal-contact.tsx`, and backend `/siteverify` endpoint; actual implementation uses `RevealContact.tsx`, `AdminLoginForm.tsx`, and `TurnstileVerifier` service + reveal/login verification flows.
- **Task 5:** Plan names `ALLOWED_ORIGINS`/`/admin/login` backend shape; actual backend uses `CORS_ORIGINS` and `/api/v1/auth/login` with frontend admin login routes.
- **Task 6:** Plan names `hard_delete`/`soft_delete`; actual CRUD exposes `delete_expired_jobs`/`delete_job` and expiry sweep via scheduler/tests.
- **Task 7:** Plan expects SP/RJ/BH/Remoto whitelist; current product contract (v1.6) uses Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré. Preserved current contract.

## Issues Encountered

- Plan acceptance criteria are partially stale relative to the mature v1.6+ codebase. Execution prioritized correctness and non-regression over literal greenfield compliance.

## User Setup Required

None - no external service configuration performed. Existing env files remain authoritative.

## Next Phase Readiness

- Foundational stack markers verified; safe gaps fixed.
- Phase planning should reconcile Phase 01 plan specs with current v1.6+ contracts before using them as hard gates.

## Self-Check: PASSED

- FOUND: frontend/app/layout.tsx
- FOUND: frontend/app/globals.css
- FOUND: backend/app/models/job.py
- FOUND: .env.example
- FOUND: .planning/phases/01-phase-01/01-PLAN-SUMMARY.md
- FOUND commit: 4da156b
- FOUND commit: 234f0c3
- FOUND commit: 785ec54
- VERIFIED: `pytest backend/tests/test_extractor.py -q` (64 passed)
- VERIFIED: `pytest backend/tests/test_expiry_sweep_integration.py -q` (1 passed)
