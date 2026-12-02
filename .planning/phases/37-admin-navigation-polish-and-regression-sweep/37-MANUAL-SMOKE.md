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
- **Automated regression sweep:** pending
- **Notes:**
