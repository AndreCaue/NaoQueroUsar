# Phase 47: Privacidade, Consent Mode v2 e Exclusão de Tráfego Interno - Research

**Phase:** 47
**Domain:** Privacidade, Consent Mode v2 (Basic), Exclusão de Tráfego Interno e LGPD
**Status:** Complete
**Date:** 2026-12-08

## Executive Summary

A Fase 47 implementa a camada de conformidade de privacidade, consentimento e controle de tráfego do EmpregaNoix, atendendo aos requisitos **PRIV-01**, **PRIV-02**, **PRIV-03** e **PRIV-04**.
O projeto adota uma política estrita de respeito ao usuário:
1. **Google Consent Mode v2 (Basic estrito):** Todos os 4 sinais (`ad_storage`, `ad_user_data`, `ad_personalization`, `analytics_storage`) iniciam obrigatoriamente como `'denied'`. Os 3 sinais publicitários permanecem permanentemente em `'denied'`. O script de carregamento do GTM (`gtm.js`) só é injetado no DOM se e quando o usuário conceder consentimento explícito para `'analytics_storage'`.
2. **Banner de Consentimento LGPD Responsivo:** Uma barra fixa no rodapé que não obstrui as vagas nem o botão flutuante do `ChatLauncher`. Botões "Aceitar" e "Rejeitar" possuem a mesma proeminência estética e de contraste (anti-dark patterns). A escolha é persistida no `localStorage`, com opção de reabertura e revogação a qualquer momento via rodapé e `/privacidade`.
3. **Exclusão Completa de Tráfego Interno:** Bloqueio total do carregamento do GTM e do envio para `window.dataLayer` em rotas `/admin/*`, na presença de token de sessão administrativa (`TOKEN_KEY = "nqu_admin_token"` do `lib/auth.ts`), em ambientes de desenvolvimento (`localhost`, `127.0.0.1`, `NODE_ENV === 'development'`), em previews da Vercel, em automações/testes (`navigator.webdriver`, `NODE_ENV === 'test'`) ou com flag desativada (`NEXT_PUBLIC_ANALYTICS_ENABLED=false`).
4. **Atualização da Política de Privacidade (`/privacidade`):** Documentação clara de GTM, GA4, Consent Mode v2 e direitos LGPD, incluindo botão in-page para gerenciamento/revogação de preferências de cookies, garantindo funcionamento ininterrupto de todas as funcionalidades públicas (vagas, busca, reveal de contato anti-bot e chatbot).

---

## 1. User Intent & Requirements Mapping

| ID | Requisito | Decisões Chave (47-CONTEXT.md) | Implementação Prevista |
|---|---|---|---|
| **PRIV-01** | Google Consent Mode v2 (Basic) | D-04, D-05, D-06, D-07 | Script inline default consent com 4 sinais `'denied'`. Script GTM injetado condicionalmente apenas se `consent === 'granted'` e não for tráfego interno. |
| **PRIV-02** | Banner de consentimento responsivo | D-01, D-02, D-03 | Componente `CookieConsentBanner` no rodapé público. Layout com "Aceitar" e "Rejeitar" iguais. Link "Preferências de cookies" no rodapé e persistência em `localStorage`. |
| **PRIV-03** | Política de Privacidade (`/privacidade`) | D-11 | Atualização das seções de cookies e analytics em `privacidade/page.tsx`, botão in-page para revogar/abrir preferências, assegurando funcionamento normal se rejeitado. |
| **PRIV-04** | Exclusão de tráfego interno | D-08, D-09, D-10 | Módulo utilitário `isInternalTraffic()` checando `admin_token`, `NODE_ENV`, `webdriver`, rotas `/admin/*` e hostnames. Guia em `docs/analytics-internal-traffic.md`. |

---

## 2. Technical Architecture & Implementation Patterns

### 2.1. Consent Mode v2 Basic & GTM Injection Flow

O Google Consent Mode v2 exige a definição de valores padrão (`consent default`) antes de qualquer execução de tags ou bibliotecas Google.
No modelo **Basic Consent Mode**:
- Antes do consentimento: O script do GTM **não é baixado** (zero chamadas de rede para `googletagmanager.com`), e o `dataLayer` registra apenas o comando `consent default denied`.
- Se o usuário aceitar: Executa-se `gtag('consent', 'update', { analytics_storage: 'granted', ... })` e injeta-se o `<Script id="gtm-loader">`. O primeiro `page_view` é enviado imediatamente.
- Se o usuário rejeitar: O `localStorage` armazena `denied`, nenhum script externo é baixado, e nenhum evento é transmitido.
- Se o usuário revogar: Executa-se `gtag('consent', 'update', { analytics_storage: 'denied', ... })`, o estado no `localStorage` passa a `denied`, e eventos subsequentes são silenciados.

