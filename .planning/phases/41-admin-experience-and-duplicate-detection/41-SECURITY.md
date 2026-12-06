---
phase: 41
slug: admin-experience-and-duplicate-detection
status: verified
threats_open: 0
asvs_level: 1
created: 2026-12-06
---

# Phase 41 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| admin HTTP -> backend admin routes | Authenticated admin reads duplicate evidence/counts and review queue data | Admin JSON (review_evidence, counts, candidate metadata) |
| extraction runner -> database | Save-time duplicate lookup/persist writes review evidence from extracted candidate fields | Untrusted extracted text fields -> ORM queries / JSONB `jobs.review_evidence` |
| database -> admin UI JSON | Stored review evidence rendered in admin browser | Stored reasons/candidate titles/status/links (admin-only) |
| admin UI -> public site navigation | Duplicate candidate link may point to published public job page | Public `/job/{id}` URL only for published candidates |
| public API -> anonymous users | Public job payloads must never include review evidence or contact details | Public job DTO (no review_evidence/contact) |

---

## Threat Register

| Threat ID | Category | Component | Disposition | Mitigation | Status |
|-----------|----------|-----------|-------------|------------|--------|
| P01-T-41-01 | Information Disclosure | `backend/app/schemas/job.py` / admin responses | mitigate | `review_evidence`/`counts` added only to `JobAdmin`/`JobAdminListResponse`; `JobPublic` has no `review_evidence` (tests assert absence). | closed |
| P01-T-41-02 | Tampering | `backend/app/services/duplicate_detection.py` | mitigate | SQLAlchemy ORM filters/parameters only (`select/where/and_/or_/in_/func.lower`), no raw SQL interpolation; deterministic normalization (`_norm_*`, `normalize_phone`, `normalize_city`). | closed |
| P01-T-41-03 | Denial of Service | `find_duplicate_candidate` query path | mitigate | Bounded by 30-day lookback (`DUPLICATE_LOOKBACK_DAYS`), in-scope status/expiry filters, and cheap city/contact prefilters before scoring; no unbounded regex/full-table fuzzy scan. | closed |
| P01-T-41-04 | Elevation of Privilege | admin review surfaces | accept | No new admin endpoints/actions added; existing `require_admin` + admin-only schemas remain enforcement point. | closed |
| P02-T-41-01 | Information Disclosure | `backend/app/api/v1/admin.py` / `JobAdminListResponse` | mitigate | `/admin/jobs` requires `Depends(require_admin)` and returns admin-only payload with additive `counts`; `JobPublic` unchanged; admin tests cover non-exposure. | closed |
| P02-T-41-02 | Tampering | `backend/app/services/extraction/job_runner.py` duplicate persistence | mitigate | Deterministic detector output persisted via ORM/row dicts + `bulk_create_pending()`; no raw SQL from candidate content; transaction boundaries preserved. | closed |
| P02-T-41-03 | Denial of Service | save-time duplicate lookup | mitigate | Bounded detector reused only for kept inserted candidates (not merge-apply), inside per-batch DB flow; no extra LLM calls for duplicate check. | closed |
| P02-T-41-04 | Elevation of Privilege | admin actions | mitigate | Existing approve/update/delete handlers preserved; no new merge/ignore/bulk actions; admin auth (`require_admin`) unchanged. | closed |
| P03-T-41-01 | Information Disclosure | `frontend/components/admin/ReviewRow.tsx` candidate links/details | mitigate | Renders admin-fetched data only; public link shown only when candidate is published (`/job/{id}`); no evidence on public pages. | closed |
| P03-T-41-02 | Tampering / XSS | `frontend/components/admin/ReviewRow.tsx` evidence rendering | mitigate | Reason/candidate fields rendered as React text nodes; no `dangerouslySetInnerHTML`; native `<details>` disclosure. | closed |
| P03-T-41-04 | Elevation of Privilege | review actions (UI) | mitigate | Only existing `Editar`/`Aprovar`/`Excluir` actions kept; no bulk/merge/ignore controls. | closed |
| P03-T-41-03 | Denial of Service | `ReviewQueue` counters/render | accept | Minimal additive counters from existing API response; no polling loop; candidate list bounded (`slice(0,3)`). | closed |
| P04-T-41-04-01 | Tampering | `backend/app/services/duplicate_detection.py` evidence payload | mitigate | JSON-safe primitive payload (`str(job_id)`, ISO `created_at`, bounded fields) prevents JSONB persistence corruption/tampered object shapes. | closed |
| P04-T-41-04-02 | Information Disclosure | `jobs.review_evidence` / admin review payload | accept | No new exposed fields beyond Phase 41 admin-review metadata; public URL only for published candidates; admin-only surface. | closed |
| P04-T-41-04-03 | Denial of Service | extraction save path on duplicate case | mitigate | JSON-safe serialization removes JSONB save-path failure for duplicate cases; DB-backed regression tests added for exact/possible persistence. | closed |
| P04-T-41-04-04 | Repudiation | duplicate review evidence | accept | Evidence shape preserved (`kind/duplicate_type/score/matched_fields/reason/candidates`); fix is serialization/persistence safety only. | closed |

*Status: open | closed*
*Disposition: mitigate (implementation required) | accept (documented risk) | transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-41-01 | P01-T-41-04 | No new admin endpoints/actions were introduced in Phase 41; existing `require_admin` dependency and admin-only schema boundary remain the enforcement point. Residual risk is limited to pre-existing admin surface, not Phase 41 changes. | gsd-security-auditor | 2026-12-06 |
| AR-41-02 | P03-T-41-03 | Review queue counters/details are additive, rendered from existing admin API payload, with bounded candidate list (max 3) and no polling. DoS risk is negligible for admin-only UI. | gsd-security-auditor | 2026-12-06 |
| AR-41-03 | P04-T-41-04-02 | `review_evidence` contains only admin-review metadata already planned for Phase 41 (candidate summary + public URL only for published jobs). No public exposure; accepted as intended admin-only disclosure. | gsd-security-auditor | 2026-12-06 |
| AR-41-04 | P04-T-41-04-04 | Evidence shape is preserved and change is serialization safety only; no additional audit-signature mechanism was in scope. Repudiation residual risk accepted for this phase. | gsd-security-auditor | 2026-12-06 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-06 | 16 | 16 | 0 | gsd-security-auditor (subagent) + orchestrator |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-06
