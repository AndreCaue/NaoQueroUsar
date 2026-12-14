import type { MetadataRoute } from "next";

import { fetchSitemapJobs } from "@/lib/seo/sitemapJobs";
import { getSiteUrl } from "@/lib/seo/siteUrl";

export const dynamic = "force-dynamic";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const siteUrl = getSiteUrl();
  const jobs = await fetchSitemapJobs();

  const staticRoutes: MetadataRoute.Sitemap = [
    { url: `${siteUrl}/`, changeFrequency: "hourly", priority: 1 },
    { url: `${siteUrl}/doacoes`, changeFrequency: "monthly", priority: 0.4 },
    { url: `${siteUrl}/privacidade`, changeFrequency: "monthly", priority: 0.3 },
    {
      url: `${siteUrl}/termos-de-uso`,
      changeFrequency: "monthly",
      priority: 0.3,
    },
  ];

  const jobRoutes: MetadataRoute.Sitemap = jobs.map((job) => ({
    url: `${siteUrl}/vagas/${job.id}`,
    lastModified: new Date(job.created_at),
    changeFrequency: "daily",
    priority: 0.8,
  }));

  return [...staticRoutes, ...jobRoutes];
}