Snippet de Consent Mode Inicialização (em `AnalyticsProvider`):
```typescript
window.dataLayer = window.dataLayer || [];
function gtag(...args: unknown[]) {
  window.dataLayer.push(args);
}
gtag('consent', 'default', {
  'ad_storage': 'denied',
  'ad_user_data': 'denied',
  'ad_personalization': 'denied',
  'analytics_storage': 'denied',
});
```

### 2.2. Módulo de Gerenciamento de Consentimento (`frontend/lib/analytics/consent.ts`)

```typescript
export const CONSENT_STORAGE_KEY = "nqu_cookie_consent";

export type CookieConsentChoice = "granted" | "denied";

export interface StoredConsent {
  analytics: CookieConsentChoice;
  updatedAt: string;
}

export function getStoredConsent(): CookieConsentChoice | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(CONSENT_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as StoredConsent;
    return parsed.analytics === "granted" || parsed.analytics === "denied"
      ? parsed.analytics
      : null;
  } catch {
    return null;
  }
}

export function setStoredConsent(choice: CookieConsentChoice): void {
  if (typeof window === "undefined") return;
  try {
    const payload: StoredConsent = {
      analytics: choice,
      updatedAt: new Date().toISOString(),
    };
    localStorage.setItem(CONSENT_STORAGE_KEY, JSON.stringify(payload));
  } catch {
    // Silent no-op
  }
}
```

### 2.3. Exclusão de Tráfego Interno (`frontend/lib/analytics/internalTraffic.ts`)

Conforme **D-08** e **D-09**, tráfego interno abrange:
1. Rotas `/admin/*`
2. Sessão administrativa ativa (`localStorage.getItem(TOKEN_KEY)` com `TOKEN_KEY = "nqu_admin_token"`)
3. Ambiente de desenvolvimento (`process.env.NODE_ENV === 'development'` ou host `localhost` / `127.0.0.1`)
4. Testes automatizados (`navigator.webdriver === true` ou `process.env.NODE_ENV === 'test'`)
5. Previews da Vercel (`process.env.NEXT_PUBLIC_VERCEL_ENV === 'preview'` ou hostname de preview)
6. Flag global desativada (`!isAnalyticsEnabled()`)

```typescript
import { TOKEN_KEY } from "@/lib/auth";
import { isAnalyticsEnabled } from "@/lib/publicEnv";

export function isInternalTraffic(pathname?: string | null): boolean {
  if (typeof window === "undefined") return false;

  // 1. Flag desativada
  if (!isAnalyticsEnabled()) return true;

  // 2. Rota administrativa
  if (pathname && pathname.startsWith("/admin")) return true;

  // 3. Sessão admin autenticada presente
  try {
    const token = localStorage.getItem(TOKEN_KEY);
    if (token) return true;
  } catch {
    // localStorage indisponível
  }

  // 4. Testes automatizados / headless
  if (navigator.webdriver) return true;

  // 5. Hostname de desenvolvimento ou preview Vercel
  const host = window.location.hostname.toLowerCase();
  if (host === "localhost" || host === "127.0.0.1") return true;
  if (host.endsWith(".vercel.app") && process.env.NEXT_PUBLIC_VERCEL_ENV === "preview") return true;

  return false;
}
```

### 2.4. Integração no `AnalyticsProvider` e `AnalyticsService`

- `AnalyticsProvider` coordena:
  1. Script inline do Consent Mode v2 default (`denied`).
  2. Leitura inicial do `getStoredConsent()`.
  3. Checagem de `isInternalTraffic(pathname)`.
  4. Injeção do script do GTM somente se `storedConsent === "granted"` e `!isInternalTraffic`.
  5. Escuta de eventos ou estado compartilhado de consentimento (`consent_change` event no `window`).
- `AnalyticsService`:
  - Antes de qualquer `dataLayer.push`, verifica se consentimento de analytics está concedido e se não é tráfego interno (em dev, mantém apenas o `console.debug("[Analytics]", payload)`).

### 2.5. Design do Banner e Acessibilidade (`CookieConsentBanner.tsx`)

