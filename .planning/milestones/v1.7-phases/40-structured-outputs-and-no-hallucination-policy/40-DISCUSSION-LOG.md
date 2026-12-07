# Phase 40: Structured Outputs and No-Hallucination Policy - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-05
**Phase:** 40-structured-outputs-and-no-hallucination-policy
**Areas discussed:** Normalização salarial, Política de não-alucinação visível, Validação semântica antes de salvar, Contrato de saída/erro do LLM

---

## Normalização salarial

| Option | Description | Selected |
|--------|-------------|----------|
| Canônico em texto | Normaliza para formato padrão legível em `salary`; preserva original quando necessário; sem campo numérico novo | ✓ |
| Estruturado numérico + texto | Extrai min/max/moeda/periodicidade para campos estruturados e mantém texto canônico | |
| Só regra "A combinar" + limpeza leve | Mantém comportamento atual com limpeza mínima | |

**User's choice:** Canônico em texto (Recomendado)
**Notes:** Ausente continua "A combinar" (consistente com Phase 35).

| Option | Description | Selected |
|--------|-------------|----------|
| Normaliza + marca revisão | Best-effort canônico + needs_review com motivo de ambiguidade salarial | ✓ |
| Não normaliza, só sinaliza | Mantém original e marca needs_review | |
| Normaliza sem bloquear | Normaliza e salva sem needs_review | |

**User's choice:** Normaliza + marca revisão (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Só salário na Fase 40 | Foco em salário; não expandir para cargos/benefícios/siglas | ✓ |
| Salário + benefícios óbvios | Incluir VT/VR/VA | |
| Base centralizada completa | Normalização ampla (cargo/benefícios/cidade) | |

**User's choice:** Só salário na Fase 40 (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Metadado de extração | Preservar original em metadado/proveniência de extração | ✓ |
| Só no snippet/fonte | Confiar no source_snippet/texto original | |
| Novo campo visível no admin | Persistir e mostrar campo raw no admin | |

**User's choice:** Metadado de extração (Recomendado)

---

## Política de não-alucinação visível

| Option | Description | Selected |
|--------|-------------|----------|
| Regras + motivos | Modelo simples; null/limpo/descartado/needs_review com motivos claros; sem UI nova de confiança | ✓ |
| Proveniência por campo no admin | Status por campo visível na revisão | |
| Proveniência só interna/logs | Status interno sem UI nova | |

**User's choice:** Regras + motivos (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Não persistir inferência | Só explícito/ancorado; inferências não viram fato confirmado | ✓ |
| Salvar como inferência marcada | Permite inferência marcada em metadado | |
| Você decide por campo | Regra por tipo de campo | |

**User's choice:** Não persistir inferência (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Grounding literal no trecho | Confirmar quando valor/forma equivalente aparece no texto-fonte | ✓ |
| Grounding + validação de formato | Exigir ancoragem e formato válido | |
| Permitir normalização sem literal exato | Aceitar equivalência semântica sem match literal | |

**User's choice:** Grounding literal no trecho (Recomendado)
**Notes:** Tensão registrada no CONTEXT: normalização salarial é transformação pós-grounding (evidência original deve estar ancorada).

| Option | Description | Selected |
|--------|-------------|----------|
| Null + motivo específico | Ausente vira null/default aplicável; ambíguo vira needs_review com razão | ✓ |
| Sempre needs_review se faltar crítico | Mais conservador | |
| Salvar nulo sem sinalizar | Menos ruído | |

**User's choice:** Null + motivo específico (Recomendado)

---

## Validação semântica antes de salvar

| Option | Description | Selected |
|--------|-------------|----------|
| Limpa + aplica regra D-05 | Contato inválido vira null; sem contato válido restante descarta | ✓ |
| Sempre needs_review | Nunca descarta por contato inválido | |
| Descartar a vaga | Qualquer contato inválido descarta | |

**User's choice:** Limpa + aplica regra D-05 (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Parse + faixa plausível | Valida formatos reconhecíveis e sinaliza incoerência/ambiguidade | ✓ |
| Só formato reconhecível | Sem julgamento de plausibilidade | |
| Validação mínima | Apenas string/tamanho | |

**User's choice:** Parse + faixa plausível (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Whitelist + needs_review fora | Preserva raw útil e marca needs_review; sem coerção silenciosa | ✓ |
| Rejeitar/descartar fora do enum | Rígido | |
| Coagir ao mais próximo | Fuzzy/arriscado | |

**User's choice:** Whitelist + needs_review fora (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Camada central no pipeline | Módulo central reutilizável chamado antes de persistir | ✓ |
| Espalhado por campo | Manter helpers atuais sem camada nova | |
| Você decide | Planejamento define desenho | |

**User's choice:** Camada central no pipeline (Recomendado)

---

## Contrato de saída/erro do LLM

| Option | Description | Selected |
|--------|-------------|----------|
| Falha só o lote | Lote falha com erro pt-BR acionável; outros lotes OK preservados; reprocessável | ✓ |
| Falha o job inteiro | Aborta tudo | |
| Tentar fallback extra e falhar lote | Mais resiliente, mais custo/latência | |

**User's choice:** Falha só o lote (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Simples + validação fora | Schema strict focado em forma/tipos; regras de negócio fora | ✓ |
| Mais restritivo no schema | Constraints/enums no JSON Schema | |
| Híbrido conservador | Só restrições muito seguras no schema | |

**User's choice:** Simples + validação fora (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Lote ok com alerta | Concluído com alerta "nenhuma vaga válida identificada"; preserva original | ✓ |
| Marcar como falha/needs_review | Trata como suspeito | |
| Você decide | Critério pelo planejamento | |

**User's choice:** Lote ok com alerta (Recomendado)

| Option | Description | Selected |
|--------|-------------|----------|
| Motivos agregados | Motivos por vaga/lote, padrão atual | ✓ |
| Rastreio por campo persistido | Mapa por campo persistido | |
| Só logs técnicos | Sem exposição ao admin | |

**User's choice:** Motivos agregados (Recomendado)

---

## OpenCode's Discretion

Desenho interno do módulo central de normalização/validação; formato/metadado de proveniência salarial; heurística de parsing/plausibilidade salarial; regras exatas de validação e-mail/telefone; texto final pt-BR dos motivos/alertas.

## Deferred Ideas

ADM-AI-07 completo (cargos/benefícios/siglas/cidade); proveniência/confiança por campo na UI; novos enums (modalidade/regime/senioridade) quando entrarem no contrato; rastreio detalhado por campo persistido.
