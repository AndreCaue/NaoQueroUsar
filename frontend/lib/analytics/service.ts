import { isAnalyticsEnabled } from "@/lib/publicEnv";
import { getStoredConsent } from "./consent";
import { isInternalTraffic } from "./internalTraffic";
import { sanitizeEventParams } from "./sanitizer";
import type {
  AnalyticsConsent,
  AnalyticsConsentStatus,
  AnalyticsEventMap,
  AnalyticsEventName,
} from "./types";
import { getStoredUtmParams } from "./utm";

declare global {
  interface Window {
    dataLayer?: Array<Record<string, unknown> | unknown[]>;
    gtag?: (...args: unknown[]) => void;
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
      const sanitizedParams = sanitizeEventParams(
        params as Record<string, unknown> | undefined
      );

      const utmParams = getStoredUtmParams();

      const payload: Record<string, unknown> = {
        event: eventName,
        ...utmParams,
        ...sanitizedParams,
      };

      if (process.env.NODE_ENV === "development") {
        console.debug("[Analytics]", payload);
      }

      if (
        !isAnalyticsEnabled() ||
        isInternalTraffic() ||
        getStoredConsent() !== "granted"
      ) {
        return;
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

  updateConsent(
    consentOrChoice: AnalyticsConsentStatus | Partial<AnalyticsConsent>
  ): void {
    if (typeof window === "undefined") {
      return;
    }

    try {
      if (!isAnalyticsEnabled() || isInternalTraffic()) {
        return;
      }

      const status: AnalyticsConsentStatus =
        typeof consentOrChoice === "string"
          ? consentOrChoice
          : consentOrChoice.analytics_storage || "denied";

      const consentPayload: AnalyticsConsent = {
        analytics_storage: status,
        ad_storage: "denied",
        ad_user_data: "denied",
        ad_personalization: "denied",
      };

      window.dataLayer = window.dataLayer || [];

      if (typeof window.gtag === "function") {
        window.gtag("consent", "update", consentPayload);
      } else {
        window.dataLayer.push([
          "consent",
          "update",
          consentPayload,
        ] as unknown as Record<string, unknown>);
      }

      window.dataLayer.push({
        event: "consent_update",
        ...consentPayload,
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

export function updateConsent(
  consentOrChoice: AnalyticsConsentStatus | Partial<AnalyticsConsent>
): void {
  AnalyticsService.updateConsent(consentOrChoice);
}
