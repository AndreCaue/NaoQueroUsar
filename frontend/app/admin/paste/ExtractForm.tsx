"use client";

import { useEffect, useRef, useState, type ClipboardEvent } from "react";

import { useAdminGuard } from "@/components/admin/AdminGuard";
import {
  ApiError,
  cancelExtractionJob,
  createExtractionJob,
  getExtractionJob,
  retryExtractionBatch,
  type ExtractionBatchStatus,
  type ExtractionJob,
  type ExtractionJobStatus,
} from "@/lib/api";
import { buildAdminLoginHref } from "@/lib/adminReturnTo";
import { TOKEN_KEY } from "@/lib/auth";
import { TERM_REMOVED_NOTICE, stripBlockedTerms } from "@/lib/blocklist";

const TERMINAL_STATUSES: ExtractionJobStatus[] = [
  "completed",
  "partial",
  "failed",
  "cancelled",
];

const BATCH_STATUS_LABELS: Record<ExtractionBatchStatus, string> = {
  queued: "Pendente",
  running: "Rodando",
  ok: "OK",
  failed: "Falhou",
  cancelled: "Cancelado",
};

const JOB_STATUS_LABELS: Record<ExtractionJobStatus, string> = {
  queued: "Na fila",
  running: "Processando",
  completed: "Concluído",
  partial: "Concluído com falhas",
  failed: "Falhou",
  cancelled: "Cancelado",
};

function isTerminal(status: ExtractionJobStatus): boolean {
  return TERMINAL_STATUSES.includes(status);
}

function isActive(status: ExtractionJobStatus): boolean {
  return status === "queued" || status === "running";
}

