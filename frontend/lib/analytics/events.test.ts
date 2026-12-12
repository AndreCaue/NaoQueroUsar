import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { trackEvent } from "./service";
import { CONSENT_STORAGE_KEY } from "./types";

describe("Analytics Board Events (job_search, filter_applied, search_no_results)", () => {
  let storage: Record<string, string>;

  beforeEach(() => {
    vi.restoreAllMocks();

    storage = {
      [CONSENT_STORAGE_KEY]: JSON.stringify({
        analytics: "granted",
        updatedAt: "2026-12-08T12:00:00Z",
      }),
    };

    vi.stubGlobal("window", {
      dataLayer: [],
      localStorage: {
        getItem: (key: string) => storage[key] ?? null,
        setItem: (key: string, value: string) => {
          storage[key] = value;
        },
        removeItem: (key: string) => {
          delete storage[key];
        },
      },
      location: {
        hostname: "empreganoix.com.br",
        pathname: "/vagas",
        href: "https://empreganoix.com.br/vagas",
      },
    });
    vi.stubGlobal("navigator", {
      webdriver: false,
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("sanitizes PII and limits search_term to 100 characters for job_search", () => {
    const rawTerm =
      "contato rh@empresa.com telefone (19) 99887-6655 " + "a".repeat(100);

    trackEvent("job_search", {
      search_term: rawTerm,
      city_filter: "americana",
      results_count: 5,
    });

    expect(window.dataLayer?.length).toBe(1);
    const event = window.dataLayer?.[0] as Record<string, unknown>;
    expect(event?.event).toBe("job_search");
    expect(event?.city_filter).toBe("americana");
    expect(event?.results_count).toBe(5);

    const term = event?.search_term as string;
    expect(term).not.toContain("rh@empresa.com");
    expect(term).not.toContain("99887-6655");
    expect(term).toContain("[sanitized]");
    expect(term.length).toBeLessThanOrEqual(100);
  });

  it("emits structured parameters for filter_applied with city and sort", () => {
    trackEvent("filter_applied", {
      filter_type: "city",
      filter_value: "santa-barbara-doeste",
    });

    trackEvent("filter_applied", {
      filter_type: "sort",
      filter_value: "recentes",
    });

    expect(window.dataLayer?.length).toBe(2);
    expect(window.dataLayer?.[0]).toEqual({
      event: "filter_applied",
      filter_type: "city",
      filter_value: "santa-barbara-doeste",
    });
    expect(window.dataLayer?.[1]).toEqual({
      event: "filter_applied",
      filter_type: "sort",
      filter_value: "recentes",
    });
  });

  it("emits search_no_results with search_term and city_filter", () => {
    trackEvent("search_no_results", {
      search_term: "analista fiscal pleno",
      city_filter: "sumare",
    });

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "search_no_results",
      search_term: "analista fiscal pleno",
      city_filter: "sumare",
    });
  });
});
