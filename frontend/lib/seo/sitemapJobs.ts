import type { JobListResponse, JobPublic } from "@/lib/api";

export const SITEMAP_PAGE_LIMIT = 50;
export const SITEMAP_MAX_PAGES = 40;
export const SITEMAP_TIMEOUT_MS = 8_000;

function getBackendApiUrl(): string {
  return (
    process.env.BACKEND_API_URL ??
    process.env.NEXT_PUBLIC_API_URL ??
    "http://localhost:8000"
  ).replace(/\/+$/, "");
}

export async function fetchSitemapJobs(): Promise<JobPublic[]> {
  const apiUrl = getBackendApiUrl();
  const collected: JobPublic[] = [];

  try {
    for (let page = 1; page <= SITEMAP_MAX_PAGES; page += 1) {
      const response = await fetch(
        `${apiUrl}/api/v1/public/jobs?page=${page}&limit=${SITEMAP_PAGE_LIMIT}`,
        {
          cache: "no-store",
          signal: AbortSignal.timeout(SITEMAP_TIMEOUT_MS),
        },
      );

      if (!response.ok) {
        return [];
      }

      const data = (await response.json()) as JobListResponse;
      const items = Array.isArray(data.items) ? data.items : [];
      collected.push(...items);

      if (
        items.length < SITEMAP_PAGE_LIMIT ||
        collected.length >= data.total ||
        items.length === 0
      ) {
        break;
      }
    }

    return collected;
  } catch {
    return [];
  }
}
