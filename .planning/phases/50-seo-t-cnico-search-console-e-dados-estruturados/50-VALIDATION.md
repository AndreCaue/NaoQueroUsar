---
phase: 50
slug: seo-t-cnico-search-console-e-dados-estruturados
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-14
---

# Phase 50 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Vitest `2.1.9` |
| **Config file** | `frontend/vitest.config.ts` |
| **Quick run command** | `cd frontend && npx vitest run lib/seo/` |
| **Full suite command** | `cd frontend && npm test` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd frontend && npx vitest run lib/seo/`
- **After every plan wave:** Run `cd frontend && npm test` (and `npm run build` / `npm run lint`)
- **Before `$gsd-verify-work`:** Full suite must be green + `next build` clean
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 50-01-01 | 01 | 1 | SEOO-01 | T-50-01 | `/admin` and `/admin/*` disallowed in `robots.ts`; `admin/layout.tsx` sets `noindex, nofollow` | unit | `cd frontend && npx vitest run lib/seo/seoRoutes.test.ts` | ❌ W0 | ⬜ pending |
| 50-01-02 | 01 | 1 | SEOO-01 | — | `sitemap.ts` paginates with `limit=50` and degrades gracefully to static routes on backend error/timeout | unit | `cd frontend && npx vitest run lib/seo/sitemapJobs.test.ts` | ❌ W0 | ⬜ pending |
| 50-01-03 | 01 | 1 | SEOO-01 | — | Home `generateMetadata` always sets `canonical: "/"` and `noindex, follow` on `?q=`/`?vaga=`; GSC verification wired | unit/contract | `cd frontend && npx vitest run lib/seo/metadataContract.test.ts` | ❌ W0 | ⬜ pending |
| 50-02-01 | 02 | 1 | SEOO-02 | T-50-02 | Conservative BRL `baseSalary` parser + `buildJobPostingJsonLd` (no contact PII, no fabricated fields, `<` escaped) | unit | `cd frontend && npx vitest run lib/seo/salaryParser.test.ts lib/seo/jobPosting.test.ts` | ❌ W0 | ⬜ pending |
| 50-02-02 | 02 | 2 | SEOO-02 | T-50-03 | `/vagas/[id]` validates UUID with `isUuid`, returns 404 on invalid/null, lets `BoardError` propagate, emits `JobPosting`, tracks `job_page` | unit/contract | `cd frontend && npx vitest run lib/seo/jobPageContract.test.ts` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `frontend/lib/seo/salaryParser.test.ts` — covers `SEOO-02` conservative `baseSalary` extraction
- [ ] `frontend/lib/seo/jobPosting.test.ts` — covers `SEOO-02` `JobPosting` JSON-LD rules (`D-05`..`D-08`)
- [ ] `frontend/lib/seo/sitemapJobs.test.ts` — covers `SEOO-01` pagination (`limit=50`) and graceful degradation (`D-10`)
- [ ] `frontend/lib/seo/seoRoutes.test.ts` — covers `robots.ts` and `sitemap.ts` output (`D-09`, `D-10`)
- [ ] `frontend/lib/seo/metadataContract.test.ts` — covers canonicals, `noindex` on `?q=`/`?vaga=`, admin `noindex`, GSC verification (`D-11`..`D-13`)
- [ ] `frontend/lib/seo/jobPageContract.test.ts` — covers `/vagas/[id]` 404/error/JSON-LD/analytics & `JobDetailDialog` link (`D-01`..`D-04`)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Google Rich Results Test validation on `/vagas/[id]` HTML | SEOO-02 | External Google validator | Deploy or tunnel `/vagas/[id]`, paste URL/HTML into Google Rich Results Test and confirm zero errors (only optional `hiringOrganization` notice when `company` is null) |
| Google Search Console ownership verification & sitemap submission | SEOO-01 | Requires live domain & Google account | Follow documented steps in `docs/analytics-setup.md` (Meta Tag via `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` or DNS TXT) and submit `/sitemap.xml` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
