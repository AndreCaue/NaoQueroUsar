import { describe, expect, it } from "vitest";

import type { JobPublic } from "@/lib/api";
import { buildJobPostingJsonLd, serializeJsonLd } from "@/lib/seo/jobPosting";

function makeJob(overrides: Partial<JobPublic> = {}): JobPublic {
  return {
    id: "11111111-1111-4111-8111-111111111111",
    title: "Operador de Caixa",
    company: "Supermercado Central",
    activities: "Atendimento ao cliente e operação de caixa.",
    requirements: "Ensino médio completo.",
    salary: "R$ 2.500,00",
    benefits: "Vale transporte e vale alimentação.",
    city: "santa_barbara_doeste",
    status: "published",
    created_at: "2026-12-10T10:00:00Z",
    expires_at: "2026-12-24T10:00:00Z",
    ...overrides,
  };
}

describe("buildJobPostingJsonLd", () => {
  it("builds a complete Schema.org JobPosting from real JobPublic fields", () => {
    const jsonLd = buildJobPostingJsonLd(makeJob(), {
      url: "https://empreganoix.com.br/vagas/11111111-1111-4111-8111-111111111111",
    });

    expect(jsonLd["@context"]).toBe("https://schema.org");
    expect(jsonLd["@type"]).toBe("JobPosting");
    expect(jsonLd.title).toBe("Operador de Caixa");
    expect(jsonLd.datePosted).toBe("2026-12-10T10:00:00Z");
    expect(jsonLd.validThrough).toBe("2026-12-24T10:00:00Z");
    expect(jsonLd.url).toBe(
      "https://empreganoix.com.br/vagas/11111111-1111-4111-8111-111111111111",
    );
    expect(jsonLd.hiringOrganization).toEqual({
      "@type": "Organization",
      name: "Supermercado Central",
    });
    expect(jsonLd.jobLocation).toEqual({
      "@type": "Place",
      address: {
        "@type": "PostalAddress",
        addressLocality: "santa_barbara_doeste",
        addressRegion: "SP",
        addressCountry: "BR",
      },
    });
    expect(jsonLd.baseSalary).toEqual({
      "@type": "MonetaryAmount",
      currency: "BRL",
      value: {
        "@type": "QuantitativeValue",
        value: 2500,
        unitText: "MONTH",
      },
    });
  });

  it("uses cityLabel for canonical/slug cities", () => {
    const jsonLd = buildJobPostingJsonLd(makeJob({ city: "sumare" }));

    expect(jsonLd.jobLocation).toEqual({
      "@type": "Place",
      address: {
        "@type": "PostalAddress",
        addressLocality: "Sumaré",
        addressRegion: "SP",
        addressCountry: "BR",
      },
    });
  });

  it("omits hiringOrganization when company is null or whitespace (D-06)", () => {
    const withNull = buildJobPostingJsonLd(makeJob({ company: null }));
    expect("hiringOrganization" in withNull).toBe(false);

    const withSpaces = buildJobPostingJsonLd(makeJob({ company: "   " }));
    expect("hiringOrganization" in withSpaces).toBe(false);
  });

  it("omits baseSalary when salary is 'A combinar' but keeps original salary text in description (D-07)", () => {
    const jsonLd = buildJobPostingJsonLd(makeJob({ salary: "A combinar" }));

    expect("baseSalary" in jsonLd).toBe(false);
    expect(String(jsonLd.description)).toContain("Salário: A combinar");
  });

  it("formats minValue/maxValue in baseSalary for salary ranges", () => {
    const jsonLd = buildJobPostingJsonLd(
      makeJob({ salary: "R$ 2.000 a R$ 3.000" }),
    );

    expect(jsonLd.baseSalary).toEqual({
      "@type": "MonetaryAmount",
      currency: "BRL",
      value: {
        "@type": "QuantitativeValue",
        minValue: 2000,
        maxValue: 3000,
        unitText: "MONTH",
      },
    });
  });

  it("falls back description to title and city when all optional sections are empty", () => {
    const jsonLd = buildJobPostingJsonLd(
      makeJob({
        city: "americana",
        activities: null,
        requirements: null,
        benefits: null,
        salary: null,
      }),
    );

    expect(jsonLd.description).toBe("Operador de Caixa — Americana");
  });

  it("never fabricates employmentType, jobLocationType, or contact fields (D-08)", () => {
    const jsonLd = buildJobPostingJsonLd(makeJob());

    expect("employmentType" in jsonLd).toBe(false);
    expect("jobLocationType" in jsonLd).toBe(false);
    expect("contact_email" in jsonLd).toBe(false);
    expect("contact_phone" in jsonLd).toBe(false);
  });
});

describe("serializeJsonLd", () => {
  it("escapes '<' as \\u003c to prevent </script> injection", () => {
    const serialized = serializeJsonLd({
      title: "</script><script>alert(1)</script>",
    });

    expect(serialized).not.toContain("<");
    expect(serialized).toContain("\\u003c/script>");
  });
});
