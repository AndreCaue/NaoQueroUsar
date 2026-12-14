"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { trackJobViewOnce } from "@/lib/analytics/viewDeduplication";
import type { JobPublic } from "@/lib/api";
import { cityLabel } from "@/lib/cities";
import { formatDateBR } from "@/lib/format";

import { ReportJobDialog } from "./ReportJobDialog";
import { RevealContact } from "./RevealContact";

interface JobDetailViewProps {
  job: JobPublic;
}

function hasText(value: string | null): value is string {
  return Boolean(value && value.trim());
}

function DetailSection({ label, value }: { label: string; value: string }) {
  return (
    <section className="border-b border-line px-4 py-4 sm:px-6">
      <h2 className="text-sm font-normal text-fg-muted">{label}</h2>
      <p className="mt-1 whitespace-pre-wrap text-base leading-relaxed text-fg [overflow-wrap:anywhere]">
        {value}
      </p>
    </section>
  );
}

export function JobDetailView({ job }: JobDetailViewProps) {
  const router = useRouter();
  const [reportOpen, setReportOpen] = useState(false);

  useEffect(() => {
    trackJobViewOnce(job, "job_page");
  }, [job]);

  const company = job.company?.trim() ? job.company : null;
  const city = cityLabel(job.city);
  const activities = hasText(job.activities) ? job.activities : null;
  const requirements = hasText(job.requirements) ? job.requirements : null;
  const benefits = hasText(job.benefits) ? job.benefits : null;
  const salary = hasText(job.salary) ? job.salary : null;

  return (
    <div className="mx-auto w-full max-w-[720px] pt-4">
      <div className="mb-4">
        <Link
          href="/"
          className="inline-flex min-h-11 items-center rounded-lg border border-line-strong px-4 text-sm font-semibold text-fg transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
        >
          Ver todas as vagas
        </Link>
      </div>

      <article className="overflow-hidden rounded-[16px] border border-line bg-surface text-fg">
        <header className="border-b border-line px-4 py-5 sm:px-6">
          <h1 className="text-2xl font-semibold leading-tight [overflow-wrap:anywhere] [text-wrap:balance]">
            {job.title}
          </h1>
          {company || city ? (
            <p className="mt-1 text-sm text-fg-muted [overflow-wrap:anywhere]">
              {[company, city].filter(Boolean).join(" · ")}
            </p>
          ) : null}
          {job.status === "published" ? (
            <span className="mt-2 inline-flex items-center rounded-full border border-line-strong px-2 py-0.5 text-xs font-medium text-fg-muted">
              Vaga revisada
            </span>
          ) : null}
        </header>

        <div>
          {activities ? (
            <DetailSection label="Atividades" value={activities} />
          ) : null}
          {requirements ? (
            <DetailSection label="Requisitos" value={requirements} />
          ) : null}
          {benefits ? (
            <DetailSection label="Benefícios" value={benefits} />
          ) : null}
          {salary ? <DetailSection label="Salário" value={salary} /> : null}
          <DetailSection label="Local" value={city} />

          <div className="flex flex-wrap gap-x-4 gap-y-1 px-4 py-4 text-sm text-fg-muted sm:px-6">
            <span>Publicada em {formatDateBR(job.created_at)}</span>
            <span>Encerra em {formatDateBR(job.expires_at)}</span>
          </div>
        </div>

        <footer className="border-t border-line p-4 sm:px-6">
          <RevealContact job={job} onClose={() => router.refresh()} />
          <div className="mt-3 flex flex-wrap items-center justify-center gap-3">
            <button
              type="button"
              onClick={() => setReportOpen(true)}
              className="inline-flex h-11 items-center justify-center rounded-lg border border-line-strong px-4 text-sm font-semibold text-fg-muted transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
            >
              Reportar vaga
            </button>
          </div>
        </footer>
      </article>

      <ReportJobDialog
        jobId={job.id}
        open={reportOpen}
        onClose={() => setReportOpen(false)}
      />
    </div>
  );
}
