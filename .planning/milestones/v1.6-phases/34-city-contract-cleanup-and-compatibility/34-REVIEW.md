---
phase: 34-city-contract-cleanup-and-compatibility
reviewed: 2026-11-29T13:02:34-03:00
depth: standard
files_reviewed: 28
files_reviewed_list:
  - backend/app/services/cities.py
  - backend/app/services/extraction/extractor.py
  - backend/app/schemas/job.py
  - backend/app/services/intent/mapper.py
  - backend/app/api/v1/public.py
  - backend/app/api/v1/admin.py
  - backend/app/crud/jobs.py
  - backend/tests/conftest.py
  - backend/tests/test_extractor.py
  - backend/tests/test_extraction_core.py
  - backend/tests/test_intent_mapper.py
  - backend/tests/test_public_api.py
  - backend/tests/test_public_search.py
  - backend/tests/test_admin_jobs.py
  - backend/tests/test_admin_expire.py
  - backend/scripts/seed.py
  - backend/scripts/seed_dev.py
  - backend/tests/test_city_contract_phase34.py
  - frontend/lib/cities.ts
  - frontend/lib/filters.ts
  - frontend/app/(public)/page.tsx
  - frontend/components/board/BoardToolbar.tsx
  - frontend/components/admin/CityChips.tsx
  - frontend/lib/cities.test.ts
  - frontend/lib/chatApply.test.ts
  - frontend/lib/filters.test.ts
  - backend/alembic/versions/0009_city_whitelist_cleanup_34.py
  - backend/tests/test_city_cleanup_migration_phase34.py
findings:
  critical: 0
  warning: 1
  info: 3
  total: 4
status: issues_found
---

# Phase 34: Code Review Report

**Reviewed:** 2026-11-29T13:02:34-03:00
**Depth:** standard
**Files Reviewed:** 28
**Status:** issues_found

## Summary

Reviewed the Phase 34 city-contract cleanup/compatibility scope: shared city whitelist resolution, extraction normalization/classification, intent mapping, public/admin API guards, CRUD/query behavior, frontend city/filter UI, Alembic cleanup migration, and the associated backend/frontend tests. The 4-city whitelist contract is mostly consistent and guarded by parity tests. No critical correctness or security vulnerabilities were identified in the reviewed files. One warning was found where an admin approval error message contradicts actual blocking behavior, plus three maintainability/info items.

## Warnings

### WR-01: Instagram invalid-image approval error message contradicts blocking behavior

**File:** `backend/app/api/v1/admin.py:179-200`
**Issue:** When an Instagram draft exists and `publish_enabled` is true, the endpoint validates the IG media before site approval. If the image is invalid/unavailable, it raises `HTTP 422` at lines 187-195 before `approve_job` is called (line 202). That blocks the site approval flow. The returned detail, however, states `"O Facebook e o site não são bloqueados."`, which is factually incorrect and can mislead the admin into expecting site publication to proceed.
**Fix:**
```python
        ig_media = await prepare_instagram_media(session, job_id, settings=settings)
        if not ig_media.validation.valid:
            raise HTTPException(
                status_code=422,
                detail=(
                    "A imagem do Instagram é inválida ou não está disponível. "
                    "Corrija ou desative a publicação no Instagram desta vaga para aprovar. "
                    "A aprovação do site fica bloqueada enquanto a publicação no Instagram estiver ativa com mídia inválida."
                ),
            )
```

If the intended product behavior is to *not* block site approval, the fix should instead move/reshape this validation so site approval can commit independently; in that case, update the flow, not just the message.

## Info

### IN-01: Unused import in CRUD module

**File:** `backend/app/crud/jobs.py:12`
**Issue:** `canonical_to_slug` is imported from `app.services.cities` but never used in the module. Dead imports add noise and can hide real dependency drift.
**Fix:**
```python
from app.services.cities import ACTIVE_CITY_SLUG_ORDER
```

### IN-02: Unused `availableCities` prop in BoardToolbar

**File:** `frontend/components/board/BoardToolbar.tsx:15,30`
**Issue:** `BoardToolbarProps` declares `availableCities`, and the component destructures it as `_availableCities` but never uses it. The component always renders the full `CITY_OPTIONS` list. This is harmless at runtime but creates dead API surface and can confuse future maintainers about whether the backend-provided city list is intended to drive the UI.
**Fix:**
```ts
interface BoardToolbarProps {
  filters: Filters;
  total: number;
}

export function BoardToolbar({
  filters,
  total,
}: BoardToolbarProps) {
```

Alternatively, if the prop is intentionally reserved for future behavior, document that intent explicitly and add a lint-safe comment at the usage site.

### IN-03: City contract duplicated across backend/frontend modules

**File:** `backend/app/services/cities.py:12-42`, `backend/app/services/extraction/extractor.py:57-92`, `backend/app/services/intent/mapper.py:34-57`, `frontend/lib/cities.ts:8-61`
**Issue:** The 4-city whitelist, aliases/variants, remote markers, and supported-city display strings are duplicated across several modules. Phase 34 parity tests (`backend/tests/test_city_contract_phase34.py`) reduce regression risk, but duplication still makes future city-contract changes easy to apply incompletely.
**Fix:** Consider centralizing canonical city data/derivations where practical (e.g., shared backend constants/helpers and a frontend contract generated or explicitly mirrored from a single documented source). At minimum, keep a short "city contract source of truth" comment in each duplicate location pointing to `backend/app/services/cities.py` and the parity test.

---

_Reviewed: 2026-11-29T13:02:34-03:00_
_Reviewer: OpenCode (gsd-code-reviewer)_
_Depth: standard_
