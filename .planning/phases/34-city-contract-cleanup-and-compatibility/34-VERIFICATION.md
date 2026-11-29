---
phase: 34-city-contract-cleanup-and-compatibility
verified: 2026-11-29T13:08:52-03:00
status: gaps_found
score: 3/4 must-haves verified
overrides_applied: 0
gaps:
  - truth: "Admin extraction/review and public/chat flows only accept or present Santa Bárbara d'Oeste, Americana, Sumaré, Nova Odessa as valid cities."
    status: failed
    reason: "Backend/admin/extraction/intent enforcement is aligned to the 4-city contract, but the public chat composer still presents unsupported city examples/placeholders (São Paulo, BH, remoto)."
    artifacts:
      - path: "frontend/components/board/chat/ChatComposer.tsx"
        issue: "Placeholder and quick suggestions include unsupported cities/modalities: 'Dev pleno em São Paulo', 'Frontend React remoto', 'Analista de dados em BH ou remoto', and placeholder text mentions 'remoto'."
    missing:
      - "Replace ChatComposer placeholder and CHAT_SUGGESTIONS with 4-city-compliant examples (Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré) and remove Remoto/BH/São Paulo as supported-looking examples."
      - "If Remoto is mentioned, it must be clearly framed as outside regional coverage, not suggested as a valid city filter example."
human_verification:
  - test: "Execute CITY-02 cleanup migration in target environment and capture real evidence"
    expected: "Running `cd backend && alembic upgrade head` in the target environment produces `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]` logs showing remaining_outside_whitelist=0, and `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md` is updated with real timestamp/environment/counts."
    why_human: "The migration and evidence template exist in-repo and were verified by DB integration test, but the actual target-environment execution/evidence fill is an operational step not performed in this verification."
---

# Phase 34: City Contract, Cleanup, and Compatibility Verification Report

**Phase Goal:** The platform enforces the new 4-city regional whitelist consistently and existing out-of-whitelist jobs are removed safely
**Verified:** 2026-11-29T13:08:52-03:00
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Admin extraction/review and public/chat flows only accept or present `Santa Bárbara d'Oeste`, `Americana`, `Sumaré`, `Nova Odessa` as valid cities. | ✗ FAILED | Backend contract enforced in `backend/app/services/cities.py` (4 aliases/slugs, fixed order, no SBO/remoto/legacy capitals), `backend/app/services/extraction/extractor.py` (`ALLOWED_CITIES` only 4, remote/out-of-whitelist -> needs_review reasons), `backend/app/services/intent/mapper.py` (4-city patterns, remote ignored as city filter), `backend/app/schemas/job.py` and `backend/app/api/v1/admin.py` (exact 4-city pt-BR validation message), `backend/app/api/v1/public.py` chat guidance lists only 4 cities and states Remoto outside coverage. Frontend public/admin filters use `CITY_OPTIONS` fixed to 4 cities (`frontend/lib/cities.ts`, `BoardToolbar.tsx`, `CityChips.tsx`). **Gap:** `frontend/components/board/chat/ChatComposer.tsx` still suggests/presents unsupported examples: "Dev pleno em São Paulo", "Frontend React remoto", "Analista de dados em BH ou remoto", placeholder includes "remoto". |
| 2 | A city outside the whitelist is rejected with clear pt-BR validation/review feedback and is never silently coerced into a whitelisted city. | ✓ VERIFIED | `resolve_city` returns None for old/SBO/remoto (`cities.py`). Extractor `_process_row` keeps raw city, sets `needs_review` with exact pt-BR reasons for Remoto-outside-coverage and out-of-whitelist (`extractor.py:316-329`). Intent mapper does not apply remote as city and returns clear reason codes/messages (`mapper.py:119-138,387-396,511-526`). Admin invalid city returns 422 with "Cidade inválida. Use uma das cidades suportadas: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré." (`admin.py:100-103`, `schemas/job.py:173`). `test_city_contract_phase34.py` and `tests/test_extractor.py`/intent/public/admin tests passed in targeted runs. |
| 3 | Jobs previously stored outside the new whitelist are absent from the database after a deterministic cleanup, with auditable pre/post counts and FK/cascade-safe execution. | ? UNCERTAIN | Deterministic migration exists: `backend/alembic/versions/0009_city_whitelist_cleanup_34.py` logs `[CITY-34 CLEANUP PRE/POST]`, inventories by city/status, Remoto count, social_posts/social_media_assets impact, notes `social_post_logs` cascade, deletes `DELETE FROM jobs WHERE city NOT IN ('Americana', 'Nova Odessa', 'Santa Bárbara d''Oeste', 'Sumaré')`, downgrade is irreversible `pass`. Evidence artifact exists with required sections: `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md`, but real run values are `PENDENTE`. `backend/tests/test_city_cleanup_migration_phase34.py` passed (2 tests), proving delete logic on test DB removes out-of-whitelist across statuses and preserves whitelisted rows. Actual target DB cleanup not evidenced. |
| 4 | Automated tests and fixtures covering city normalization, filters, intent/chat, and extraction reflect only the 4-city whitelist. | ✓ VERIFIED | Targeted backend tests passed: `test_city_contract_phase34.py`, `test_city_cleanup_migration_phase34.py` (6 passed). 34-02 targeted suite passed: `153 passed in 289.75s` (`tests/test_extractor.py tests/test_extraction_core.py tests/test_intent_mapper.py tests/test_public_api.py tests/test_public_search.py tests/test_admin_jobs.py tests/test_city_contract_phase34.py`). Frontend tests passed: `lib/cities.test.ts`, `lib/filters.test.ts` (11 passed). Parity guard covers resolver/extractor/intent; fixtures/seeds updated per summaries and spot checks show 4-city values. |

