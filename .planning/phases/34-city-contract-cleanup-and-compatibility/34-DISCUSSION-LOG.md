# Phase 34: City Contract, Cleanup, and Compatibility - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-29
**Phase:** 34-city-contract-cleanup-and-compatibility
**Areas discussed:** Fechamento de gaps/verificação, Evidência operacional CITY-02, Guardrails do contrato de cidades
**Mode:** Update de contexto em fase já executada (usuário selecionou "Update it")

---

## Fechamento de gaps/verificação

| Option | Description | Selected |
|--------|-------------|----------|
| Registrar como resolvido no código (Recomendado) | Atualizar CONTEXT/decisões indicando que o gap do ChatComposer foi corrigido no working tree; manter VERIFICATION.md como artefato histórico. | ✓ |
| Atualizar VERIFICATION também | Além do contexto, reabrir/atualizar 34-VERIFICATION.md para refletir o fechamento do gap de UI. | |
| Você decide | Deixo o Claude registrar da forma mais consistente com os artefatos GSD. | |

**User's choice:** Registrar como resolvido no código (Recomendado)
**Notes:** Inspeção atual mostrou `frontend/components/board/chat/ChatComposer.tsx` já alinhado à whitelist de 4 cidades, enquanto `34-VERIFICATION.md` registrava gap histórico.

| Option | Description | Selected |
|--------|-------------|----------|
| Handoff operacional explícito (Recomendado) | Aceitar como pendência operacional: migration/testes determinísticos prontos, execução real + evidência preenchida exigidas no ambiente alvo antes de declarar cleanup operacional fechado. | ✓ |
| Bloquear fechamento da fase | Considerar Phase 34 só totalmente fechada após rodar migration no ambiente alvo e preencher 34-CLEANUP-EVIDENCE.md com números reais. | |
| Você decide | Escolher o tratamento mais alinhado ao estado atual do milestone. | |

**User's choice:** Handoff operacional explícito (Recomendado)
**Notes:** `34-CLEANUP-EVIDENCE.md` permanece com contagens/timestamp/ambiente PENDENTE.

| Option | Description | Selected |
|--------|-------------|----------|
| Registrar estado real + decisões remanescentes (Recomendado) | Preservar decisões originais e adicionar seção clara de status/gaps/handoffs atuais, sem reescrever histórico como se fosse pré-planejamento. | ✓ |
| Reescrever como contexto atual | Substituir partes antigas para refletir apenas o estado atual, podendo perder nuance histórica. | |
| Você decide | Aplicar o formato mais útil para downstream agents. | |

**User's choice:** Registrar estado real + decisões remanescentes (Recomendado)
**Notes:** Atualização de contexto deve preservar D-01..D-16 e histórico.

---

## Evidência operacional CITY-02

| Option | Description | Selected |
|--------|-------------|----------|
| CONTEXT.md + nota em STATE/ROADMAP (Recomendado) | Registrar decisão e critério no 34-CONTEXT.md; manter referência curta em STATE.md/blockers ou deferred para visibilidade operacional. | ✓ |
| Só no 34-CONTEXT.md | Mantém a decisão local à fase, sem adicionar sinalização em STATE/ROADMAP. | |
| Você decide | Usar o local mais consistente com o fluxo GSD atual. | |

**User's choice:** CONTEXT.md + nota em STATE/ROADMAP (Recomendado)
**Notes:** Evitar que o handoff operacional se perca.

| Option | Description | Selected |
|--------|-------------|----------|
| Não bloqueia milestone; handoff explícito (Recomendado) | Milestone pode fechar se o handoff estiver documentado e aceito, mas a evidência real deve ser preenchida antes de considerar cleanup operacional concluído. | ✓ |
| Bloqueia milestone v1.6 | Não fechar v1.6 enquanto 34-CLEANUP-EVIDENCE.md não tiver contagens/timestamp/ambiente reais. | |
| Você decide | Escolher com base no risco operacional atual. | |

**User's choice:** Não bloqueia milestone; handoff explícito (Recomendado)
**Notes:** Separar fechamento de milestone do fechamento operacional do cleanup.

| Option | Description | Selected |
|--------|-------------|----------|
| Logs PRE/POST + evidência preenchida (Recomendado) | Preencher 34-CLEANUP-EVIDENCE.md com ambiente, timestamp UTC, operador, contagens pré/pós por city/status, Remoto, impacto social e remaining_outside_whitelist=0. | ✓ |
| Só remaining_outside_whitelist=0 | Registro mínimo; menos auditável, mas mais simples. | |
| Você decide | Definir evidência mínima coerente com D-02. | |

**User's choice:** Logs PRE/POST + evidência preenchida (Recomendado)
**Notes:** Evidência mínima deve manter auditabilidade D-02/D-03/D-04.

---

## Guardrails do contrato de cidades

| Option | Description | Selected |
|--------|-------------|----------|
| Teste de paridade + guard de UI copy (Recomendado) | Manter/expandir testes de paridade (backend/frontend/extractor/intent) e adicionar guard que falha se exemplos/sugestões públicas usarem cidade fora da whitelist ou Remoto como suportada. | ✓ |
| Só testes de paridade backend/frontend | Cobrir contrato canônico, mas sem guard específico para copy/exemplos de UI. | |
| Você decide | Escolher o nível de proteção mais pragmático. | |

**User's choice:** Teste de paridade + guard de UI copy (Recomendado)
**Notes:** Motivado pelo gap histórico do ChatComposer.

| Option | Description | Selected |
|--------|-------------|----------|
| Backend autoridade + adapters testados (Recomendado) | Manter D-11: backend/app/services/cities.py como autoridade; frontend/extractor/intent seguem por adapters/tabelas com testes de paridade. Pequena duplicação só com teste guardando. | ✓ |
| Arquivo compartilhado único gerado | Gerar artefato compartilhado (JSON/TS/Py) a partir de uma única fonte. Mais robusto, mas maior mudança de tooling. | |
| Você decide | Manter a abordagem mais consistente com o código atual. | |

**User's choice:** Backend autoridade + adapters testados (Recomendado)
**Notes:** Reafirma D-11.

| Option | Description | Selected |
|--------|-------------|----------|
| Checklist completo cross-stack (Recomendado) | Atualizar cities backend, schemas/validation, extractor, intent/mapper, public/admin API copy, frontend cities/filters/chat, fixtures/testes e evidência/migração quando houver cleanup. | ✓ |
| Checklist mínimo (backend+frontend) | Cobre pontos principais, mas pode deixar intent/extractor/copy sem atualização. | |
| Você decide | Definir checklist proporcional ao risco. | |

**User's choice:** Checklist completo cross-stack (Recomendado)
**Notes:** Contrato de cidade tem múltiplos pontos de drift na stack.

---

## OpenCode's Discretion

- Redação exata das mensagens pt-BR (claras, acionáveis, sem coerção).
- Formato interno do inventário na migration, desde que gere evidência pré/pós auditável.
- Forma de estruturar testes de paridade e organização de fixtures.
- Detalhes de implementação do adapter entre `cities.py` e `extractor.py`.
- Forma exata da nota curta de visibilidade operacional em STATE/roadmap/blockers.

## Deferred Ideas

- Execução operacional real da CITY-02 no ambiente alvo (handoff explícito; não bloqueia v1.6, mas requer evidência real antes de declarar cleanup operacional fechado).
- ADM2-01 / CITY2-01: whitelist configurável por admin e remapeamento/migração assistida (v2).
- Salary normalization (`"A combinar"`) — Phase 35.
- Social draft auto-prefill/readiness UX — Phase 36.
- Admin back-to-panel navigation polish — Phase 37.