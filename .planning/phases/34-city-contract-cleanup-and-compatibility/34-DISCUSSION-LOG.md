# Phase 34: City Contract, Cleanup, and Compatibility - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-29
**Phase:** 34-city-contract-cleanup-and-compatibility
**Areas discussed:** Cleanup e evidência, Remoto e semântica, Normalização e aliases, Filtro e compatibilidade

---

## Cleanup e evidência

| Option | Description | Selected |
|--------|-------------|----------|
| Migração Alembic | Data migration em `backend/alembic/versions` com `op.execute` determinístico. Roda no deploy, versionada em git; pesquisa v1.6 recomenda. | ✓ |
| Script operacional | Script Python/SQL separado executado manualmente. Mais controle manual, mas passo operacional fora do deploy. | |

**User's choice:** Migração Alembic (Recomendado)
**Notes:** Caminho determinístico e versionado.

| Option | Description | Selected |
|--------|-------------|----------|
| Artefato em .planning + saída da migration | Salvar contagens por cidade/status/impacto social em `.planning/phases/34-.../34-CLEANUP-EVIDENCE.md` e também imprimir/logar no upgrade da migration. | ✓ |
| Só saída da migration/log | Registrar apenas no output da migration/console. | |
| Você decide | OpenCode escolhe o formato mais rastreável. | |

**User's choice:** Artefato em .planning + saída da migration (Recomendado)
**Notes:** Evidência auditável precisa ser fácil de encontrar no repo.

| Option | Description | Selected |
|--------|-------------|----------|
| Aceitar cascata e documentar | Deletar jobs e aceitar cascata em `social_posts`/`social_media_assets`/logs; inventariar impacto antes e registrar na evidência. | ✓ |
| Exportar antes de deletar | Exportar rows afetadas (jobs + social_posts relacionados) antes do delete. | |

**User's choice:** Aceitar cascata e documentar (Recomendado)
**Notes:** Alinhado ao caminho mais simples e seguro; impacto deve ser inventariado/documentado.

| Option | Description | Selected |
|--------|-------------|----------|
| Todos os status | Remover `published/pending/needs_review/invalid` fora das 4 cidades. | ✓ |
| Apenas publicados/ativos | Remover só jobs publicados/visíveis. | |

**User's choice:** Todos os status (Recomendado)
**Notes:** Contrato de cidade consistente em toda a base.

---

## Remoto e semântica

| Option | Description | Selected |
|--------|-------------|----------|
| needs_review com motivo específico | Marcar como `needs_review` com motivo pt-BR claro indicando Remoto fora da whitelist regional; sem coerção. | ✓ |
| needs_review genérico fora da whitelist | Usar o mesmo motivo de qualquer cidade fora do conjunto permitido. | |

**User's choice:** needs_review com motivo específico (Recomendado)
**Notes:** Remoto era válido antes; motivo específico reduz confusão.

| Option | Description | Selected |
|--------|-------------|----------|
| Ignorar cidade + aproximar em q | Não aplicar filtro de cidade; tratar `remoto` como aproximação textual em `q` quando útil, com status/limitação claros. | ✓ |
| Ignorar totalmente | Marcar cidade/modalidade remota como ignorada sem aproximação textual. | |

**User's choice:** Ignorar cidade + aproximar em q (Recomendado)
**Notes:** Preserva sinal útil sem aplicar cidade inexistente na whitelist.

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, mencionar 4 cidades suportadas | Atualizar guidance e mensagens para listar apenas as 4 cidades novas; explicitar que remoto não está na cobertura regional. | ✓ |
| Apenas listar as 4 cidades | Trocar whitelist nas mensagens sem chamar atenção especial para Remoto. | |

**User's choice:** Sim, mencionar 4 cidades suportadas (Recomendado)
**Notes:** Evitar confusão de usuários acostumados com Remoto.

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, remover como fora da whitelist | `Remoto` entra no cleanup CITY-02; inventariar contagem separadamente na evidência. | ✓ |
| Preservar/decidir caso a caso | Tratamento especial para Remoto. | |

**User's choice:** Sim, remover como fora da whitelist (Recomendado)
**Notes:** Consistente com whitelist restrita às 4 cidades.

---

## Normalização e aliases

