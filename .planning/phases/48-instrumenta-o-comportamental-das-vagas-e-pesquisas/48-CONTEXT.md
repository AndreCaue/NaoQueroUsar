# Phase 48: Instrumentação Comportamental das Vagas e Pesquisas - Context

**Gathered:** 2026-12-11
**Status:** Ready for planning

<domain>
## Phase Boundary

Instrumentar as interações reais dos visitantes com vagas, buscas, filtros e cliques de contato nos fluxos públicos existentes (`JobGrid`, `JobDetailDialog`, `BoardToolbar`, `RevealContact`) utilizando a camada centralizada `trackEvent`, sem enviar PII (contatos de recrutadores, descrições completas ou texto livre não sanitizado) e sem duplicar visualizações de vagas. Funcionalidades ausentes no produto (`job_share`, `job_favorite`) permanecem documentadas como N/A (conforme `D-10` da Fase 45), sem criar UI nova apenas para gerar eventos.

</domain>

<decisions>
## Implementation Decisions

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

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Planejamento e Requisitos da Milestone v1.8
- `.planning/PROJECT.md` — Visão do EmpregaNoix, core value e constraints de stack/idioma
- `.planning/REQUIREMENTS.md` — Requisitos `JOBS-01`, `JOBS-02`, `JOBS-03`
- `.planning/ROADMAP.md` — Objetivo e critérios de sucesso da Fase 48
- `docs/auditoria-v1.8.md` — Seções 2.1, 6.1, 6.3 e 7 (pontos de injeção no board, `D-10` para `job_share`/`job_favorite`, contrato `JobPublic`)

### Camada Centralizada de Analytics (Fases 46 e 47)
- `frontend/lib/analytics/types.ts` — Contratos `AnalyticsEventMap`, `JobViewParams`, `JobSearchParams`, `FilterAppliedParams`, `JobApplyClickParams`, `ContactClickParams`, `SearchNoResultsParams`
- `frontend/lib/analytics/service.ts` — `trackEvent` centralizado (com respeito a consentimento, exclusão de tráfego interno e sanitização)
- `frontend/lib/analytics/sanitizer.ts` — Sanitizador de PII e limite de 100 caracteres por valor GA4

### Componentes do Board Público (Pontos de Injeção)
- `frontend/app/(public)/page.tsx` — Passagem de `filters`, `data.total`, `data.items` e `initialJob` (`?vaga=<id>`)
- `frontend/components/board/JobGrid.tsx` — Controle de abertura do modal (`handleOpen`), `initialJob` (deep link) e instância de `JobDetailDialog`
- `frontend/components/board/JobDetailDialog.tsx` — Modal `<dialog>` de detalhes da vaga
- `frontend/components/board/BoardToolbar.tsx` — Input de busca (`DEBOUNCE_MS = 300`), chips de cidade e `SortDropdown`
- `frontend/components/board/RevealContact.tsx` — Fluxo `idle → verifying → revealed`, botões WhatsApp (`waHref`) e e-mail (`mailtoHref`)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/lib/analytics/service.ts` (`trackEvent`) — Já aplica `sanitizeEventParams`, respeita `Consent Mode v2` (`getStoredConsent() === "granted"`), bloqueia tráfego interno/admin/dev e faz `console.debug("[Analytics]", ...)` em desenvolvimento.
- `frontend/lib/analytics/types.ts` — Já define os tipos base para `job_view`, `job_search`, `filter_applied`, `job_apply_click`, `whatsapp_click`, `email_click` e `search_no_results`.
- `frontend/lib/cities.ts` (`cityLabel`) — Formata slug de cidade para label legível em pt-BR.

### Established Patterns
- `BoardToolbar` sincroniza busca, cidade e ordenação na URL via `router.replace` com `useTransition` e `DEBOUNCE_MS = 300`; a página SSR `(public)/page.tsx` re-renderiza com o novo `total` e `data.items`.
- `JobGrid` inicializa `selected` com `initialJob ?? null` para deep links `?vaga=<id>` e atualiza `selected` em `handleOpen`.
- `RevealContact` gerencia a máquina de estados `idle → verifying → revealed | error`, mantendo o contato apenas em cache de memória (`lib/contact-cache.ts`).

### Integration Points
- `frontend/components/board/JobGrid.tsx` / `JobDetailDialog.tsx` — Disparo deduplicado de `job_view` com `source_type` diferenciando abertura via card (`modal_card`) vs deep link (`deep_link`).
- `frontend/components/board/BoardToolbar.tsx` — Disparo de `job_search`, `filter_applied` e `search_no_results` quando busca/filtros retornam resultados (ou `total === 0`).
- `frontend/components/board/RevealContact.tsx` — Disparo de `job_apply_click` na intenção de revelação/candidatura e `whatsapp_click` / `email_click` nos cliques dos links revelados (sem incluir telefone ou e-mail).

</code_context>

<specifics>
## Specific Ideas

- Manter aderência estrita ao princípio de não fabricar dados inexistentes em `JobPublic` (ex.: `job_category`, `employment_type`, `work_model`), enviando apenas parâmetros reais e estruturados.
- Garantir que `whatsapp_click`, `email_click` e `job_apply_click` nunca incluam o número de telefone, e-mail do recrutador ou mensagem pré-preenchida do WhatsApp no payload do evento.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 48-Instrumentação Comportamental das Vagas e Pesquisas*
*Context gathered: 2026-12-11*
