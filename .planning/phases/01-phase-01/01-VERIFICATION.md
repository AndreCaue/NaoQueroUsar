---
phase: 01-phase-01
verified: 2026-12-03T20:10:11-03:00
status: human_needed
score: 8/8 must-haves verified
overrides_applied: 0
human_verification:
  - test: "Run frontend and confirm dark-mode visual foundation"
    expected: "App loads with dark background (#0f0a1a), purple accents (#8b5cf6/#a78bfa), readable text, and no light-mode flash on initial load."
    why_human: "Visual appearance and perceived contrast cannot be verified reliably by static grep."
  - test: "Connect backend to a real Neon Postgres and run migrations/startup"
    expected: "FastAPI boots, SQLAlchemy async engine connects via `postgresql+asyncpg://` pooled URL, and migrations/tables operate against Neon."
    why_human: "Requires real DATABASE_URL/Neon credentials and networked database; not available in static verification."
  - test: "Perform a live Groq extraction with a real GROQ_API_KEY"
    expected: "Admin paste/extraction flow returns structured job candidates, handles chunking/throttling, and surfaces validation/needs_review cases without raw unvalidated output."
    why_human: "Requires valid Groq credentials, live API behavior, and model availability/rate limits."
  - test: "Complete Turnstile challenge in browser for reveal and admin login"
    expected: "Reveal and login widgets render, token is verified server-side, invalid/missing token blocks action, and valid token allows contact reveal/login."
    why_human: "Cloudflare Turnstile is an external browser challenge; static code cannot prove end-to-end widget behavior."
  - test: "Smoke-test public board UX on mobile and desktop"
    expected: "Responsive cards, city filters, job modal/detail, and contact reveal flow work without exposing contact data before verification."
    why_human: "Responsive layout and interactive flow quality require browser/device interaction."
---

# Phase 01: phase-01 Verification Report

