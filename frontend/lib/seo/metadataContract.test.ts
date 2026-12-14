import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

import { generateMetadata as generateHomeMetadata } from "@/app/(public)/page";
import { metadata as doacoesMetadata } from "@/app/(public)/doacoes/page";
import { metadata as privacidadeMetadata } from "@/app/(public)/privacidade/page";
import { metadata as termosMetadata } from "@/app/(public)/termos-de-uso/page";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}

describe("SEO Metadata Contracts (SEOO-01)", () => {
  it("Home generateMetadata always sets canonical '/' and pt_BR Open Graph", async () => {
    const meta = await generateHomeMetadata({
      searchParams: Promise.resolve({}),
    });

    expect(meta.title).toBe("EmpregaNoix — Vagas sem cadastro");
    expect(meta.description).toBeTruthy();
    expect(meta.alternates?.canonical).toBe("/");
    expect(meta.openGraph).toMatchObject({
      url: "/",
      locale: "pt_BR",
      type: "website",
    });
    expect(meta.robots).toBeUndefined();
  });

  it("Home generateMetadata emits noindex, follow when ?q= or ?vaga= is present", async () => {
    const withQuery = await generateHomeMetadata({
      searchParams: Promise.resolve({ q: "caixa" }),
    });
    expect(withQuery.alternates?.canonical).toBe("/");
    expect(withQuery.robots).toEqual({ index: false, follow: true });

    const withVaga = await generateHomeMetadata({
      searchParams: Promise.resolve({
        vaga: "11111111-1111-4111-8111-111111111111",
      }),
    });
    expect(withVaga.alternates?.canonical).toBe("/");
    expect(withVaga.robots).toEqual({ index: false, follow: true });
  });

  it("Static public pages export title, description, canonical, and pt_BR Open Graph", () => {
    expect(doacoesMetadata).toMatchObject({
      title: "Doações — EmpregaNoix",
      alternates: { canonical: "/doacoes" },
      openGraph: { url: "/doacoes", locale: "pt_BR", type: "website" },
    });
    expect(doacoesMetadata.description).toBeTruthy();

    expect(privacidadeMetadata).toMatchObject({
      title: "Política de Privacidade — EmpregaNoix",
      alternates: { canonical: "/privacidade" },
      openGraph: { url: "/privacidade", locale: "pt_BR", type: "website" },
    });
    expect(privacidadeMetadata.description).toBeTruthy();

    expect(termosMetadata).toMatchObject({
      title: "Termos de Uso — EmpregaNoix",
      alternates: { canonical: "/termos-de-uso" },
      openGraph: { url: "/termos-de-uso", locale: "pt_BR", type: "website" },
    });
    expect(termosMetadata.description).toBeTruthy();
  });

  it("Public layout wires getSiteUrl() and getGoogleSiteVerification()", () => {
    const layout = readFrontendFile("app", "(public)", "layout.tsx");

    expect(layout).toContain("getSiteUrl()");
    expect(layout).toContain("getGoogleSiteVerification()");
    expect(layout).toContain("verification: { google: googleVerification }");
    expect(layout).toContain('locale: "pt_BR"');
  });

  it("Admin layout sets robots noindex, nofollow", () => {
    const adminLayout = readFrontendFile("app", "admin", "layout.tsx");

    expect(adminLayout).toContain("index: false");
    expect(adminLayout).toContain("follow: false");
  });
});
