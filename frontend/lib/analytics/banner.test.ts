import { readFileSync } from "node:fs";
import path from "node:path";
import React from "react";
// @ts-expect-error @types/react-dom is not installed in devDependencies
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { getStoredConsent, setStoredConsent } from "./consent";
import { updateConsent } from "./service";
import { CONSENT_STORAGE_KEY } from "./types";

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...props
  }: {
    href: string;
    children: React.ReactNode;
  }) => React.createElement("a", { href, ...props }, children),
}));

import { CookieConsentBanner } from "@/components/privacy/CookieConsentBanner";
import {
  CookiePreferencesButton,
  CookiePreferencesModal,
} from "@/components/privacy/CookiePreferencesModal";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}

describe("PRIV-02: CookieConsentBanner and CookiePreferencesModal", () => {
  let storage: Record<string, string>;

  beforeEach(() => {
    storage = {};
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
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    });
    vi.stubGlobal("navigator", { webdriver: false });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders nothing on initial SSR pass (hydration-safe isMounted guard)", () => {
    const html = renderToStaticMarkup(React.createElement(CookieConsentBanner));
    expect(html).toBe("");

    const modalHtml = renderToStaticMarkup(
      React.createElement(CookiePreferencesModal)
    );
    expect(modalHtml).toBe("");
  });

  it("renders CookiePreferencesButton with accessible label", () => {
    const html = renderToStaticMarkup(
      React.createElement(CookiePreferencesButton)
    );
    expect(html).toContain("Preferências de cookies");
    expect(html).toContain('type="button"');
  });

  it("enforces equal visual weight between Aceitar and Rejeitar (anti-dark pattern)", () => {
    const bannerSrc = readFrontendFile(
      "components",
      "privacy",
      "CookieConsentBanner.tsx"
    );

    expect(bannerSrc).toContain("ACTION_BUTTON_CLASS");
    expect(bannerSrc).toContain("min-h-11");
    expect(bannerSrc).toContain("border-line-strong bg-surface");
    expect(bannerSrc).toContain("Aceitar");
    expect(bannerSrc).toContain("Rejeitar");

    // Both buttons use the exact same ACTION_BUTTON_CLASS
    const classOccurrences = bannerSrc.match(/className=\{ACTION_BUTTON_CLASS\}/g);
    expect(classOccurrences?.length).toBe(2);
  });

  it("wires consent persistence and GTM update for granted and denied choices", () => {
    setStoredConsent("granted");
    updateConsent({ analytics_storage: "granted" });

    expect(getStoredConsent()).toBe("granted");
    expect(JSON.parse(storage[CONSENT_STORAGE_KEY]).analytics).toBe("granted");
    expect(window.dataLayer).toContainEqual(
      expect.objectContaining({
        event: "consent_update",
        analytics_storage: "granted",
        ad_storage: "denied",
        ad_user_data: "denied",
        ad_personalization: "denied",
      })
    );

    setStoredConsent("denied");
    updateConsent({ analytics_storage: "denied" });

    expect(getStoredConsent()).toBe("denied");
    expect(JSON.parse(storage[CONSENT_STORAGE_KEY]).analytics).toBe("denied");
  });

  it("mounts CookieConsentBanner, CookiePreferencesModal, and footer trigger in PublicLayout", () => {
    const layoutSrc = readFrontendFile("app", "(public)", "layout.tsx");

    expect(layoutSrc).toContain("CookieConsentBanner");
    expect(layoutSrc).toContain("CookiePreferencesModal");
    expect(layoutSrc).toContain("CookiePreferencesButton");
    expect(layoutSrc).toContain("<CookieConsentBanner />");
    expect(layoutSrc).toContain("<CookiePreferencesModal />");
  });
});
