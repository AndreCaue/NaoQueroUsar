import {
  CONSENT_STORAGE_KEY,
  type AnalyticsConsentStatus,
  type StoredConsent,
} from "./types";

export function getStoredConsent(): AnalyticsConsentStatus | null {
  if (typeof window === "undefined") {
    return null;
  }

  try {
    const raw = window.localStorage.getItem(CONSENT_STORAGE_KEY);
    if (!raw) {
      return null;
    }

    const parsed = JSON.parse(raw) as Partial<StoredConsent>;
    if (parsed.analytics === "granted" || parsed.analytics === "denied") {
      return parsed.analytics;
    }

    return null;
  } catch {
    return null;
  }
}

export function setStoredConsent(choice: AnalyticsConsentStatus): void {
  if (typeof window === "undefined") {
    return;
  }

  try {
    const payload: StoredConsent = {
      analytics: choice,
      updatedAt: new Date().toISOString(),
    };

    window.localStorage.setItem(CONSENT_STORAGE_KEY, JSON.stringify(payload));

    window.dispatchEvent(
      new CustomEvent("nqu_consent_updated", { detail: choice })
    );
  } catch {
    // Silent fail if localStorage is disabled or throws
  }
}