| Option | Description | Selected |
|--------|-------------|----------|
| Variantes óbvias e seguras | Sem acento, caixa, apóstrofo ASCII/Unicode, `d Oeste/doeste/d'oeste`, espaços extras; sem abreviações ambíguas por padrão. | ✓ |
| Apenas canônico + slug/label exatos | Muito estrito; aumenta needs_review. | |
| Amplo com abreviações comuns | Inclui abreviações como SBO; mais risco de ambiguidade. | |

**User's choice:** Variantes óbvias e seguras (Recomendado)
**Notes:** Equilíbrio entre robustez em texto informal e segurança.

| Option | Description | Selected |
|--------|-------------|----------|
| Lista explícita segura | Canônico, sem acento, sem apóstrofo, `d'oeste/doeste/d oeste`, `Santa Barbara d Oeste`, `Sta Barbara d'Oeste`, slug. `SBO` só se confirmado; por padrão evitar. | ✓ |
| Incluir 'SBO' e 'Sta. Barbara' | Aceita abreviações comuns locais. | |
| Você decide | OpenCode define a tabela segura com testes. | |

**User's choice:** Lista explícita segura (Recomendado)
**Notes:** Não incluir `SBO` por padrão.

| Option | Description | Selected |
|--------|-------------|----------|
| Fonte canônica + adapters testados | `cities.py` autoridade; extractor/frontend/intent alinhados por adapters/tabelas com testes de paridade. | ✓ |
| Duplicar tabelas em cada camada | Simples no curto prazo, alto risco de drift. | |

**User's choice:** Fonte canônica + adapters testados (Recomendado)
**Notes:** Reduz regressão em contrato cross-stack.

| Option | Description | Selected |
|--------|-------------|----------|
| Nunca mapear; needs_review/erro claro | Preserva CITY-03: sem coerção silenciosa. | ✓ |
| Tentar melhor correspondência | Fuzzy matching/sugestão automática; arriscado. | |

**User's choice:** Nunca mapear; needs_review/erro claro (Recomendado)
**Notes:** Ambiguidade não deve virar mapeamento errado.

---

## Filtro e compatibilidade

| Option | Description | Selected |
|--------|-------------|----------|
| Sempre as 4 cidades | Mostrar as 4 cidades da whitelist sempre, em ordem fixa. | ✓ |
| Apenas cidades com vagas ativas | Comportamento dinâmico atual. | |

**User's choice:** Sempre as 4 cidades (Recomendado)
**Notes:** Whitelist pequena; UI previsível.

| Option | Description | Selected |
|--------|-------------|----------|
| Ignorar filtro e manter página 200 | Tratar como cidade desconhecida: não aplicar filtro, sem 400. | ✓ |
| Redirecionar para / sem o param city | Limpa a URL explicitamente. | |

**User's choice:** Ignorar filtro e manter página 200 (Recomendado)
**Notes:** Compatibilidade segura com links antigos.

| Option | Description | Selected |
|--------|-------------|----------|
| Ordem alfabética pt-BR | `Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré`. | ✓ |
| Ordem geográfica/negócio definida | Ordem manual específica. | |
| Você decide | OpenCode escolhe ordem clara e consistente. | |

**User's choice:** Ordem alfabética pt-BR (Recomendado)
**Notes:** Ordem fixa e consistente em todos os surfaces.

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, mesmo contrato e fonte | Admin usa a mesma whitelist/canonicalização/ordem. | ✓ |
| Admin pode ver cidades legadas | Permitir filtros legados para inspeção. | |

**User's choice:** Sim, mesmo contrato e fonte (Recomendado)
**Notes:** Evita drift público/admin; atende CITY-01.

---

## OpenCode's Discretion

- Redação exata das mensagens pt-BR, desde que claras e sem coerção silenciosa.
- Estrutura interna da evidência na migration, desde que auditável (pré/pós por cidade/status/impacto social).
- Organização de testes de paridade e fixtures.
- Forma do adapter entre `cities.py` e `extractor.py`, desde que haja teste guardando o contrato.

## Deferred Ideas

- Whitelist configurável por admin / remapeamento assistido (ADM2-01, CITY2-01, v2).
- Salário "A combinar" (Phase 35).
- Auto-prefill drafts sociais (Phase 36).
- Botão Voltar para Painel admin (Phase 37).
