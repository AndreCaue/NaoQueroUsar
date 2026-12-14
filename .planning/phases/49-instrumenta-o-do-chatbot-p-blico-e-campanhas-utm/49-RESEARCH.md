# Phase 49: Instrumentação do Chatbot Público e Campanhas UTM - Research

**Researched:** 2026-12-12
**Status:** Complete

## 1. Codebase Audit for Phase 49

### 1.1 Existing Analytics Layer (`frontend/lib/analytics/`)
- `types.ts`: Already declares initial interfaces for `ChatbotOpenParams`, `ChatbotMessageSentParams`, `ChatbotResultsReturnedParams`, `ChatbotJobClickParams`, `ChatbotNoResultsParams`, and `ChatbotErrorParams`. Needs extension to match Phase 49 decisions (`D-01` through `D-08`) and addition of `chatbot_apply_to_board`.
- `service.ts`: Central `AnalyticsService.trackEvent(eventName, params)` sanitizes all parameters via `sanitizeEventParams()`, checks `isAnalyticsEnabled()`, `isInternalTraffic()`, and `getStoredConsent() === "granted"` before pushing to `window.dataLayer`.
- `sanitizer.ts`: Enforces 100-character limit (`MAX_GA4_PARAM_LENGTH`), strips emails, BR phones, CPF/CNPJ, JWTs, bearer tokens, and sensitive query params.
- `provider.tsx`: Client Component mounted in `app/layout.tsx`. Handles Consent Mode v2 default signals, GTM loader, and SPA `trackPageView` via `usePathname()` and `useSearchParams()`. Ideal place for passive UTM ingestion (`D-10`, `D-16`).
- `viewDeduplication.ts`: Exports `JobViewSourceType = "modal_card" | "deep_link"` and `trackJobViewOnce()`. Needs `"chatbot"` added to `JobViewSourceType` (`D-06`).
- `internalTraffic.ts`: Excludes `/admin*` routes, authenticated admin sessions (`TOKEN_KEY` in `localStorage`), `navigator.webdriver`, `localhost`, and Vercel preview URLs.

### 1.2 Public Chatbot Components (`frontend/components/board/chat/`)
- `ChatWidget.tsx`: Central state orchestrator for the public search chat.
  - Controls `isOpen` state, `turns` array (`ChatTurn[]`), `activeCriteria`, `lastResponse`, `selectedJob`.
  - Executes `chatSearch()` in three flows:
    1. `runSend(message)` — initial user message or retry (`handleRetry`).
    2. `handleLoadMore()` — pagination (`page + 1`).
    3. `runCriteriaAction(nextCriteria, label)` — chip removal (`handleRemoveFilterChip`) or relaxation click (`handleApplyRelaxation`).
  - `handleApplyToBoard()` — converts `lastResponse.interpretation.applied_params` to board filters via `appliedParamsToBoardFilters()` and navigates using `buildBoardHref()` + `router.replace(href, { scroll: false })`.
  - `handleOpenDetail(job, trigger)` & `handleOpenDetailById(jobId, trigger)` — sets `selectedJob` and calls `syncVagaParam(job.id)`, rendering `<JobDetailDialog job={selectedJob} open onClose={handleCloseDetail} />`. Currently omits `sourceType="chatbot"`.
- `ChatLauncher.tsx`: Floating button calling `onOpen`.
- `ChatPanel.tsx`: Modal/drawer panel with `open` prop.
- `ChatThread.tsx` & `ChatResultsList.tsx`: Render `exactItems` (`match.bucket === "exact"`), `approximateItems` (`match.bucket === "approximate"`), `alternatives` (`match.bucket === "alternative"`), fallback `items`, and `comparison.items`.
- `ChatResultItem.tsx`: Receives `job: JobPublic`, `match?: ChatMatchMetadata`, and `onOpen: (job: JobPublic, trigger?: HTMLElement | null) => void`.

### 1.3 API Error Handling (`frontend/lib/api.ts`)
- `chatSearch()` throws `ApiError(message, status)`:
  - `status === 0` when `fetch` rejects (timeout/abort or network error). Timeout messages contain `"demorou"`.
  - `status > 0` for non-OK HTTP responses (e.g., `429`, `500`, `422`).
