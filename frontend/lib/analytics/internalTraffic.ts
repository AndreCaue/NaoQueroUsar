import { TOKEN_KEY } from "@/lib/auth";
import { isAnalyticsEnabled } from "@/lib/publicEnv";

export function isInternalTraffic(pathname?: string | null): boolean {
  if (!isAnalyticsEnabled()) {
    return true;
  }

  const currentPath =
    pathname ??
    (typeof window !== "undefined" && window.location?.pathname
      ? window.location.pathname
      : null);

  if (currentPath && currentPath.startsWith("/admin")) {
    return true;
  }

  if (typeof window === "undefined") {
    return false;
  }

  try {
    const adminToken = window.localStorage?.getItem(TOKEN_KEY);
    if (adminToken) {
      return true;
    }
  } catch {
    // localStorage inaccessible
  }

  if (typeof navigator !== "undefined" && Boolean(navigator.webdriver)) {
    return true;
  }

  try {
    const hostname = (window.location?.hostname || "").toLowerCase();
    if (hostname === "localhost" || hostname === "127.0.0.1") {
      return true;
    }

    if (
      process.env.NEXT_PUBLIC_VERCEL_ENV === "preview" ||
      (hostname.endsWith(".vercel.app") &&
        hostname !== "empreganoix.vercel.app" &&
        hostname !== "www.empreganoix.vercel.app")
    ) {
      return true;
    }
  } catch {
    // Ignore location errors
  }

  return false;
}
