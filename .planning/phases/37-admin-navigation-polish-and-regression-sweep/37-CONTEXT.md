# Phase 37: Admin Navigation Polish and Regression Sweep - Context

**Gathered:** 2026-12-02
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 37 entrega polimento de navegação admin e varredura de regressão da v1.6: adicionar controle explícito "Voltar para Painel admin" apontando para `/admin` nas telas `/admin/paste`, `/admin/review`, `/admin/social-posts` e `/admin/integracoes`, com acessibilidade de teclado/foco visível e sem `router.back()`, e confirmar por checks direcionados que os comportamentos de cidade, salário, rascunhos sociais e navegação da v1.6 permanecem intactos. Esta fase cobre **NAV-01**; não adiciona novas capacidades admin, não altera contratos de cidade/salário/social além de proteger contra regressão e não muda o escopo das telas fora das 4 nomeadas.

</domain>

<decisions>
## Implementation Decisions

### Posição e padrão do link
- **D-01:** O controle "Voltar para Painel admin" fica no conteúdo de cada uma das 4 telas alvo, como link discreto acima do `h1` da página (não no `AdminChrome` compartilhado). Isso mantém o controle explícito no contexto da página e evita acoplar o chrome à lista de rotas.
- **D-02:** Tratamento visual: link textual pequeno e discreto com seta (ex.: `← Voltar para Painel admin`), cor muted com hover/foco visível, alinhado ao padrão já usado no admin (`text-fg-muted`/`hover:text-fg`/foco visível). Não usar estilo de botão secundário destacado que compita com ações principais.
- **D-03:** O rótulo exato exigido por NAV-01 permanece "Voltar para Painel admin" e o destino é `/admin` por link explícito (`next/link` ou âncora equivalente), sem `router.back()` ou comportamento dependente de histórico.

### Integração com AdminChrome
- **D-04:** Manter a navegação de topo do `AdminChrome` como está ("Publicações" e "Integrações"). O novo link "Voltar para Painel admin" no conteúdo complementa o topo; não adicionar item "Painel" no nav do header para evitar ruído, especialmente em mobile.

### Escopo do regression sweep
- **D-05:** O regression sweep da v1.6 é híbrido: testes automatizados focados para invariantes estáveis + checklist manual curto para smoke visual/browser em desktop/mobile onde a automação for frágil ou ausente.
- **D-06:** Divisão da cobertura: automatizar contratos/API/componentes onde já houver padrão (cidades/slugs, boundaries de salário, idempotência/não-sobrescrita/não-publicação/não-dispatch de drafts sociais, presença de `href="/admin"` e ausência de `router.back()` nas 4 telas). Checklist manual cobre smoke visual/browser desktop/mobile.
- **D-07:** O guard de cidades antigas/slugs inspeciona código/runtime, contratos, fixtures e testes ativos. Ignorar `.planning/milestones` e artefatos históricos de planejamento, exceto referências operacionais ativas. Objetivo: pegar vazamentos reais sem falsos positivos em histórico intencional.

### OpenCode's Discretion
- Espaçamento, classes Tailwind exatas e tipografia do link, desde que discreto, consistente, acessível por teclado e com foco visível.
- Extrair componente compartilhado pequeno (ex.: link de retorno admin) ou repetir markup nas 4 páginas, desde que o resultado seja consistente e fácil de manter.
- Localização/nome exato dos arquivos de teste adicionados ou estendidos, desde que cubram os invariantes do critério 4.
- Formato e localização do checklist manual curto (artefato de fase, seção de verificação ou equivalente), desde que cubra smoke desktop/mobile das 4 telas e invariantes não automatizados.
- Estratégia de asserção para "sem `router.back()`" (teste estático, lint-like test, ou inspeção de código direcionada), desde que confiável.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Escopo e requisitos da fase
- `.planning/ROADMAP.md` §"Phase 37: Admin Navigation Polish and Regression Sweep" — Goal, success criteria, dependency on Phase 36, NAV-01, UI hint e research flags de regression sweep.
- `.planning/REQUIREMENTS.md` §"NAV-01" — Requisito travado: botão/link "Voltar para Painel admin" para `/admin` nas 4 telas admin, rótulo claro, teclado/foco visível, sem `router.back()`.
- `.planning/PROJECT.md` — Core value, stack Next.js/Tailwind, dark mode, operação admin única e constraints do produto.
- `.planning/STATE.md` — Posição atual v1.6 (Phase 37 pronta para discutir/planejar), decisões acumuladas e flags operacionais; observar handoff CITY-02 pendente (não bloquear v1.6, mas não confundir com sweep).

