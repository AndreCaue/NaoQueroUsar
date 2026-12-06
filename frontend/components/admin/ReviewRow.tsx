"use client";

import { useState } from "react";

import type { JobAdmin, SocialPostStatusItem } from "@/lib/api";
import { cityLabel } from "@/lib/cities";
import { formatDateBR } from "@/lib/format";

import { Check, Pencil, Spinner, Trash } from "./icons";

/**
 * ReviewRow — linha da fila de revisão admin (REVW-01).
 *
 * Card bg-surface, borda line, radius 12px, padding 16px.
 * Ações com texto: Aprovar (primário), Editar (secundário),
 * Excluir (destrutivo) — alvos de 44px.
 * Enquanto uma ação corre, a linha fica opaca e o botão acionado mostra
 * spinner + texto "Aprovando..."/"Excluindo...".
 */
export interface ReviewRowProps {
  job: JobAdmin;
  socialStatus?: SocialPostStatusItem | null;
  onApprove: () => Promise<void> | void;
  onEdit: () => void;
  onDelete: () => void;
  loading?: boolean;
}

type PendingAction = "approve" | "delete" | null;

const STATUS_LABELS: Record<JobAdmin["status"], string> = {
  pending: "Pendente",
  published: "Publicada",
  needs_review: "Necessita revisão",
  invalid: "Inválida",
};

const FIELD_LABELS: Record<string, string> = {
  title: "título",
  company: "empresa",
  city: "cidade",
  contact_phone: "telefone",
  contact_email: "e-mail",
  salary: "salário",
  activities: "atividades",
  requirements: "requisitos",
  benefits: "benefícios",
};

function fieldLabel(field: string): string {
  return FIELD_LABELS[field] ?? field;
}

function candidateStatusLabel(status: string): string {
  return STATUS_LABELS[status as JobAdmin["status"]] ?? status;
}

const secondaryButton =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border border-line-strong px-4 text-sm text-fg transition-colors hover:border-accent hover:text-accent-soft disabled:opacity-50 disabled:cursor-not-allowed";

