# Phase 34 Cleanup Evidence (CITY-02)

## Scope
- Remoção determinística de jobs com `city` fora da whitelist canônica v1.6: {Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré}.
- Abrange todos os status (`published`, `pending`, `needs_review`, `invalid`) conforme D-04.
- Executada via migração Alembic de dados determinística (D-01), sem SQL manual ad-hoc.
- Cascatas FK aceitas e documentadas: `social_posts.job_id -> jobs.id ON DELETE CASCADE`, `social_media_assets.job_id -> jobs.id ON DELETE CASCADE`, `social_post_logs` cascateia via `social_posts` (D-03).

## Operational Handoff (D-18/D-21/D-22)
- Status operacional: PENDENTE execução real no ambiente alvo (não fabricado pelo agente).
- Code/test ready: SIM (migration determinística + teste DB-backed passaram).
- Target-env execution: PENDENTE (obrigatória para fechamento operacional CITY-02).
- v1.6 milestone closure: NÃO bloqueado por esta execução pendente, desde que handoff aceito (D-21).

Checklist (operador):
- [ ] Backup/snapshot confirmado conforme política operacional
- [ ] Executar `cd backend && alembic upgrade head` no ambiente alvo
- [ ] Capturar blocos completos `[CITY-34 CLEANUP PRE]` e `[CITY-34 CLEANUP POST]`
- [ ] Preencher ambiente, timestamp UTC, operador
- [ ] Preencher contagens pré/pós por city,status, Remoto, social_posts, social_media_assets
- [ ] Confirmar remaining_outside_whitelist=0 e cidades distintas restantes vazias
- [ ] Atualizar Execution Record com evidência real

## Whitelist (canonical)
| Ordem (pt-BR) | Cidade canônica | Slug |
|---|---|---|
| 1 | Americana | `americana` |
| 2 | Nova Odessa | `nova-odessa` |
| 3 | Santa Bárbara d'Oeste | `santa-barbara-doeste` |
| 4 | Sumaré | `sumare` |

## Pre-cleanup inventory (run context)
> Preencher com os números reais ao executar a migration no ambiente alvo. Fonte: blocos `[CITY-34 CLEANUP PRE]` do output Alembic.

- **Ambiente:** PENDENTE (preencher ao executar)
- **Timestamp (UTC):** PENDENTE
- **Operador:** PENDENTE

### Contagens por `city,status` (fora da whitelist)
| city | status | count |
|---|---:|---:|
| PENDENTE | PENDENTE | PENDENTE |

### Totais pré-cleanup
| Métrica | Valor |
|---|---:|
| Total jobs fora da whitelist | PENDENTE |
| Contagem `Remoto` (separada, D-08) | PENDENTE |
| `social_posts` impactados (job_id fora da whitelist) | PENDENTE |
| `social_media_assets` impactados (job_id fora da whitelist) | PENDENTE |
| `social_post_logs` | cascata via `social_posts` (indicador: `social_posts` impactados) |

## Post-cleanup inventory
> Preencher com os números reais ao executar a migration no ambiente alvo. Fonte: blocos `[CITY-34 CLEANUP POST]` do output Alembic.

| Métrica | Esperado | Observado |
|---|---:|---:|
| Jobs restantes fora da whitelist | 0 | PENDENTE |
| Cidades distintas restantes fora da whitelist | (vazio) | PENDENTE |
| Deleção completa | true | PENDENTE |

- **Timestamp pós-execução (UTC):** PENDENTE
- **Ambiente:** PENDENTE

## Migration reference
- Alembic revision: `0009_city_whitelist_cleanup_34`
- File: `backend/alembic/versions/0009_city_whitelist_cleanup_34.py`
- Down revision: `0008_instagram_publish_reconciliation`
- Comando: `cd backend && alembic upgrade head` (ambiente alvo; não executar contra produção sem evidência/backup conforme política operacional)

## Operator Runbook (target environment)

> **Estado atual:** validação automatizada em banco de teste passou (`backend/tests/test_city_cleanup_migration_phase34.py`), porém a evidência de execução real em ambiente alvo ainda é obrigatória para fechamento operacional da CITY-02. Não fabricar contagens, timestamps ou ambiente.

### Pré-requisitos e segurança
- **Backup/snapshot:** confirmar que existe backup/snapshot do banco alvo conforme política operacional antes da limpeza destrutiva.
- **Segurança:** não executar contra produção sem backup/aprovação operacional. A migration é irreversível (`downgrade()` é no-op); restauração exige backup anterior à execução.
- **Escopo:** a migration remove jobs com `city` fora da whitelist canônica em todos os status (D-04). Sem remapeamento/backfill.

### Comando de execução
```bash
cd backend && alembic upgrade head
```

### Marcadores de log esperados
- `[CITY-34 CLEANUP PRE]` - inventário determinístico pré-delete (contagens por `city,status`, total fora da whitelist, contagem `Remoto` D-08, impactos `social_posts`/`social_media_assets`, `social_post_logs` cascata via social_posts).
- `[CITY-34 CLEANUP POST]` - resumo pós-delete.

### Condição pós-execução esperada
- `remaining_outside_whitelist=0`
- `remaining_distinct_outside_whitelist=[]` (nenhuma cidade distinta fora da whitelist restante)
- `deletion_complete=true`

### Captura de evidência (obrigatória)
1. Copiar/colar os blocos completos `[CITY-34 CLEANUP PRE]` e `[CITY-34 CLEANUP POST]` (ou resumo fiel contendo todas as contagens) neste arquivo.
2. Preencher campos reais após execução: Ambiente, Timestamp (UTC), Operador, tabela city/status/count, totais, impactos sociais, e resultados pós-execução.
3. Atualizar o `## Execution Record` com status/nome do operador/revisor.

## Execution Record
- Status: PENDENTE - aguardando execução em ambiente alvo
- Evidence captured by: PENDENTE
- Reviewed by: PENDENTE

## Notes
- Irreversível: `downgrade()` é no-op. Restaurar linhas removidas requer backup do banco anterior à execução.
- Sem remapeamento/backfill: nenhuma cidade antiga foi mapeada para as 4 novas; linhas fora da whitelist foram removidas.
- Evidência obrigatória: após executar em ambiente alvo, preencher este arquivo com output real `[CITY-34 CLEANUP PRE/POST]`.
