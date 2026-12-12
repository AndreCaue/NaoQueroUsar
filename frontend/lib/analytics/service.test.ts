import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as publicEnv from "@/lib/publicEnv";
import {
  AnalyticsService,
  trackEvent,
  trackPageView,
  updateConsent,
} from "./service";
import { CONSENT_STORAGE_KEY } from "./types";

describe("AnalyticsService", () => {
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
      dispatchEvent: vi.fn(),
    });
    vi.stubGlobal("navigator", {
      webdriver: false,
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
  });

  it("returns silently on SSR when window is undefined", () => {
    vi.stubGlobal("window", undefined);
    expect(() => {
      trackEvent("job_search", { search_term: "dev" });
      trackPageView("/vagas");
      updateConsent("granted");
    }).not.toThrow();
  });

  it("initializes window.dataLayer when undefined before pushing (D-02)", () => {
    vi.stubGlobal("window", {
      dataLayer: undefined,
      localStorage: {
        getItem: (key: string) => storage[key] ?? null,
        setItem: (key: string, value: string) => {
          storage[key] = value;
        },
      },
      location: {
        hostname: "empreganoix.com.br",
        pathname: "/vagas",
        href: "https://empreganoix.com.br/vagas",
      },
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
    const event = window.dataLayer?.[0] as Record<string, unknown>;
    expect(event?.event).toBe("job_view");
    expect(event?.job_title).toContain("[sanitized]");
    expect(event?.job_title).not.toContain("rh@empresa.com");
  });

  it("handles trackPageView properly with sanitized page location", () => {
    trackPageView("/vagas", "Vagas de Emprego");

    expect(window.dataLayer?.length).toBe(1);
    const pageView = window.dataLayer?.[0] as Record<string, unknown>;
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

  it("performs a silent no-op when consent is pending (null) or denied", () => {
    // 1. Pending (null)
    delete storage[CONSENT_STORAGE_KEY];
    trackEvent("chatbot_open", {});
    trackPageView("/vagas");
    expect(window.dataLayer?.length).toBe(0);

    // 2. Denied
    storage[CONSENT_STORAGE_KEY] = JSON.stringify({
      analytics: "denied",
      updatedAt: "2026-12-08T12:00:00Z",
    });
    trackEvent("chatbot_open", {});
    trackPageView("/vagas");
    expect(window.dataLayer?.length).toBe(0);
  });

  it("performs a silent no-op when internal traffic is detected", () => {
    // 1. Admin route
    window.location.pathname = "/admin/vagas";
    trackEvent("job_search", { search_term: "dev" });
    expect(window.dataLayer?.length).toBe(0);

    // 2. Localhost
    window.location.pathname = "/vagas";
    window.location.hostname = "localhost";
    trackEvent("job_search", { search_term: "dev" });
    expect(window.dataLayer?.length).toBe(0);
  });

  it("is resilient when dataLayer.push throws (e.g. ad-blocker frozen array) (D-01)", () => {
    vi.stubEnv("NODE_ENV", "production");
    const consoleErrorSpy = vi.spyOn(console, "error").mockImplementation(() => {});

    vi.stubGlobal("window", {
      dataLayer: {
        push: () => {
          throw new Error("Blocked by browser extension");
        },
      },
      localStorage: {
        getItem: (key: string) => storage[key] ?? null,
      },
      location: {
        hostname: "empreganoix.com.br",
        pathname: "/vagas",
        href: "https://empreganoix.com.br",
      },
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
    vi.stubEnv("NODE_ENV", "development");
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

  it("pushes consent_update and calls window.gtag on updateConsent", () => {
    const gtagMock = vi.fn();
    window.gtag = gtagMock;

    updateConsent("granted");

    expect(gtagMock).toHaveBeenCalledWith("consent", "update", {
      analytics_storage: "granted",
      ad_storage: "denied",
      ad_user_data: "denied",
      ad_personalization: "denied",
    });

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "consent_update",
      analytics_storage: "granted",
      ad_storage: "denied",
      ad_user_data: "denied",
      ad_personalization: "denied",
    });
  });

  it("updateConsent suppresses dataLayer writes if internal traffic is detected", () => {
    window.location.pathname = "/admin/vagas";
    updateConsent("granted");
    expect(window.dataLayer?.length).toBe(0);
  });

  it("enriches event payloads with stored UTM params when available in sessionStorage", () => {
    vi.stubGlobal("window", {
      dataLayer: [],
      sessionStorage: {
        getItem: (key: string) =>
          key === "nqu_utm_params"
            ? JSON.stringify({ utm_source: "instagram", utm_medium: "social-bio" })
            : null,
      },
      localStorage: {
        getItem: (key: string) => storage[key] ?? null,
      },
      location: {
        hostname: "empreganoix.com.br",
        pathname: "/vagas",
        href: "https://empreganoix.com.br/vagas",
      },
    });

    trackEvent("job_search", { search_term: "desenvolvedor" });

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "job_search",
      utm_source: "instagram",
      utm_medium: "social-bio",
      search_term: "desenvolvedor",
    });
  });
});
