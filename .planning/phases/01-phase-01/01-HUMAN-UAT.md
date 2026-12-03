---
status: partial
phase: 01-phase-01
source: [01-VERIFICATION.md]
started: 2026-12-03T20:11:49-03:00
updated: 2026-12-03T20:11:49-03:00
---

## Current Test

[awaiting human testing]

## Tests

### 1. Dark-mode visual foundation
expected: Run frontend and confirm dark background/purple accents/readable contrast on initial load. Dark UI renders with `#0f0a1a` background and configured accent variables, no light-mode flash.
result: [pending]

### 2. Neon Postgres live connectivity
expected: Configure a real Neon `DATABASE_URL` and start backend/migrations. Async SQLAlchemy connects via `postgresql+asyncpg://` and Job operations work against Neon.
result: [pending]

### 3. Live Groq extraction
expected: Run extraction with a valid `GROQ_API_KEY`. Structured candidates are returned/validated; ambiguous cases become `needs_review` without unvalidated raw persistence.
result: [pending]

### 4. Browser Turnstile end-to-end
expected: Complete Turnstile in public reveal and admin login flows. Valid challenge allows action; invalid/expired/missing token blocks with pt-BR feedback.
result: [pending]

### 5. Public board responsive smoke
expected: Test mobile/desktop browse, filter, modal/detail, and contact reveal. Responsive UX works and contact is not exposed before verified reveal.
result: [pending]

## Summary

total: 5
passed: 0
issues: 0
pending: 5
skipped: 0
blocked: 0

## Gaps
