import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as publicEnv from "@/lib/publicEnv";
import { AnalyticsService, trackEvent, trackPageView } from "./service";

describe("AnalyticsService", () => {
  const originalNodeEnv = process.env.NODE_ENV;

  beforeEach(() => {
    vi.restoreAllMocks();
    vi.stubGlobal("window", {
      dataLayer: [],
      location: {
        href: "https://empreganoix.com.br/vagas",
      },
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    process.env.NODE_ENV = originalNodeEnv;
  });

  it("returns silently on SSR when window is undefined", () => {
    vi.stubGlobal("window", undefined);
    expect(() => {
      trackEvent("job_search", { search_term: "dev" });
      trackPageView("/vagas");
    }).not.toThrow();
  });

  it("initializes window.dataLayer when undefined before pushing (D-02)", () => {
    vi.stubGlobal("window", {
      dataLayer: undefined,
      location: { href: "https://empreganoix.com.br/vagas" },
    });

    trackEvent("filter_applied", {
      filter_type: "city",
      filter_value: "São Paulo",
    });

    expect(window.dataLayer).toBeDefined();
    expect(Array.isArray(window.dataLayer)).toBe(true);
    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "filter_applied",
      filter_type: "city",
      filter_value: "São Paulo",
    });
  });

  it("sanitizes PII and truncates parameters before pushing to dataLayer", () => {
    trackEvent("job_view", {
      job_id: "job-123",
      job_title: "Dev em rh@empresa.com",
      city: "São Paulo",
    });

    expect(window.dataLayer?.length).toBe(1);
    const event = window.dataLayer?.[0];
    expect(event?.event).toBe("job_view");
    expect(event?.job_title).toContain("[sanitized]");
    expect(event?.job_title).not.toContain("rh@empresa.com");
  });

  it("handles trackPageView properly with sanitized page location", () => {
    trackPageView("/vagas", "Vagas de Emprego");

    expect(window.dataLayer?.length).toBe(1);
    const pageView = window.dataLayer?.[0];
    expect(pageView?.event).toBe("page_view");
    expect(pageView?.page_path).toBe("/vagas");
    expect(pageView?.page_title).toBe("Vagas de Emprego");
    expect(pageView?.page_location).toBe("https://empreganoix.com.br/vagas");
  });

  it("performs a silent no-op when analytics is disabled via env", () => {
    vi.spyOn(publicEnv, "isAnalyticsEnabled").mockReturnValue(false);

    trackEvent("chatbot_open", {});
    trackPageView("/vagas");

    expect(window.dataLayer?.length).toBe(0);
  });

  it("is resilient when dataLayer.push throws (e.g. ad-blocker frozen array) (D-01)", () => {
    process.env.NODE_ENV = "production";
    const consoleErrorSpy = vi.spyOn(console, "error").mockImplementation(() => {});

    vi.stubGlobal("window", {
      dataLayer: {
        push: () => {
          throw new Error("Blocked by browser extension");
        },
      },
      location: { href: "https://empreganoix.com.br" },
    });

    expect(() => {
      trackEvent("job_apply_click", {
        job_id: "job-1",
        channel: "whatsapp",
      });
    }).not.toThrow();

    expect(consoleErrorSpy).not.toHaveBeenCalled();
  });

  it("logs console.debug with [Analytics] in development mode (D-04)", () => {
    process.env.NODE_ENV = "development";
    const debugSpy = vi.spyOn(console, "debug").mockImplementation(() => {});

    trackEvent("search_no_results", {
      search_term: "astronauta",
    });

    expect(debugSpy).toHaveBeenCalledWith(
      "[Analytics]",
      expect.objectContaining({
        event: "search_no_results",
        search_term: "astronauta",
      })
    );
  });
});
