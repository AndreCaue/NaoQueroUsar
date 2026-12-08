import React from "react";
// @ts-expect-error @types/react-dom is not installed in devDependencies
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...props
  }: {
    href: string;
    children: React.ReactNode;
  }) => React.createElement("a", { href, ...props }, children),
}));

import PrivacidadePage from "@/app/(public)/privacidade/page";

describe("PRIV-03: /privacidade Page", () => {
  it("renders Consent Mode v2 Basic details, LGPD rights, and in-page preference button", () => {
    const html = renderToStaticMarkup(React.createElement(PrivacidadePage));

    expect(html).toContain("Política de Privacidade");
    expect(html).toContain("Google Tag Manager (GTM)");
    expect(html).toContain("Google Analytics 4 (GA4)");
    expect(html).toContain("Google Consent Mode v2 (Basic)");
    expect(html).toContain("analytics_storage");
    expect(html).toContain("ad_storage");
    expect(html).toContain("ad_user_data");
    expect(html).toContain("ad_personalization");
    expect(html).toContain("100% normalmente");
    expect(html).toContain("Lei Geral de Proteção de Dados (LGPD)");
    expect(html).toContain("Revogação de consentimento");
    expect(html).toContain("Configurações de Consentimento e Cookies");
    expect(html).toContain("Gerenciar preferências de cookies");
  });
});