export default function ExtractForm() {
  const token = useAdminGuard();
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [polling, setPolling] = useState(false);
  const [job, setJob] = useState<ExtractionJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const jobRef = useRef<ExtractionJob | null>(null);
  const pollTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const pollInFlightRef = useRef(false);

  const stopPolling = () => {
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    setPolling(false);
  };

  useEffect(() => {
    jobRef.current = job;
  }, [job]);

  useEffect(() => {
    return () => {
      if (pollTimerRef.current) {
        clearInterval(pollTimerRef.current);
        pollTimerRef.current = null;
      }
    };
  }, []);

  const redirectToLogin = () => {
    try {
      sessionStorage.removeItem(TOKEN_KEY);
    } catch {
      // ignore storage errors
    }
    window.location.replace(
      buildAdminLoginHref(`${window.location.pathname}${window.location.search}`),
    );
  };

  const handleApiError = (err: unknown, fallback: string): boolean => {
    if (err instanceof ApiError && err.status === 401) {
      redirectToLogin();
      return true;
    }
    setError(err instanceof Error ? err.message : fallback);
    return false;
  };

  const startPolling = (jobId: string, authToken: string) => {
    stopPolling();
    setPolling(true);
    pollTimerRef.current = setInterval(async () => {
      const current = jobRef.current;
      if (!current || current.id !== jobId || isTerminal(current.status)) {
        stopPolling();
        return;
      }
      if (pollInFlightRef.current) return;
      pollInFlightRef.current = true;
      try {
        const next = await getExtractionJob(authToken, jobId);
        if (jobRef.current?.id !== jobId) {
          return;
        }
        setJob(next);
        jobRef.current = next;
        if (isTerminal(next.status)) {
          stopPolling();
        }
      } catch (err) {
        stopPolling();
        handleApiError(err, "Erro ao consultar status da extração");
      } finally {
        pollInFlightRef.current = false;
      }
    }, 2000);
  };

  const handleSubmit = async () => {
    const cleaned = stripBlockedTerms(text); // defesa final: nada de termo vai à API
    if (!token || !cleaned.trim()) return;
    if (cleaned !== text) {
      setText(cleaned);
      setNotice(TERM_REMOVED_NOTICE);
    }
    setError(null);
    setJob(null);
    jobRef.current = null;
    stopPolling();
    setLoading(true);
    try {
      const created = await createExtractionJob(token, cleaned);
      setJob(created);
      jobRef.current = created;
      if (isActive(created.status)) {
        startPolling(created.id, token);
      }
    } catch (err) {
      handleApiError(err, "Erro ao criar extração");
    } finally {
      setLoading(false);
    }
  };

  const handleCancel = async () => {
    if (!token || !job) return;
    setError(null);
    try {
      const next = await cancelExtractionJob(token, job.id);
      setJob(next);
      jobRef.current = next;
      if (isTerminal(next.status)) {
        stopPolling();
      }
    } catch (err) {
      handleApiError(err, "Erro ao cancelar extração");
    }
  };

  const handleRetryBatch = async (batchId: string) => {
    if (!token || !job) return;
    setError(null);
    try {
      const next = await retryExtractionBatch(token, job.id, batchId);
      setJob(next);
      jobRef.current = next;
      if (isActive(next.status)) {
        startPolling(next.id, token);
      }
    } catch (err) {
      handleApiError(err, "Erro ao reprocessar lote");
    }
  };

  const handleReset = () => {
    stopPolling();
    setJob(null);
    jobRef.current = null;
    setText("");
    setError(null);
    setNotice(null);
  };

  // Colar conteúdo com o termo não é recusado: o termo sai e o resto entra
  // no cursor. Sem o termo, o paste nativo segue intocado.
  const handlePaste = (e: ClipboardEvent<HTMLTextAreaElement>) => {
    const pasted = e.clipboardData.getData("text");
    const cleaned = stripBlockedTerms(pasted);
    if (cleaned === pasted) return;

    e.preventDefault();
    const el = e.currentTarget;
    const start = el.selectionStart ?? text.length;
    const end = el.selectionEnd ?? start;
    const next = text.slice(0, start) + cleaned + text.slice(end);
    setText(next);
    setNotice(TERM_REMOVED_NOTICE);
    const caret = start + cleaned.length;
    requestAnimationFrame(() => {
      el.focus();
      el.setSelectionRange(caret, caret);
    });
  };

  const isSubmitDisabled = loading || !token || !stripBlockedTerms(text).trim();
  const activeJob = job ? isActive(job.status) : false;
  const canCancel = !!job && activeJob;
  const submitLabel = loading
    ? "Enviando texto..."
    : polling || activeJob
      ? "Processando lotes..."
      : "Extrair vagas";

  return (
    <div className="max-w-[720px] mx-auto p-6 bg-surface border border-line rounded-lg">
      <main className="space-y-8">
        <div>
          <h2 className="text-xl font-semibold">Extrair vagas</h2>
          <label>
            Texto bruto
            <textarea
              value={text}
              onChange={(e) => {
                setText(e.target.value);
                if (notice) setNotice(null);
              }}
              onPaste={handlePaste}
              rows={8}
              minLength={1}
              placeholder="Cole aqui o texto com uma ou mais vagas..."
              disabled={loading || polling || activeJob}
              className="min-h-[96px] resize-y w-full rounded-lg border border-line-strong bg-canvas px-3 text-base text-fg placeholder:text-fg-muted"
            />
          </label>
          {notice && (
            <div
              role="status"
              className="rounded-lg border border-line-strong bg-canvas p-3 text-fg-muted"
            >
              {notice}
            </div>
          )}
          <div className="flex flex-wrap gap-3">
            <button
              className="min-h-11 rounded-lg bg-accent-strong px-4 text-sm font-semibold text-white hover:bg-accent-strong-hover disabled:opacity-60"
              onClick={handleSubmit}
              disabled={isSubmitDisabled || activeJob}
            >
              {submitLabel}
            </button>
            {canCancel && (
              <button
                type="button"
                className="min-h-11 rounded-lg border border-danger px-4 text-sm font-semibold text-danger-soft hover:bg-[rgba(248,113,113,0.1)]"
                onClick={handleCancel}
              >
                Cancelar job
              </button>
            )}
          </div>

          {error && (
            <div className="bg-[rgba(248,113,113,0.1)] border border-danger text-danger-soft rounded-lg p-3">
              {error}
            </div>
          )}

          {job && (
            <div className="space-y-4">
              <h3 className="text-xl font-semibold">Resumo da extração</h3>
              <div className="flex flex-wrap gap-2">
                <span className="badge">Status: {JOB_STATUS_LABELS[job.status]}</span>
                <span className="badge">
                  Lotes concluídos: {job.completed_batches}/{job.total_batches}
                </span>
                <span className="badge">Salvas (pendentes): {job.saved_pending}</span>
                <span className="badge">Precisam revisão: {job.saved_needs_review}</span>
                <span className="badge">Duplicatas sinalizadas: {job.duplicate_flagged_count ?? 0}</span>
                <span className="badge">Descartadas: {job.discarded_count}</span>
              </div>

              {job.cap_reached && (
                <div
                  role="status"
                  className="rounded-lg border border-warning bg-[rgba(250,204,21,0.1)] p-3 text-warning-soft"
                >
                  <p className="font-medium">
                    {job.warning_message ??
                      `Limite de ${job.max_jobs} vagas por extração atingido. As vagas até o limite foram mantidas e o texto original foi preservado. Divida o texto restante em uma nova extração ou ajuste EXTRACT_MAX_JOBS.`}
                  </p>
                  <p className="mt-2 text-sm">
                    Próximo passo: divida o texto restante e envie uma nova extração.
                  </p>
                </div>
              )}

              {job.error_message && (
                <div className="bg-[rgba(248,113,113,0.1)] border border-danger text-danger-soft rounded-lg p-3">
                  {job.error_message}
                </div>
              )}

              {job.discarded_items.length > 0 && (
                <div className="space-y-2">
                  <h4 className="font-semibold">Descartadas (motivo + evidência)</h4>
                  <div className="space-y-2">
                    {job.discarded_items.map((item, index) => (
                      <div
                        key={`${item.batch_index}-${index}-${item.reason}`}
                        className="rounded-lg border border-line bg-canvas p-3"
                      >
                        <p className="text-sm text-fg-muted">
                          Lote {item.batch_index + 1}: {item.reason}
                        </p>
                        <pre className="mt-2 whitespace-pre-wrap text-sm text-fg">
                          {item.snippet}
                        </pre>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="space-y-2">
                <h4 className="font-semibold">Lotes</h4>
                {job.batches.length === 0 ? (
                  <p className="text-sm text-fg-muted">Nenhum lote registrado ainda.</p>
                ) : (
                  <div className="space-y-3">
                    {job.batches.map((batch) => (
                      <div
                        key={batch.id}
                        className="rounded-lg border border-line bg-canvas p-3"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <p className="font-medium">
                            Lote {batch.batch_index + 1} — {BATCH_STATUS_LABELS[batch.status]}
                          </p>
                          {batch.status === "failed" && (
                            <button
                              type="button"
                              className="min-h-11 rounded-lg border border-accent-strong px-3 text-sm font-semibold text-accent-soft hover:bg-[rgba(139,92,246,0.1)]"
                              onClick={() => handleRetryBatch(batch.id)}
                            >
                              Reprocessar lote
                            </button>
                          )}
                        </div>
                        <div className="mt-2 flex flex-wrap gap-2 text-sm text-fg-muted">
                          <span>extraídas: {batch.extracted_count}</span>
                          <span>descartadas: {batch.discarded_count}</span>
                          <span>salvas: {batch.saved_pending}</span>
                          <span>revisão: {batch.saved_needs_review}</span>
                        </div>
                        {batch.cap_reached && batch.warning_message && (
                          <p className="mt-2 rounded border border-warning bg-[rgba(250,204,21,0.08)] p-2 text-sm text-warning-soft">
                            {batch.warning_message}
                          </p>
                        )}
                        {batch.error_message && (
                          <p className="mt-2 text-sm text-danger-soft">
                            erro: {batch.error_message}
                          </p>
                        )}
                        {batch.discarded_items.length > 0 && (
                          <div className="mt-3 space-y-2">
                            {batch.discarded_items.map((item, index) => (
                              <div
                                key={`${batch.id}-${index}-${item.reason}`}
                                className="rounded border border-line-strong p-2"
                              >
                                <p className="text-sm text-fg-muted">{item.reason}</p>
                                <pre className="mt-1 whitespace-pre-wrap text-xs text-fg">
                                  {item.snippet}
                                </pre>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <button
                className="min-h-11 rounded-lg bg-accent-strong px-4 text-sm font-semibold text-white hover:bg-accent-strong-hover"
                onClick={handleReset}
              >
                Nova extração
              </button>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