**Score:** 3/4 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/services/cities.py` | Canonical 4-city whitelist/aliases/slugs/order | ✓ VERIFIED | Exact 4 slugs/order; no sbo/remoto/legacy capital aliases; `resolve_city` whitelist-only. |
| `backend/app/services/extraction/extractor.py` | Extraction normalization + needs_review reasons, no coercion | ✓ VERIFIED | `ALLOWED_CITIES` only 4; remote/out-of-whitelist produce pt-BR needs_review reasons; raw city retained. |
| `backend/app/services/intent/mapper.py` | Intent maps only 4 cities; Remoto not applied as city | ✓ VERIFIED | 4-city patterns; remote detected as outside coverage; no Remoto-as-city mapping. Minor stale dead branch `if applied_city == "Remoto"` remains harmless. |
| `backend/app/schemas/job.py` | 4-city pt-BR validation message | ✓ VERIFIED | Exact message present. |
| `backend/app/api/v1/public.py` | Public/chat guidance 4-city contract, old URL ignored | ✓ VERIFIED | Guidance lists 4 cities and Remoto outside coverage; `resolve_city` used so unknown ignored. |
| `backend/app/api/v1/admin.py` | Admin invalid city 422 4-city pt-BR message | ✓ VERIFIED | 422 detail matches required message. |
| `backend/tests/test_city_contract_phase34.py` | Parity guard for 4-city contract | ✓ VERIFIED | Exists, passed. |
| `frontend/lib/cities.ts` | 4-city options/order/aliases/slugs | ✓ VERIFIED | `CitySlug` union and `CITY_OPTIONS` match 4-city pt-BR alpha order. |
| `frontend/lib/filters.ts` | Unknown/old city URL slugs parse to null | ✓ VERIFIED | `parseCitySlug` accepts only `CITY_OPTIONS` slugs; tests pass. |
| `frontend/components/board/BoardToolbar.tsx` | Fixed 4-city chips from `CITY_OPTIONS` | ✓ VERIFIED | Renders `CITY_OPTIONS.map(...)`; no availability hiding. |
| `frontend/components/admin/CityChips.tsx` | Fixed 4-city chips from `CITY_OPTIONS` | ✓ VERIFIED | Uses shared `CITY_OPTIONS`. |
| `frontend/components/board/chat/ChatComposer.tsx` | Public chat copy/examples aligned to 4-city contract | ✗ STUB/DRIFT | Contains stale São Paulo/BH/remoto suggestions and placeholder. |
| `backend/alembic/versions/0009_city_whitelist_cleanup_34.py` | Deterministic cleanup migration | ✓ VERIFIED | Has whitelist, PRE/POST markers, FK inventory, deterministic DELETE, irreversible downgrade. |
| `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md` | Auditable pre/post evidence | ⚠️ PARTIAL | Required sections exist; real run counts/timestamp/env are PENDENTE. |
| `backend/tests/test_city_cleanup_migration_phase34.py` | Cleanup behavior/counts verification | ✓ VERIFIED | Exists, passed. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `backend/app/services/cities.py` | `backend/app/api/v1/admin.py` | `resolve_city` for filter/validation | ✓ WIRED | `admin.py` imports and uses `resolve_city`, returns 4-city 422. |
| `backend/app/services/extraction/extractor.py` | 4-city contract | `ALLOWED_CITIES`/normalize/reasons | ✓ WIRED | Extractor enforces same 4-city set and pt-BR reasons. |
| `backend/app/services/intent/mapper.py` | `backend/app/services/cities.py` | `resolve_city` + 4-city detection | ✓ WIRED | Imports `resolve_city`; applies only 4-city whitelist. |
| `frontend/lib/cities.ts` | `frontend/components/board/BoardToolbar.tsx` | `CITY_OPTIONS` render | ✓ WIRED | Toolbar maps `CITY_OPTIONS`. |
| `frontend/lib/filters.ts` | `frontend/app/(public)/page.tsx` | `normalizeFilters`/unknown slug ignored | ✓ WIRED | Page normalizes filters; old slugs become null; board renders normally. |
| `backend/alembic/versions/0009_city_whitelist_cleanup_34.py` | `jobs` table cleanup | `DELETE FROM jobs WHERE city NOT IN (...)` | ✓ WIRED | Deterministic SQL present; test mirrors same delete. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `frontend/components/board/BoardToolbar.tsx` | `CITY_OPTIONS` chips | `frontend/lib/cities.ts` constant | Yes (static contract data by design) | ✓ FLOWING |
| `frontend/components/admin/CityChips.tsx` | `CITY_OPTIONS` chips | `frontend/lib/cities.ts` constant | Yes (static contract data by design) | ✓ FLOWING |
| `backend/app/crud/jobs.py:list_active_cities` | active city slugs | `ACTIVE_CITY_SLUG_ORDER` constant | Yes (fixed 4-city contract, per D-13) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Phase 34 parity/cleanup backend tests | `cd backend && python -m pytest tests/test_city_contract_phase34.py tests/test_city_cleanup_migration_phase34.py -q` | `6 passed` | ✓ PASS |
| Frontend cities/filters tests | `cd frontend && npm test -- --run lib/cities.test.ts lib/filters.test.ts` | `2 files passed, 11 tests passed` | ✓ PASS |
| 34-02 targeted backend suite | `cd backend && python -m pytest tests/test_extractor.py tests/test_extraction_core.py tests/test_intent_mapper.py tests/test_public_api.py tests/test_public_search.py tests/test_admin_jobs.py tests/test_city_contract_phase34.py -q` | `153 passed in 289.75s (0:04:49)` | ✓ PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| CITY-01 | 34-01, 34-02, 34-03 | Whitelist de cidades restrita a Santa Bárbara d'Oeste, Americana, Sumaré, Nova Odessa em toda a stack (canônico backend, extração/normalização, validação admin/schemas, opções/filtros frontend, intent/chat e testes/fixtures afetados). | ✗ BLOCKED | Core/backend/frontend contract and tests mostly aligned; public chat composer still presents unsupported city examples (`ChatComposer.tsx`), so "toda a stack" / chat presentation is not fully clean. |
| CITY-02 | 34-04 | Vagas existentes fora da nova whitelist são removidas pelo caminho mais simples e seguro (operação determinística, com awareness de FKs/cascatas), com evidência auditável de contagem/critério. | ? NEEDS HUMAN | Deterministic Alembic migration, FK impact logging, and test exist; `34-CLEANUP-EVIDENCE.md` exists but real-run pre/post counts/timestamp/environment remain PENDENTE. |
| CITY-03 | 34-01, 34-02, 34-03 | Cidade fora da whitelist não é coercida silenciosamente; extração/admin retorna estado de revisão/erro de validação claro em pt-BR conforme o fluxo. | ✓ SATISFIED | Extractor needs_review reasons, intent ignores remote/out-of-whitelist with clear reasons, admin/schemas return explicit pt-BR 4-city validation message. |

**Orphaned requirements check:** REQUIREMENTS.md traceability maps CITY-01/02/03 to Phase 34; all three appear in plan frontmatter. No orphaned Phase 34 requirements.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/components/board/chat/ChatComposer.tsx` | 6-9,83 | Stale city/modality examples (`São Paulo`, `BH`, `remoto`) | ⚠️ Warning | Public chat UI suggests unsupported cities/modalities, conflicting with 4-city contract presentation. |
| `backend/app/services/intent/mapper.py` | 421 | Dead/stale branch `if applied_city == "Remoto"` | ℹ️ Info | Harmless today because Remoto cannot be applied; indicates leftover legacy assumption. |
| `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md` | multiple | `PENDENTE` placeholders | ⚠️ Warning | Audit artifact exists but lacks real execution evidence required by CITY-02 operational closure. |

