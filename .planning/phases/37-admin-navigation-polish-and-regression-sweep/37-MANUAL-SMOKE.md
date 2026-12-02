# Phase 37 Manual Smoke Checklist

**Phase:** 37 - Admin Navigation Polish and Regression Sweep
**Requirements:** NAV-01 (+ v1.6 regression smoke)
**Status:** pending

## Desktop Smoke (~1280px)

- [ ] /admin/paste — "← Voltar para Painel admin" visible above h1, does not obscure primary actions, keyboard Tab focus shows visible ring, activation navigates to /admin.
- [ ] /admin/review — "← Voltar para Painel admin" visible above h1, does not obscure primary actions, keyboard Tab focus shows visible ring, activation navigates to /admin.
- [ ] /admin/social-posts — "← Voltar para Painel admin" visible above h1, does not obscure primary actions, keyboard Tab focus shows visible ring, activation navigates to /admin.
- [ ] /admin/integracoes — "← Voltar para Painel admin" visible above h1, does not obscure primary actions, keyboard Tab focus shows visible ring, activation navigates to /admin.

## Mobile Smoke (~390px viewport)

- [ ] /admin/paste — "← Voltar para Painel admin" visible above h1, no overlap with primary actions, tap target comfortable (min 44px), keyboard focus visible, navigates to /admin.
- [ ] /admin/review — "← Voltar para Painel admin" visible above h1, no overlap with primary actions, tap target comfortable (min 44px), keyboard focus visible, navigates to /admin.
- [ ] /admin/social-posts — "← Voltar para Painel admin" visible above h1, no overlap with primary actions, tap target comfortable (min 44px), keyboard focus visible, navigates to /admin.
- [ ] /admin/integracoes — "← Voltar para Painel admin" visible above h1, no overlap with primary actions, tap target comfortable (min 44px), keyboard focus visible, navigates to /admin.

## v1.6 Regression Spot Checks

- [ ] City contract: active admin/public flows expose only Santa Bárbara d'Oeste, Americana, Sumaré, Nova Odessa; no old-city drift in active runtime UI/contracts.
- [ ] Salary: touched admin/extraction flows still normalize missing/blank/whitespace to "A combinar"; explicit non-empty salary preserved.
- [ ] Social drafts: prefill remains idempotent, no auto-publish/dispatch, no overwrite of admin-edited/frozen/published drafts; FB/IG readiness independent.

## Targeted Automated Commands (authoritative for stable invariants)

```bash
cd frontend && npm test -- lib/adminNavigation.contract.test.ts
cd backend && pytest tests/test_city_contract_phase34.py -q
cd frontend && npm test -- lib/cities.test.ts lib/chatComposer.contract.test.ts
cd backend && pytest tests/test_admin_jobs.py tests/test_extractor.py tests/test_extract_api.py -q
cd backend && pytest tests/test_social_draft_prefill.py tests/test_social_publish_pipeline.py -q
```

## Result

- **Desktop:** pending
- **Mobile:** pending
- **Automated regression sweep:** blocked (environment schema drift) — see Notes
- **Notes:** Automated sweep run 2026-12-02. Passed: `cd frontend && npm test -- lib/adminNavigation.contract.test.ts` (10/10); `cd backend && pytest tests/test_city_contract_phase34.py -q` (4/4); `cd frontend && npm test -- lib/cities.test.ts lib/chatComposer.contract.test.ts` (9/9). Blocked by local test DB schema missing `jobs.social_prefill_failures` (env issue, not Phase 37 regression): `cd backend && pytest tests/test_admin_jobs.py tests/test_extractor.py tests/test_extract_api.py -q` → 77 passed, 34 failed/errors with `UndefinedColumnError: column jobs.social_prefill_failures does not exist`; `cd backend && pytest tests/test_social_draft_prefill.py tests/test_social_publish_pipeline.py -q` → 11 passed, 6 errors with same schema error. D-07 active-path old-city scan (frontend/app, frontend/components, frontend/lib, backend/app, backend/tests; excluding .planning/milestones): found legal jurisdiction text in `frontend/app/(public)/termos-de-uso/page.tsx` ("São Paulo" in foro text, not city contract), stale doc example in `frontend/lib/api.ts` comment (`city=sao-paulo`), comment in `backend/app/services/extraction/extractor.py`, and old-city tokens in guard/legacy test fixtures; no confirmed runtime contract leak. No code fixes applied outside plan scope.
