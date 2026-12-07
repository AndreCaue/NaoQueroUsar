---
phase: 45
slug: auditoria-t-cnica-e-planejamento
status: draft
nyquist_compliant: false
wave_0_complete: true
created: 2026-12-07
---

# Phase 45 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Vitest (`frontend/vitest.config.ts`) + file/content verification |
| **Config file** | `frontend/vitest.config.ts` |
| **Quick run command** | `Test-Path docs/auditoria-v1.8.md` |
| **Full suite command** | `cd frontend && npm test` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Verify `docs/auditoria-v1.8.md` exists and contains required sections
- **After every plan wave:** Run `cd frontend && npm test` (confirming zero code regression: 11 files, 60 tests)
- **Before `$gsd-verify-work`:** Full suite must be green + `docs/auditoria-v1.8.md` complete
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 45-01-01 | 01 | 1 | AUDT-01 | T-45-01 | No secret/PII/token values from `.env` or production leaked into `docs/auditoria-v1.8.md` | file+content | `Test-Path docs/auditoria-v1.8.md` | ✅ | ⬜ pending |
| 45-01-02 | 01 | 1 | AUDT-02 | — | Public production URL only (`https://empreganoix.com.br/`) | file+content | `cd frontend && npm test` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| PageSpeed Insights Mobile & Desktop baseline (LCP, INP/TBT, CLS, FCP, TTFB, CrUX availability) | AUDT-02 | Unauthenticated PSI API v5 returns `429 Too Many Requests` without `PAGESPEED_API_KEY` | Run `https://pagespeed.web.dev/` for `https://empreganoix.com.br/` on Mobile & Desktop (or provide `PAGESPEED_API_KEY`) and record lab + CrUX metrics in `docs/auditoria-v1.8.md` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
