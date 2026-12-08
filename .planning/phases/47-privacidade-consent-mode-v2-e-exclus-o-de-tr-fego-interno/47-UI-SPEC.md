---
phase: 47
slug: privacidade-consent-mode-v2-e-exclus-o-de-tr-fego-interno
status: draft
shadcn_initialized: false
preset: none
created: 2026-12-08
---

# Phase 47 — UI Design Contract

> Visual and interaction contract for Phase 47 frontend components.

---

## Design System

| Property | Value |
|----------|-------|
| Tool | none (Tailwind CSS v4 + Dark Minimal Purple Tokens) |
| Preset | not applicable |
| Component library | none (Custom React Client Components in Next.js App Router) |
| Icon library | Inline SVG icons |
| Font | ui-sans-serif, system-ui, -apple-system, sans-serif |

---

## Spacing Scale

Declared values (multiples of 4):

| Token | Value | Usage |
|-------|-------|-------|
| xs | 4px | Gap entre ícones e textos |
| sm | 8px | Espaçamento de botões e chips |
| md | 16px | Padding do banner de consentimento e cards |
| lg | 24px | Margem externa da barra inferior |
| xl | 32px | Breakpoints de tela |

---

## Color

| Role | Value | Usage |
|------|-------|-------|
| Canvas (60%) | `#0f0a1a` (`var(--color-canvas)`) | Fundo da página e layout público |
| Surface (30%) | `#1a1025` (`var(--color-surface)`) | Fundo da barra inferior do banner de cookies e modal de preferências |
| Line / Border | `#2a1f3d` (`var(--color-line)`) | Borda superior do banner e divisórias |
| Line Strong | `#6d5a91` (`var(--color-line-strong)`) | Borda dos botões "Aceitar" e "Rejeitar" |
| Accent Soft | `#a78bfa` (`var(--color-accent-soft)`) | Texto de destaque, foco acessível e links em hover |
| Text Main | `#e2e8f0` (`var(--color-fg)`) | Texto principal do banner |
| Text Muted | `#b8a9cc` (`var(--color-fg-muted)`) | Subtítulo e explicações curtas de privacidade |

**Accent reserved for:** Foco acessível, links "Preferências de cookies", link "Política de Privacidade" e indicador ativo.

---

## Layout & Accessibility Contract (PRIV-02 & D-01)

1. **Posicionamento da Barra de Consentimento (`CookieConsentBanner`):**
   - Fixa no rodapé público: `fixed bottom-0 left-0 right-0 z-40 bg-surface border-t border-line shadow-2xl`.
   - Layout responsivo: no mobile, alinha o texto e empilha os botões ou usa flex-row compacto com botões em 44px (`touch-target`).
   - Evita colisão/bloqueio com o `ChatLauncher` (`bottom-4 right-4 z-40 sm:bottom-6 sm:right-6`): o banner ocupa a largura total inferior com z-index compatível (`z-40`), deixando a área útil respirável e mantendo a navegabilidade do usuário.

2. **Equivalência Visual (Anti-Dark Pattern — D-02):**
   - Os botões "Aceitar" e "Rejeitar" utilizam o mesmo peso visual e contraste:
     - **"Aceitar":** `inline-flex min-h-11 items-center justify-center rounded-md border border-line-strong bg-surface px-4 py-2 text-sm font-semibold text-fg hover:border-accent-soft hover:bg-line transition-colors`
     - **"Rejeitar":** `inline-flex min-h-11 items-center justify-center rounded-md border border-line-strong bg-surface px-4 py-2 text-sm font-semibold text-fg hover:border-accent-soft hover:bg-line transition-colors`
   - Nenhum botão terá destaque enganoso (como cor verde vibrante contra cinza apagado).

3. **Gerenciador / Modal de Preferências In-Page (PRIV-02 & PRIV-03):**
   - Reaberto por evento global ou handler React acionado por:
     - Link **"Preferências de cookies"** no rodapé público (`(public)/layout.tsx`).
     - Botão **"Gerenciar preferências de cookies"** na página `/privacidade`.
   - Permite visualizar o estado atual (Consentimento Concedido / Negado) e alterar ou revogar a decisão com um clique.

---

## Copywriting Contract

| Element | Copy |
|---------|------|
| Banner Heading | Valorizamos sua privacidade |
| Banner Body | Utilizamos apenas o Google Analytics (com Consent Mode v2) de forma agregada para entender o uso do site. Nenhum dado de anúncio ou PII é coletado. |
| Button Accept | Aceitar |
| Button Reject | Rejeitar |
| Footer Link | Preferências de cookies |
| Privacy Page Section | Configurações de Consentimento e Cookies |
| Privacy Page Button | Alterar preferências de cookies |

---

## Checker Sign-Off

- [x] Dimension 1 Copywriting: PASS
- [x] Dimension 2 Visuals: PASS
- [x] Dimension 3 Color: PASS
- [x] Dimension 4 Typography: PASS
- [x] Dimension 5 Spacing: PASS
- [x] Dimension 6 Registry Safety: PASS

**Approval:** approved 2026-12-08
