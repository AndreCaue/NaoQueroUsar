# Comparativo de Performance e Core Web Vitals — v1.8

**Fase:** 51 — Performance, testes e prevenção de regressões (`PERF-01`)
**Data da verificação inicial:** `2026-12-14`
**Baseline de referência:** Seção 8 de [auditoria-v1.8.md](file:///C:/Users/AndreC/Desktop/Teste/NaoQueroUsar/docs/auditoria-v1.8.md) (`2026-12-07` — mantido intacto, sem sobrescrita).

---

## 1. Metodologia e Fontes

1. **Ambiente e URL analisada:**
   - **Aplicação:** EmpregaNoix (produção Vercel).
   - **URL analisada:** `https://empreganoix.com.br/` (Home `/`).
   - **Descoberta de `/vagas/<uuid>` (D-01):** `https://empreganoix.com.br/sitemap.xml` e `https://nqu-backend-x60n.onrender.com/api/v1/public/jobs?limit=1` consultados em `2026-12-14` retornaram `total: 0` vagas ativas em produção (`items: []`). Sem criação de vagas fictícias, a validação de `/vagas/<uuid>` permanece **pendente** até haver uma vaga ativa publicada em produção.

2. **Método de coleta:**
   - Tentativa automatizada via PageSpeed Insights API v5 (sem `PAGESPEED_API_KEY`) retornou **HTTP `429 Too Many Requests`**.
   - **Fallback manual executado em `2026-12-14`** via `https://pagespeed.web.dev/analysis?url=https%3A%2F%2Fempreganoix.com.br%2F`.

3. **Distinção Lab vs Campo (D-05):**
   - **Dados de Laboratório (Lighthouse Lab):** `Performance Score`, `LCP`, `FCP`, `CLS`, `TBT`, `Speed Index`, `Accessibility`, `Best Practices`, `SEO`.
   - **Dados de Campo (CrUX Field Data):** não verificados nos registros coletados em `2026-12-14` (não assumir `No Data` sem confirmação direta). Enquanto não houver dados de campo verificados, `TBT` (Lab) é utilizado como proxy operacional de responsividade para a meta `≤ 200ms`.

4. **Metas de Aceitação (`PERF-01` / D-04):**
   - `LCP ≤ 2,5 s`
   - `TBT (proxy Lab) / INP (Campo) ≤ 200 ms`
   - `CLS ≤ 0,1`

---

## 2. Coleta Pós-v1.8 (Antes das Otimizações da Fase 51) — `2026-12-14`

### 2.1 Home (`https://empreganoix.com.br/`) — Dados de Laboratório (Lighthouse Lab) — Mobile

| Métrica | Baseline Fase 45 (`2026-12-07`) | Pós-v1.8 (`2026-12-14`, pré-fix) | Meta `PERF-01` | Status |
|---------|----------------------------------|----------------------------------|----------------|--------|
| Performance Score | **95** / 100 | **92** / 100 | ≥ 90 | OK |
| LCP | Não informado na coleta manual (peso `+25`) | **2,7 s** | `≤ 2,5 s` | **VIOLADO** |
| FCP | Não informado na coleta manual (peso `+10`) | **0,9 s** | ≤ 1,8 s | OK |
| CLS | Não informado na coleta manual (peso `+25`) | **0,124** | `≤ 0,1` | **VIOLADO** |
| TBT *(proxy operacional D-05)* | Não informado na coleta manual (peso `+30`) | **10 ms** | `≤ 200 ms` | OK |
| Speed Index | — | **2,5 s** | — | — |
| Accessibility | — | **96** / 100 | ≥ 96 | OK |
| Best Practices | — | **100** / 100 | 100 | OK |
| SEO | — | **100** / 100 | 100 | OK |

### 2.2 Home (`https://empreganoix.com.br/`) — Dados de Laboratório (Lighthouse Lab) — Desktop

| Métrica | Baseline Fase 45 (`2026-12-07`) | Pós-v1.8 (`2026-12-14`, pré-fix) | Meta `PERF-01` | Status |
|---------|----------------------------------|----------------------------------|----------------|--------|
| Performance Score | **99** / 100 | **100** / 100 | ≥ 90 | OK |
| LCP | Não informado na coleta manual (peso `+25`) | **0,6 s** | `≤ 2,5 s` | OK |
| FCP | Não informado na coleta manual (peso `+10`) | **0,2 s** | ≤ 1,8 s | OK |
| CLS | Não informado na coleta manual (peso `+25`) | **0** | `≤ 0,1` | OK |
| TBT *(proxy operacional D-05)* | Não informado na coleta manual (peso `+30`) | **60 ms** | `≤ 200 ms` | OK |
| Speed Index | — | **0,7 s** | — | — |
| Accessibility | — | **96** / 100 | ≥ 96 | OK |
| Best Practices | — | **100** / 100 | 100 | OK |
| SEO | — | **100** / 100 | 100 | OK |

### 2.3 Dados de Campo (CrUX Field Data) — Home (`/`)

| Métrica | Baseline Fase 45 (`2026-12-07`) | Pós-v1.8 (`2026-12-14`) | Observação |
|---------|--------------------------------|-------------------------|------------|
| Status CrUX | `dados de campo indisponíveis (CrUX)` (`No Data`) | `dados de campo indisponíveis (CrUX)` (`No Data`) | Confirmado no topo do PageSpeed Insights em `2026-12-14` |
| INP / LCP / CLS / TTFB (Campo) | `dados de campo indisponíveis (CrUX)` | `dados de campo indisponíveis (CrUX)` | Proxy Lab operacional: `TBT` (`0 ms` Mobile / `10 ms` Desktop pós-fix 1) |

### 2.4 Página Individual de Vaga (`/vagas/<uuid>`)

- **Status:** **Pendente** (fora desta coleta). Não havia vagas ativas em produção (`sitemap.xml` e `/api/v1/public/jobs?limit=1` retornaram `total: 0` em `2026-12-14`). Sem criação de vagas fictícias; validar em `pagespeed.web.dev` quando houver vaga ativa publicada em produção.

---

## 3. Diagnóstico das Violações (Mobile LCP e Mobile CLS)

Inspeção direta do HTML servido em produção (`https://empreganoix.com.br/`) e dos componentes envolvidos (`frontend/app/(public)/layout.tsx`, `frontend/app/(public)/page.tsx`, `frontend/app/(public)/loading.tsx`, `frontend/components/board/AdSlot.tsx`):

1. **Causa raiz do LCP elevado no Mobile (`2,7 s > 2,5 s`):**
   - Em `frontend/app/(public)/layout.tsx`, o logo do cabeçalho (`assets/logo2.png`, `2172×724`) era renderizado com `<Image alt="LogoMark" src={Logo} className="w-full h-15" />` sem `priority` e sem `sizes`.
   - No HTML de produção, isso gerava `loading="lazy"` e `srcSet="/_next/image?...&w=3840&q=75 1x"` (~**53 KB** para um espaço exibido em `180×60 px`).
   - Em rede Mobile simulada pelo Lighthouse, a imagem `loading="lazy"` de `3840 px` só inicia o download após layout/renderização e sem preload no `<head>`, atrasando o LCP acima da dobra.

2. **Causa raiz do CLS elevado no Mobile (`0,124 > 0,1` — confirmada via Lighthouse *Layout shift culprits*):**
   - O relatório Mobile do PageSpeed Insights identificou **100% do CLS (`0,124`)** no elemento `<footer class="border-t border-line">`.
   - `frontend/app/(public)/loading.tsx` renderiza 6 cards skeleton empilhados em 1 coluna no Mobile (~`1.550 px`), empurrando o `<footer>` para fora da dobra inicial (`y ≈ 1.600 px`). Quando o streaming SSR substitui `loading.tsx` por `page.tsx` (`total: 0`, conteúdo ~`650 px`), `<main class="... flex-1 ...">` encolhe e o `<footer>` (`~114 px` de altura) salta para dentro da viewport Mobile (`114 / 915 ≈ 0,124`).
   - Nota: a iteração 1 também havia adicionado reserva de `<AdSlot>` em `loading.tsx`:
   - `frontend/app/(public)/page.tsx` renderiza `{adsEnabled ? <AdSlot variant="header" /> : null}` (`h-[90px]`, + `mt-6` = **`114 px`**) acima de `<h1>Vagas abertas</h1>`.
   - Porém `frontend/app/(public)/loading.tsx` (exibido durante o streaming SSR enquanto `fetchBoard(filters)` consulta o backend) **não reservava** o `AdSlot` de cabeçalho (`90 px` + `24 px` de margem = `114 px`), nem o grid com `<AdSlot variant="sidebar" />`.
   - Quando `page.tsx` substituía `loading.tsx`, todo o conteúdo abaixo do cabeçalho deslocava **`114 px` para baixo** na viewport Mobile (`114 / 915 ≈ 0,1245`, correspondente ao `0,124` medido).
   - Adicionalmente, o `<Link>` sem `shrink-0` e o `<Image>` com `w-full` sem `w-auto` no cabeçalho foram ajustados para reservar a caixa exata `h-15 w-auto` (`3:1`).

---

## 4. Alterações Implementadas (D-04)

1. `frontend/app/(public)/layout.tsx`:
   - Adicionado `shrink-0` ao `<Link href="/">` do logo e configurada a `<Image>` com `priority`, `sizes="180px"` e `className="h-15 w-auto"`.
   - Remove `loading="lazy"`, habilita `<link rel="preload" as="image">` no `<head>` e reduz o payload da imagem do logo de `w=3840` (`53.053` bytes em produção) para `w=384` (`4.530` bytes — redução de ~91%).
2. `frontend/app/(public)/loading.tsx`:
   - Adicionada reserva estrutural de `<AdSlot variant="header" />` (e `<AdSlot variant="sidebar" />` no layout `lg:grid`) condicionada a `isAdsEnabled()`, com o mesmo espaçamento `mt-6` de `page.tsx`, eliminando o salto vertical de `114 px` na transição streaming de `loading.tsx` para `page.tsx`.

3. `frontend/app/(public)/layout.tsx` (iteração 2 — CLS do `<footer>`):
   - Adicionado `min-h-[calc(100dvh-4rem)]` ao `<main>` (descontando `h-16` = `4rem` do `<header>`), garantindo que o `<footer>` permaneça abaixo da dobra inicial tanto durante o `loading.tsx` quanto após o streaming de `page.tsx` (com `0` ou muitas vagas), eliminando o salto de `0,124` no Mobile.

### Evidências de Testes Locais (pós-correção)

- `cd frontend && npm run verify`: **passou** (33 arquivos / 195 testes Vitest, `tsc --noEmit` com 0 erros, `eslint .` com 0 erros).

---

## 5. Re-medição em Produção e Status de `PERF-01`

- **Necessidade de deploy:** **Sim** — as otimizações em `layout.tsx` e `loading.tsx` precisam ser publicadas em produção (`https://empreganoix.com.br/`) antes da nova medição no PageSpeed Insights.
- **Status atual de `PERF-01`:** **Pendente de re-medição pós-deploy** (`LCP ≤ 2,5 s`, `CLS ≤ 0,1`, `TBT ≤ 200 ms`, além da confirmação do bloco CrUX e da pendência de `/vagas/<uuid>` enquanto `total = 0`).

### Coleta Pós-Otimização (`2026-12-14` — após deploy 1)

- **Link direto:** https://pagespeed.web.dev/analysis?url=https%3A%2F%2Fempreganoix.com.br%2F

| Métrica | Mobile Pós-Fix 1 | Desktop Pós-Fix 1 | Meta `PERF-01` | Status |
|---------|------------------|-------------------|----------------|--------|
| Performance Score | **94** / 100 | **100** / 100 | ≥ 90 | OK |
| LCP | **2,3 s** | **0,5 s** | `≤ 2,5 s` | **OK** (corrigido de `2,7 s`) |
| FCP | **0,9 s** | **0,2 s** | ≤ 1,8 s | OK |
| CLS | **0,124** | **0** | `≤ 0,1` | **VIOLADO** (inalterado no Mobile) |
| TBT *(proxy Lab)* | **0 ms** | **10 ms** | `≤ 200 ms` | OK |
| Speed Index | **1,7 s** | **0,5 s** | — | — |
| Status CrUX *(Campo)* | `dados de campo indisponíveis (CrUX)` (`No Data`) | `dados de campo indisponíveis (CrUX)` (`No Data`) | — | Confirmado |

### Coleta Pós-Fix 2 (`[AGUARDANDO DEPLOY 2 + RE-MEDIÇÃO MANUAL]`)

- **Link direto:** https://pagespeed.web.dev/analysis?url=https%3A%2F%2Fempreganoix.com.br%2F

| Métrica | Mobile Pós-Fix 2 | Desktop Pós-Fix 2 | Meta `PERF-01` | Status |
|---------|------------------|-------------------|----------------|--------|
| Performance Score | `[AGUARDANDO RE-MEDIÇÃO]` | `[AGUARDANDO RE-MEDIÇÃO]` | ≥ 90 | Pendente |
| LCP | `[AGUARDANDO RE-MEDIÇÃO]` | `[AGUARDANDO RE-MEDIÇÃO]` | `≤ 2,5 s` | Pendente |
| FCP | `[AGUARDANDO RE-MEDIÇÃO]` | `[AGUARDANDO RE-MEDIÇÃO]` | ≤ 1,8 s | Pendente |
| CLS | `[AGUARDANDO RE-MEDIÇÃO]` | `[AGUARDANDO RE-MEDIÇÃO]` | `≤ 0,1` | Pendente |
| TBT *(proxy Lab)* | `[AGUARDANDO RE-MEDIÇÃO]` | `[AGUARDANDO RE-MEDIÇÃO]` | `≤ 200 ms` | Pendente |