**Phase Goal:** Establish the foundational infrastructure for EmpregaNoix: Next.js 16 + Tailwind CSS 4.3.3 frontend, FastAPI + SQLAlchemy 2.x async + asyncpg backend on Neon Postgres, Groq LLM for structured job extraction, Cloudflare Turnstile anti-spam, admin auth with JWT, job model with 14-day hard expiry, and all pt-BR locale conventions.
**Verified:** 2026-12-03T20:10:11-03:00
**Status:** human_needed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Next.js 16 + Tailwind CSS 4.3.3 dark-mode frontend foundation is present | ✓ VERIFIED | `frontend/package.json` pins `next@16.4.6`, `tailwindcss@4.3.3`; `frontend/app/layout.tsx` sets `<html lang="pt-BR" className="dark">` and `themeColor #0f0a1a`; `frontend/app/globals.css` imports Tailwind and defines required dark CSS vars (`--color-primary-500 #8b5cf6`, `--color-primary-400 #a78bfa`, `--bg-dark-900 #0f0a1a`, `--bg-dark-800 #1a1025`, `--color-accent-yellow #facc15`). |
| 2 | FastAPI backend uses SQLAlchemy 2.x async model patterns and Neon-compatible Postgres config | ✓ VERIFIED | `backend/app/models/job.py` uses SQLAlchemy 2.x `Mapped[...]`/`mapped_column`, `DeclarativeBase` via `app.db.base`, UUID/Postgres types, indexes (`status`, `expires_at`, `created_at`, `city`), and `expires_at` server default `now() + interval '14 days'`; `backend/app/core/config.py` requires `DATABASE_URL` and supports async stack; `.env.example` and `backend/.env.example` document `postgresql+asyncpg://...neon...`; `backend/app/main.py` wires FastAPI lifespan, CORS, rate limiting, router. |
| 3 | Groq LLM extraction pipeline exists with structured schema validation and grounding | ✓ VERIFIED | `backend/app/services/extraction/schema.py` defines strict JSON schema + Pydantic models (`ExtractedJobRaw`, `ExtractionLLMOutput`, `JobCandidate`); `backend/app/services/extraction/extractor.py` implements chunking, Groq calls, count pre-pass, grounding, D-05/D-06 classification, cap handling, and never-persist-here orchestration; targeted test run: `cd backend; python -m pytest tests/test_extractor.py tests/test_expiry_sweep_integration.py -q` => **65 passed** (includes extractor suite). |
| 4 | Cloudflare Turnstile anti-spam is wired for sensitive flows | ✓ VERIFIED | Backend: `backend/app/services/turnstile.py` performs fail-closed Siteverify, action binding, pt-BR error mapping; `backend/app/deps.py` provides verifier; `backend/app/api/v1/auth.py` verifies `expected_action="login"` before password/JWT; `backend/app/api/v1/public.py` verifies `expected_action="reveal"` before returning contact and never exposes contacts in public list/detail. Frontend: `frontend/components/board/RevealContact.tsx` uses `next-turnstile` with `action="reveal"`; `frontend/components/admin/AdminLoginForm.tsx` uses `next-turnstile` with `action="login"`. |
| 5 | Admin auth uses JWT and protected admin routes/deps | ✓ VERIFIED | `backend/app/core/security.py` uses bcrypt + PyJWT HS256, `create_access_token`/`decode_access_token`, algorithm pinned; `backend/app/api/v1/auth.py` exposes `/auth/login` (mounted under `/api/v1`) and issues bearer token only after Turnstile + password pass; `backend/app/deps.py` `require_admin` enforces Bearer token, validates claims, returns 401 with WWW-Authenticate; `backend/app/api/v1/admin.py` protects admin routes with `Depends(require_admin)` (e.g., `/admin/me`, jobs, review, social, expire uses cron secret). |
| 6 | Job model and expiry system enforce 14-day hard expiry | ✓ VERIFIED | `backend/app/models/job.py` sets `expires_at` server default `now() + interval '14 days'`; `backend/app/crud/jobs.py` filters published by `expires_at > now()`, sets `expires_at` on approve to `now + 14 days`, and `delete_expired_jobs` hard-deletes `expires_at < now()`; `backend/app/core/scheduler.py` runs daily APScheduler sweep at 03:00 UTC with bounded shutdown drain; `backend/app/main.py` starts/stops scheduler in lifespan; `backend/app/api/v1/admin.py` exposes cron-protected `/admin/expire`; `backend/tests/test_expiry_sweep_integration.py` passed in targeted run. |
| 7 | pt-BR locale and city-contract conventions are enforced in active code paths | ✓ VERIFIED | `frontend/app/layout.tsx` sets `lang="pt-BR"`; user-facing errors/messages across auth/turnstile/public/admin are pt-BR; `backend/app/services/cities.py` and `frontend/lib/cities.ts` implement explicit 4-city supported contract (Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré) with safe alias resolution and no silent remap to unsupported/remote values; extractor flags out-of-whitelist/remote-like/blank city as `needs_review` with clear pt-BR reason. |
| 8 | Public board/contact flow exists without exposing contact in public payload | ✓ VERIFIED | Public API: `backend/app/api/v1/public.py` lists/details as `JobPublic`, reveal-contact requires Turnstile + published/non-expired job; report endpoint is anonymous/rate-limited. Frontend: public routes exist under `frontend/app/(public)/page.tsx`; `frontend/components/board/RevealContact.tsx` keeps contact out of DOM until revealed, uses Turnstile, handles 403/429/404/network/timeout, and caches in memory only. Admin/public app routes and board components are present. |

