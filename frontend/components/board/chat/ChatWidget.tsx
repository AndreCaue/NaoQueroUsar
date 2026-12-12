"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { chatSearch, getChatSearchStatus, ApiError } from "@/lib/api";
import type {
  ChatSearchMatchItem,
  ChatSearchResponse,
  JobPublic,
  RelaxationSuggestion,
  SearchCriteriaPayload,
} from "@/lib/api";
import { appliedParamsToBoardFilters, canApplyChatToBoard } from "@/lib/chatApply";
import { getChatDetailCloseFocusTarget } from "@/lib/chatFocus";
import {
  clearChatSession,
  extractActiveFilterChips,
  loadChatSession,
  removeFilterFromCriteria,
  saveChatSession,
} from "@/lib/chatSession";
import { trackEvent } from "@/lib/analytics";
import { cityLabel } from "@/lib/cities";
import { buildBoardHref } from "@/lib/filters";
import { JobDetailDialog } from "@/components/board/JobDetailDialog";
import { ChatComposer } from "./ChatComposer";
import { ChatLauncher } from "./ChatLauncher";
import { ChatPanel } from "./ChatPanel";
import { ChatThread, type ChatTurn } from "./ChatThread";

function syncVagaParam(jobId: string | null): void {
  const params = new URLSearchParams(window.location.search);
  if (jobId) {
    params.set("vaga", jobId);
  } else {
    params.delete("vaga");
  }
  const query = params.toString();
  const path = window.location.pathname || "/";
  window.history.replaceState(null, "", query ? `${path}?${query}` : path);
}

function focusManualSearch() {
  const input = document.querySelector<HTMLInputElement>(
    'input[aria-label="Buscar vagas"]',
  );
  if (input) {
    input.scrollIntoView({ block: "center" });
    input.focus();
  } else {
    const anchor = document.getElementById("vagas");
    anchor?.scrollIntoView({ block: "start" });
  }
}

function isChatDisabledResponse(response: ChatSearchResponse): boolean {
  return response.interpretation.meta?.degradation_reason === "chat_disabled";
}

function classifyChatError(err: unknown): {
  error_code: string;
  stage: "request" | "parsing" | "network";
} {
  if (err instanceof ApiError) {
    if (err.status === 0) {
      if (typeof err.message === "string" && err.message.toLowerCase().includes("demorou")) {
        return { error_code: "timeout", stage: "network" };
      }
      return { error_code: "network_error", stage: "network" };
    }
    if (err.status > 0) {
      return { error_code: String(err.status), stage: "request" };
    }
  }
  return { error_code: "unknown", stage: "parsing" };
}

function sanitizeDisabledResponse(response: ChatSearchResponse): ChatSearchResponse {
  if (!isChatDisabledResponse(response)) return response;
  const safeGuidance =
    typeof response.interpretation.meta?.guidance === "string" &&
    response.interpretation.meta.guidance.trim().length > 0
      ? response.interpretation.meta.guidance
      : "A busca por chat está indisponível no momento. Use a busca manual para encontrar vagas.";
  return {
    ...response,
    interpretation: {
      ...response.interpretation,
      limitations: (response.interpretation.limitations ?? []).filter(
        (item) => item !== "chat_disabled",
      ),
      meta: {
        ...response.interpretation.meta,
        degraded: true,
        degradation_reason: "chat_disabled",
        guidance: safeGuidance,
      },
    },
    results: {
      ...response.results,
      items: [],
      total: 0,
    },
  };
}

function mergeUniqueMatchItems(
  prev: ChatSearchMatchItem[],
  next: ChatSearchMatchItem[],
): ChatSearchMatchItem[] {
  if (next.length === 0) return prev;
  const seen = new Set(prev.map((entry) => entry.job.id));
  const merged = [...prev];
  for (const entry of next) {
    if (!seen.has(entry.job.id)) {
      seen.add(entry.job.id);
      merged.push(entry);
    }
  }
  return merged;
}

