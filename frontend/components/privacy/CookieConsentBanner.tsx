"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import {
  getStoredConsent,
  setStoredConsent,
  updateConsent,
} from "@/lib/analytics";

const ACTION_BUTTON_CLASS =
  "inline-flex min-h-11 items-center justify-center rounded-md border border-line-strong bg-surface px-4 py-2 text-sm font-semibold text-fg hover:border-accent-soft hover:bg-line transition-colors cursor-pointer";

export function CookieConsentBanner() {
  const [isMounted, setIsMounted] = useState(false);
  const [hasDecision, setHasDecision] = useState(true);

  useEffect(() => {
    setIsMounted(true);
    const existing = getStoredConsent();
    setHasDecision(existing !== null);

    const handleConsentUpdated = () => {
      const updated = getStoredConsent();
      setHasDecision(updated !== null);
    };

    window.addEventListener("nqu_consent_updated", handleConsentUpdated);
    return () => {
      window.removeEventListener("nqu_consent_updated", handleConsentUpdated);
    };
  }, []);

  if (!isMounted || hasDecision) {
    return null;
  }

  const handleAccept = () => {
    setStoredConsent("granted");
    updateConsent({ analytics_storage: "granted" });
    setHasDecision(true);
  };

  const handleReject = () => {
    setStoredConsent("denied");
    updateConsent({ analytics_storage: "denied" });
    setHasDecision(true);
  };

  return (
    <aside
      aria-label="Aviso de privacidade e cookies"
      className="fixed bottom-0 left-0 right-0 z-40 border-t border-line bg-surface p-4 text-sm text-fg shadow-2xl"
    >
      <div className="mx-auto flex w-full max-w-[1120px] flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1 pr-2">
          <p className="font-semibold text-fg">Valorizamos sua privacidade</p>
          <p className="text-fg-muted leading-relaxed">
            Utilizamos apenas o Google Analytics (com Consent Mode v2) de forma
            agregada para entender o uso do site. Nenhum dado de anúncio ou PII
            é coletado.{" "}
            <Link
              href="/privacidade"
              className="text-accent-soft underline hover:opacity-80"
            >
              Política de Privacidade
            </Link>
            .
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleReject}
            className={ACTION_BUTTON_CLASS}
          >
            Rejeitar
          </button>
          <button
            type="button"
            onClick={handleAccept}
            className={ACTION_BUTTON_CLASS}
          >
            Aceitar
          </button>
        </div>
      </div>
    </aside>
  );
}