**Score:** 8/8 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `frontend/package.json` | Next.js 16.4.6 + Tailwind 4.3.3 foundation | ✓ VERIFIED | Pins `next@16.4.6`, `tailwindcss@4.3.3`, `next-turnstile@1.0.7`, React 19.1.1; scripts include build/test. |
| `frontend/app/layout.tsx` | Dark root layout / pt-BR html | ✓ VERIFIED | `className="dark"`, `lang="pt-BR"`, viewport theme color dark. |
| `frontend/app/globals.css` | Tailwind v4 + dark CSS variables | ✓ VERIFIED | Imports `tailwindcss`; defines required dark color variables in `:root` and `.dark`. |
| `backend/app/models/job.py` | SQLAlchemy 2.x Job model with 14-day expiry/indexes | ✓ VERIFIED | 2.x mapped model; `expires_at` default +14 days; city/status/created/expires indexes; contact check constraint. |
| `backend/app/core/config.py` | Env/config for DB, Groq, Turnstile, JWT/CORS, scheduler | ✓ VERIFIED | Pydantic settings; DATABASE_URL required; Groq/Turnstile/CORS/JWT/cron/scheduler settings present; fail-closed validators. |
| `backend/app/services/extraction/schema.py` | Structured extraction schema | ✓ VERIFIED | Strict JSON schema and Pydantic models; extra forbidden. |
| `backend/app/services/extraction/extractor.py` | Groq extraction orchestration with grounding/classification | ✓ VERIFIED | Chunking, throttling, strict calls, grounding, needs_review/discard rules, city normalization guardrails. |
| `backend/app/services/turnstile.py` | Server-side Turnstile verification | ✓ VERIFIED | Fail-closed, action binding, pt-BR error mapping. |
| `backend/app/api/v1/auth.py` | Admin login issuing JWT after Turnstile | ✓ VERIFIED | `/auth/login`, Turnstile before password, 403 on challenge fail, 401 on bad password. |
| `backend/app/deps.py` | Admin auth + cron + Turnstile deps | ✓ VERIFIED | `require_admin`, `require_cron_secret`, `get_turnstile_verifier`. |
| `backend/app/crud/jobs.py` | Job CRUD, publish TTL refresh, hard-delete expiry | ✓ VERIFIED | `delete_expired_jobs` hard delete; approve refreshes 14-day TTL; published filters by expiry. |
| `backend/app/core/scheduler.py` | In-process expiry sweep scheduler | ✓ VERIFIED | AsyncIOScheduler, daily 03:00 UTC, bounded drain on shutdown. |
| `backend/app/main.py` | FastAPI app wiring | ✓ VERIFIED | Lifespan starts/stops scheduler; CORS/rate-limit/router wired. |
| `frontend/components/board/RevealContact.tsx` | Public contact reveal with Turnstile | ✓ VERIFIED | No contact in DOM before reveal; Turnstile action `reveal`; error handling; memory cache only. |
| `frontend/components/admin/AdminLoginForm.tsx` | Admin login UI with Turnstile | ✓ VERIFIED | Turnstile action `login`; token required; stores JWT in sessionStorage; safe next redirect. |
| `backend/.env.example` | Backend env reference | ✓ VERIFIED | Includes DATABASE_URL, GROQ_*, TURNSTILE_*, JWT/admin, CORS, CRON/SCHEDULER. |
| `.env.example` | Root env reference | ✓ VERIFIED | Present at repo root; includes required keys and notes; no secrets. |
| `frontend/app/(public)/page.tsx` | Public board route | ✓ VERIFIED | Public route exists. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `frontend/components/board/RevealContact.tsx` | `backend/app/api/v1/public.py` | `revealContact()` -> `POST /api/v1/public/jobs/{id}/reveal-contact` with Turnstile token | ✓ WIRED | Client calls API; server verifies Turnstile `action=reveal`, checks published/non-expired job, returns contact only after success. |
| `frontend/components/admin/AdminLoginForm.tsx` | `backend/app/api/v1/auth.py` | `loginAdmin()` -> `POST /api/v1/auth/login` | ✓ WIRED | Client sends password+cf_token; server verifies Turnstile `action=login`, authenticates bcrypt hash, returns JWT. |
| `backend/app/api/v1/auth.py` | `backend/app/services/turnstile.py` | `Depends(get_turnstile_verifier)` + `verifier.verify(...)` | ✓ WIRED | Login rejects before password on Turnstile failure. |
| `backend/app/api/v1/public.py` | `backend/app/services/turnstile.py` | `Depends(get_turnstile_verifier)` + `verifier.verify(...)` | ✓ WIRED | Reveal rejects before contact return on Turnstile failure. |
| `backend/app/api/v1/admin.py` | `backend/app/deps.py` | `Depends(require_admin)` / `Depends(require_cron_secret)` | ✓ WIRED | Admin routes protected; expire endpoint cron-secret gated. |
| `backend/app/main.py` | `backend/app/core/scheduler.py` | lifespan `start_scheduler()` / `shutdown_scheduler()` | ✓ WIRED | Scheduler starts on app startup and drains before engine dispose. |
| `backend/app/core/scheduler.py` | `backend/app/crud/jobs.py` | `delete_expired_jobs(session)` | ✓ WIRED | Daily sweep hard-deletes expired jobs. |
| `backend/app/crud/jobs.py` | `backend/app/models/job.py` | SQLAlchemy queries on `Job.status`/`Job.expires_at` | ✓ WIRED | Public/admin reads and expiry deletion use model fields/indexed predicates. |
| `backend/app/services/extraction/extractor.py` | `backend/app/services/extraction/schema.py` | `ExtractedJobRaw`, schema-driven validation | ✓ WIRED | Extraction output parsed/validated against schema models before classification. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `frontend/components/board/RevealContact.tsx` | `contact` | `revealContact(job.id, token)` -> `/api/v1/public/jobs/{id}/reveal-contact` | Yes, when Turnstile passes and job is published/non-expired; server returns DB contact fields | ✓ FLOWING |
| `frontend/components/admin/AdminLoginForm.tsx` | auth token / session | `loginAdmin(password, cfToken)` -> `/api/v1/auth/login` | Yes, returns JWT on valid Turnstile+password | ✓ FLOWING |
| `backend/app/api/v1/public.py` public list/detail | `JobPublic` items/job | `list_published` / `get_published` CRUD queries | Yes, DB-backed query filtered by published + non-expired | ✓ FLOWING |
| `backend/app/services/extraction/extractor.py` | `ExtractionResult.kept` | Groq chat completions + grounding/classification | Yes, produces candidates from source text; no DB write inside extractor (by design) | ✓ FLOWING |
| `backend/app/core/scheduler.py` | deleted row count | `delete_expired_jobs()` SQL delete | Yes, executes real DB delete on expired rows | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Extraction + expiry integration tests pass | `cd backend; python -m pytest tests/test_extractor.py tests/test_expiry_sweep_integration.py -q` | `65 passed in 10.50s` | ✓ PASS |
| Phase verification report created in phase directory | File write | `01-VERIFICATION.md` created | ✓ PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| (none declared) | `01-PLAN.md` has no `requirements` frontmatter | Phase prompt stated "Phase requirement IDs: (none declared)" | ✓ SATISFIED | No PLAN-declared requirement IDs to cross-reference. REQUIREMENTS.md is the v1.7 milestone requirements register; this Phase 01 foundational verification was evaluated against the phase goal and plan must-haves. |

