import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}

function collectSourceFiles(dir: string): string[] {
  const results: string[] = [];
  for (const entry of readdirSync(dir)) {
    const fullPath = path.join(dir, entry);
    const stat = statSync(fullPath);
    if (stat.isDirectory()) {
      if (entry === "node_modules" || entry === ".next") continue;
      results.push(...collectSourceFiles(fullPath));
    } else if (
      (entry.endsWith(".ts") || entry.endsWith(".tsx")) &&
      !entry.endsWith(".test.ts") &&
      !entry.endsWith(".test.tsx")
    ) {
      results.push(fullPath);
    }
  }
  return results;
}

describe("Phase 46 & 47 Analytics and Privacy Architectural Contracts", () => {
  it("ANLY-01: window.dataLayer is isolated to lib/analytics/service.ts (and GTM loader/consent snippet in provider.tsx)", () => {
    const roots = ["app", "components", "lib"].map((d) =>
      path.resolve(process.cwd(), d)
    );
    const files = roots.flatMap(collectSourceFiles);

    const allowedRelative = new Set([
      path.normalize("lib/analytics/service.ts"),
      path.normalize("lib/analytics/provider.tsx"),
    ]);

    const violations: string[] = [];
    for (const file of files) {
      const rel = path.relative(process.cwd(), file);
      if (allowedRelative.has(path.normalize(rel))) continue;

      const content = readFileSync(file, "utf8");
      if (/\bdataLayer\b/.test(content)) {
        violations.push(rel);
      }
    }

    expect(violations).toEqual([]);
  });

  it("ANLY-02 / ANLY-03: app/layout.tsx mounts AnalyticsProvider around {children}", () => {
    const layout = readFrontendFile("app", "layout.tsx");

    expect(layout).toContain('import { AnalyticsProvider } from "@/lib/analytics"');
    expect(layout).toContain("<AnalyticsProvider>{children}</AnalyticsProvider>");
  });

  it("ANLY-02 / ANLY-03 / PRIV-01: AnalyticsProvider implements Consent Mode v2 Basic defaults and gatechecks", () => {
    const provider = readFrontendFile("lib", "analytics", "provider.tsx");

    expect(provider.startsWith('"use client"') || provider.startsWith("'use client'")).toBe(true);
    expect(provider).toContain('strategy="afterInteractive"');
    expect(provider).toContain("<Suspense");
    expect(provider).toContain("useSearchParams");
    expect(provider).toContain("usePathname");
    expect(provider).toContain("trackPageView");
    expect(provider).toContain("getGtmId");
    expect(provider).toContain("isAnalyticsEnabled");
    expect(provider).toContain("isInternalTraffic");
    expect(provider).toContain("getStoredConsent");
    expect(provider).toContain("'ad_storage': 'denied'");
    expect(provider).toContain("'ad_user_data': 'denied'");
    expect(provider).toContain("'ad_personalization': 'denied'");
    expect(provider).toContain("'analytics_storage': 'denied'");
    expect(provider).toContain('storedConsent === "granted"');
  });

  it("PRIV-01 / PRIV-04: lib/analytics/index.ts exports public consent and internal traffic modules", () => {
    const indexFile = readFrontendFile("lib", "analytics", "index.ts");

    expect(indexFile).toContain('export * from "./consent"');
    expect(indexFile).toContain('export * from "./internalTraffic"');
    expect(indexFile).toContain('export * from "./service"');
  });

  it("ANLY-02: .env.example documents NEXT_PUBLIC_GTM_ID and NEXT_PUBLIC_ANALYTICS_ENABLED", () => {
    const envExample = readFrontendFile(".env.example");

    expect(envExample).toContain("NEXT_PUBLIC_GTM_ID=");
    expect(envExample).toContain("NEXT_PUBLIC_ANALYTICS_ENABLED=");
  });
});