export function ReviewRow({
  job,
  socialStatus = null,
  onApprove,
  onEdit,
  onDelete,
  loading = false,
}: ReviewRowProps) {
  const [pendingAction, setPendingAction] = useState<PendingAction>(null);
  const busy = loading || pendingAction !== null;

  const handleApprove = async () => {
    if (busy) return;
    setPendingAction("approve");
    try {
      await onApprove();
    } finally {
      setPendingAction(null);
    }
  };

  const handleDelete = () => {
    if (busy) return;
    onDelete();
  };

  const statusLabel = STATUS_LABELS[job.status];
  const duplicate = job.review_evidence?.duplicate ?? null;
  const reviewReasons = job.review_evidence?.reasons ?? [];
  const missingFields = job.review_evidence?.missing_fields ?? [];
  const showReviewReason = reviewReasons.length > 0;
  const socialLabel =
    socialStatus && ["scheduled", "publishing", "published", "failed"].includes(socialStatus.status)
      ? socialStatus.status_label
      : null;
  const socialClass =
    socialStatus?.status === "failed"
      ? "border-danger bg-[rgba(248,113,113,0.12)] text-danger-soft"
      : socialStatus?.status === "published"
        ? "border-accent bg-[rgba(139,92,246,0.12)] text-fg"
        : "border-accent/40 bg-[rgba(139,92,246,0.08)] text-fg";
  const duplicateBadgeLabel =
    duplicate?.duplicate_type === "exact" ? "Duplicata exata" : "Possível duplicata";

  return (
    <article
      className={`flex h-full flex-col gap-3 rounded-[12px] border border-line bg-surface p-4 transition-colors hover:border-accent focus-within:border-accent ${
        busy ? "pointer-events-none opacity-60" : ""
      }`}
      aria-busy={busy}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h2 className="min-w-0 text-[20px] font-semibold leading-tight [overflow-wrap:anywhere] [text-wrap:balance]">
          {job.title}
        </h2>
        <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">
          {duplicate ? (
            <span className="rounded-full border border-warning bg-[rgba(250,204,21,0.10)] px-3 py-1 text-[14px] text-warning-soft">
              {duplicateBadgeLabel}
            </span>
          ) : null}
          {socialLabel ? (
            <span className={`rounded-full border px-3 py-1 text-[14px] ${socialClass}`}>
              {socialLabel}
            </span>
          ) : null}
          <span className="rounded-full bg-[rgba(139,92,246,0.12)] px-3 py-1 text-[14px] text-accent-soft">
            {statusLabel}
          </span>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-fg-muted">
        {job.company ? <p className="line-clamp-1">{job.company}</p> : null}
        <span className="inline-flex items-center gap-1">
          <svg
            aria-hidden="true"
            className="h-4 w-4"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth={1.75}
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z" />
            <circle cx="12" cy="10" r="2.5" />
          </svg>
          {job.city ? cityLabel(job.city) : "—"}
        </span>
      </div>

      <p className="text-[14px] text-fg-muted">
        Criada em {formatDateBR(job.created_at)}
      </p>

      {job.salary ? (
        <p className="text-sm text-fg-muted">
          Salário: <span className="font-semibold text-fg">{job.salary}</span>
        </p>
      ) : null}

      {job.source_snippet ? (
        <p className="text-[12px] text-fg-muted line-clamp-2 mt-1 [overflow-wrap:anywhere]">
          <strong>Trecho:</strong> {job.source_snippet}
        </p>
      ) : null}

      {showReviewReason ? (
        <div className="rounded-lg border border-line bg-canvas p-3 text-[14px] [overflow-wrap:anywhere]">
          <p className="font-semibold text-fg">Motivo da revisão:</p>
          <div className="mt-1 space-y-1 text-fg-muted">
            {reviewReasons.map((reason, index) => (
              <p key={`${index}-${reason}`}>{reason}</p>
            ))}
          </div>
          {missingFields.length > 0 ? (
            <div className="mt-3">
              <p className="font-semibold text-fg">Campos que precisam revisão:</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {missingFields.map((field) => (
                  <span
                    key={field}
                    className="inline-flex items-center rounded-full border border-line-strong bg-surface px-3 py-1 text-[12px] text-fg-muted"
                  >
                    {fieldLabel(field)}
                  </span>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      ) : null}

      {duplicate ? (
        <details className="rounded-lg border border-line bg-canvas p-3 text-[14px]">
          <summary className="inline-flex min-h-11 cursor-pointer items-center font-semibold text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60">
            Ver detalhes da duplicata
          </summary>
          <div className="mt-3 space-y-3 text-fg-muted [overflow-wrap:anywhere]">
            <p>
              <span className="font-semibold text-fg">Motivo:</span> {duplicate.reason}
            </p>
            {duplicate.matched_fields.length > 0 ? (
              <p>
                <span className="font-semibold text-fg">Campos coincidentes:</span>{" "}
                {duplicate.matched_fields.map(fieldLabel).join(", ")}
              </p>
            ) : null}
            {duplicate.score > 0 ? (
              <p>
                <span className="font-semibold text-fg">Pontuação:</span> {duplicate.score.toFixed(2)}
              </p>
            ) : null}
            <div>
              <p className="font-semibold text-fg">Candidatas encontradas</p>
              {duplicate.candidates.length > 0 ? (
                <ul className="mt-2 space-y-2">
                  {duplicate.candidates.slice(0, 3).map((candidate, index) => {
                    const publicHref =
                      candidate.public_url ?? `/job/${candidate.job_id}`;
                    const isPublished = candidate.status === "published";
                    return (
                      <li
                        key={`${candidate.job_id}-${index}`}
                        className="rounded-lg border border-line-strong bg-surface p-3"
                      >
                        <p className="font-semibold text-fg">{candidate.title || "Vaga sem título"}</p>
                        <p className="mt-1">
                          {candidate.company?.trim() || "Empresa não informada"}
                          {candidate.city ? ` • ${cityLabel(candidate.city)}` : ""}
                        </p>
                        <p className="mt-1">
                          Status: {candidateStatusLabel(candidate.status)}
                          {candidate.created_at ? ` • ${formatDateBR(candidate.created_at)}` : ""}
                        </p>
                        {isPublished ? (
                          <a
                            href={publicHref}
                            className="mt-2 inline-flex min-h-11 items-center text-accent-soft underline underline-offset-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60"
                          >
                            Ver vaga publicada
                          </a>
                        ) : (
                          <p className="mt-2">Vaga não publicada</p>
                        )}
                      </li>
                    );
                  })}
                </ul>
              ) : (
                <p className="mt-2">Nenhuma candidata para exibir.</p>
              )}
            </div>
          </div>
        </details>
      ) : null}

      <div className="mt-auto flex flex-wrap gap-2 pt-1">
        <button
          type="button"
          onClick={handleApprove}
          disabled={busy}
          className="inline-flex min-h-11 items-center justify-center gap-2 rounded-lg bg-accent-strong px-4 text-sm font-semibold text-white transition-colors hover:bg-accent-strong-hover disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {pendingAction === "approve" ? (
            <Spinner size={16} />
          ) : (
            <Check size={16} />
          )}
          {pendingAction === "approve" ? "Aprovando..." : "Aprovar"}
        </button>

        <button
          type="button"
          onClick={onEdit}
          disabled={busy}
          className={secondaryButton}
        >
          <Pencil size={16} />
          Editar
        </button>

        <button
          type="button"
          onClick={handleDelete}
          disabled={busy}
          className="inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border border-danger px-4 text-sm text-danger transition-colors hover:bg-[rgba(248,113,113,0.12)] disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Trash size={16} />
          Excluir
        </button>
      </div>
    </article>
  );
}

export default ReviewRow;