### Padrões e superfícies admin afetadas
- `frontend/components/admin/AdminChrome.tsx` — Layout/chrome compartilhado admin; já contém nav topo para Publicações/Integrações e tratamento especial de `/admin/login`. Decisão D-04 mantém esse topo.
- `frontend/app/admin/layout.tsx` — Layout admin que aplica `AdminChrome` e `ToastProvider`.
- `frontend/app/admin/page.tsx` — Painel admin (`/admin`); destino do link e referência de navegação existente.
- `frontend/app/admin/paste/page.tsx` — Tela alvo NAV-01; h1 atual `text-6xl`.
- `frontend/app/admin/review/page.tsx` — Tela alvo NAV-01; h1 atual `text-[20px]`.
- `frontend/app/admin/social-posts/page.tsx` — Tela alvo NAV-01; h1 atual `text-3xl`.
- `frontend/app/admin/integracoes/page.tsx` — Tela alvo NAV-01; h1 atual `text-3xl`.

### Invariantes de regressão v1.6 a proteger
- `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CONTEXT.md` — Contrato de 4 cidades, sem coerção silenciosa, Remoto fora da whitelist, guard anti-drift/paridade (D-23/D-24/D-25). Usar como referência de invariantes, não reabrir escopo.
- `.planning/phases/35-salary-default-normalization/35-CONTEXT.md` — Boundaries de escrita de salário, `exclude_unset`, sem backfill em legados não tocados (D-01..D-10).
- `.planning/phases/36-social-draft-auto-prefill-and-readiness-ux/36-CONTEXT.md` — Prefill idempotente, prontidão por plataforma, sem auto-publicação/dispatch, sem sobrescrever rascunho editado/congelado/publicado (D-01..D-03 e restrições).
- `.planning/REQUIREMENTS.md` §"CITY-01..03, SALR-01..02, SOCL-01..03" — Requisitos já completos que o sweep deve proteger contra regressão.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/components/admin/AdminChrome.tsx`: layout compartilhado das telas admin; já define padrões de link/foco (`text-fg-muted`, `hover:text-fg`, `focus-visible:text-fg`, `min-h-11`) que podem orientar o estilo discreto do link de retorno.
- `frontend/app/admin/page.tsx`: cards/links existentes para as 4 áreas admin; confirma `/admin` como hub canônico.
- Padrões de teste existentes no repo (pytest no backend, testes frontend conforme stack do projeto): usar convenções locais ao adicionar guards de regressão.

### Established Patterns
- **Navegação explícita:** NAV-01 e roadmap proíbem `router.back()`; usar `Link href="/admin"`/âncora explícita.
- **Admin layout compartilhado:** `AdminChrome` aplica header/main/container; páginas fornecem conteúdo. Mudança de navegação deve respeitar esse limite.
- **Contrato determinístico e guards:** Fases 34-36 usaram invariantes explícitas e testes de paridade/guards; sweep deve seguir o mesmo espírito, focado e auditável.
- **Sem regressão cross-phase:** alterações de navegação não podem quebrar fluxos de revisão/publicação social, filtros/cidade ou normalização de salário.

### Integration Points
- **4 páginas alvo:** `frontend/app/admin/paste/page.tsx`, `frontend/app/admin/review/page.tsx`, `frontend/app/admin/social-posts/page.tsx`, `frontend/app/admin/integracoes/page.tsx` — inserir link acima do h1.
- **Possível componente compartilhado:** novo componente pequeno em `frontend/components/admin/` (se escolhido pela implementação) para padronizar markup/acessibilidade.
- **Suíte de regressão:** testes backend/frontend existentes próximos a city/salary/social/admin; checklist manual pode viver no diretório da fase ou artefato de verificação.

</code_context>

<specifics>
## Specific Ideas

- Rótulo visual esperado: "Voltar para Painel admin" com seta discreta (ex.: `← Voltar para Painel admin`), sem competir com CTAs principais.
- Manter o header do AdminChrome enxuto em mobile; evitar adicionar mais um item de navegação no topo.
- Sweep deve ser pragmático: automatizar o que é estável e barato de garantir; usar checklist manual curto para smoke visual/browser.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 37-admin-navigation-polish-and-regression-sweep*
*Context gathered: 2026-12-02*
