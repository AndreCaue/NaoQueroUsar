# Phase 37: Admin Navigation Polish and Regression Sweep - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-02
**Phase:** 37-admin-navigation-polish-and-regression-sweep
**Areas discussed:** Posição e padrão do link, Integração com AdminChrome, Escopo do regression sweep

---

## Posição e padrão do link

| Option | Description | Selected |
|--------|-------------|----------|
| Link acima do h1 (Recomendado) | Cada página renderiza um link discreto acima do título. Fica explícito no conteúdo, fácil de manter consistente, sem acoplar AdminChrome à lista de rotas. Funciona bem em mobile/desktop. | ✓ |
| Elemento no AdminChrome | AdminChrome renderiza o controle compartilhado para as 4 rotas alvo. DRY, mas o chrome passa a conhecer rotas/páginas específicas e precisa cuidar para não aparecer no /admin/login ou /admin. | |
| Você decide | Deixo a escolha de posicionamento para o planejamento/implementação, desde que cumpra NAV-01 (visível, acessível, sem router.back). | |

**User's choice:** Link acima do h1 (Recomendado)
**Notes:** Páginas alvo têm h1s com escalas diferentes (paste text-6xl, review text-[20px], social-posts/integracoes text-3xl); padrão precisa funcionar em todas.

| Option | Description | Selected |
|--------|-------------|----------|
| Texto discreto com seta (Recomendado) | Link textual pequeno (ex.: ← Voltar para Painel admin), cor muted com hover/focus visível, alinhado ao padrão já usado no AdminChrome (text-fg-muted hover:text-fg). Discreto e consistente. | ✓ |
| Link em estilo botão secundário | Controle com borda/fundo leve, mais destacado. Mais visível, mas pode competir com ações principais da página em telas densas como revisão. | |
| Você decide | Implementação escolhe o estilo visual desde que mantenha rótulo claro, acessibilidade teclado/foco visível e não obscureça ações existentes. | |

**User's choice:** Texto discreto com seta (Recomendado)
**Notes:** Rótulo exato travado por NAV-01: "Voltar para Painel admin".

---

## Integração com AdminChrome

| Option | Description | Selected |
|--------|-------------|----------|
| Manter topo como está (Recomendado) | Mantém "Publicações" e "Integrações" no AdminChrome e adiciona o link "Voltar para Painel admin" no conteúdo das 4 telas alvo. Complementares: topo para atalhos, link de conteúdo para retorno previsível. | ✓ |
| Adicionar Painel no topo também | Inclui "Painel admin" (ou equivalente) no nav do AdminChrome além do link nas 4 telas. Mais caminhos, mas aumenta ruído no header mobile. Requer cuidado com rótulo/consistência. | |
| Você decide | Implementação decide a coexistência desde que NAV-01 seja atendido nas 4 telas e o header não fique confuso em mobile. | |

**User's choice:** Manter topo como está (Recomendado)
**Notes:** AdminChrome já mostra links de topo para Publicações e Integrações em todas as telas admin exceto login.

---

## Escopo do regression sweep

| Option | Description | Selected |
|--------|-------------|----------|
| Testes automatizados focados (Recomendado) | Adicionar/ajustar testes automatizados direcionados para os invariantes citados no roadmap (cidades antigas/slugs, boundaries de salário, idempotência/não-sobrescrita/não-publicação de drafts sociais, navegação /admin sem router.back). Checklist manual só para lacunas não cobertas. | |
| Checklist manual + smoke tests | Documento/checklist de verificação manual com poucos smoke tests automatizados. Mais rápido de preparar, mas menor proteção contra regressão futura. | |
| Híbrido: testes + checklist (Recomendado se houver gaps) | Testes automatizados para invariantes estáveis e checklist manual curto para fluxos UI/browser difíceis de automatizar. Mais cobertura, um pouco mais de esforço. | ✓ |

**User's choice:** Híbrido: testes + checklist (Recomendado se houver gaps)
**Notes:** Critério 4 da fase exige confirmação de comportamentos de cidade, salário, rascunhos sociais e navegação.

| Option | Description | Selected |
|--------|-------------|----------|
| Auto: contrato/API; Manual: UI browser (Recomendado) | Automatizar invariantes de contrato/API/testes de componente onde já houver padrão (cidades/slugs, salary boundaries, draft idempotency/no-overwrite, href /admin sem router.back). Checklist manual curto para smoke visual/browser em desktop/mobile. | ✓ |
| Auto máximo, manual mínimo | Tentar automatizar também fluxos UI/browser com testes e2e/componentes existentes; checklist manual só como fallback. Pode ampliar escopo se infra e2e estiver frágil. | |
| Você decide | Planejamento define a divisão ideal por custo/benefício, mantendo os 4 invariantes do critério 4 cobertos. | |

**User's choice:** Auto: contrato/API; Manual: UI browser (Recomendado)
**Notes:** —

| Option | Description | Selected |
|--------|-------------|----------|
| Código/runtime + testes (Recomendado) | Escanear backend/frontend/runtime, contratos, fixtures e testes ativos. Ignorar .planning/milestones e artefatos históricos, exceto se houver referência operacional ativa. Evita ruído em docs históricos. | ✓ |
| Todo o repositório | Inclui docs e artefatos de planejamento. Máximo rigor, mas vai gerar falsos positivos por histórico de milestones/fases antigas que mencionam SP/RJ/BH/Remoto legitimamente. | |
| Você decide | Planejamento define o escopo do guard para pegar vazamentos reais sem poluir com histórico intencional. | |

**User's choice:** Código/runtime + testes (Recomendado)
**Notes:** Guard de cidades antigas/slugs deve evitar falsos positivos em artefatos históricos de planejamento.

---

## OpenCode's Discretion

- Espaçamento, classes Tailwind exatas e tipografia do link, desde que discreto, consistente, acessível por teclado e com foco visível.
- Extrair componente compartilhado pequeno ou repetir markup nas 4 páginas, desde que consistente e fácil de manter.
- Localização/nome exato dos arquivos de teste adicionados ou estendidos.
- Formato e localização do checklist manual curto.
- Estratégia de asserção para "sem `router.back()`".

## Deferred Ideas

None — discussion stayed within phase scope.
