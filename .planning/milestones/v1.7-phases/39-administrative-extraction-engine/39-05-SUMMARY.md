---
phase: 39-administrative-extraction-engine
plan: 05
subsystem: ui
tags: [nextjs, react, typescript, admin-ui, extraction, polling]
requires:
  - phase: 39-04
    provides: Async extraction job admin endpoints, batch/job status contract, cancel/retry actions
provides:
  - Typed frontend client for async extraction job create/status/cancel/retry endpoints
  - Admin paste UI that polls per-batch extraction progress and exposes cancel/retry controls
  - Cap-hit and discarded-item (reason + snippet) visibility for async extraction jobs
affects: [admin-paste, phase-39-verification]
tech-stack:
  added: []
  patterns: [2s polling only while extraction job is queued/running, 401 session-clear redirect on admin extraction actions]
key-files:
  created: []
  modified:
    - frontend/lib/api.ts
    - frontend/app/admin/paste/ExtractForm.tsx
key-decisions:
  - "Kept polling client-side at 2000ms and stopped on terminal job state/unmount to avoid fake progress and unnecessary requests."
  - "Rendered discarded evidence from job-level discarded_items (with batch index) so D-15/D-16 details remain visible without extra requests."
patterns-established:
  - "Async admin extraction UI pattern: create job -> poll job status -> render per-batch counters/errors -> cancel/retry via typed API client."
requirements-completed: [ADM-AI-01]
duration: 3min
completed: 2026-12-04
---

# Phase 39 Plan 05: Async Extraction Job Admin UI Summary

**Admin paste flow now creates async extraction jobs, polls per-batch status, and supports cancel/retry with cap and discarded-item evidence visibility.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-12-04T20:10:44Z
- **Completed:** 2026-12-04T20:13:31Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- Added typed `ExtractionJob`/`ExtractionBatch`/`ExtractionDiscardedItem` contracts and async extraction client functions (`create/get/cancel/retry`) using existing `ApiError` + Bearer auth patterns.
- Replaced the synchronous paste submit flow with async job creation and 2-second polling while jobs are queued/running, with terminal-state/unmount stop guards.
- Added per-batch operational UI: status labels, extracted/discarded/saved counters, pt-BR batch errors, failed-batch retry action, active-job cancel action, cap-hit warning/guidance, and discarded-item reason+snippet evidence.

## Task Commits

Each task was committed atomically:

1. **Task 1: Add typed extraction-job API client functions** - `6dada1e` (feat)
2. **Task 2: Replace synchronous paste flow with polling batch panel** - 6b3fa2f (feat)
3. **Cleanup: Remove unused sync extract client** - 18d8d8d (refactor)

## Files Created/Modified
- `frontend/lib/api.ts` - Adds async extraction job types and authenticated create/get/cancel/retry API client functions.
- `frontend/app/admin/paste/ExtractForm.tsx` - Polling admin extraction panel with per-batch status, cancel/retry controls, cap warning, and discarded-item details.

## Decisions Made
- Used client-side polling (2000ms) with ref/timer cleanup instead of fake progress indicators to reflect real backend batch counters.
- Kept 401 handling consistent with existing admin pages by clearing `nqu_admin_token` and redirecting to `/admin/login` with return path.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Used working ESLint command for verification**
- **Found during:** Task 1 (verification)
- **Issue:** Plan verification command used `npm run -s lint -- --file ...`, but this repo's ESLint config rejects `--file`.
- **Fix:** Verified with `npx eslint <file>` (and `npx tsc --noEmit`) for touched frontend files.
- **Files modified:** None
- **Verification:** ESLint passed for `lib/api.ts` and `app/admin/paste/ExtractForm.tsx`; TypeScript check passed.
- **Committed in:** N/A (no code change)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Verification-only adjustment; no scope creep and no product behavior change.

## Issues Encountered
- `next build` was not run as primary proof because production builds require `NEXT_PUBLIC_API_URL`; lint and TypeScript checks passed for the touched files.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None - UI is wired to the async extraction job endpoints and renders backend-provided job/batch/discarded fields.

## Threat Flags

None - all new extraction job requests keep `Authorization: Bearer` token handling, 401 redirects clear local admin token, polling stops on terminal/unmount, and UI renders structured text fields only.

## Next Phase Readiness
- Plan 39-05 delivers the admin UI for the async extraction control plane from 39-04.
- Manual smoke against a running backend/admin session can confirm polling/cancel/retry UX end-to-end.

## Self-Check: PASSED

- FOUND: `.planning/phases/39-administrative-extraction-engine/39-05-SUMMARY.md`
- FOUND: `6dada1e` (Task 1)
- FOUND: `6b3fa2f` (Task 2)

---
*Phase: 39-administrative-extraction-engine*
*Completed: 2026-12-04*

