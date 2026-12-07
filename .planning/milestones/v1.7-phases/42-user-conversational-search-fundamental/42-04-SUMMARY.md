---
phase: 42-user-conversational-search-fundamental
plan: 04
subsystem: frontend-chat
tags: [nextjs, typescript, react, chat-ui, two-bucket]
requires: [42-01, 42-03]
provides:
  - Additive `ChatMatchMetadata`, `ChatSearchMatchItem`, and bucketed `ChatSearchResults` in `frontend/lib/api.ts`
  - Bucketed state + deduplicated pagination in `ChatWidget.tsx` and `ChatThread.tsx`
  - Multi-city pt-BR interpretation in `ChatInterpretation.tsx`
  - Two-bucket sections (`Correspondências exatas` and `Aproximadas / dados não confirmados`) in `ChatResultsList.tsx`
  - Concise `reasons_ptbr` pills in `ChatResultItem.tsx`
affects: [43]
tech-stack:
  added: []
  patterns: [additive-ts-contracts, two-bucket-ui-rendering]
key-files:
  created: []
  modified:
    - frontend/lib/api.ts
    - frontend/components/board/chat/ChatWidget.tsx
    - frontend/components/board/chat/ChatThread.tsx
    - frontend/components/board/chat/ChatInterpretation.tsx
    - frontend/components/board/chat/ChatResultsList.tsx
    - frontend/components/board/chat/ChatResultItem.tsx
    - frontend/lib/chatApply.test.ts
key-decisions:
  - Kept `items`, `page`, `limit`, `total`, `canApplyChatToBoard`, and `JobDetailDialog` focus restoration intact
  - Rendered max 3 `reasons_ptbr` pills per card with zero percentage scores and zero contact info
metrics:
  completed: "2026-12-06"
  tests-passed: 8
---

# Phase 42 Plan 04: Frontend Chat Types & Two-Bucket UI Summary

Evolved the frontend chat types and components additively to surface Phase 42's pt-BR multi-city/multi-criteria interpretation and two-bucket results ("Correspondências exatas" and "Aproximadas / dados não confirmados").

## What Was Built
- **`frontend/lib/api.ts`**: Added `ChatMatchMetadata`, `ChatSearchMatchItem`, and optional `cities`/`criteria`/`exact_items`/`approximate_items`/`exact_total`/`approximate_total` fields.
- **`frontend/components/board/chat/ChatWidget.tsx` & `ChatThread.tsx`**: Wired `exactItems`, `approximateItems`, `exactTotal`, and `approximateTotal` state with `mergeUniqueMatchItems` deduplication on `handleLoadMore`.
- **`frontend/components/board/chat/ChatInterpretation.tsx`**: Formatted multi-city OR summaries (`"em Cidade A ou Cidade B"`) and array values legibly in pt-BR.
- **`frontend/components/board/chat/ChatResultsList.tsx` & `ChatResultItem.tsx`**: Rendered two accessible sections (`Correspondências exatas` and `Aproximadas / dados não confirmados`) and up to 3 `reasons_ptbr` badges per card without percentages or contact info.
- **`frontend/lib/chatApply.test.ts`**: Added compatibility test for additive `cities` and `criteria` fields.

## Verification
- `cd frontend; npx tsc --noEmit; npm run test:chat` → **8 passed in 8ms**, 0 TS errors.
- `cd frontend; npm run lint; npm run build` → **0 lint errors** (13 pre-existing warnings in unrelated admin/board files), production `next build` succeeded.
