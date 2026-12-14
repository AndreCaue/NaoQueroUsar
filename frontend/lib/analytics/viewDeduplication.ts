import type { JobPublic } from "@/lib/api";
import { cityLabel } from "@/lib/cities";
import { trackEvent } from "./service";

export type JobViewSourceType = "modal_card" | "deep_link" | "chatbot" | "job_page";

const viewedJobIds = new Set<string>();

/**
 * Dispara o evento `job_view` no máximo uma vez por `job.id` durante a sessão
 * da aba atual (em memória), evitando duplicatas em re-renders, StrictMode ou
 * reabertura do modal na mesma sessão.
 */
export function trackJobViewOnce(
  job: JobPublic,
  sourceType: JobViewSourceType = "modal_card"
): void {
  if (!job?.id || viewedJobIds.has(job.id)) {
    return;
  }

  viewedJobIds.add(job.id);

  trackEvent("job_view", {
    job_id: job.id,
    job_title: job.title,
    company: job.company?.trim() || undefined,
    city: cityLabel(job.city),
    source_type: sourceType,
  });
}

/**
 * Limpa o estado de deduplicação em memória (uso exclusivo em testes).
 */
export function resetViewDeduplication(): void {
  viewedJobIds.clear();
}
