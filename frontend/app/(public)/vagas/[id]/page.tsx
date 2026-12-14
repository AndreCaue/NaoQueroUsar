import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { cache } from "react";

import { JobDetailView } from "@/components/board/JobDetailView";
import { cityLabel } from "@/lib/cities";
import { isUuid } from "@/lib/filters";
import { fetchJob } from "@/lib/jobs";
import { buildJobPostingJsonLd, serializeJsonLd } from "@/lib/seo/jobPosting";
import { getSiteUrl } from "@/lib/seo/siteUrl";

const getCachedJob = cache(fetchJob);

type JobPageParams = Promise<{ id: string }>;

function buildMetaDescription(
  title: string,
  city: string,
  activities: string | null,
): string {
  const localizedCity = cityLabel(city) || city;
  const base = activities?.trim()
    ? `${title} em ${localizedCity}. ${activities.trim()}`
    : `${title} em ${localizedCity}. Candidate-se direto, sem cadastro e sem login no EmpregaNoix.`;
  return base.length > 155 ? `${base.slice(0, 152).trimEnd()}...` : base;
}

export async function generateMetadata({
  params,
}: {
  params: JobPageParams;
}): Promise<Metadata> {
  const { id } = await params;

  if (!isUuid(id)) {
    return {
      title: "Vaga não encontrada — EmpregaNoix",
      robots: { index: false, follow: false },
    };
  }

  const job = await getCachedJob(id);
  if (!job) {
    return {
      title: "Vaga não encontrada — EmpregaNoix",
      robots: { index: false, follow: false },
    };
  }

  const company = job.company?.trim();
  const title = `${job.title}${company ? ` — ${company}` : ""} | EmpregaNoix`;
  const description = buildMetaDescription(
    job.title,
    job.city,
    job.activities,
  );
  const canonicalPath = `/vagas/${job.id}`;
  const canonicalUrl = `${getSiteUrl()}${canonicalPath}`;

  return {
    title,
    description,
    alternates: {
      canonical: canonicalPath,
    },
    openGraph: {
      title,
      description,
      url: canonicalUrl,
      locale: "pt_BR",
      type: "article",
    },
  };
}

export default async function JobPage({ params }: { params: JobPageParams }) {
  const { id } = await params;

  if (!isUuid(id)) {
    notFound();
  }

  // BoardError intentionally propagates to (public)/error.tsx (HTTP 500 state).
  const job = await getCachedJob(id);
  if (!job) {
    notFound();
  }

  const jobUrl = `${getSiteUrl()}/vagas/${job.id}`;
  const jobPosting = buildJobPostingJsonLd(job, { url: jobUrl });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: serializeJsonLd(jobPosting) }}
      />
      <JobDetailView job={job} />
    </>
  );
}
