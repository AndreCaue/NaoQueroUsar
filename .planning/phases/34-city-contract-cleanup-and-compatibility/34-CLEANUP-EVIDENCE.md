# Phase 34 Cleanup Evidence (CITY-02)

## Scope
- Remoção determinística de jobs com `city` fora da whitelist canônica v1.6: {Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré}.
- Abrange **todos os status** (`published`, `pending`, `needs_review`, `invalid`) conforme D-04.
- Executada via migração Alembic de dados determinística (D-01), sem SQL manual ad-hoc.
- Cascatas FK aceitas e documentadas: `social_posts.job_id -> jobs.id ON DELETE CASCADE`, `social_media_assets.job_id -> jobs.id ON DELETE CASCADE`, `social_post_logs` cascateia via `social_posts` (D-03).

## Whitelist (canonical)
| Ordem (pt-BR) | Cidade canônica | Slug |
|---|---|---|
| 1 | Americana | `americana` |
| 2 | Nova Odessa | `nova-odessa` |
| 3 | Santa Bárbara d'Oeste | `santa-barbara-doeste` |
| 4 | Sumaré | `sumare` |

## Pre-cleanup inventory (run context)
> Preencher com os números reais ao executar a migration no ambiente alvo. Fonte: blocos `[CITY-34 CLEANUP PRE]` do output Alembic.

- **Ambiente:** _PENDENTE (preencher ao executar)_
- **Timestamp (UTC):** _PENDENTE_
- **Operador:** _PENDENTE_

### Contagens por `city,status` (fora da whitelist)
| city | status | count |
|---|---:|---:|
| _PENDENTE_ | _PENDENTE_ | _PENDENTE_ |

### Totais pré-cleanup
| Métrica | Valor |
|---|---:|
| Total jobs fora da whitelist | _PENDENTE_ |
| Contagem `Remoto` (separada, D-08) | _PENDENTE_ |
| `social_posts` impactados (job_id fora da whitelist) | _PENDENTE_ |
| `social_media_assets` impactados (job_id fora da whitelist) | _PENDENTE_ |
| `social_post_logs` | cascata via `social_posts` (indicador: `social_posts` impactados) |

## Post-cleanup inventory
> Preencher com os números reais ao executar a migration no ambiente alvo. Fonte: blocos `[CITY-34 CLEANUP POST]` do output Alembic.

| Métrica | Esperado | Observado |
|---|---:|---:|
| Jobs restantes fora da whitelist | 0 | _PENDENTE_ |
| Cidades distintas restantes fora da whitelist | (vazio) | _PENDENTE_ |
| Deleção completa | true | _PENDENTE_ |

- **Timestamp pós-execução (UTC):** _PENDENTE_
- **Ambiente:** _PENDENTE_

## Migration reference
- Alembic revision: `0009_city_whitelist_cleanup_34`
- File: `backend/alembic/versions/0009_city_whitelist_cleanup_34.py`
- Down revision: `0008_instagram_publish_reconciliation`
- Comando: `cd backend && alembic upgrade head` (ambiente alvo; não executar contra produção sem evidência/backup conforme política operacional)

## Operator Runbook (target environment)

> **Estado atual:** validação automatizada em banco de teste passou (`backend/tests/test_city_cleanup_migration_phase34.py`), porém a evidência de execução real em ambiente alvo ainda é obrigatória para fechamento operacional da CITY-02. Não fabricar contagens, timestamps ou ambiente.

### Pré-requisitos e segurança
- **Backup/snapshot:** confirmar que existe backup/snapshot do banco alvo conforme política operacional antes da limpeza destrutiva.
- **Segurança:** não executar contra produção sem backup/aprovação operacional. A migration é **irreversível** (`downgrade()` é no-op); restauração exige backup anterior à execução.
- **Escopo:** a migration remove jobs com `city` fora da whitelist canônica em **todos os status** (D-04). Sem remapeamento/backfill.

### Comando de execução
```bash
cd backend && alembic upgrade head
```

### Marcadores de log esperados
- `[CITY-34 CLEANUP PRE]` — inventário determinístico pré-delete (contagens por `city,status`, total fora da whitelist, contagem `Remoto` D-08, impactos `social_posts`/`social_media_assets`, `social_post_logs` cascata via social_posts).
- `[CITY-34 CLEANUP POST]` — resumo pós-delete.

### Condição pós-execução esperada
- `remaining_outside_whitelist=0`
- `remaining_distinct_outside_whitelist=[]` (nenhuma cidade distinta fora da whitelist restante)
- `deletion_complete=true`

### Captura de evidência (obrigatória)
1. Copiar/colar os blocos completos `[CITY-34 CLEANUP PRE]` e `[CITY-34 CLEANUP POST]` (ou resumo fiel contendo todas as contagens) neste arquivo.
2. Preencher campos reais após execução:
   - **Ambiente**
   - **Timestamp (UTC)**
   - **Operador**
   - Tabela `city,status,count` (pré-cleanup)
   - **Total jobs fora da whitelist**
   - **Contagem `Remoto` (D-08)**
   - **`social_posts` impactados**
   - **`social_media_assets` impactados**
   - **Jobs restantes fora da whitelist** (esperado 0, observado real)
   - **Cidades distintas restantes** (esperado vazio)
   - **Deleção completa**
   - **Timestamp pós-execução**
   - **Ambiente pós-execução**
3. Atualizar o `## Execution Record` com status/nome do operador/revisor.

## Execution Record
- Status: PENDENTE - aguardando execução em ambiente alvo
- Evidence captured by: PENDENTE
- Reviewed by: PENDENTE

## Notes
- **Irreversível:** `downgrade()` é no-op. Restaurar linhas removidas requer backup do banco anterior à execução.
- **Sem remapeamento/backfill:** nenhuma cidade antiga foi mapeada para as 4 novas; linhas fora da whitelist foram removidas.
- **Cascatas aceitas:** impactos em `social_posts`, `social_post_logs` (via `social_posts`) e `social_media_assets` foram inventariados antes do delete e devem ser registrados com os números reais.
- **Evidência obrigatória:** após executar em ambiente alvo, copiar/resumir o output `[CITY-34 CLEANUP PRE/POST]` neste arquivo, preenchendo timestamp e ambiente.
