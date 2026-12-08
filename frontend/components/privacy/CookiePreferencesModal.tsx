"use client";

import React, { useEffect, useState } from "react";

import {
  getStoredConsent,
  setStoredConsent,
  updateConsent,
  type AnalyticsConsentStatus,
} from "@/lib/analytics";

const ACTION_BUTTON_CLASS =
  "inline-flex min-h-11 items-center justify-center rounded-md border border-line-strong bg-surface px-4 py-2 text-sm font-semibold text-fg hover:border-accent-soft hover:bg-line transition-colors cursor-pointer";

export function openCookiePreferencesModal() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent("nqu_open_cookie_preferences"));
  }
}

export function CookiePreferencesButton({
  label = "Preferências de cookies",
  className = "min-h-11 inline-flex items-center text-fg-muted hover:text-accent-soft transition-colors cursor-pointer",
}: {
  label?: string;
  className?: string;
}) {
  return (
    <button
      type="button"
      onClick={openCookiePreferencesModal}
      className={className}
    >
      {label}
    </button>
  );
}

export function CookiePreferencesModal() {
  const [isOpen, setIsOpen] = useState(false);
  const [currentStatus, setCurrentStatus] =
    useState<AnalyticsConsentStatus | null>(null);

  useEffect(() => {
    const handleOpen = () => {
      setCurrentStatus(getStoredConsent());
      setIsOpen(true);
    };

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    };

    window.addEventListener("nqu_open_cookie_preferences", handleOpen);
    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("nqu_open_cookie_preferences", handleOpen);
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  if (!isOpen) {
    return null;
  }

  const handleChoice = (choice: AnalyticsConsentStatus) => {
    setStoredConsent(choice);
    updateConsent({ analytics_storage: choice });
    setCurrentStatus(choice);
    setIsOpen(false);
  };

  const statusLabel =
    currentStatus === "granted"
      ? "Concedido"
      : currentStatus === "denied"
        ? "Negado"
        : "Não definido (Negado por padrão)";

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="cookie-preferences-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
    >
      <div className="w-full max-w-md rounded-lg border border-line bg-surface p-6 text-fg shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <h2
            id="cookie-preferences-title"
            className="text-lg font-semibold text-fg"
          >
            Preferências de cookies
          </h2>
          <button
            type="button"
            onClick={() => setIsOpen(false)}
            aria-label="Fechar preferências de cookies"
            className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-md text-fg-muted hover:text-fg transition-colors cursor-pointer"
          >
            ✕
          </button>
        </div>

        <p className="mt-2 text-sm leading-relaxed text-fg-muted">
          Utilizamos apenas o Google Analytics (Consent Mode v2 Basic) de forma
          agregada para entender como o site é utilizado. Sinais de anúncios e
          personalização permanecem sempre desativados.
        </p>

        <div className="mt-4 rounded-md border border-line bg-canvas p-3 text-sm">
          <span className="text-fg-muted">Estado atual de analytics: </span>
          <strong className="text-fg">{statusLabel}</strong>
        </div>

        <div className="mt-6 flex flex-wrap items-center justify-end gap-2">
          <button
            type="button"
            onClick={() => handleChoice("denied")}
            className={ACTION_BUTTON_CLASS}
          >
            Rejeitar
          </button>
          <button
            type="button"
            onClick={() => handleChoice("granted")}
            className={ACTION_BUTTON_CLASS}
          >
            Aceitar
          </button>
        </div>
      </div>
    </div>
  );
}
