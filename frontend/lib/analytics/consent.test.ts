import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { getStoredConsent, setStoredConsent } from "./consent";
import { CONSENT_STORAGE_KEY } from "./types";

describe("Analytics Consent Manager", () => {
  let storage: Record<string, string>;

  beforeEach(() => {
    storage = {};
    vi.stubGlobal("window", {
      localStorage: {
        getItem: (key: string) => storage[key] ?? null,
        setItem: (key: string, value: string) => {
          storage[key] = value;
        },
        removeItem: (key: string) => {
          delete storage[key];
        },
      },
      dispatchEvent: vi.fn(),
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("returns null when window is undefined (SSR safety)", () => {
    vi.stubGlobal("window", undefined);
    expect(getStoredConsent()).toBeNull();
    expect(() => setStoredConsent("granted")).not.toThrow();
  });

  it("returns null when no consent has been stored yet", () => {
    expect(getStoredConsent()).toBeNull();
  });

  it("returns 'granted' when valid granted payload is in localStorage", () => {
    storage[CONSENT_STORAGE_KEY] = JSON.stringify({
      analytics: "granted",
      updatedAt: "2026-12-08T12:00:00Z",
    });
    expect(getStoredConsent()).toBe("granted");
  });

  it("returns 'denied' when valid denied payload is in localStorage", () => {
    storage[CONSENT_STORAGE_KEY] = JSON.stringify({
      analytics: "denied",
      updatedAt: "2026-12-08T12:00:00Z",
    });
    expect(getStoredConsent()).toBe("denied");
  });

  it("handles corrupted JSON gracefully and returns null", () => {
    storage[CONSENT_STORAGE_KEY] = "{invalid-json";
    expect(getStoredConsent()).toBeNull();
  });

  it("handles unexpected analytics values gracefully and returns null", () => {
    storage[CONSENT_STORAGE_KEY] = JSON.stringify({
      analytics: "unknown_value",
      updatedAt: "2026-12-08T12:00:00Z",
    });
    expect(getStoredConsent()).toBeNull();
  });

  it("persists consent with ISO timestamp in localStorage and dispatches nqu_consent_updated", () => {
    setStoredConsent("granted");

    expect(storage[CONSENT_STORAGE_KEY]).toBeDefined();
    const parsed = JSON.parse(storage[CONSENT_STORAGE_KEY]);
    expect(parsed.analytics).toBe("granted");
    expect(parsed.updatedAt).toBeDefined();

    expect(window.dispatchEvent).toHaveBeenCalledTimes(1);
    const event = (window.dispatchEvent as unknown as ReturnType<typeof vi.fn>).mock.calls[0][0] as CustomEvent;
    expect(event.type).toBe("nqu_consent_updated");
    expect(event.detail).toBe("granted");
  });

  it("silently swallows localStorage.setItem exceptions (e.g. quota exceeded / privacy mode)", () => {
    vi.stubGlobal("window", {
      localStorage: {
        getItem: () => null,
        setItem: () => {
          throw new Error("QuotaExceededError");
        },
      },
      dispatchEvent: vi.fn(),
    });

    expect(() => setStoredConsent("denied")).not.toThrow();
  });
});