export function ChatWidget() {
  const router = useRouter();
  const [chatEnabled, setChatEnabled] = useState(true);
  const [isOpen, setIsOpen] = useState(false);
  const [draft, setDraft] = useState("");
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [isSending, setIsSending] = useState(false);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [sendError, setSendError] = useState<string | null>(null);
  const [activeQuery, setActiveQuery] = useState<string | null>(null);
  const [activeTurnId, setActiveTurnId] = useState<string | null>(null);
  const [lastResponse, setLastResponse] = useState<ChatSearchResponse | null>(null);
  const [items, setItems] = useState<JobPublic[]>([]);
  const [exactItems, setExactItems] = useState<ChatSearchMatchItem[]>([]);
  const [approximateItems, setApproximateItems] = useState<ChatSearchMatchItem[]>([]);
  const [exactTotal, setExactTotal] = useState(0);
  const [approximateTotal, setApproximateTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [limit, setLimit] = useState(20);
  const [total, setTotal] = useState(0);
  const [selectedJob, setSelectedJob] = useState<JobPublic | null>(null);
  const [activeCriteria, setActiveCriteria] = useState<SearchCriteriaPayload | null>(null);
  const [shownJobIds, setShownJobIds] = useState<string[]>([]);

  const requestSeq = useRef(0);
  const activeRequestRef = useRef(0);
  const idRef = useRef(0);
  const detailTriggerRef = useRef<HTMLElement | null>(null);
  const hydratedRef = useRef(false);
  const prevIsOpenRef = useRef(false);

  useEffect(() => {
    if (!prevIsOpenRef.current && isOpen) {
      trackEvent("chatbot_open", { trigger_location: "floating_launcher" });
    }
    prevIsOpenRef.current = isOpen;
  }, [isOpen]);

  useEffect(() => {
    const saved = loadChatSession();
    if (saved) {
      setTurns(saved.turns);
      setActiveTurnId(saved.activeTurnId);
      setActiveCriteria(saved.activeCriteria);
      setShownJobIds(saved.shownJobIds);
      setLastResponse(saved.lastResponse);
      if (saved.lastResponse) {
        const res = saved.lastResponse.results;
        setItems(res.items ?? []);
        setExactItems(res.exact_items ?? []);
        setApproximateItems(res.approximate_items ?? []);
        setExactTotal(res.exact_total ?? 0);
        setApproximateTotal(res.approximate_total ?? 0);
        setPage(res.page ?? 1);
        setLimit(res.limit ?? 20);
        setTotal(res.total ?? 0);
      }
      idRef.current = saved.turns.length;
    }
    hydratedRef.current = true;
  }, []);

  useEffect(() => {
    if (!hydratedRef.current) return;
    saveChatSession({
      turns,
      activeTurnId,
      activeCriteria,
      shownJobIds,
      lastResponse,
    });
  }, [turns, activeTurnId, activeCriteria, shownJobIds, lastResponse]);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const status = await getChatSearchStatus();
        if (cancelled) return;
        if (status.enabled === false) {
          setChatEnabled(false);
          setIsOpen(false);
        } else {
          setChatEnabled(true);
        }
      } catch {
        // Fail safe without blocking the board; backend remains authoritative on send.
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const activeChips = useMemo(
    () => extractActiveFilterChips(activeCriteria),
    [activeCriteria],
  );

  const canApply = useMemo(() => {
    if (!lastResponse) return false;
    return canApplyChatToBoard(lastResponse.interpretation);
  }, [lastResponse]);

  const handleManualSearch = () => {
    setIsOpen(false);
    focusManualSearch();
  };

  const runSend = async (
    message: string,
    actionType: "new_message" | "retry" = "new_message",
  ) => {
    const trimmed = message.trim();
    if (!trimmed || isSending) return;
    if (!chatEnabled) {
      setIsOpen(false);
      focusManualSearch();
      return;
    }
    const turnId = `turn-${++idRef.current}`;
    const seq = ++requestSeq.current;
    activeRequestRef.current = seq;

    const turnNumber = turns.length + 1;
    const hasActiveFilters = activeChips.length > 0;
    trackEvent("chatbot_message_sent", {
      message_length: trimmed.length,
      turn_number: turnNumber,
      has_active_filters: hasActiveFilters,
      action_type: actionType,
    });

    const startMs = performance.now();

    setSendError(null);
    setIsSending(true);
    setIsOpen(true);
    setActiveQuery(trimmed);
    setActiveTurnId(turnId);
    setLastResponse(null);
    setItems([]);
    setExactItems([]);
    setApproximateItems([]);
    setExactTotal(0);
    setApproximateTotal(0);
    setPage(1);
    setLimit(20);
    setTotal(0);
    setTurns((prev) => [...prev, { id: turnId, user: trimmed, status: "loading" }]);

    try {
      const response = await chatSearch({
        message: trimmed,
        page: 1,
        limit: 20,
        previous_criteria: activeCriteria,
        shown_job_ids: shownJobIds.slice(0, 50),
      });
      if (activeRequestRef.current !== seq) return;

      const responseTimeMs = Math.round(performance.now() - startMs);

      if (isChatDisabledResponse(response)) {
        trackEvent("chatbot_error", {
          error_code: "disabled",
          stage: "request",
          response_time_ms: responseTimeMs,
        });
        const disabledResponse = sanitizeDisabledResponse(response);
        setChatEnabled(false);
        setIsOpen(false);
        setLastResponse(disabledResponse);
        setItems([]);
        setExactItems([]);
        setApproximateItems([]);
        setExactTotal(0);
        setApproximateTotal(0);
        setPage(disabledResponse.results.page ?? 1);
        setLimit(disabledResponse.results.limit ?? 20);
        setTotal(0);
        setActiveQuery(null);
        setActiveTurnId(null);
        setSendError(null);
        setTurns((prev) =>
          prev.map((t) =>
            t.id === turnId
              ? { ...t, status: "done", response: disabledResponse, error: undefined }
              : t,
          ),
        );
        setDraft("");
        focusManualSearch();
        return;
      }

      const resultsCount =
        response.results.total ?? (response.results.items ?? []).length;
      const exactCount =
        response.results.exact_total ?? (response.results.exact_items ?? []).length;
      const approximateCount =
        response.results.approximate_total ??
        (response.results.approximate_items ?? []).length;

      trackEvent("chatbot_results_returned", {
        results_count: resultsCount,
        exact_count: exactCount,
        approximate_count: approximateCount,
        response_time_ms: responseTimeMs,
      });

      if ((response.results.total ?? 0) === 0) {
        trackEvent("chatbot_no_results", {
          has_relaxations: (response.results.relaxations?.length ?? 0) > 0,
          has_alternatives: (response.results.alternatives?.length ?? 0) > 0,
        });
      }

      setLastResponse(response);
      setItems(response.results.items ?? []);
      setExactItems(response.results.exact_items ?? []);
      setApproximateItems(response.results.approximate_items ?? []);
      setExactTotal(response.results.exact_total ?? 0);
      setApproximateTotal(response.results.approximate_total ?? 0);
      setPage(response.results.page ?? 1);
      setLimit(response.results.limit ?? 20);
      setTotal(response.results.total ?? 0);
      setActiveCriteria(response.results.active_criteria ?? null);
      if (response.results.turn_operation === "reset") {
        setActiveCriteria(null);
        setShownJobIds([]);
      } else if ((response.results.items ?? []).length > 0) {
        const nextIds = (response.results.items ?? []).map((j) => j.id);
        setShownJobIds(nextIds.slice(0, 50));
      } else if ((response.results.alternatives ?? []).length > 0) {
        const altIds = (response.results.alternatives ?? []).map((a) => a.job.id);
        setShownJobIds(altIds.slice(0, 50));
      }
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turnId ? { ...t, status: "done", response, error: undefined } : t,
        ),
      );
      setDraft("");
    } catch (err) {
      if (activeRequestRef.current !== seq) return;
      const responseTimeMs = Math.round(performance.now() - startMs);
      trackEvent("chatbot_error", {
        ...classifyChatError(err),
        response_time_ms: responseTimeMs,
      });
      const messageErr =
        err instanceof ApiError && err.message
          ? err.message
          : "Não foi possível buscar agora.";
      const safeMessage = messageErr || "Não foi possível buscar agora.";
      setSendError(safeMessage);
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turnId ? { ...t, status: "error", error: safeMessage } : t,
        ),
      );
    } finally {
      if (activeRequestRef.current === seq) {
        setIsSending(false);
      }
    }
  };

  const handleRetry = (message: string) => {
    if (isSending) return;
    void runSend(message, "retry");
  };

  const handleLoadMore = async () => {
    if (!activeQuery || !activeTurnId || !lastResponse) return;
    if (isLoadingMore || isSending) return;
    if (items.length >= total) return;

    const queryAtStart = activeQuery;
    const turnAtStart = activeTurnId;
    const nextPage = page + 1;
    const seq = ++requestSeq.current;
    activeRequestRef.current = seq;

    trackEvent("chatbot_message_sent", {
      message_length: queryAtStart.length,
      turn_number: turns.length,
      has_active_filters: activeChips.length > 0,
      action_type: "load_more",
    });

    const startMs = performance.now();
    setIsLoadingMore(true);

    try {
      const response = await chatSearch({
        message: queryAtStart,
        page: nextPage,
        limit,
        previous_criteria: activeCriteria,
        shown_job_ids: shownJobIds.slice(0, 50),
      });
      if (activeRequestRef.current !== seq) return;
      if (activeQuery !== queryAtStart || activeTurnId !== turnAtStart) return;

      const responseTimeMs = Math.round(performance.now() - startMs);

      if (isChatDisabledResponse(response)) {
        trackEvent("chatbot_error", {
          error_code: "disabled",
          stage: "request",
          response_time_ms: responseTimeMs,
        });
        const disabledResponse = sanitizeDisabledResponse(response);
        setChatEnabled(false);
        setIsOpen(false);
        setLastResponse(disabledResponse);
        setItems([]);
        setExactItems([]);
        setApproximateItems([]);
        setExactTotal(0);
        setApproximateTotal(0);
        setPage(disabledResponse.results.page ?? nextPage);
        setLimit(disabledResponse.results.limit ?? limit);
        setTotal(0);
        setActiveQuery(null);
        setActiveTurnId(null);
        setSendError(null);
        focusManualSearch();
        return;
      }

      const resultsCount =
        response.results.total ?? (response.results.items ?? []).length;
      const exactCount =
        response.results.exact_total ?? (response.results.exact_items ?? []).length;
      const approximateCount =
        response.results.approximate_total ??
        (response.results.approximate_items ?? []).length;

      trackEvent("chatbot_results_returned", {
        results_count: resultsCount,
        exact_count: exactCount,
        approximate_count: approximateCount,
        response_time_ms: responseTimeMs,
      });

      setLastResponse((prev) => prev ?? response);
      setItems((prev) => [...prev, ...(response.results.items ?? [])]);
      setExactItems((prev) =>
        mergeUniqueMatchItems(prev, response.results.exact_items ?? []),
      );
      setApproximateItems((prev) =>
        mergeUniqueMatchItems(prev, response.results.approximate_items ?? []),
      );
      setExactTotal(response.results.exact_total ?? exactTotal);
      setApproximateTotal(response.results.approximate_total ?? approximateTotal);
      setPage(response.results.page ?? nextPage);
      setLimit(response.results.limit ?? limit);
      setTotal(response.results.total ?? total);
      const addedIds = (response.results.items ?? []).map((j) => j.id);
      if (addedIds.length > 0) {
        setShownJobIds((prev) => Array.from(new Set([...prev, ...addedIds])).slice(0, 50));
      }
    } catch (err) {
      if (activeRequestRef.current !== seq) return;
      if (activeQuery !== queryAtStart || activeTurnId !== turnAtStart) return;
      const responseTimeMs = Math.round(performance.now() - startMs);
      trackEvent("chatbot_error", {
        ...classifyChatError(err),
        response_time_ms: responseTimeMs,
      });
      const msg =
        err instanceof ApiError && err.message
          ? err.message
          : "Não foi possível buscar agora.";
      setSendError(msg || "Não foi possível buscar agora.");
    } finally {
      if (activeRequestRef.current === seq) {
        setIsLoadingMore(false);
      }
    }
  };

  const handleApplyToBoard = () => {
    if (!lastResponse) return;
    if (!canApplyChatToBoard(lastResponse.interpretation)) return;
    trackEvent("chatbot_apply_to_board", {
      applied_filters_count: activeChips.length,
    });
    const filters = appliedParamsToBoardFilters(
      lastResponse.interpretation.applied_params,
    );
    const href = buildBoardHref({ ...filters, page: 1, vaga: null });
    router.replace(href, { scroll: false });
    setIsOpen(false);
  };

  const runCriteriaAction = async (
    nextCriteria: SearchCriteriaPayload,
    label: string,
  ) => {
    if (isSending || !chatEnabled) return;
    const turnId = `turn-${++idRef.current}`;
    const seq = ++requestSeq.current;
    activeRequestRef.current = seq;

    const turnNumber = turns.length + 1;
    const hasActiveFilters = activeChips.length > 0;
    trackEvent("chatbot_message_sent", {
      message_length: label.length,
      turn_number: turnNumber,
      has_active_filters: hasActiveFilters,
      action_type: "apply_criteria",
    });

    const startMs = performance.now();

    setSendError(null);
    setIsSending(true);
    setActiveQuery(label);
    setActiveTurnId(turnId);
    setTurns((prev) => [...prev, { id: turnId, user: label, status: "loading" }]);

    try {
      const response = await chatSearch({
        message: label,
        page: 1,
        limit: 20,
        action: "apply_criteria",
        criteria_override: nextCriteria,
        previous_criteria: activeCriteria,
        shown_job_ids: shownJobIds.slice(0, 50),
      });
      if (activeRequestRef.current !== seq) return;

      const responseTimeMs = Math.round(performance.now() - startMs);

      if (isChatDisabledResponse(response)) {
        trackEvent("chatbot_error", {
          error_code: "disabled",
          stage: "request",
          response_time_ms: responseTimeMs,
        });
      } else {
        const resultsCount =
          response.results.total ?? (response.results.items ?? []).length;
        const exactCount =
          response.results.exact_total ?? (response.results.exact_items ?? []).length;
        const approximateCount =
          response.results.approximate_total ??
          (response.results.approximate_items ?? []).length;

        trackEvent("chatbot_results_returned", {
          results_count: resultsCount,
          exact_count: exactCount,
          approximate_count: approximateCount,
          response_time_ms: responseTimeMs,
        });

        if ((response.results.total ?? 0) === 0) {
          trackEvent("chatbot_no_results", {
            has_relaxations: (response.results.relaxations?.length ?? 0) > 0,
            has_alternatives: (response.results.alternatives?.length ?? 0) > 0,
          });
        }
      }

      setLastResponse(response);
      setItems(response.results.items ?? []);
      setExactItems(response.results.exact_items ?? []);
      setApproximateItems(response.results.approximate_items ?? []);
      setExactTotal(response.results.exact_total ?? 0);
      setApproximateTotal(response.results.approximate_total ?? 0);
      setPage(response.results.page ?? 1);
      setLimit(response.results.limit ?? 20);
      setTotal(response.results.total ?? 0);
      setActiveCriteria(response.results.active_criteria ?? nextCriteria);
      const nextIds =
        (response.results.items ?? []).length > 0
          ? (response.results.items ?? []).map((j) => j.id)
          : (response.results.alternatives ?? []).map((a) => a.job.id);
      setShownJobIds(nextIds.slice(0, 50));
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turnId ? { ...t, status: "done", response, error: undefined } : t,
        ),
      );
    } catch (err) {
      if (activeRequestRef.current !== seq) return;
      const responseTimeMs = Math.round(performance.now() - startMs);
      trackEvent("chatbot_error", {
        ...classifyChatError(err),
        response_time_ms: responseTimeMs,
      });
      const msg =
        err instanceof ApiError && err.message
          ? err.message
          : "Não foi possível atualizar os filtros agora.";
      setSendError(msg);
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turnId ? { ...t, status: "error", error: msg } : t,
        ),
      );
    } finally {
      if (activeRequestRef.current === seq) {
        setIsSending(false);
      }
    }
  };

  const handleRemoveFilterChip = (chipKey: string) => {
    if (!activeCriteria || isSending) return;
    const next = removeFilterFromCriteria(activeCriteria, chipKey);
    void runCriteriaAction(next, "Filtro removido");
  };

  const handleApplyRelaxation = (suggestion: RelaxationSuggestion) => {
    if (isSending) return;
    void runCriteriaAction(suggestion.relaxed_criteria, suggestion.label_ptbr);
  };

  const handleNewSearch = () => {
    activeRequestRef.current = ++requestSeq.current;
    setIsSending(false);
    setIsLoadingMore(false);
    setSendError(null);
    setDraft("");
    setTurns([]);
    setActiveQuery(null);
    setActiveTurnId(null);
    setLastResponse(null);
    setItems([]);
    setExactItems([]);
    setApproximateItems([]);
    setExactTotal(0);
    setApproximateTotal(0);
    setPage(1);
    setTotal(0);
    setActiveCriteria(null);
    setShownJobIds([]);
    clearChatSession();
  };

  const handleOpenDetail = (
    job: JobPublic,
    trigger?: HTMLElement | null,
    matchBucket?: "exact" | "approximate" | "alternative",
  ) => {
    detailTriggerRef.current = trigger ?? null;
    setSelectedJob(job);
    syncVagaParam(job.id);
    trackEvent("chatbot_job_click", {
      job_id: job.id,
      job_title: job.title,
      city: cityLabel(job.city),
      match_bucket: matchBucket ?? "exact",
    });
  };

  const handleOpenDetailById = (
    jobId: string,
    trigger?: HTMLElement | null,
    matchBucket?: "exact" | "approximate" | "alternative",
  ) => {
    const fromExact = exactItems.find((e) => e.job.id === jobId)?.job;
    if (fromExact) {
      handleOpenDetail(fromExact, trigger, matchBucket ?? "exact");
      return;
    }
    const fromApprox = approximateItems.find((e) => e.job.id === jobId)?.job;
    if (fromApprox) {
      handleOpenDetail(fromApprox, trigger, matchBucket ?? "approximate");
      return;
    }
    const fromAlt = lastResponse?.results.alternatives?.find((a) => a.job.id === jobId)?.job;
    if (fromAlt) {
      handleOpenDetail(fromAlt, trigger, matchBucket ?? "alternative");
      return;
    }
    const fromCurrent = items.find((j) => j.id === jobId);
    if (fromCurrent) {
      handleOpenDetail(fromCurrent, trigger, matchBucket ?? "exact");
      return;
    }
    for (let i = turns.length - 1; i >= 0; i -= 1) {
      const res = turns[i].response?.results;
      const foundAlt = res?.alternatives?.find((a) => a.job.id === jobId)?.job;
      if (foundAlt) {
        handleOpenDetail(foundAlt, trigger, matchBucket ?? "alternative");
        return;
      }
      const foundExact = res?.exact_items?.find((e) => e.job.id === jobId)?.job;
      if (foundExact) {
        handleOpenDetail(foundExact, trigger, matchBucket ?? "exact");
        return;
      }
      const foundApprox = res?.approximate_items?.find((a) => a.job.id === jobId)?.job;
      if (foundApprox) {
        handleOpenDetail(foundApprox, trigger, matchBucket ?? "approximate");
        return;
      }
      const found = res?.items?.find((j) => j.id === jobId);
      if (found) {
        handleOpenDetail(found, trigger, matchBucket ?? "exact");
        return;
      }
    }
  };

  const handleCloseDetail = () => {
    setSelectedJob(null);
    syncVagaParam(null);
    const trigger = detailTriggerRef.current;
    const fallback = document.getElementById("chat-panel-close");
    const target = getChatDetailCloseFocusTarget(
      trigger,
      fallback instanceof HTMLElement ? fallback : null,
    );
    window.requestAnimationFrame(() => {
      target?.focus();
    });
  };

  if (!chatEnabled) {
    return selectedJob ? (
      <JobDetailDialog
        job={selectedJob}
        open
        onClose={handleCloseDetail}
        sourceType="chatbot"
      />
    ) : null;
  }

  return (
    <>
      {!isOpen && !selectedJob ? (
        <ChatLauncher
          onOpen={() => {
            if (!chatEnabled) return;
            setIsOpen(true);
          }}
        />
      ) : null}
      <ChatPanel
        open={isOpen}
        dismissible={!selectedJob}
        titleId="chat-panel-title"
        onClose={() => setIsOpen(false)}
        activeChips={activeChips}
        onRemoveChip={handleRemoveFilterChip}
        onNewSearch={handleNewSearch}
        showNewSearch={turns.length > 0 || activeChips.length > 0}
        composer={
          <ChatComposer
            draft={draft}
            isSending={isSending}
            showExamples={turns.length === 0}
            onDraftChange={setDraft}
            onSend={(msg) => void runSend(msg)}
          />
        }
      >
        <ChatThread
          turns={turns}
          activeTurnId={activeTurnId}
          items={items}
          exactItems={exactItems}
          approximateItems={approximateItems}
          exactTotal={exactTotal}
          approximateTotal={approximateTotal}
          total={total}
          isLoadingMore={isLoadingMore}
          canApply={canApply}
          onRetry={handleRetry}
          onLoadMore={() => void handleLoadMore()}
          onApplyToBoard={handleApplyToBoard}
          onOpenDetail={(job, trigger, bucket) =>
            handleOpenDetail(job, trigger ?? null, bucket)
          }
          onOpenDetailById={handleOpenDetailById}
          onApplyRelaxation={handleApplyRelaxation}
          onManualSearch={handleManualSearch}
        />
        {sendError ? (
          <p className="sr-only" aria-live="polite">
            {sendError}
          </p>
        ) : null}
      </ChatPanel>
      {selectedJob ? (
        <JobDetailDialog
          job={selectedJob}
          open
          onClose={handleCloseDetail}
          sourceType="chatbot"
        />
      ) : null}
    </>
  );
}
