// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mockState = vi.hoisted(() => ({
  pathname: "/",
  searchParamsString: "",
  analyticsEnabled: true,
  gtmId: "GTM-TEST123" as string | null,
  internalTraffic: false,
}));

const mockTrackPageView = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  usePathname: () => mockState.pathname,
  useSearchParams: () => new URLSearchParams(mockState.searchParamsString),
}));

vi.mock("next/script", () => ({
  default: ({
    id,
    strategy,
  }: {
    id?: string;
    strategy?: string;
    dangerouslySetInnerHTML?: { __html: string };
  }) => <script data-testid={id} data-strategy={strategy} />,
}));

vi.mock("@/lib/publicEnv", () => ({
  isAnalyticsEnabled: () => mockState.analyticsEnabled,
  getGtmId: () => mockState.gtmId,
}));

vi.mock("@/lib/analytics/internalTraffic", () => ({
  isInternalTraffic: (pathname?: string | null) =>
    mockState.internalTraffic || Boolean(pathname?.startsWith("/admin")),
}));

vi.mock("@/lib/analytics/service", () => ({
  trackPageView: mockTrackPageView,
}));

import { AnalyticsProvider } from "./provider";
import { CONSENT_STORAGE_KEY } from "./types";

describe("AnalyticsProvider (DOM & lifecycle)", () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.sessionStorage.clear();
    mockState.pathname = "/";
    mockState.searchParamsString = "";
    mockState.analyticsEnabled = true;
    mockState.gtmId = "GTM-TEST123";
    mockState.internalTraffic = false;
    mockTrackPageView.mockReset();
    document.title = "EmpregaNoix";
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("mounts gtm-consent-default but suppresses gtm-loader and trackPageView when consent is null", () => {
    render(
      <AnalyticsProvider>
        <div>Conteúdo público</div>
      </AnalyticsProvider>
    );

    expect(screen.getByText("Conteúdo público")).toBeInTheDocument();
    expect(screen.getByTestId("gtm-consent-default")).toBeInTheDocument();
    expect(screen.queryByTestId("gtm-loader")).not.toBeInTheDocument();
    expect(mockTrackPageView).not.toHaveBeenCalled();
  });

  it("reacts to nqu_consent_updated granted and revoked (denied) events", async () => {
    render(
      <AnalyticsProvider>
        <div>App</div>
      </AnalyticsProvider>
    );

    expect(screen.queryByTestId("gtm-loader")).not.toBeInTheDocument();

    act(() => {
      window.dispatchEvent(
        new CustomEvent("nqu_consent_updated", { detail: "granted" })
      );
    });

    await waitFor(() => {
      expect(screen.getByTestId("gtm-loader")).toBeInTheDocument();
      expect(mockTrackPageView).toHaveBeenCalledTimes(1);
      expect(mockTrackPageView).toHaveBeenCalledWith("/", "EmpregaNoix");
    });

    act(() => {
      window.dispatchEvent(
        new CustomEvent("nqu_consent_updated", { detail: "denied" })
      );
    });

    await waitFor(() => {
      expect(screen.queryByTestId("gtm-loader")).not.toBeInTheDocument();
    });
    expect(mockTrackPageView).toHaveBeenCalledTimes(1);
  });

  it("tracks SPA navigation once per unique pathname + searchParams without duplicates", async () => {
    window.localStorage.setItem(
      CONSENT_STORAGE_KEY,
      JSON.stringify({ analytics: "granted", updatedAt: "2026-12-14T00:00:00Z" })
    );

    const { rerender } = render(
      <AnalyticsProvider>
        <div>Board</div>
      </AnalyticsProvider>
    );

    await waitFor(() => {
      expect(mockTrackPageView).toHaveBeenCalledTimes(1);
      expect(mockTrackPageView).toHaveBeenLastCalledWith("/", "EmpregaNoix");
    });

    // Re-render with identical URL must not duplicate page_view
    rerender(
      <AnalyticsProvider>
        <div>Board re-rendered</div>
      </AnalyticsProvider>
    );
    expect(mockTrackPageView).toHaveBeenCalledTimes(1);

    // Navigate to job page
    mockState.pathname = "/vagas/123";
    rerender(
      <AnalyticsProvider>
        <div>Vaga 123</div>
      </AnalyticsProvider>
    );

    await waitFor(() => {
      expect(mockTrackPageView).toHaveBeenCalledTimes(2);
      expect(mockTrackPageView).toHaveBeenLastCalledWith(
        "/vagas/123",
        "EmpregaNoix"
      );
    });

    // Change query params
    mockState.searchParamsString = "city=americana";
    rerender(
      <AnalyticsProvider>
        <div>Vaga 123 filtrada</div>
      </AnalyticsProvider>
    );

    await waitFor(() => {
      expect(mockTrackPageView).toHaveBeenCalledTimes(3);
      expect(mockTrackPageView).toHaveBeenLastCalledWith(
        "/vagas/123?city=americana",
        "EmpregaNoix"
      );
    });
  });

  it("suppresses GTM scripts and tracking on /admin/* routes and internal sessions", () => {
    window.localStorage.setItem(
      CONSENT_STORAGE_KEY,
      JSON.stringify({ analytics: "granted", updatedAt: "2026-12-14T00:00:00Z" })
    );

    mockState.pathname = "/admin/review";
    const { rerender } = render(
      <AnalyticsProvider>
        <div>Admin</div>
      </AnalyticsProvider>
    );

    expect(screen.queryByTestId("gtm-consent-default")).not.toBeInTheDocument();
    expect(screen.queryByTestId("gtm-loader")).not.toBeInTheDocument();
    expect(mockTrackPageView).not.toHaveBeenCalled();

    // Public route but internal traffic active
    mockState.pathname = "/";
    mockState.internalTraffic = true;
    rerender(
      <AnalyticsProvider>
        <div>Internal public</div>
      </AnalyticsProvider>
    );

    expect(screen.queryByTestId("gtm-consent-default")).not.toBeInTheDocument();
    expect(screen.queryByTestId("gtm-loader")).not.toBeInTheDocument();
    expect(mockTrackPageView).not.toHaveBeenCalled();
  });

  it("renders children safely when analytics is disabled, GTM ID is missing, or dataLayer throws", () => {
    window.localStorage.setItem(
      CONSENT_STORAGE_KEY,
      JSON.stringify({ analytics: "granted", updatedAt: "2026-12-14T00:00:00Z" })
    );

    mockState.analyticsEnabled = false;
    const { rerender } = render(
      <AnalyticsProvider>
        <div>Modo desativado</div>
      </AnalyticsProvider>
    );
    expect(screen.getByText("Modo desativado")).toBeInTheDocument();
    expect(screen.queryByTestId("gtm-consent-default")).not.toBeInTheDocument();
    expect(screen.queryByTestId("gtm-loader")).not.toBeInTheDocument();
    expect(mockTrackPageView).not.toHaveBeenCalled();

    mockState.analyticsEnabled = true;
    mockState.gtmId = "";
    rerender(
      <AnalyticsProvider>
        <div>Sem GTM ID</div>
      </AnalyticsProvider>
    );
    expect(screen.getByText("Sem GTM ID")).toBeInTheDocument();
    expect(screen.queryByTestId("gtm-loader")).not.toBeInTheDocument();

    // Simulate ad-blocker / broken dataLayer
    mockState.gtmId = "GTM-TEST123";
    Object.defineProperty(window, "dataLayer", {
      configurable: true,
      value: {
        push: () => {
          throw new Error("Blocked by ad-blocker");
        },
      },
    });
    expect(() =>
      rerender(
        <AnalyticsProvider>
          <div>Com bloqueador</div>
        </AnalyticsProvider>
      )
    ).not.toThrow();
    expect(screen.getByText("Com bloqueador")).toBeInTheDocument();
  });
});
