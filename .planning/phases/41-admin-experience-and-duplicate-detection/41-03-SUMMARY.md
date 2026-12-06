---
phase: 41-admin-experience-and-duplicate-detection
plan: 03
subsystem: ui
tags: [nextjs, react, typescript, admin, duplicate-detection, review-queue]
requires:
  - phase: 41-02
    provides: Admin duplicate evidence/count backend contract and persisted review evidence
provides:
  - Typed admin duplicate evidence/count frontend contracts
  - Review queue duplicate/incomplete visibility with expandable evidence
  - Extraction summary duplicate flagged counter
affects: [admin-review, admin-extraction, phase-41-verification]
tech-stack:
  added: []
  patterns: [additive API typing, explainable admin review evidence, native details disclosure]
key-files:
  created: []
  modified:
    - frontend/lib/api.ts
    - frontend/components/admin/ReviewRow.tsx
    - frontend/app/admin/review/ReviewQueue.tsx
    - frontend/app/admin/paste/ExtractForm.tsx
key-decisions:
  - "Rendered duplicate evidence as informational UI only (badge/details/counters) while preserving existing Editar/Aprovar/Excluir actions."
  - "Mapped missing/matched field ids to pt-BR labels in ReviewRow and kept public candidate links only for published jobs."
patterns-established:
  - "Review evidence rendering: show reasons/missing fields for any needs_review item; show duplicate details only when duplicate evidence exists."
requirements-completed: [ADM-AI-08, ADM-AI-09]
duration: 4min
completed: 2026-12-06
---

# Phase 41 Plan 03: Admin Duplicate Review UI Summary

**Admin review and extraction screens now expose typed duplicate evidence, review reasons, and operational counters while keeping the existing individual approve/edit/delete flow.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-12-06T00:29:06-03:00
- **Completed:** 2026-12-06T00:33:09-03:00
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Added additive frontend admin contracts for duplicate candidates/evidence, review reasons/missing fields, admin list counts, and extraction duplicate counts.
- Updated ReviewRow to show `Duplicata exata`/`Possível duplicata`, `Motivo da revisão`, `Campos que precisam revisão`, and a collapsed duplicate-details block with matched fields, score, and candidate summaries.
- Updated ReviewQueue and ExtractForm to surface ADM-AI-09 operational visibility (pending/needs_review/duplicates/incomplete and extraction duplicate flagged count) without adding new screens or bulk actions.

## Task Commits

Each task was committed atomically:

1. **Task 1: Add typed duplicate evidence/count contracts to admin frontend API** - `ad9aa67` (feat)
2. **Task 2: Render duplicate evidence and counters in ReviewQueue/ReviewRow/ExtractForm** - `027c453` (feat)

## Files Created/Modified
- `frontend/lib/api.ts` - Additive admin review/evidence/count types for duplicate-aware UI.
- `frontend/components/admin/ReviewRow.tsx` - Duplicate badge, review reason/missing-fields block, and expandable candidate evidence.
- `frontend/app/admin/review/ReviewQueue.tsx` - Review summary counters and ADM-AI-09 counter-mapping note.
- `frontend/app/admin/paste/ExtractForm.tsx` - Extraction summary `Duplicatas sinalizadas` counter.

## Decisions Made
- Kept duplicate evidence informational and preserved the existing per-item admin actions (Editar/Aprovar/Excluir) with no merge/ignore/bulk behavior.
- Used native `<details>` for duplicate evidence and rendered all reason/candidate fields as React text nodes for safe, keyboard-accessible admin review.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- `npx tsc --noEmit --pretty false` and `npm run build` produced no warnings/errors; build completed successfully.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None.

## Threat Flags

None - no new network endpoints, auth paths, or trust-boundary changes were introduced. Public links are rendered only for published candidates using admin-provided data.

## Next Phase Readiness
- Phase 41 admin UI now consumes the Plan 02 duplicate evidence/count contract.
- Ready for phase verification/human UAT of duplicate review flow in the existing admin screens.

## Self-Check: PASSED

- FOUND: frontend/lib/api.ts
- FOUND: frontend/components/admin/ReviewRow.tsx
- FOUND: frontend/app/admin/review/ReviewQueue.tsx
- FOUND: frontend/app/admin/paste/ExtractForm.tsx
- FOUND: .planning/phases/41-admin-experience-and-duplicate-detection/41-03-SUMMARY.md
- FOUND commit: ad9aa67
- FOUND commit: 027c453

---
*Phase: 41-admin-experience-and-duplicate-detection*
*Completed: 2026-12-06*
