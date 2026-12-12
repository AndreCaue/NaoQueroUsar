# Phase 48: Instrumentação Comportamental das Vagas e Pesquisas - Research

**Researched:** 2026-12-11
**Domain:** Frontend Analytics & Behavioral Interaction Tracking (Next.js App Router / React)
**Confidence:** HIGH

## Summary

A Fase 48 instrumenta as interações comportamentais do visitante com a busca, filtros, modal de vaga e intenção de candidatura/contato no EmpregaNoix. Toda a telemetria comportamental é roteada exclusivamente pela camada `trackEvent` em `frontend/lib/analytics/service.ts`, garantindo sanitização prévia contra PII, respeitando o consentimento do visitante (Consent Mode v2) e bloqueando o tráfego interno/admin/dev.

A instrumentação foca nos fluxos reais e existentes dos componentes `JobGrid`, `JobDetailDialog`, `BoardToolbar` e `RevealContact`. Para evitar contagens duplicadas e disparos em falso (como re-renders do React 19, StrictMode ou navegações repetidas sem troca de contexto), a deduplicação de `job_view` é gerenciada em memória via `Set<string>` por sessão de aba do navegador. Funcionalidades ausentes no produto (`job_share`, `job_favorite`) permanecem documentadas como N/A (conforme `D-10` da Fase 45), sem fabricar componentes visuais artificiais apenas para gerar eventos.

**Primary recommendation:** plugar chamadas diretas a `trackEvent` com payloads estritamente tipados e sanitizados em `JobDetailDialog` (abertura de vaga), `BoardToolbar` (busca/filtros com debounce e busca sem resultados) e `RevealContact` (cliques de intenção e contato revelado).

## User Constraints (from 48-CONTEXT.md)

<decisions>
### Gatilhos e Deduplicação de `job_view` (`JOBS-01`, `JOBS-03`)
- **D-01:** O evento `job_view` será disparado **apenas ao abrir o modal `JobDetailDialog`** (tanto pelo clique em um card no `JobGrid` quanto por abertura direta via deep link `?vaga=<id>`), representando interesse real do visitante na vaga (sem disparo de impressão na listagem do feed).
- **D-02:** A deduplicação de `job_view` será feita **por sessão de aba do navegador usando `Set<string>` em memória** (módulo/ref), garantindo que cada `job_id` dispare apenas 1 vez por visita/aba — imune a re-renderizações, React StrictMode e fechamento/reabertura do mesmo modal.
- **D-03:** O disparo de `job_view` ocorrerá **imediatamente na abertura do modal**, sem atraso/timer artificial.
- **D-04:** Os parâmetros enviados em `job_view` serão restritos aos **campos canônicos reais existentes** no contrato `JobPublic`: `job_id`, `job_title`, `company` (quando presente), `city` (label legível via `cityLabel`) e `source_type` (ex.: `'modal_card'` ou `'deep_link'`), sem inventar campos ausentes (`job_category`, `employment_type`, `work_model`, `salary_range` estruturado) nem enviar descrições completas.

### Claude's Discretion
- **Busca e Filtros (`BoardToolbar` — `JOBS-01`, `JOBS-02`):** Momento exato e deduplicação de `job_search`, `filter_applied` (cidade e ordenação `SortDropdown`) e `search_no_results`, respeitando o debounce existente (`DEBOUNCE_MS = 300`), evitando disparos duplicados em re-renders/RSC e garantindo sanitização de `search_term` pelo `sanitizer.ts`.
- **Fluxo de Contato e Key Event (`RevealContact` — `JOBS-01`, `JOBS-02`, `JOBS-03`):** Disparo de `job_apply_click` (documentado como Key Event de intenção de candidatura, nunca candidatura concluída), `whatsapp_click` e `email_click` (com `channel`, e `target_domain` apenas quando aplicável sem expor telefone/e-mail do recrutador), além do alinhamento eventual de tipos em `AnalyticsEventMap` (`types.ts`) se parâmetros adicionais estruturados de `JOBS-02` (ex.: `job_state: "SP"` ou `application_method`) forem necessários.
- **Documentação de `job_share` / `job_favorite` e Key Event:** Confirmar formalmente na documentação/plano que `job_share` e `job_favorite` são N/A no código atual e documentar `job_apply_click` como Key Event de intenção.
</decisions>

## Project Constraints (from AGENTS.md)

