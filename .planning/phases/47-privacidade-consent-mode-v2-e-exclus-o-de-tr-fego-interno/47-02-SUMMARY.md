---
phase: 47
plan: 02
subsystem: ui-privacy
tags: [cookie-banner, modal, accessibility, anti-dark-pattern, lgpd, privacy-policy]
dependency_graph:
  requires:
    - 47-01
  provides:
    - CookieConsentBanner component
    - CookiePreferencesModal component
    - CookiePreferencesButton component
    - Updated /privacidade with Consent Mode v2 and LGPD controls
  affects:
    - frontend/components/privacy/*
    - frontend/app/(public)/layout.tsx
    - frontend/app/(public)/privacidade/page.tsx
    - frontend/lib/analytics/banner.test.ts
    - frontend/lib/analytics/privacyPage.test.ts
tech_stack:
  added: []
  patterns:
    - Anti-dark pattern consent buttons (Aceitar and Rejeitar with identical visual weight, border, background, and sizing)
    - Hydration-safe client components with isMounted check
    - Global event communication (nqu_open_cookie_preferences and nqu_consent_updated)
key_files:
  created:
    - frontend/components/privacy/CookieConsentBanner.tsx
    - frontend/components/privacy/CookiePreferencesModal.tsx
    - frontend/lib/analytics/banner.test.ts
    - frontend/lib/analytics/privacyPage.test.ts
  modified:
    - frontend/app/(public)/layout.tsx
    - frontend/app/(public)/privacidade/page.tsx
decisions:
  - "Aceitar and Rejeitar buttons share the exact same ACTION_BUTTON_CLASS (min-h-11, border-line-strong, bg-surface, text-fg) eliminating dark patterns."
  - "CookiePreferencesModal can be opened from the footer on every public page and from an in-page action button on /privacidade."
  - "Users who reject cookies retain 100% full access to all features (job listings, filters, contact reveal, and chatbot)."
metrics:
  duration: "~15 min"
  completed_date: "2026-12-08"
---

# Phase 47 Plan 02: Banner de Consentimento Responsivo e Atualização de Privacidade Summary

Implementação do banner de consentimento no rodapé sem dark patterns (`CookieConsentBanner`), modal para gerenciamento e revogação de preferências (`CookiePreferencesModal`), integração no layout público e atualização integral da página `/privacidade`.

## What Was Built
1. **Componentes de Privacidade (`frontend/components/privacy/`):**
   - `CookieConsentBanner`: barra fixa no rodapé (`bottom-0 z-40`), segura contra hidratação (`isMounted`), com botões "Aceitar" e "Rejeitar" de peso visual idêntico (`ACTION_BUTTON_CLASS` com `min-h-11`, `border-line-strong`, `bg-surface`, `text-fg`).
   - `CookiePreferencesModal`: diálogo acessível com suporte a tecla `Escape`, exibindo o estado atual de consentimento e permitindo alterar entre "Aceitar" e "Rejeitar" a qualquer momento.
   - `CookiePreferencesButton`: botão/gatilho para disparo do evento `nqu_open_cookie_preferences`.
2. **Integração no Layout Público (`frontend/app/(public)/layout.tsx`):**
   - Montados `<CookieConsentBanner />` e `<CookiePreferencesModal />`.
   - Adicionado o botão "Preferências de cookies" no rodapé ao lado de "Privacidade" e "Termos de Uso".
3. **Atualização da Política de Privacidade (`frontend/app/(public)/privacidade/page.tsx`):**
   - Seção 8 reescrita com detalhamento de GTM, GA4 e Google Consent Mode v2 (Basic).
   - Inclusão de botão in-page "Gerenciar preferências de cookies".
   - Explicação clara de que a recusa não afeta nenhuma funcionalidade da plataforma.
4. **Testes (`banner.test.ts` e `privacyPage.test.ts`):**
   - Cobertura de ausência de renderização no SSR inicial (hydration guard).
   - Validação da equivalência exata de classes de estilo entre Aceitar e Rejeitar.
   - Validação do fluxo de gravação e atualização no dataLayer.
   - Validação dos textos e botões na página `/privacidade`.

## Verification Results
- `npm --prefix frontend test` → 18 test files, 119/119 tests passed (100% green).
- `./frontend/node_modules/.bin/tsc -p frontend/tsconfig.json --noEmit` → 0 errors.

## Commits
- `7137fb6` — `feat(47-02): add CookieConsentBanner and CookiePreferencesModal`
- `e3180c4` — `feat(47-02): integrate cookie banner and preferences link in PublicLayout`
- `a4ca0cb` — `feat(47-02): update /privacidade with Consent Mode v2 and add tests`
