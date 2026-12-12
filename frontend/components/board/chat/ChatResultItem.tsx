"use client";

import type { ChatMatchMetadata, JobPublic } from "@/lib/api";
import { cityLabel } from "@/lib/cities";

interface ChatResultItemProps {
  job: JobPublic;
  match?: ChatMatchMetadata;
  onOpen: (
    job: JobPublic,
    trigger?: HTMLElement | null,
    matchBucket?: "exact" | "approximate" | "alternative"
  ) => void;
}

const HIGHLIGHT_RULES: ReadonlyArray<{ label: string; pattern: RegExp }> = [
  { label: "VT", pattern: /\b(vt|vale[- ]transporte)\b/i },
  { label: "VR", pattern: /\b(vr|vale[- ]refei[cç][aã]o)\b/i },
  { label: "VA", pattern: /\b(va|vale[- ]alimenta[cç][aã]o|cesta b[aá]sica)\b/i },
  { label: "Plano de saúde", pattern: /\b(plano de sa[uú]de|conv[eê]nio m[eé]dico|assist[eê]ncia m[eé]dica)\b/i },
  { label: "Odonto", pattern: /\b(odonto|plano odontol[oó]gico)\b/i },
  { label: "CLT", pattern: /\bclt\b/i },
  { label: "PJ", pattern: /\bpj\b/i },
  { label: "Estágio", pattern: /\best[aá]gio\b/i },
  { label: "Sem experiência", pattern: /\b(sem experi[eê]ncia|primeiro emprego|n[aã]o exige experi[eê]ncia)\b/i },
];

export function extractHighlightChips(job: JobPublic, existingReasons: string[] = []): string[] {
  const haystack = [job.benefits, job.requirements, job.activities]
    .filter((part): part is string => typeof part === "string" && part.trim().length > 0)
    .join(" ");
  if (!haystack) return [];

  const reasonLower = existingReasons.map((r) => r.toLowerCase());
  const tags: string[] = [];
  for (const rule of HIGHLIGHT_RULES) {
    if (tags.length >= 3) break;
    if (!rule.pattern.test(haystack)) continue;
    const labelLower = rule.label.toLowerCase();
    if (reasonLower.some((r) => r.includes(labelLower))) continue;
    tags.push(rule.label);
  }
  return tags;
}

export function ChatResultItem({ job, match, onOpen }: ChatResultItemProps) {
  const company = job.company?.trim() || null;
  const salary = job.salary?.trim() || null;
  const reasons = (match?.reasons_ptbr ?? []).slice(0, 3);
  const highlights = extractHighlightChips(job, reasons);

  return (
    <button
      type="button"
      onClick={(e) => onOpen(job, e.currentTarget, match?.bucket)}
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
        {reasons.length > 0 || highlights.length > 0 ? (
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
            {highlights.map((tag) => (
              <span
                key={`hl-${tag}`}
                className="inline-flex items-center rounded-full border border-line bg-canvas px-2 py-0.5 text-xs text-fg-muted"
              >
                {tag}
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