- **Posicionamento:** Barra fixa inferior (`fixed bottom-0 left-0 right-0 z-40`).
- **Coexistência com ChatLauncher:** O `ChatLauncher` usa `fixed bottom-4 right-4 z-40 sm:bottom-6 sm:right-6`.
  O banner deve possuir padding lateral e inferior adequado ou ajuste de margem para não encobrir o botão, ou manter o botão visível/elevado.
- **Visual:** Fundo `bg-surface` (`#1a1025`), borda `border-t border-line` (`#2a1f3d`), tipografia com tokens de contraste (`text-fg`, `text-fg-muted`), botões com `min-h-11` (touch targets de 44px).
- **Sem dark patterns:** Botão "Aceitar" e botão "Rejeitar" utilizam classes de mesmo peso visual (ex.: botões secundários elegantes, ou ambos com estilo consistente).
- **Gerenciador de Preferências:** Um dialog ou banner reaberto via custom event (`open-cookie-preferences` disparado pelo link do rodapé ou pelo botão da página de privacidade).

---

## 3. Pitfalls & Edge Cases

1. **Hydration Mismatch:**
   - *Problema:* `localStorage` só existe no navegador. Renderizar o banner condicionalmente com base em `localStorage` no SSR causará erro de hidratação no Next.js App Router.
   - *Solução:* Montar o banner somente após o primeiro `useEffect` do componente cliente (`isMounted: true`).
2. **Ordem de Execução do Consent Mode v2:**
   - *Problema:* Se o GTM carregar antes do `gtag('consent', 'default')`, o Google não respeitará o estado `'denied'` do Basic Consent Mode.
   - *Solução:* O comando default é injetado via script inline no topo do `AnalyticsProvider`, e o script do GTM só é renderizado dinamicamente após a confirmação de consentimento concedido.
3. **Persistência de Sessão Admin:**
   - *Problema:* Administrador acessa `/admin/login`, armazena `nqu_admin_token` e depois volta para a home `/`. Se a checagem for apenas por rota (`pathname.startsWith("/admin")`), o tráfego do admin na home seria computado no GA4.
   - *Solução:* A checagem `isInternalTraffic()` inspeciona `localStorage.getItem("nqu_admin_token")` ativamente mesmo em páginas públicas.
4. **Resiliência das Funcionalidades Públicas:**
   - *Problema:* Erro no banner ou bloqueio de cookies quebrar o reveal de contato ou o chatbot.
   - *Solução:* Nenhuma funcionalidade essencial depende de consentimento. `RevealContact` e `ChatWidget` operam de forma 100% autônoma.

---

## 4. Documentation Requirements (PRIV-04)

Criar o documento `docs/analytics-internal-traffic.md` detalhando:
1. As regras programáticas no frontend que impedem disparo de GTM/GA4 (dev, preview, admin, webdriver).
2. Como configurar a exclusão de tráfego interno nativa no console do Google Analytics 4 (Definição de Tráfego Interno por IP + Filtro de Dados Ativo para `traffic_type = internal`).
3. Checklist de verificação com Tag Assistant e GA4 DebugView.

---

## 5. Validation Architecture

### Testes Unitários e de Integração (Vitest)
1. **`lib/analytics/consent.test.ts`:**
   - Persistência e recuperação de escolhas (`granted`, `denied`) no `localStorage`.
   - Tratamento de corrupção de JSON ou `localStorage` inacessível.
2. **`lib/analytics/internalTraffic.test.ts`:**
   - Detecção de rota `/admin/*`.
   - Detecção de token administrativo (`nqu_admin_token`).
   - Detecção de `NODE_ENV === 'development'` e `localhost`.
   - Detecção de `navigator.webdriver`.
   - Detecção de `NEXT_PUBLIC_ANALYTICS_ENABLED=false`.
3. **`lib/analytics/service.test.ts` (atualização):**
   - Não disparar para `window.dataLayer` se consentimento não estiver concedido.
   - Disparar `consent_update` no aceite/rejeição.
   - Bloquear eventos se for tráfego interno.
4. **`components/CookieConsentBanner.test.tsx` (ou teste de componente/contrato):**
   - Renderização dos botões "Aceitar" e "Rejeitar" com equivalência visual.
   - Clique em "Aceitar" define `granted` e dispara evento de atualização.
   - Clique em "Rejeitar" define `denied` e fecha banner.
   - Disparo do evento customizado para reabrir banner via rodapé.
5. **`lib/analytics/contract.test.ts` (atualização):**
   - Assegurar que `dataLayer` permanece isolado e protegido.
   - Validar integridade de `app/layout.tsx` e `(public)/layout.tsx`.

---

## RESEARCH COMPLETE