### Human Verification Required

### 1. Run CITY-02 cleanup in target environment

**Test:** In the target environment, run `cd backend && alembic upgrade head` (after backup/safety checks per ops policy). Capture `[CITY-34 CLEANUP PRE]` and `[CITY-34 CLEANUP POST]` output and update `34-CLEANUP-EVIDENCE.md` with real timestamp/environment/counts.
**Expected:** Migration completes; post-cleanup reports `remaining_outside_whitelist=0` and empty remaining distinct outside-whitelist cities; evidence file contains real pre/post numbers.
**Why human:** Requires target DB/environment access and operational execution; verifier can only confirm migration/test artifacts in repo.

### Gaps Summary

The 4-city contract is largely implemented across backend canonical services, extraction, intent, schemas, public/admin APIs, frontend filters/components, and automated tests. Two gaps block full goal closure: (1) the public chat composer still presents unsupported example cities/modalities (`São Paulo`, `BH`, `remoto`), which conflicts with the phase goal's "only accept or present..." contract; and (2) CITY-02's deterministic cleanup migration and evidence template exist and pass test-DB validation, but the real target-environment execution evidence in `34-CLEANUP-EVIDENCE.md` is still pending.

---

_Verified: 2026-11-29T13:08:52-03:00_
_Verifier: OpenCode (gsd-verifier)_
