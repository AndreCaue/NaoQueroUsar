export const DEFAULT_SITE_URL = "https://empreganoix.com.br";

export function parseSiteUrl(value: string | undefined): string {
  const normalized = value?.trim().replace(/\/+$/, "");
  if (!normalized) return DEFAULT_SITE_URL;
  try {
    const parsed = new URL(normalized);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
      return DEFAULT_SITE_URL;
    }
    return normalized;
  } catch {
    return DEFAULT_SITE_URL;
  }
}

export function getSiteUrl(): string {
  // Static property access required for Next.js NEXT_PUBLIC inlining in client bundles.
  return parseSiteUrl(process.env.NEXT_PUBLIC_SITE_URL);
}

export function parseGoogleSiteVerification(
  value: string | undefined,
): string | null {
  const normalized = value?.trim();
  if (!normalized) return null;
  return normalized;
}

export function getGoogleSiteVerification(): string | null {
  // Static property access required for Next.js NEXT_PUBLIC inlining in client bundles.
  return parseGoogleSiteVerification(
    process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION,
  );
}
