---
status: partial
phase: 37-admin-navigation-polish-and-regression-sweep
source: [37-VERIFICATION.md]
started: 2026-12-02T22:47:37Z
updated: 2026-12-02T22:47:37Z
---

## Current Test

[awaiting human testing]

## Tests

### 1. Desktop NAV-01 smoke on 4 admin routes (~1280px)
expected: On /admin/paste, /admin/review, /admin/social-posts, /admin/integracoes, "← Voltar para Painel admin" is visible above the h1, does not obscure primary actions, shows a visible focus ring on Tab, and activates to /admin.
result: [pending]

### 2. Mobile NAV-01 smoke on 4 admin routes (~390px)
expected: On the same 4 routes at mobile viewport, the back link is visible above h1, has comfortable tap target, no overlap with primary actions, visible keyboard focus, and navigates to /admin.
result: [pending]

### 3. Re-run env-blocked backend regression suites against a migrated test DB
expected: `cd backend && pytest tests/test_admin_jobs.py tests/test_extractor.py tests/test_extract_api.py -q` and `cd backend && pytest tests/test_social_draft_prefill.py tests/test_social_publish_pipeline.py -q` exit 0 on a DB with `jobs.social_prefill_failures` applied.
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
