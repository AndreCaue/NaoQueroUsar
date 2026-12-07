"use client";

import Script from "next/script";
import { usePathname, useSearchParams } from "next/navigation";
import React, { Suspense, useEffect, useRef } from "react";

import { getGtmId, isAnalyticsEnabled } from "@/lib/publicEnv";
import { trackPageView } from "./service";

function AnalyticsRouteTracker() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const lastTrackedUrlRef = useRef<string | null>(null);

  useEffect(() => {
    if (!pathname || pathname.startsWith("/admin")) {
      return;
    }

    const query = searchParams?.toString();
    const currentUrl = query ? `${pathname}?${query}` : pathname;

    if (lastTrackedUrlRef.current === currentUrl) {
      return;
    }

    lastTrackedUrlRef.current = currentUrl;
    const pageTitle = typeof document !== "undefined" ? document.title : undefined;
    trackPageView(currentUrl, pageTitle);
  }, [pathname, searchParams]);

  return null;
}

export function AnalyticsProvider({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const enabled = isAnalyticsEnabled();
  const gtmId = getGtmId();
  const isAdminRoute = pathname?.startsWith("/admin") ?? false;

  const shouldLoadGtm = enabled && Boolean(gtmId) && !isAdminRoute;
  const shouldTrackRoutes = enabled && !isAdminRoute;

  return (
    <>
      {shouldLoadGtm && gtmId && (
        <Script
          id="gtm-loader"
          strategy="afterInteractive"
          dangerouslySetInnerHTML={{
            __html: `(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':
new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],
j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
})(window,document,'script','dataLayer','${gtmId}');`,
          }}
        />
      )}

      {shouldTrackRoutes && (
        <Suspense fallback={null}>
          <AnalyticsRouteTracker />
        </Suspense>
      )}

      {children}
    </>
  );
}
