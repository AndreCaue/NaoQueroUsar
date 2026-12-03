---
phase: 37
slug: admin-navigation-polish-and-regression-sweep
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-02
---

# Phase 37 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Frontend: Vitest 2.1.9; Backend: pytest 9.1.1 + pytest-asyncio |
| **Config file** | Frontend: `frontend/vitest.config.ts`; Backend: `backend/pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `cd frontend && npm test -- lib/adminNavigation.contract.test.ts` |
| **Full suite command** | `cd frontend && npm test` and `cd backend && pytest` |
| **Estimated runtime** | ~30 seconds (targeted), ~120 seconds (full) |

---

## Sampling Rate

- **After every task commit:** Run the narrowest affected command (new NAV-01 contract test, or targeted existing pytest/vitest file).
- **After every plan wave:** Run frontend contract tests relevant to touched pages + targeted backend regression files for touched invariants.
- **Before `/gsd-verify-work`:** Targeted frontend+backend regression commands green; manual desktop/mobile smoke checklist completed.
- **Max feedback latency:** 30 seconds

---

## Per-task Verification Map

| task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 37-01-01 | 01 | 1 | NAV-01 | N/A | Fixed internal `href="/admin"` link, no `router.back()`/history dependency | static contract (vitest) | `cd frontend && npm test -- lib/adminNavigation.contract.test.ts` | ❌ W0 | ⬜ pending |
| 37-01-02 | 01 | 1 | NAV-01 | N/A | Link visible, keyboard/focus-visible, does not obscure actions on desktop/mobile | manual smoke | Manual checklist (desktop + mobile viewport) | ❌ W0 | ⬜ pending |
| 37-01-03 | 01 | 1 | CITY-01/CITY-03 | N/A | Existing 4-city contract and no-silent-coercion invariants remain intact | unit/contract (pytest+vitest) | `cd backend && pytest tests/test_city_contract_phase34.py -q` && `cd frontend && npm test -- lib/cities.test.ts lib/chatComposer.contract.test.ts` | ✅ | ⬜ pending |
| 37-01-04 | 01 | 1 | SALR-01/SALR-02 | N/A | Salary write boundaries unchanged: missing/blank/whitespace -> "A combinar"; explicit preserved; omitted not mutated | unit/API/integration (pytest) | `cd backend && pytest tests/test_admin_jobs.py tests/test_extractor.py tests/test_extract_api.py -q` | ✅ | ⬜ pending |
| 37-01-05 | 01 | 1 | SOCL-01/SOCL-02/SOCL-03 | N/A | Draft prefill idempotent, no overwrite edited/frozen/published, no auto-publish/dispatch, provider failures isolated | integration (pytest) | `cd backend && pytest tests/test_social_draft_prefill.py tests/test_social_publish_pipeline.py -q` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `frontend/lib/adminNavigation.contract.test.ts` — static contract for NAV-01 (4 pages, exact label "Voltar para Painel admin", `href="/admin"`, no `router.back`/`history.back`, focus-visible/muted link pattern)
- [ ] `.planning/phases/37-admin-navigation-polish-and-regression-sweep/37-MANUAL-SMOKE.md` — desktop/mobile smoke checklist for 4 admin screens

*Existing infrastructure covers city/salary/social regression commands; no framework install needed.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Back link visible and non-obstructive on desktop/mobile in 4 admin screens | NAV-01 | Visual layout/obstruction is fragile in static tests; Playwright not installed | Open `/admin/paste`, `/admin/review`, `/admin/social-posts`, `/admin/integracoes` on desktop and ~390px mobile viewport; confirm "Voltar para Painel admin" appears above h1, does not obscure primary actions, has visible keyboard focus, and navigates to `/admin`. |

*All other phase behaviors have automated verification or existing regression commands.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
