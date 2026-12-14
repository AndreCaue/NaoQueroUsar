// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...rest
  }: {
    href: string;
    children: React.ReactNode;
    className?: string;
  }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

vi.mock("@/lib/publicEnv", () => ({
  isAnalyticsEnabled: () => true,
  getGtmId: () => "GTM-TEST123",
}));

vi.mock("@/lib/analytics/internalTraffic", () => ({
  isInternalTraffic: () => false,
}));

import { getStoredConsent, setStoredConsent } from "@/lib/analytics/consent";
import { CookieConsentBanner } from "./CookieConsentBanner";
import {
  CookiePreferencesButton,
  CookiePreferencesModal,
} from "./CookiePreferencesModal";

describe("CookieConsentBanner & CookiePreferencesModal (DOM)", () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.dataLayer = [];
    delete window.gtag;
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("renders banner with equal-prominence Reject and Accept buttons and /privacidade link when no prior decision exists", async () => {
    render(<CookieConsentBanner />);

    const banner = await screen.findByRole("complementary", {
      name: "Aviso de privacidade e cookies",
    });
    expect(banner).toBeInTheDocument();

    const rejectBtn = screen.getByRole("button", { name: "Rejeitar" });
    const acceptBtn = screen.getByRole("button", { name: "Aceitar" });
    expect(rejectBtn.className).toBe(acceptBtn.className);

    const privacyLink = screen.getByRole("link", {
      name: "Política de Privacidade",
    });
    expect(privacyLink).toHaveAttribute("href", "/privacidade");
  });

  it("persists granted in localStorage, updates dataLayer, dispatches nqu_consent_updated, and hides banner on Accept", async () => {
    const events: string[] = [];
    const listener = (e: Event) => {
      events.push((e as CustomEvent<string>).detail);
    };
    window.addEventListener("nqu_consent_updated", listener);

    render(<CookieConsentBanner />);

    const acceptBtn = await screen.findByRole("button", { name: "Aceitar" });
    fireEvent.click(acceptBtn);

    await waitFor(() => {
      expect(
        screen.queryByRole("complementary", {
          name: "Aviso de privacidade e cookies",
        })
      ).not.toBeInTheDocument();
    });

    expect(getStoredConsent()).toBe("granted");
    expect(events).toEqual(["granted"]);
    expect(
      window.dataLayer?.some(
        (entry) =>
          !Array.isArray(entry) &&
          entry.event === "consent_update" &&
          entry.analytics_storage === "granted"
      )
    ).toBe(true);

    window.removeEventListener("nqu_consent_updated", listener);
  });

  it("persists denied in localStorage, updates consent to denied, and hides banner on Reject", async () => {
    const events: string[] = [];
    const listener = (e: Event) => {
      events.push((e as CustomEvent<string>).detail);
    };
    window.addEventListener("nqu_consent_updated", listener);

    render(<CookieConsentBanner />);

    const rejectBtn = await screen.findByRole("button", { name: "Rejeitar" });
    fireEvent.click(rejectBtn);

    await waitFor(() => {
      expect(
        screen.queryByRole("complementary", {
          name: "Aviso de privacidade e cookies",
        })
      ).not.toBeInTheDocument();
    });

    expect(getStoredConsent()).toBe("denied");
    expect(events).toEqual(["denied"]);
    expect(
      window.dataLayer?.some(
        (entry) =>
          !Array.isArray(entry) &&
          entry.event === "consent_update" &&
          entry.analytics_storage === "denied"
      )
    ).toBe(true);

    window.removeEventListener("nqu_consent_updated", listener);
  });

  it("allows inspecting, revoking, re-accepting, and closing via Escape in CookiePreferencesModal", async () => {
    setStoredConsent("granted");

    render(
      <>
        <CookiePreferencesButton />
        <CookiePreferencesModal />
      </>
    );

    // Open modal
    fireEvent.click(
      screen.getByRole("button", { name: "Preferências de cookies" })
    );

    const dialog = await screen.findByRole("dialog");
    expect(dialog).toBeInTheDocument();
    expect(screen.getByText("Concedido")).toBeInTheDocument();

    // Revoke consent
    fireEvent.click(screen.getByRole("button", { name: "Rejeitar" }));

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(getStoredConsent()).toBe("denied");

    // Reopen and verify status is Negado, then re-accept
    fireEvent.click(
      screen.getByRole("button", { name: "Preferências de cookies" })
    );
    expect(await screen.findByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText("Negado")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Aceitar" }));
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(getStoredConsent()).toBe("granted");

    // Reopen and close with Escape
    fireEvent.click(
      screen.getByRole("button", { name: "Preferências de cookies" })
    );
    expect(await screen.findByRole("dialog")).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });
});
