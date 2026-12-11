# Phase 48: Instrumentação Comportamental das Vagas e Pesquisas - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-11
**Phase:** 48-Instrumentação Comportamental das Vagas e Pesquisas
**Areas discussed:** Gatilhos e Deduplicação de job_view

---

## Gatilhos e Deduplicação de job_view

### Pergunta 1: Qual deve ser o gatilho exato para o evento job_view?
| Option | Description | Selected |
|--------|-------------|----------|
| Apenas ao abrir o modal JobDetailDialog (no clique do card e deep link ?vaga=) | representa interesse real do usuário | ✓ |
| Ao exibir os cards na tela via IntersectionObserver | impressão do card no feed | |
| Ambos: card_impression para visualização em lista e job_view ao abrir os detalhes | | |

**User's choice:** Apenas ao abrir o modal JobDetailDialog (no clique do card e deep link ?vaga=) — representa interesse real do usuário
**Notes:** —

### Pergunta 2: Qual deve ser o escopo da deduplicação de job_view?
| Option | Description | Selected |
|--------|-------------|----------|
| Por sessão de aba do navegador (Set em memória) | a mesma vaga só dispara 1 vez por visita/sessão, independente de fechar e reabrir o modal | ✓ |
| Por abertura do modal (useRef por transição de job.id) | dispara toda vez que o usuário abre o modal, mas bloqueia o re-render e StrictMode duplo na mesma abertura | |
| Armazenado em sessionStorage com expiração | persiste mesmo se o usuário recarregar a página (F5) na mesma sessão | |

**User's choice:** Por sessão de aba do navegador (Set em memória) — a mesma vaga só dispara 1 vez por visita/sessão, independente de fechar e reabrir o modal
**Notes:** —

### Pergunta 3: Quais parâmetros devem acompanhar o evento job_view?
| Option | Description | Selected |
|--------|-------------|----------|
| Apenas campos canônicos existentes | job_id, job_title, company (se houver), city (label) e source_type (ex: 'modal_card' ou 'deep_link') | ✓ |
| Incluir também tamanho do texto das atividades/requisitos para métrica de densidade da vaga | | |
| Você decide | o que for mais enxuto e estritamente aderente ao schema GA4 sem PII | |

**User's choice:** Apenas campos canônicos existentes: job_id, job_title, company (se houver), city (label) e source_type (ex: 'modal_card' ou 'deep_link')
**Notes:** —

### Pergunta 4: Quando exatamente o evento job_view deve ser enviado ao abrir o modal?
| Option | Description | Selected |
|--------|-------------|----------|
| Imediatamente na abertura do modal, sem atraso artificial | | ✓ |
| Aguardar 2 segundos de visualização com o modal aberto para contar como leitura efetiva | | |

**User's choice:** Imediatamente na abertura do modal, sem atraso artificial
**Notes:** —

---

## Claude's Discretion

- Mapeamento de Filtros e Busca (`job_search`, `filter_applied`, `search_no_results`) em `BoardToolbar`.
- Fluxo de Contato e Intenção de Candidatura (`job_apply_click` como Key Event, `whatsapp_click`, `email_click`) em `RevealContact`.
- Documentação formal de `job_share` / `job_favorite` como N/A no estado atual do produto.

## Deferred Ideas

None — discussion stayed within phase scope