- Stack Frontend: Next.js 16 (App Router) + React 19 + Tailwind CSS + Dark Mode.
- Idioma/Locale: Português (Brasil) pt-BR.
- Privacidade e PII: NENHUM dado pessoal de contato (e-mail/telefone de recrutador ou visitante), nem textos livres não sanitizados devem trafegar para o GA4 / dataLayer.
- Testes: Manter suíte Vitest em `frontend/lib/analytics/` sem regressão e cobrir novos fluxos/componentes instrumentados.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Deduplicação de `job_view` | Client (React Component / Set ref) | — | O estado de aba de navegação vive no cliente; a deduplicação precisa reagir à interação do usuário no DOM. |
| Sanitização de PII e payloads | Client Layer (`trackEvent` / `sanitizer.ts`) | — | Executada antes de fazer `window.dataLayer.push` para impedir contaminação do GA4 no browser. |
| Rastreio de Busca e Filtros | Client Component (`BoardToolbar.tsx`) | SSR Page (`(public)/page.tsx`) | O `BoardToolbar` gerencia os eventos de digitação, clique em chips de cidade e ordenação, disparando telemetria na confirmação do filtro. |
| Rastreio de intenção de candidatura e contato | Client Component (`RevealContact.tsx`) | — | A revelação de contato e os cliques em WhatsApp/mailto ocorrem após verificação Turnstile no cliente. |

## Standard Stack

### Core
| Library / File | Purpose | Why Standard |
|----------------|---------|--------------|
| `frontend/lib/analytics/service.ts` | Disparo central de telemetria | `trackEvent` já cuida de consentimento, tráfego interno, sanitização e suporte SSR/window. |
| `frontend/lib/analytics/types.ts` | Definição de contratos TypeScript | Tipagem forte de payloads para prevenir parâmetros soltos. |
| `frontend/lib/analytics/sanitizer.ts` | Sanitizador regex & URLs | Truncamento em 100 caracteres e remoção de e-mails, telefones, CPFs/CNPJs e tokens. |
| Vitest 5.0.4 | Testes unitários/integração | Executor rápido para testar `trackEvent` e hooks/componentes do board. |

## Architecture Patterns

### Pattern 1: Set em memória no módulo ou ref para Deduplicação de `job_view`
**What:** Manter um `Set<string>` com os IDs das vagas já visualizadas nesta sessão de aba.
**When to use:** Em `JobDetailDialog.tsx` ou em utilitário `frontend/lib/analytics/viewDeduplication.ts`.
**Example:**
```typescript
// frontend/lib/analytics/viewDeduplication.ts
const viewedJobIds = new Set<string>();

export function trackJobViewOnce(job: JobPublic, sourceType: "modal_card" | "deep_link" = "modal_card"): void {
  if (viewedJobIds.has(job.id)) {
    return;
  }
  viewedJobIds.add(job.id);
  trackEvent("job_view", {
    job_id: job.id,
    job_title: job.title,
    company: job.company?.trim() || undefined,
    city: cityLabel(job.city),
    source_type: sourceType,
  });
}
```

### Pattern 2: Disparo de `job_search`, `filter_applied` e `search_no_results` no `BoardToolbar`
**What:** Rastrear buscas e filtros efetuados no board.
**When to use:** Na função `commit` do `BoardToolbar` e na mudança do total de resultados recebido por prop.
**Rules:**
- `job_search`: Disparado quando `q` é modificado e com tamanho > 0.
- `filter_applied`: Disparado ao alternar cidade (`filter_type: "city"`, `filter_value: citySlug`) ou ordenação (`filter_type: "sort"`, `filter_value: sortValue`).
- `search_no_results`: Disparado quando `total === 0` e existia busca ou filtro ativo.

### Pattern 3: Disparo de Intent Key Event e Cliques de Contato no `RevealContact`
**What:** Registrar intenção de candidatura (`job_apply_click`) e abertura de canais (`whatsapp_click`, `email_click`).
**When to use:**
- `job_apply_click`: No início da verificação de contato (`startVerification` ou `handleVerify`), identificando intenção real sem garantia de candidatura finalizada.
- `whatsapp_click`: No clique do botão WhatsApp revelado (payload: `job_id`, `channel: "whatsapp"`).
- `email_click`: No clique do botão E-mail revelado (payload: `job_id`, `channel: "email"`).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Envio de eventos GA4 | Não montar `window.dataLayer.push` manualmente nos componentes | `trackEvent(...)` de `service.ts` | `trackEvent` centraliza consentimento, ambiente, ambiente dev (debug log) e PII sanitizer. |
| Sanitização de strings/URLs | Não usar regex ad-hoc em componentes | `sanitizer.ts` (`sanitizeString`, `sanitizeUrl`) | Garante conformidade com LGPD/ASVS V5 sem escorregar e-mails ou telefones. |

