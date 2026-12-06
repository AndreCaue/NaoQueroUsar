"use client";

import type { ChatMatchMetadata, JobPublic } from "@/lib/api";
import { cityLabel } from "@/lib/cities";

interface ChatResultItemProps {
  job: JobPublic;
  match?: ChatMatchMetadata;
  onOpen: (job: JobPublic, trigger?: HTMLElement | null) => void;
}

export function ChatResultItem({ job, match, onOpen }: ChatResultItemProps) {
  const company = job.company?.trim() || null;
  const salary = job.salary?.trim() || null;
  const reasons = (match?.reasons_ptbr ?? []).slice(0, 3);

  return (
    <button
      type="button"
      onClick={(e) => onOpen(job, e.currentTarget)}
      className="w-full rounded-lg border border-line bg-surface p-3 text-left transition-colors hover:border-accent focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
    >
      <div className="flex min-h-11 flex-col gap-1">
        <p className="text-base font-semibold text-fg [overflow-wrap:anywhere]">
          {job.title}
        </p>
        {company ? (
          <p className="text-sm text-fg-muted [overflow-wrap:anywhere]">{company}</p>
        ) : null}
        <p className="text-sm text-fg-muted">
          Local: {cityLabel(job.city)}
        </p>
        {salary ? (
          <p className="text-sm text-fg-muted">Salário: {salary}</p>
        ) : null}
        {reasons.length > 0 ? (
          <div className="mt-1 flex flex-wrap gap-1.5">
            {reasons.map((reason, idx) => (
              <span
                key={`${reason}-${idx}`}
                className={
                  match?.bucket === "exact"
                    ? "inline-flex items-center rounded-full border border-accent/40 bg-canvas px-2 py-0.5 text-xs text-accent-soft"
                    : "inline-flex items-center rounded-full border border-line bg-canvas px-2 py-0.5 text-xs text-fg-muted"
                }
              >
                {reason}
              </span>
            ))}
          </div>
        ) : null}
        <span className="mt-1 inline-flex text-sm font-semibold text-accent-soft">
          Ver detalhes
        </span>
      </div>
    </button>
  );
}