**Orphaned requirements check:** Not applicable — no requirement IDs were declared by Phase 01 plans and no Phase 01 requirement mapping was provided in phase inputs.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/components/board/RevealContact.tsx` | 229 | `return null` inside revealed-contact render | ℹ️ Info | Guard clause for missing contact values; not a stub. UI falls back to "Contato não disponível para esta vaga." |
| `.planning/phases/01-phase-01/01-PLAN.md` | 9-18, 30-37, 150-156 | Stale acceptance criteria vs mature v1.6+ codebase | ℹ️ Info | Plan is historically stale in paths/contracts (noted by SUMMARY). Verification used phase goal + actual codebase reality; no regression introduced. |

### Human Verification Required

### 1. Dark-mode visual foundation

**Test:** Run the frontend locally and open the public/admin pages.
**Expected:** Dark background, purple/yellow accent styling, readable typography, and no light-mode flash.
**Why human:** Visual styling and contrast cannot be fully validated by static analysis.

### 2. Neon Postgres live connectivity

**Test:** Configure a real Neon `DATABASE_URL` and start backend/migrations.
**Expected:** Async SQLAlchemy connects successfully and Job table operations work.
**Why human:** Requires live credentials/network and external managed database.

### 3. Live Groq extraction

**Test:** Configure `GROQ_API_KEY` and run an extraction through the admin flow/API.
**Expected:** Structured candidates returned, invalid/ambiguous cases classified appropriately, no hallucinated persistence without validation.
**Why human:** External LLM service behavior, quotas, and model responses are runtime-dependent.

### 4. Browser Turnstile end-to-end

**Test:** Complete Turnstile challenge in reveal and login flows.
**Expected:** Valid challenge allows action; invalid/expired/missing token blocks with pt-BR feedback.
**Why human:** Requires browser widget interaction and Cloudflare service.

### 5. Public board responsive smoke

**Test:** Use mobile and desktop viewport to browse jobs, filter by city, open details, and reveal contact.
**Expected:** Responsive layout, no contact leakage before reveal, and usable modal/filters.
**Why human:** Responsive/interaction quality is visual and behavioral.

### Gaps Summary

No code gaps found against the phase goal. Automated checks and targeted tests passed. Status is `human_needed` because external services (Neon/Groq/Cloudflare Turnstile) and visual/responsive UX require human/runtime confirmation.

**Plan/codebase mismatches (informational, not gaps):** The Phase 01 PLAN contains stale greenfield assumptions (e.g., `frontend/src/app`, `tailwind.config.ts`, TS 7.0.2, SP/RJ/BH/Remoto whitelist, large D-19 Job schema, `hard_delete/soft_delete` naming, `/admin/login` backend shape). The current v1.6+ codebase intentionally preserves evolved contracts; SUMMARY documented these deviations and avoided destructive rewrites.

---

_Verified: 2026-12-03T20:10:11-03:00_
_Verifier: OpenCode (gsd-verifier)_