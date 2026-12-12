import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { JobPublic } from "@/lib/api";
import { CONSENT_STORAGE_KEY } from "./types";
import {
  resetViewDeduplication,
  trackJobViewOnce,
} from "./viewDeduplication";

function makeJob(overrides: Partial<JobPublic> = {}): JobPublic {
  return {
    id: "job-101",
    title: "Atendente de Loja",
    company: "  Mercado Central  ",
    city: "santa-barbara-doeste",
    activities: "Atendimento ao cliente",
    requirements: "Ensino médio completo",
    benefits: "VT + VR",
    salary: "R$ 2.000",
    status: "published",
    created_at: "2026-12-01T10:00:00Z",
    expires_at: "2026-12-15T10:00:00Z",
    ...overrides,
  };
}

describe("viewDeduplication", () => {
  let storage: Record<string, string>;

  beforeEach(() => {
    vi.restoreAllMocks();
    resetViewDeduplication();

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
    resetViewDeduplication();
  });

  it("dispatches job_view once with formatted cityLabel and permitted fields", () => {
    const job = makeJob();

    trackJobViewOnce(job, "modal_card");

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "job_view",
      job_id: "job-101",
      job_title: "Atendente de Loja",
      company: "Mercado Central",
      city: "Santa Bárbara d'Oeste",
      source_type: "modal_card",
    });
  });

  it("omits company when blank or null and supports deep_link source_type", () => {
    const job = makeJob({ id: "job-202", company: "   ", city: "sumare" });

    trackJobViewOnce(job, "deep_link");

    expect(window.dataLayer?.length).toBe(1);
    const payload = window.dataLayer?.[0] as Record<string, unknown>;
    expect(payload).toEqual({
      event: "job_view",
      job_id: "job-202",
      job_title: "Atendente de Loja",
      city: "Sumaré",
      source_type: "deep_link",
    });
    expect("company" in payload).toBe(false);
  });

  it("deduplicates subsequent calls for the same job.id in the same session", () => {
    const job = makeJob({ id: "job-dup" });

    trackJobViewOnce(job, "modal_card");
    trackJobViewOnce(job, "modal_card");
    trackJobViewOnce(job, "deep_link");

    expect(window.dataLayer?.length).toBe(1);

    const otherJob = makeJob({ id: "job-other" });
    trackJobViewOnce(otherJob, "modal_card");

    expect(window.dataLayer?.length).toBe(2);
  });

  it("allows re-tracking after resetViewDeduplication() in tests", () => {
    const job = makeJob({ id: "job-reset" });

    trackJobViewOnce(job, "modal_card");
    expect(window.dataLayer?.length).toBe(1);

    resetViewDeduplication();
    trackJobViewOnce(job, "deep_link");

    expect(window.dataLayer?.length).toBe(2);
    expect((window.dataLayer?.[1] as Record<string, unknown>).source_type).toBe(
      "deep_link"
    );
  });
});
