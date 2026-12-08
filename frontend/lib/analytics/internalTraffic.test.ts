import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { TOKEN_KEY } from "@/lib/auth";
import * as publicEnv from "@/lib/publicEnv";
import { isInternalTraffic } from "./internalTraffic";

describe("isInternalTraffic", () => {
  let storage: Record<string, string>;

  beforeEach(() => {
    vi.restoreAllMocks();
    storage = {};
    vi.stubGlobal("window", {
      localStorage: {
        getItem: (key: string) => storage[key] ?? null,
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
    vi.unstubAllEnvs();
  });

  it("returns true when analytics is globally disabled via env", () => {
    vi.spyOn(publicEnv, "isAnalyticsEnabled").mockReturnValue(false);
    expect(isInternalTraffic()).toBe(true);
  });

  it("returns true for /admin routes passed as argument or active pathname", () => {
    expect(isInternalTraffic("/admin")).toBe(true);
    expect(isInternalTraffic("/admin/vagas")).toBe(true);

    window.location.pathname = "/admin/configuracoes";
    expect(isInternalTraffic()).toBe(true);
  });

  it("returns true when admin token is stored in localStorage even on public routes", () => {
    storage[TOKEN_KEY] = "mock_admin_jwt_token";
    expect(isInternalTraffic("/vagas")).toBe(true);
    expect(isInternalTraffic("/")).toBe(true);
  });

  it("returns true when automated browser test (navigator.webdriver) is detected", () => {
    vi.stubGlobal("navigator", {
      webdriver: true,
    });
    expect(isInternalTraffic("/vagas")).toBe(true);
  });

  it("returns true on localhost and 127.0.0.1", () => {
    window.location.hostname = "localhost";
    expect(isInternalTraffic("/vagas")).toBe(true);

    window.location.hostname = "127.0.0.1";
    expect(isInternalTraffic("/vagas")).toBe(true);
  });

  it("returns true on Vercel preview environments", () => {
    vi.stubEnv("NEXT_PUBLIC_VERCEL_ENV", "preview");
    expect(isInternalTraffic("/vagas")).toBe(true);

    vi.stubEnv("NEXT_PUBLIC_VERCEL_ENV", "production");
    window.location.hostname = "branch-pr-123.vercel.app";
    expect(isInternalTraffic("/vagas")).toBe(true);
  });

  it("returns false for regular public visitors on production domain", () => {
    window.location.hostname = "empreganoix.com.br";
    window.location.pathname = "/vagas";
    expect(isInternalTraffic("/vagas")).toBe(false);
    expect(isInternalTraffic("/")).toBe(false);
    expect(isInternalTraffic("/sobre")).toBe(false);
  });

  it("is safe on SSR when window is undefined", () => {
    vi.stubGlobal("window", undefined);
    expect(isInternalTraffic("/vagas")).toBe(false);
    expect(isInternalTraffic("/admin/login")).toBe(true);
  });
});
