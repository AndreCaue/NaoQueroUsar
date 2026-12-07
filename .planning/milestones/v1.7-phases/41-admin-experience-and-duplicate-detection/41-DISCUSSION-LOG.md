# Phase 41: Admin Experience and Duplicate Detection - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-05
**Phase:** 41-admin-experience-and-duplicate-detection
**Areas discussed:** Momento/escopo da detecção, Como o admin resolve duplicatas, Critério exato vs similar, Painel/fluxo admin (ADM-AI-09)

---

## Momento/escopo da detecção

| Option | Description | Selected |
|--------|-------------|----------|
| Na extração | Ao salvar cada vaga extraída (pending/needs_review), calcular duplicatas contra o banco e gravar o sinal. Admin já vê aviso na revisão. | ✓ |
| Na fila de revisão | Calcular ao abrir/listar a ReviewQueue (ou sob demanda). Não persiste sinal na extração; mais lento/complexo. | |
| Extração + revalidar na revisão | Sinal inicial na extração e rechecagem na revisão. Mais completo, mais estados. | |

**User's choice:** Na extração (Recomendado)
**Notes:** Comparar com `published` não expiradas + `pending` + `needs_review`; ignorar `expired/invalid/discarded`. Janela padrão 30 dias (configurável). Efeito: salvar como `needs_review` com IDs + tipo + campos/score/motivo (não descartar automaticamente). D-15 (mesmo texto) continua descartando. Evidência: IDs + motivo + score.

---

## Como o admin resolve duplicatas

| Option | Description | Selected |
|--------|-------------|----------|
| Badge + bloco de evidência | Badge "Possível duplicata" e bloco expansível com motivo, campos que bateram e resumo/link das candidatas. Reaproveita fila atual. | ✓ |
| Aba/filtro dedicado | Aba/filtro "Duplicatas" separado. Mais visível, mas fragmenta triagem. | |
| Comparação lado a lado | Modal de comparação completa campo a campo. Maior esforço. | |

**User's choice:** Badge + bloco de evidência (Recomendado)
**Notes:** Ações atuais mantidas (Editar/Aprovar/Excluir). Sem "Ignorar duplicata" e sem "Mesclar". Acesso à candidata: resumo inline + link público quando publicada (ou indicar status se não publicada).

---

## Critério exato vs similar

| Option | Description | Selected |
|--------|-------------|----------|
| Cargo + cidade + contato (exata) | Título normalizado + cidade canônica + (telefone normalizado OU e-mail). | ✓ |
| Cargo + empresa + cidade + contato | Mais estrito; perde casos com empresa vazia/diferente. | |
| Você decide (exata) | Implementação escolhe chave conservadora. | |

| Option | Description | Selected |
|--------|-------------|----------|
| Heurística por pontuação (possível) | Pontuar sinais (contato+cidade, título parecido+cidade, empresa+cargo+cidade etc.); limiar = possível; mostrar campos batidos. Sem IA. | ✓ |
| Só regras fixas | Regras explícitas sem score. | |
| Você decide (possível) | Implementação define heurística conservadora explicável. | |

**User's choice:** Exata = cargo+cidade+contato. Possível = heurística por pontuação conservadora e explicável.
**Notes:** Usar apenas campos existentes no schema (sem nova coluna "link candidatura"; descrição fragmentada em activities/requirements/benefits). Sensibilidade conservadora (preferir perder duplicados a poluir fila).

---

## Painel/fluxo admin (ADM-AI-09)

| Option | Description | Selected |
|--------|-------------|----------|
| Nos dois, mínimo útil | Paste/job: manter painel por lote e adicionar contadores de duplicidades/incompletas. Review: contadores por status e badges por item. Sem dashboard novo. | ✓ |
| Só no paste/job | Resumo só na extração. | |
| Nova tela de resumo | Dashboard/relatório separado. | |

**User's choice:** Nos dois, mínimo útil (Recomendado)
**Notes:** Semântica atual mantida (Aprovar=confirmar/publicar; Excluir=rejeitar hard delete; confirmação coberta pelo fluxo atual). Evidenciar `needs_review_reason` no card. Ações individuais somente (sem lote).

---

## OpenCode's Discretion

- Formato exato de persistência da evidência de duplicidade (JSON/coluna/tabela auxiliar/reaproveitamento de reason+metadado).
- Fórmula/limiar exato da pontuação e normalização de similaridade textual.
- Campo temporal da janela de 30 dias (`created_at`/`published_at`) e indexação.
- Texto pt-BR exato de badges/contadores/motivos.
- Layout mobile dos contadores/blocos.

## Deferred Ideas

- Merge/mesclagem de vagas duplicadas.
- Status "rejeitado" rastreável separado de hard delete.
- Ações em lote na revisão.
- Nova coluna estruturada para link de candidatura.
- Modal de comparação lado a lado.
