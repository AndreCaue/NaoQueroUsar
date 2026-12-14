import type { Metadata, Viewport } from "next";
import Link from "next/link";
import Logo from "../../assets/logo2.png";

import { getDonationUrl } from "@/lib/publicEnv";
import { getGoogleSiteVerification, getSiteUrl } from "@/lib/seo/siteUrl";
import { CookieConsentBanner } from "@/components/privacy/CookieConsentBanner";
import {
  CookiePreferencesButton,
  CookiePreferencesModal,
} from "@/components/privacy/CookiePreferencesModal";

import "./public.css";
import Image from "next/image";

const SITE_URL = getSiteUrl();
const googleVerification = getGoogleSiteVerification();

export const metadata: Metadata = {
  title: "EmpregaNoix — Vagas sem cadastro",
  description:
    "Encontre vagas e o contato para se candidatar em segundos. Sem conta, sem login e sem burocracia.",
  metadataBase: new URL(SITE_URL),
  icons: {
    icon: "/icon.svg",
  },
  ...(googleVerification
    ? { verification: { google: googleVerification } }
    : {}),
  openGraph: {
    title: "EmpregaNoix — Vagas sem cadastro",
    description:
      "Encontre vagas e o contato para se candidatar em segundos. Sem conta, sem login e sem burocracia.",
    url: SITE_URL,
    locale: "pt_BR",
    type: "website",
  },
};

export const viewport: Viewport = {
  themeColor: "#0f0a1a",
};

export default function PublicLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const DONATE_CLASS =
    "inline-flex min-h-11 min-w-11 items-center justify-center rounded-md border border-[rgba(250,204,21,0.40)] px-3 text-sm font-semibold text-donate hover:border-donate hover:bg-[rgba(250,204,21,0.12)]";
  const donationUrl = getDonationUrl();

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-fg">
      <a
        href="#vagas"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:border focus:border-line-strong focus:bg-surface focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-accent-soft"
      >
        Ir para as vagas
      </a>

      <header className="sticky top-0 z-40 border-b border-line bg-canvas">
        <div className="mx-auto flex h-16 w-full max-w-[1120px] items-center justify-between gap-4 px-4 md:px-6">
          <div className="flex items-center gap-4">
            <Link href="/" className="shrink-0 text-xl font-semibold text-fg">
              <Image
                alt="LogoMark"
                src={Logo}
                priority
                sizes="180px"
                className="h-15 w-auto"
              />
              {/* <span aria-hidden="true" className="text-accent-soft">
                .
              </span> */}
            </Link>
            <span className="hidden text-sm font-normal text-fg-muted md:flex">
              {/* Procurar um emprego, não deve dar trabalho */}A Oportunidade é
              &nbsp;
              <p className="-ml-1 font-bold text-purple-700">Nossa!</p>
            </span>
          </div>

          {donationUrl ? (
            <a
              href={donationUrl}
              target="_blank"
              rel="noopener noreferrer"
              className={DONATE_CLASS}
            >
              Doações
            </a>
          ) : (
            <Link href="/doacoes" className={DONATE_CLASS}>
              Doações
            </Link>
          )}
        </div>
      </header>

      <main className="mx-auto min-h-[calc(100dvh-4rem)] w-full max-w-[1120px] flex-1 px-4 py-8 md:px-6">
        {children}
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto flex w-full max-w-[1120px] flex-wrap items-center justify-between gap-2 px-4 py-6 text-sm text-fg-muted md:px-6">
          <span className="flex">
            © 2026 Emprega<p className="font-bold text-purple-700">Noix</p>
          </span>
          <span className="flex">
            A Oportunidade é &nbsp;
            <p className="font-bold text-purple-700 -ml-1">Nossa!</p>
          </span>
          <div className="flex flex-wrap items-center gap-4">
            <Link
              href="/privacidade"
              className="min-h-11 inline-flex items-center hover:text-accent-soft"
            >
              Privacidade
            </Link>
            <Link
              href="/termos-de-uso"
              className="min-h-11 inline-flex items-center hover:text-accent-soft"
            >
              Termos de Uso
            </Link>
            <CookiePreferencesButton />
          </div>
        </div>
      </footer>

      <CookieConsentBanner />
      <CookiePreferencesModal />
    </div>
  );
}
