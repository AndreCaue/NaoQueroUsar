"use client";

import Script from "next/script";
import { usePathname, useSearchParams } from "next/navigation";
import React, { Suspense, useEffect, useRef, useState } from "react";

import { getGtmId, isAnalyticsEnabled } from "@/lib/publicEnv";
import { getStoredConsent } from "./consent";
import { isInternalTraffic } from "./internalTraffic";
import { trackPageView } from "./service";
import type { AnalyticsConsentStatus } from "./types";
import { captureUtmParamsFromWindow } from "./utm";

function AnalyticsRouteTracker({
  consent,
}: {
  consent: AnalyticsConsentStatus | null;
}) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const lastTrackedUrlRef = useRef<string | null>(null);

  useEffect(() => {
    if (
      !pathname ||
      pathname.startsWith("/admin") ||
      isInternalTraffic(pathname) ||
      consent !== "granted"
    ) {
      return;
    }

    const query = searchParams?.toString();
    const currentUrl = query ? `${pathname}?${query}` : pathname;

    if (lastTrackedUrlRef.current === currentUrl) {
      return;
    }

    lastTrackedUrlRef.current = currentUrl;
    const pageTitle =
      typeof document !== "undefined" ? document.title : undefined;
    trackPageView(currentUrl, pageTitle);
  }, [pathname, searchParams, consent]);

  return null;
}

export function AnalyticsProvider({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const enabled = isAnalyticsEnabled();
  const gtmId = getGtmId();
  const isAdminRoute = pathname?.startsWith("/admin") ?? false;
  const isInternal = isInternalTraffic(pathname);

  const [storedConsent, setStoredConsentState] =
    useState<AnalyticsConsentStatus | null>(null);

  useEffect(() => {
    if (typeof window !== "undefined" && !isAdminRoute) {
      captureUtmParamsFromWindow();
    }
  }, [pathname, isAdminRoute]);

  useEffect(() => {
    setStoredConsentState(getStoredConsent());

    const handleConsent = (event: Event) => {
      const customEvent = event as CustomEvent<AnalyticsConsentStatus>;
      setStoredConsentState(customEvent.detail || getStoredConsent());
    };

    window.addEventListener("nqu_consent_updated", handleConsent);
    return () => {
      window.removeEventListener("nqu_consent_updated", handleConsent);
    };
  }, []);

  const shouldLoadGtm =
    enabled &&
    Boolean(gtmId) &&
    !isAdminRoute &&
    !isInternal &&
    storedConsent === "granted";

  const shouldTrackRoutes =
    enabled && !isAdminRoute && !isInternal && storedConsent === "granted";

  const shouldRunConsentDefault = enabled && !isAdminRoute && !isInternal;

  return (
    <>
      {shouldRunConsentDefault && (
        <Script
          id="gtm-consent-default"
          strategy="afterInteractive"
          dangerouslySetInnerHTML={{
            __html: `window.dataLayer = window.dataLayer || [];
function gtag(){dataLayer.push(arguments);}
gtag('consent', 'default', {
  'ad_storage': 'denied',
  'ad_user_data': 'denied',
  'ad_personalization': 'denied',
  'analytics_storage': 'denied'
});`,
          }}
        />
      )}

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
          <AnalyticsRouteTracker consent={storedConsent} />
        </Suspense>
      )}

      {children}
    </>
  );
}
