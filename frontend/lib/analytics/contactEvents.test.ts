import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { trackEvent } from "./service";
import { CONSENT_STORAGE_KEY } from "./types";

describe("Analytics Contact Events (job_apply_click, whatsapp_click, email_click)", () => {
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

  it("dispatches job_apply_click as a Key Event with job_id and channel", () => {
    trackEvent("job_apply_click", {
      job_id: "job-303",
      channel: "whatsapp",
    });

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "job_apply_click",
      job_id: "job-303",
      channel: "whatsapp",
    });
  });

  it("dispatches whatsapp_click with job_id and channel without exposing phone numbers", () => {
    trackEvent("whatsapp_click", {
      job_id: "job-303",
      channel: "whatsapp",
    });

    expect(window.dataLayer?.length).toBe(1);
    const payload = window.dataLayer?.[0] as Record<string, unknown>;
    expect(payload).toEqual({
      event: "whatsapp_click",
      job_id: "job-303",
      channel: "whatsapp",
    });
    expect("contact_phone" in payload).toBe(false);
    expect("phone" in payload).toBe(false);
  });

  it("dispatches email_click with job_id and channel without exposing email addresses", () => {
    trackEvent("email_click", {
      job_id: "job-303",
      channel: "email",
    });

    expect(window.dataLayer?.length).toBe(1);
    const payload = window.dataLayer?.[0] as Record<string, unknown>;
    expect(payload).toEqual({
      event: "email_click",
      job_id: "job-303",
      channel: "email",
    });
    expect("contact_email" in payload).toBe(false);
    expect("email" in payload).toBe(false);
  });
});
