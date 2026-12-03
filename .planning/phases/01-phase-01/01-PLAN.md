# Phase 1: Foundational Infrastructure - Plan

**Wave:** 1  
**Depends on:** None (foundational phase)  
**Files modified:** `.planning/phases/01-phase-01/01-CONTEXT.md`, `.planning/phases/01-phase-01/01-RESEARCH.md`, `.planning/phases/01-phase-01/01-PLAN.md`  
**Autonomous:** false  
**Phase goal:** Establish the foundational infrastructure for EmpregaNoix: Next.js 16 + Tailwind CSS 4.3.3 frontend, FastAPI + SQLAlchemy 2.x async + asyncpg backend on Neon Postgres, Groq LLM for structured job extraction, Cloudflare Turnstile anti-spam, admin auth with JWT, job model with 14-day hard expiry, and all pt-BR locale conventions.

## Must Have Goals (Phase Goal-Backward Verification)
- [ ] Next.js 16 app router configured with Tailwind CSS 4.3.3 dark mode (purple primary #8b5cf6, yellow accents #facc15)
- [ ] FastAPI SQLAlchemy 2.1.4 async model `Job` with all D-19 fields and recommended indexes
- [ ] Groq LLM extraction pipeline with Pydantic schema (D-23) and semantic normalization (D-25)
- [ ] Cloudflare Turnstile integration: site key frontend, secret key backend verification
- [ ] Admin JWT auth with bcrypt hash, ALLOWED_ORIGINS validation
- [ ] Hard delete after 14 days: `expires_at = created_at + 14 dias`, APScheduler job
- [ ] pt-BR locale: salaries formatted R$ 2.500,00, dates in pt-BR, 4 cities whitelist
- [ ] Public board: responsive cards, city filters, modal contact with Turnstile
- [ ] No silent coercion: cities outside whitelist become `needs_review` or `null`, never remapped

## Tasks

### Task 1: Verify Next.js 16 + Tailwind CSS 4.3.3 Configuration
**read_first:**
- `frontend/package.json` — verify `next@16.4.6`, `tailwindcss@4.3.3`
- `frontend/tailwind.config.ts` — verify dark mode strategy, color variables
- `frontend/src/app/layout.tsx` — verify `<html className="dark">`, CSS variables `--color-primary-500: #8b5cf6`, `--color-primary-400: #a78bfa`, `--bg-dark-900: #0f0a1a`, `--bg-dark-800: #1a1025`, `--color-accent-yellow: #facc15`
- `frontend/tsconfig.json` — verify TypeScript 7.0.2 strict mode

**acceptance_criteria:**
- `frontend/package.json` contains `"next": "16.4.6"` and `"tailwindcss": "4.3.3"`
- `frontend/src/app/layout.tsx` contains `className="dark"` on `<html>` element
- `frontend/src/app/layout.tsx` or corresponding CSS contains `--color-primary-500: #8b5cf6` defined as CSS variable
- `frontend/src/app/layout.tsx` or corresponding CSS contains `--color-primary-400: #a78bfa` defined as CSS variable
- `frontend/src/app/layout.tsx` or corresponding CSS contains `--bg-dark-900: #0f0a1a` defined as CSS variable
- `frontend/src/app/layout.tsx` or corresponding CSS contains `--bg-dark-800: #1a1025` defined as CSS variable
- `frontend/src/app/layout.tsx` or corresponding CSS contains `--color-accent-yellow: #facc15` defined as CSS variable
- `frontend/tsconfig.json` contains `typescript: 7.0.2` or equivalent

**action:**
- If any verification fails, install/update: `pnpm add next@16.4.6 tailwindcss@4.3.3` and configure `tailwind.config.ts` with `dark: "class"`, add CSS variables to `:root` and `[data-dark]` blocks, update `tsconfig.json` to TypeScript 7.x if needed.

### Task 2: Verify FastAPI + SQLAlchemy 2.1.4 + asyncpg Configuration
**read_first:**
- `backend/app/models/job.py` — verify SQLAlchemy 2.x `Job` model with `Mapped[...]`, `mapped_column`, all D-19 fields
- `backend/app/core/config.py` — verify `get_settings()` with DATABASE_URL, GROQ_API_KEY, TURNSTILE keys
- `backend/alembic/versions/0001_initial.py` — verify initial migration with Job table and indexes
- `backend/tests/test_extractor.py` — verify extraction pipeline tests pass

**acceptance_criteria:**
- `backend/app/models/job.py` has `Job` class inheriting from `Base = declarative_base()` or `Base = DeclarativeBase()`
- `Job` model has `Mapped[str]` and `mapped_column` for all D-19 fields: id, title, company, category, area, vacancies_count, seniority, city, state, neighborhood, modality, salary_min, salary_max, currency, salary_fixed, salary_commission, salary_variable, salary_unknown, contract_type, benefits, requirements, observations, contacts, status, created_at, updated_at, expires_at, source_text, job_id
- `expires_at` is set to `created_at + timedelta(days=14)` in model logic or default
- Recommended indexes exist: `ix_jobs_city`, `ix_jobs_status`, `ix_jobs_created_at`, `ix_jobs_expires_at`, `ix_jobs_modality`
- `backend/app/core/config.py` reads `DATABASE_URL` from env, compatible with Neon pooled connection `postgresql+asyncpg://`
- `backend/tests/test_extractor.py` exits 0 when run with `pytest`

**action:**
- If `Job` model missing fields or uses legacy SQLAlchemy 1.x patterns, rewrite to 2.x `Mapped[...]` / `mapped_column` style
- If indexes missing from `0001_initial.py`, add `op.create_index` for `city`, `status`, `created_at`, `expires_at`, `modality`
- If `DATABASE_URL` not configured, add to `.env.example` and config

### Task 3: Verify Groq LLM Extraction Pipeline
**read_first:**
- `backend/app/services/extraction/extractor.py` — verify LLM extraction pipeline with Pydantic schema
- `backend/app/services/extraction/schema.py` — verify Pydantic schema matches D-23
- `backend/tests/test_extractor.py` — verify test fixtures and extraction results
- `backend/app/services/pre-processing.py` — verify message pre-processing for WhatsApp texts

**acceptance_criteria:**
- `backend/app/services/extraction/schema.py` has Pydantic `BaseModel` for Job extraction with all fields from D-23: identification (cargo, título, empresa, categoria profissional, área atuação, número de vagas, senioridade), localização (cidade, estado, bairro, região, modalidade presencial/remota/híbrida), remuneração (salário mínimo/máximo, moeda, periodicidade, salário fixo/comissão/variável, salário a combinar, não informado), características contratuais (CLT/PJ/Estágio/Temporário/Aprendiz/Freelancer/Outros), benefícios (VT/VR/VA/convênio médico/odontológico/Cesta básica/Seguro de vida/Bonificações/Outros), requisitos (escolaridade, experiência, conhecimentos técnicos, certificados, idiomas, CNH, disponibilidade horária, competências, requisitos obrigatórios/desejáveis), informações operacionais (jornada, horário entrada/saida, escala, turno, dias trabalho, responsabilidades, atividades, data limite candidatura, instruções candidatura), contatos (telefone, WhatsApp, e-mail, site, link candidatura, contato recrutador)
- `backend/app/services/extraction/extractor.py` uses `groq` SDK with `response_format={"type":"json_object"}` or `structured_outputs`
- Extraction returns structured JSON, never raw text without schema validation
- `backend/tests/test_extractor.py` passes: `pytest backend/tests/test_extractor.py -q`
- Semantic normalization layer works: `Aux. Administrativo → Auxiliar Administrativo`, `R$ 2.500,00 → valor numérico 2500`, `VT → Vale-transporte`

**action:**
- If schema missing or incomplete, create/fix `backend/app/services/extraction/schema.py` per D-23
- If extractor not using Groq JSON mode, update to use `response_format={"type":"json_object"}`
- If pre-processing missing, create `backend/app/services/pre-processing.py` per D-24
- If tests failing, fix test fixtures or extraction logic

### Task 4: Verify Cloudflare Turnstile Integration
**read_first:**
- `frontend/components/admin/paste.tsx` — verify Turnstile widget on form submit
- `frontend/components/public/modal-contact.tsx` — verify Turnstile in contact reveal modal
- `backend/app/api/v1/admin.py` — verify `/siteverify` endpoint for token verification
- `backend/app/api/v1/public.py` — verify public endpoints don't expose contacts without Turnstile

**acceptance_criteria:**
- `frontend/components/admin/paste.tsx` renders `next-turnstile` widget and on submit sends token to `/api/v1/admin/verify-turnstile`
- `frontend/components/public/modal-contact.tsx` renders Turnstile widget, on verification succeeds, reveals contact from API endpoint
- `backend/app/api/v1/admin.py` has endpoint `POST /siteverify` that calls `https://challenges.cloudflare.com/turnstile/v0/siteverify` with `secret_key`, `response` (token from client), `remoteip` (optional)
- Verification returns success/failure; invalid tokens result in 400/422 response
- `backend/app/api/v1/public.py` — contact reveal endpoint `POST /reveal-contact` requires Turnstile verification before returning contact
- Contact is NOT in public payload/card data; only revealed via client-side click handler with Turnstile-verified API call

**action:**
- If Turnstile widget missing from admin paste form, add `next-turnstile` component with `siteKey` from `NEXT_PUBLIC_TURNSTILE_SITE_KEY`
- If modal-contact missing Turnstile, add widget and verification flow
- If backend `/siteverify` endpoint missing, create it with `httpx` POST to Cloudflare Turnstile API, validate `success` field, return appropriate JSON
- If public contact exposure, remove from payload and ensure only client-click-triggered API call reveals contact

### Task 5: Verify Admin JWT Authentication
**read_first:**
- `backend/app/api/v1/admin.py` — verify protected routes and JWT validation
- `.env.example` — verify `ADMIN_PASSWORD`, `JWT_SECRET`
- Any auth middleware or dependency

**acceptance_criteria:**
- `backend/app/api/v1/admin.py` has protected routes: `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes`
- JWT issued on login at `/admin/login` with admin password validated against bcrypt hash from `ADMIN_PASSWORD` env
- JWT uses `PyJWT 2.15.1` with `JWT_SECRET` from env; payload includes admin identifier
- Protected routes validate `Authorization: Bearer <jwt>` header or httpOnly cookie
- `ALLOWED_ORIGINS` from env restricts CORS to Vercel domain
- Login redireciona seguro `next` parameter

**action:**
- If protected routes missing, add JWT validation dependency in FastAPI routes
- If bcrypt hash not generated, run: `bcrypt.hashpw(admin_password, bcrypt.gensalt())` and store hash in `.env` `ADMIN_PASSWORD`
- If `ALLOWED_ORIGINS` not set, add to `.env.example` and config
- If login redirect missing, add `next` parameter handling

### Task 6: Verify 14-Day Hard Delete Expiry System
**read_first:**
- `backend/app/crud/jobs.py` — verify `hard_delete`, `soft_delete`, `expires_at` logic
- `backend/app/services/jobs.py` — verify expiry sweep job logic
- `backend/tests/test_expiry_sweep_integration.py` — verify integration tests
- `alembic/versions/0002_salary_normalization.py` — if relevant

**acceptance_criteria:**
- `expires_at` is set to `created_at + timedelta(days=14)` when job is created
- `hard_delete` function runs `DELETE FROM jobs WHERE expires_at < now()` (or status='expired')
- `soft_delete` sets status to something other than 'expired' (keeps record but marks inactive)
- Expiry sweep job (APScheduler or cron) runs periodically and hard-deletes expired jobs
- `backend/tests/test_expiry_sweep_integration.py` passes: `pytest backend/tests/test_expiry_sweep_integration.py -q`
- After 14 days from creation, job is automatically removed from `list_published` results

**action:**
- If `expires_at` not set on creation, add logic in job creation to set `expires_at = datetime.utcnow() + timedelta(days=14)`
- If `hard_delete`/`soft_delete` missing from CRUD, add per D-09
- If expiry sweep missing, add APScheduler job or cron job for periodic cleanup
- If tests failing, fix test logic or expiry implementation

### Task 7: Verify pt-BR Locale and Number Formatting
**read_first:**
- `backend/app/services/cities.py` — verify `resolve_city`, `canonical_to_slug`, `ALLOWED_CITIES`, `CITY_MAP`
- `frontend/lib/cities.ts` — verify city map, CITY_OPTIONS, `resolveCitySlugFromText`
- Any salary formatting utilities

**acceptance_criteria:**
- `backend/app/services/cities.py` has `ALLOWED_CITIES = {"São Paulo", "Rio de Janeiro", "Belo Horizonte", "Remoto"}` whitelist
- `resolve_city()` returns canonical city name or `None`/sets `needs_review` for cities outside whitelist
- `cities.ts` has `CITY_OPTIONS` with 4 cities and alphabetical pt-BR order: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré (contrato CITY-01)
- `resolveCitySlugFromText()` resolves user input to correct city slug/label
- Salary values stored as `DECIMAL(10,2)` or `NUMERIC(10,2)`; formatted as `R$ 2.500,00` in pt-BR
- Email validation via `email-validator` when storing contact_email

**action:**
- If city whitelist missing or incomplete, update `ALLOWED_CITIES` and `CITY_MAP`
- If city resolution not working, fix `resolve_city` and `resolveCitySlugFromText`
- If salary formatting missing, add number formatting to `R$ 2.500,00` (pt-BR locale)
- If email validation not present, add `email-validator` usage in Pydantic model or form handling

### Task 8: Verify Deploy Configuration (.env, Vercel, Railway/Render)
**read_first:**
- `.env.example` — verify all env vars: `DATABASE_URL`, `GROQ_API_KEY`, `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY`, `ADMIN_PASSWORD`, `JWT_SECRET`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_TURNSTILE_SITE_KEY`, `ALLOWED_ORIGINS`
- `vercel.json` — if exists, verify rewrite/redirect rules
- `render.yaml` or `railway.toml` — if exists, verify backend service config

**acceptance_criteria:**
- `.env.example` has all required vars documented (no real secrets, just keys/names)
- Frontend (Vercel) has `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_TURNSTILE_SITE_KEY` as public vars
- Backend (Railway/Render) has `DATABASE_URL` (Neon pooled), `GROQ_API_KEY`, `TURNSTILE_SECRET_KEY`, `ADMIN_PASSWORD` (bcrypt hash), `JWT_SECRET`, `ALLOWED_ORIGINS`
- No secrets committed to git (verified by `.gitignore` excluding `.env`)
- Deploy scripts work: `pnpm build` + `pnpm start` for frontend; `uvicorn app.main:app` or `gunicorn + uvicorn` for backend

**action:**
- If `.env.example` missing vars, add all listed above with descriptions (no real values)
- If env vars not matching stack, add/fix per requirements
- If `.gitignore` not excluding `.env`, add `/.env`
- If deploy scripts need updating, fix build/start commands

## Verification Criteria (Overall)
All tasks above must pass for Phase 1 to be verified. Additional gate checks:

- [ ] No subjective acceptance criteria (all checkable with grep, file read, test command, or CLI output)
- [ ] Every `<action>` contains concrete values (config keys, function signatures, SQL statements, class names, import paths, env vars)
- [ ] Dependencies correctly identified (tasks ordered so read_first files exist before execution)
- [ ] Waves assigned for parallel execution (Tasks 1-3 can run in parallel; Tasks 4-8 can run in parallel)
- [ ] must_haves derived from phase goal: all 8 must-have goals verified

## Plan Exit Criteria
Phase 1 passes verification when:
1. All 8 task acceptance criteria pass (verified via grep/file read/test command)
2. All 8 must-have goals are checked off
3. No BLOCKER issues in plan checker run
4. PLAN.md committed with `docs(01): plan phase 1 foundational infrastructure` commit message