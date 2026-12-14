import { afterEach, describe, expect, it, vi } from "vitest";

import robots from "@/app/robots";
import sitemap, { dynamic } from "@/app/sitemap";
import * as sitemapJobs from "@/lib/seo/sitemapJobs";

describe("robots.ts", () => {
  it("allows public routes, disallows /admin and /admin/, and points to sitemap.xml", () => {
    const result = robots();
    const rules = Array.isArray(result.rules) ? result.rules[0] : result.rules;

    expect(rules?.userAgent).toBe("*");
    expect(rules?.allow).toEqual([
      "/",
      "/vagas/",
      "/doacoes",
      "/privacidade",
      "/termos-de-uso",
    ]);
    expect(rules?.disallow).toEqual(["/admin", "/admin/"]);
    expect(result.sitemap).toMatch(/\/sitemap\.xml$/);
  });
});

describe("sitemap.ts", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("exports dynamic = 'force-dynamic'", () => {
    expect(dynamic).toBe("force-dynamic");
  });

  it("includes static routes and dynamic job routes with lastModified", async () => {
    vi.spyOn(sitemapJobs, "fetchSitemapJobs").mockResolvedValue([
      {
        id: "11111111-1111-4111-8111-111111111111",
        title: "Auxiliar Administrativo",
        company: "Padaria Central",
        activities: null,
        requirements: null,
        salary: null,
        benefits: null,
        city: "sao_paulo",
        status: "published",
        created_at: "2026-12-10T10:00:00Z",
        expires_at: "2026-12-24T10:00:00Z",
      },
    ]);

    const entries = await sitemap();
    const urls = entries.map((entry) => entry.url);

    expect(urls).toContain("https://empreganoix.com.br/");
    expect(urls).toContain("https://empreganoix.com.br/doacoes");
    expect(urls).toContain("https://empreganoix.com.br/privacidade");
    expect(urls).toContain("https://empreganoix.com.br/termos-de-uso");
    expect(urls).toContain(
      "https://empreganoix.com.br/vagas/11111111-1111-4111-8111-111111111111",
    );

    const jobEntry = entries.find((entry) =>
      entry.url.endsWith("/vagas/11111111-1111-4111-8111-111111111111"),
    );
    expect(jobEntry?.lastModified).toEqual(new Date("2026-12-10T10:00:00Z"));
  });

  it("still returns the 4 static routes when fetchSitemapJobs returns []", async () => {
    vi.spyOn(sitemapJobs, "fetchSitemapJobs").mockResolvedValue([]);

    const entries = await sitemap();
    expect(entries).toHaveLength(4);
  });
});
