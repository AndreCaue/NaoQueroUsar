import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}

describe("Individual Job Page & JSON-LD Architectural Contracts (SEOO-02)", () => {
  it("/vagas/[id]/page.tsx validates UUID, caches fetchJob, uses notFound(), propagates BoardError, and emits JobPosting JSON-LD", () => {
    const page = readFrontendFile("app", "(public)", "vagas", "[id]", "page.tsx");

    expect(page).toContain("cache(fetchJob)");
    expect(page).toContain("isUuid(id)");
    expect(page).toContain("notFound()");
    expect(page).toContain("buildJobPostingJsonLd");
    expect(page).toContain("serializeJsonLd");
    expect(page).toContain('type="application/ld+json"');
    expect(page).toContain("alternates:");
    expect(page).toContain("canonical: canonicalPath");
    expect(page).not.toMatch(/catch\s*\([^)]*\)\s*\{[^}]*notFound/);
  });

  it("/vagas/[id]/not-found.tsx renders pt-BR 404 copy and link to '/'", () => {
    const notFoundPage = readFrontendFile(
      "app",
      "(public)",
      "vagas",
      "[id]",
      "not-found.tsx",
    );

    expect(notFoundPage).toContain("Vaga não encontrada");
    expect(notFoundPage).toContain('href="/"');
    expect(notFoundPage).toContain("Ver todas as vagas");
  });

  it("Home (public)/page.tsx does NOT emit JobPosting or application/ld+json (D-05)", () => {
    const homePage = readFrontendFile("app", "(public)", "page.tsx");

    expect(homePage).not.toContain("JobPosting");
    expect(homePage).not.toContain("application/ld+json");
  });

  it("JobDetailView.tsx tracks 'job_page', mounts RevealContact & ReportJobDialog, and links to '/'", () => {
    const view = readFrontendFile("components", "board", "JobDetailView.tsx");

    expect(view).toContain('trackJobViewOnce(job, "job_page")');
    expect(view).toContain("<RevealContact");
    expect(view).toContain("<ReportJobDialog");
    expect(view).toContain('href="/"');
    expect(view).toContain("Ver todas as vagas");
    expect(view).not.toContain("dangerouslySetInnerHTML");
  });

  it("JobDetailDialog.tsx includes a link to /vagas/${job.id} ('Abrir página da vaga')", () => {
    const dialog = readFrontendFile("components", "board", "JobDetailDialog.tsx");

    expect(dialog).toContain("href={`/vagas/${job.id}`}");
    expect(dialog).toContain("Abrir página da vaga");
  });
});