## Common Pitfalls

### Pitfall 1: Eventos duplicados por React StrictMode e Re-renders
**What goes wrong:** `useEffect` no modal rodando 2 vezes em dev ou em cada atualização de estado enviando múltiplos `job_view` para o mesmo job.
**How to avoid:** Utilizar o padrão de `Set<string>` em memória (`viewedJobIds`). Como o Set persiste no ciclo de vida da aba, a segunda chamada da mesma `job_id` é ignorada.

### Pitfall 2: Vazamento de Telefone / E-mail do Recrutador nos Eventos de Contato
**What goes wrong:** Enviar o número de telefone completo no parâmetro do `whatsapp_click` ou `job_apply_click`.
**How to avoid:** Respeitar o tipo `ContactClickParams` (`job_id`, `channel: "whatsapp" | "email"`), nunca adicionando o destino bruto como string.

### Pitfall 3: Disparar `job_search` a cada tecla digitada
**What goes wrong:** Enviar dezenas de eventos `job_search` antes do usuário terminar de digitar.
**How to avoid:** Garantir que a telemetria do `job_search` só dispara após a execução do debounce (`DEBOUNCE_MS = 300`) ou na confirmação via tecla Enter/Clear.

## Code Examples

### Exemplo de extensão de tipos em `frontend/lib/analytics/types.ts`
```typescript
export interface JobViewParams {
  job_id: string;
  job_title: string;
  company?: string;
  city: string;
  source_type?: string;
}

export interface JobApplyClickParams {
  job_id: string;
  channel: "whatsapp" | "email" | "url" | "other";
  target_domain?: string;
}
```

## Validation Architecture (Nyquist Validation)

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Vitest 5.0.4 |
| Config file | `frontend/vitest.config.ts` |
| Quick run command | `npx vitest run frontend/lib/analytics/` |
| Full suite command | `npx vitest run` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| JOBS-01 | Eventos `job_view`, `job_search`, `filter_applied`, `job_apply_click`, `whatsapp_click`, `email_click`, `search_no_results` disparam nos momentos corretos | unit / integration | `npx vitest run frontend/lib/analytics/events.test.ts` | ❌ Wave 0 |
| JOBS-02 | Todos os eventos passam pela sanitização e enviam apenas parâmetros permitidos sem PII | unit | `npx vitest run frontend/lib/analytics/sanitizer.test.ts` | ✅ |
| JOBS-03 | `job_view` é deduplicado contra re-renders e `job_apply_click` é registrado como Key Event | unit / integration | `npx vitest run frontend/lib/analytics/viewDeduplication.test.ts` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `npx vitest run frontend/lib/analytics/`
- **Per wave merge:** `npx vitest run`
- **Phase gate:** Full suite green

### Wave 0 Gaps
- [ ] `frontend/lib/analytics/viewDeduplication.ts` & `viewDeduplication.test.ts` — Utilitário deduplicador para `job_view` e testes unitários.
- [ ] `frontend/components/board/JobDetailDialog.test.tsx` (ou `events.test.ts`) — Testes de integração cobrindo os disparos nos componentes do board.

## Security Domain

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V5 Input Validation / Output Sanitization | Yes | `sanitizeEventParams` + `sanitizeString` + `sanitizeUrl` em `sanitizer.ts`. |

### Known Threat Patterns for Frontend Analytics
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| PII Leakage (Telefones, E-mails em URLs ou busca) | Information Disclosure | Regex sanitization + truncation no `sanitizer.ts` antes de enviar ao `window.dataLayer`. |
| Ad-Blocker Error Crashing App | Denial of Service | Try/catch silencioso em `service.ts` (`trackEvent`), prevenindo que falhas de `push` quebrem a UI. |

## Sources

### Primary (HIGH confidence)
- Codebase real (`frontend/lib/analytics/*`, `frontend/components/board/*`)
- `.planning/phases/48-instrumenta-o-comportamental-das-vagas-e-pesquisas/48-CONTEXT.md`
- `.planning/REQUIREMENTS.md` (`JOBS-01`, `JOBS-02`, `JOBS-03`)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Estrutura existente em `frontend/lib/analytics` totalmente validada.
- Architecture: HIGH - Fluxo limpo e direto usando componentes existentes.
- Pitfalls: HIGH - StrictMode e sanitização de PII já mapeados e testados.

**Research date:** 2026-12-11
**Valid until:** 2026-12-31
