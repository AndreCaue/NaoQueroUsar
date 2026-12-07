const DISABLED_FLAG_VALUES = new Set(["false", "0", "off", "no", "disabled"]);
const GTM_ID_PATTERN = /^GTM-[A-Z0-9]+$/i;

export function parseAdsEnabled(value: string | undefined): boolean {
  const normalized = value?.trim().toLowerCase();
  if (!normalized) return true; // D-01: absent/empty => show ads
  if (DISABLED_FLAG_VALUES.has(normalized)) return false;
  return true; // any other value preserves current behavior
}

export function isAdsEnabled(): boolean {
  // Static property access required for Next.js NEXT_PUBLIC inlining in client bundles.
  return parseAdsEnabled(process.env.NEXT_PUBLIC_ADS_ENABLED);
}

export function parseGtmId(value: string | undefined): string | null {
  const normalized = value?.trim();
  if (!normalized) return null;
  if (!GTM_ID_PATTERN.test(normalized)) return null;
  return normalized;
}

export function getGtmId(): string | null {
  // Static property access required for Next.js NEXT_PUBLIC inlining in client bundles.
  return parseGtmId(process.env.NEXT_PUBLIC_GTM_ID);
}

export function parseAnalyticsEnabled(value: string | undefined): boolean {
  const normalized = value?.trim().toLowerCase();
  if (!normalized) return true;
  if (DISABLED_FLAG_VALUES.has(normalized)) return false;
  return true;
}

export function isAnalyticsEnabled(): boolean {
  // Static property access required for Next.js NEXT_PUBLIC inlining in client bundles.
  return parseAnalyticsEnabled(process.env.NEXT_PUBLIC_ANALYTICS_ENABLED);
}

export function parseDonationUrl(value: string | undefined): string | null {
  const normalized = value?.trim();
  if (!normalized) return null;
  try {
    const parsed = new URL(normalized);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return null;
    return parsed.toString();
  } catch {
    return null;
  }
}

export function getDonationUrl(): string | null {
  // Static property access required for Next.js NEXT_PUBLIC inlining in client bundles.
  return parseDonationUrl(process.env.NEXT_PUBLIC_DONATION_URL);
}
