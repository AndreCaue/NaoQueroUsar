import { isAnalyticsEnabled } from "@/lib/publicEnv";
import { sanitizeEventParams } from "./sanitizer";
import type {
  AnalyticsConsent,
  AnalyticsEventMap,
  AnalyticsEventName,
} from "./types";

declare global {
  interface Window {
    dataLayer?: Array<Record<string, unknown>>;
  }
}

class AnalyticsServiceClass {
  trackEvent<K extends AnalyticsEventName>(
    eventName: K,
    params?: AnalyticsEventMap[K]
  ): void {
    if (typeof window === "undefined") {
      return;
    }

    try {
      if (!isAnalyticsEnabled()) {
        return;
      }

      const sanitizedParams = sanitizeEventParams(
        params as Record<string, unknown> | undefined
      );

      const payload: Record<string, unknown> = {
        event: eventName,
        ...sanitizedParams,
      };

      if (process.env.NODE_ENV === "development") {
        console.debug("[Analytics]", payload);
      }

      window.dataLayer = window.dataLayer || [];
      window.dataLayer.push(payload);
    } catch (err) {
      // D-01: silent no-op in production, only debug/warn if explicitly developing
      if (process.env.NODE_ENV === "development") {
        console.debug("[Analytics] Failed to push to dataLayer:", err);
      }
    }
  }

  trackPageView(pagePath: string, pageTitle?: string): void {
    const pageLocation =
      typeof window !== "undefined" ? window.location?.href : undefined;

    this.trackEvent("page_view", {
      page_path: pagePath,
      page_title: pageTitle,
      page_location: pageLocation,
    });
  }

  updateConsent(consent: Partial<AnalyticsConsent>): void {
    if (typeof window === "undefined") {
      return;
    }

    try {
      if (!isAnalyticsEnabled()) {
        return;
      }

      window.dataLayer = window.dataLayer || [];
      window.dataLayer.push({
        event: "consent_update",
        ...consent,
      });
    } catch {
      // Silent no-op
    }
  }
}

export const AnalyticsService = new AnalyticsServiceClass();

export function trackEvent<K extends AnalyticsEventName>(
  eventName: K,
  params?: AnalyticsEventMap[K]
): void {
  AnalyticsService.trackEvent(eventName, params);
}

export function trackPageView(pagePath: string, pageTitle?: string): void {
  AnalyticsService.trackPageView(pagePath, pageTitle);
}