- When chat is disabled on the backend, `chatSearch()` returns a 200 response with `interpretation.meta.degradation_reason === "chat_disabled"` (detected by `isChatDisabledResponse(response)`).

### 1.4 Admin Chatbot Isolation (`frontend/app/admin/`)
- Admin extraction (`ExtractForm.tsx` under `/admin/paste`) and review (`ReviewQueue.tsx` under `/admin/review`) are completely separate from `frontend/components/board/chat/`.
- `AnalyticsProvider` disables GTM and route tracking on `/admin*`, and `isInternalTraffic()` blocks all `trackEvent()` calls on `/admin*` or when `TOKEN_KEY` is present.

### 1.5 Internal Links & Clean URLs
- `buildBoardHref()` in `frontend/lib/filters.ts` constructs clean `/?...` URLs from board filter state only, without reading or forwarding `utm_*` parameters.
- `syncVagaParam()` in `ChatWidget.tsx` only toggles `vaga` on `window.location.search` via `replaceState`.

## 2. Implementation Decisions & Technical Design

### 2.1 Chatbot Events & Contracts (`CHAT-01`)
1. `chatbot_open`: Triggered in `ChatWidget` via `useEffect` watching `prevIsOpenRef` when `isOpen` transitions `false -> true`, with `{ trigger_location: "floating_launcher" }`.
2. `chatbot_message_sent`: Triggered before `chatSearch()` in `runSend` (`action_type: "new_message"` or `"retry"`), `handleLoadMore` (`"load_more"`), and `runCriteriaAction` (`"apply_criteria"`). Params: `message_length`, `turn_number`, `has_active_filters`, `action_type`. Zero message text.
3. `chatbot_results_returned`: Triggered after non-disabled `chatSearch()` succeeds, measuring `response_time_ms = Math.round(performance.now() - startMs)`. Params: `results_count`, `exact_count`, `approximate_count`, `response_time_ms`.
4. `chatbot_no_results`: Triggered when `(response.results.total ?? 0) === 0` (and not disabled). Params: `has_relaxations`, `has_alternatives`. Zero prompt text.
5. `chatbot_error`: Triggered on `isChatDisabledResponse` (`error_code: "disabled"`, `stage: "request"`) or `catch` block (`"timeout"`/`"network_error"` with `stage: "network"`, `String(err.status)` with `stage: "request"`, or `"unknown"` with `stage: "parsing"`). Includes `response_time_ms`. Zero free-text error messages.
6. `chatbot_job_click`: Triggered in `ChatWidget.handleOpenDetail` / `handleOpenDetailById` with `{ job_id, job_title, city: cityLabel(job.city), match_bucket }`. `ChatResultItem` forwards `match?.bucket` (or `"alternative"` in alternatives list) to `onOpen`.
7. `chatbot_apply_to_board`: Triggered in `ChatWidget.handleApplyToBoard` with `{ applied_filters_count }`.
8. `job_view`: `JobDetailDialog` receives `sourceType="chatbot"` when opened from `ChatWidget`.

### 2.2 UTM Attribution & Sanitization (`CHAT-02`)
- Module `frontend/lib/analytics/utm.ts`:
  - Key: `nqu_utm_params` in `window.sessionStorage`.
  - Allowed keys: `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`.
  - Normalization: `trim().toLowerCase()` (`D-13`).
  - Sanitization: `sanitizeString()` (`D-14`).
  - Last-touch model (`D-12`): if current URL query string contains at least one valid UTM parameter, overwrite `nqu_utm_params` in `sessionStorage`.
  - Enrichment (`D-11`): `AnalyticsService.trackEvent()` merges `getStoredUtmParams()` into event payloads before pushing to `dataLayer` (only when non-empty, preserving exact payloads when no UTMs exist).
- Passive capture in `AnalyticsProvider` (`D-10`, `D-16`): runs in `useEffect` on mount and URL changes (excluding `/admin*`), reading `window.location.search`.
- Documentation (`D-15`): `docs/analytics-setup.md` documents the UTM taxonomy and examples for Instagram, Facebook, WhatsApp, and Google.
