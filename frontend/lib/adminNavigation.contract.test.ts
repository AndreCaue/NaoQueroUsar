import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}

const TARGET_PAGES = [
  ["app", "admin", "paste", "page.tsx"],
  ["app", "admin", "review", "page.tsx"],
  ["app", "admin", "social-posts", "page.tsx"],
  ["app", "admin", "integracoes", "page.tsx"],
] as const;

describe("Phase 37 Admin navigation contract (NAV-01)", () => {
  it.each(TARGET_PAGES)(
    "renders explicit Voltar para Painel admin link in %s",
    (...segments) => {
      const source = readFrontendFile(...segments);
      expect(source).toContain("AdminBackToPanelLink");
      expect(source).toContain(
        '@/components/admin/AdminBackToPanelLink'
      );
    },
  );

  it("defines shared back link with exact label, href /admin, and focus-visible style", () => {
    const source = readFrontendFile(
      "components",
      "admin",
      "AdminBackToPanelLink.tsx",
    );
    expect(source).toContain('href="/admin"');
    expect(source).toContain("← Voltar para Painel admin");
    expect(source).toContain("text-fg-muted");
    expect(source).toContain("focus-visible:ring-2");
    expect(source).toContain("min-h-11");
  });

  it.each(TARGET_PAGES)(
    "has no history-dependent back navigation in %s",
    (...segments) => {
      const source = readFrontendFile(...segments);
      expect(source).not.toMatch(/router\.back\(|history\.back\(/);
    },
  );

  it("shared back link has no history-dependent back navigation", () => {
    const source = readFrontendFile(
      "components",
      "admin",
      "AdminBackToPanelLink.tsx",
    );
    expect(source).not.toMatch(/router\.back\(|history\.back\(/);
    expect(source).not.toMatch(/useRouter\(/);
  });
});
