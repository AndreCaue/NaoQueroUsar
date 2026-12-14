import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchSitemapJobs, SITEMAP_PAGE_LIMIT } from "@/lib/seo/sitemapJobs";
import {
  DEFAULT_SITE_URL,
  parseGoogleSiteVerification,
  parseSiteUrl,
} from "@/lib/seo/siteUrl";

function makeJob(id: string) {
  return {
    id,
    title: `Vaga ${id}`,
    company: null,
    activities: null,
    requirements: null,
    salary: null,
    benefits: null,
    city: "sao_paulo",
    status: "published" as const,
    created_at: "2026-12-10T10:00:00Z",
    expires_at: "2026-12-24T10:00:00Z",
  };
}

describe("parseSiteUrl", () => {
  it("falls back to DEFAULT_SITE_URL when absent, empty, or non-http(s)", () => {
    expect(parseSiteUrl(undefined)).toBe(DEFAULT_SITE_URL);
    expect(parseSiteUrl("")).toBe(DEFAULT_SITE_URL);
    expect(parseSiteUrl("   ")).toBe(DEFAULT_SITE_URL);
    expect(parseSiteUrl("ftp://empreganoix.com.br")).toBe(DEFAULT_SITE_URL);
    expect(parseSiteUrl("empreganoix.com.br")).toBe(DEFAULT_SITE_URL);
  });

  it("trims whitespace and trailing slashes from valid http/https URLs", () => {
    expect(parseSiteUrl("https://empreganoix.com.br///")).toBe(
      "https://empreganoix.com.br",
    );
    expect(parseSiteUrl("  http://localhost:3000/  ")).toBe(
      "http://localhost:3000",
    );
  });
});

describe("parseGoogleSiteVerification", () => {
  it("returns null when absent or empty", () => {
    expect(parseGoogleSiteVerification(undefined)).toBeNull();
    expect(parseGoogleSiteVerification("")).toBeNull();
    expect(parseGoogleSiteVerification("   ")).toBeNull();
  });

  it("returns trimmed verification token", () => {
    expect(parseGoogleSiteVerification("  abc123token  ")).toBe("abc123token");
  });
});

describe("fetchSitemapJobs", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("paginates with limit=50 until all items are collected", async () => {
    const page1Items = Array.from({ length: SITEMAP_PAGE_LIMIT }, (_, i) =>
      makeJob(`job-1-${i}`),
    );
    const page2Items = [makeJob("job-2-0"), makeJob("job-2-1")];

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          items: page1Items,
          page: 1,
          limit: 50,
          total: 52,
          available_cities: ["sao_paulo"],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          items: page2Items,
          page: 2,
          limit: 50,
          total: 52,
          available_cities: ["sao_paulo"],
        }),
      });

    vi.stubGlobal("fetch", fetchMock);

    const jobs = await fetchSitemapJobs();

    expect(jobs).toHaveLength(52);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[0]?.[0]).toContain("page=1&limit=50");
    expect(fetchMock.mock.calls[1]?.[0]).toContain("page=2&limit=50");
    expect(fetchMock.mock.calls[0]?.[1]).toMatchObject({ cache: "no-store" });
  });

  it("degrades safely to [] on HTTP 500 without throwing", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 500,
      }),
    );

    await expect(fetchSitemapJobs()).resolves.toEqual([]);
  });

  it("degrades safely to [] on network error or timeout without throwing", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new DOMException("Timed out", "TimeoutError")),
    );

    await expect(fetchSitemapJobs()).resolves.toEqual([]);
  });
});
