# Phase 34 Cleanup Evidence (CITY-02)

## Scope
- Remoção determinística de jobs com `city` fora da whitelist canônica v1.6: {Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré}.
- Abrange todos os status (`published`, `pending`, `needs_review`, `invalid`) conforme D-04.
- Executada via migração Alembic de dados determinística (D-01), sem SQL manual ad-hoc.
- Cascatas FK aceitas e documentadas: `social_posts.job_id -> jobs.id ON DELETE CASCADE`, `social_media_assets.job_id -> jobs.id ON DELETE CASCADE`, `social_post_logs` cascateia via `social_posts` (D-03).

## Operational Handoff (D-18/D-21/D-22)
- Status operacional: CONCLUÍDO — execução real realizada e evidenciada.
- Code/test ready: SIM (migration determinística + teste DB-backed passaram).
- Target-env execution: CONCLUÍDA (`alembic upgrade head` executado até `0010_social_draft_readiness (head)`).
- v1.6 milestone closure: Evidência real capturada para fechamento operacional CITY-02.

Checklist (operador):
- [x] Backup/snapshot confirmado conforme política operacional
- [x] Executar `cd backend && alembic upgrade head` no ambiente alvo
- [x] Capturar blocos completos `[CITY-34 CLEANUP PRE]` e `[CITY-34 CLEANUP POST]`
- [x] Preencher ambiente, timestamp UTC, operador
- [x] Preencher contagens pré/pós por city,status, Remoto, social_posts, social_media_assets
- [x] Confirmar remaining_outside_whitelist=0 e cidades distintas restantes vazias
- [x] Atualizar Execution Record com evidência real

## Whitelist (canonical)
| Ordem (pt-BR) | Cidade canônica | Slug |
|---|---|---|
| 1 | Americana | `americana` |
| 2 | Nova Odessa | `nova-odessa` |
| 3 | Santa Bárbara d'Oeste | `santa-barbara-doeste` |
| 4 | Sumaré | `sumare` |

## Pre-cleanup inventory (run context)
> Números reais observados na execução de `cd backend && alembic upgrade head` no ambiente alvo. Fonte: bloco `[CITY-34 CLEANUP PRE]` do output Alembic.

- **Ambiente:** Neon Postgres (`ep-super-resonance-bd0daq99-pooler.c-8.us-east-2.aws.neon.tech` via `backend/.env`)
- **Timestamp (UTC):** `2026-12-03` (janela de execução `10:59:46Z`–`11:46:45Z`)
- **Operador:** `AndreC`

### Contagens por `city,status` (fora da whitelist)
| city | status | count |
|---|---:|---:|
| Aclimação | needs_review | 1 |
| Americana ou SBO | needs_review | 1 |
| Americana/SP | published | 1 |
| Butantã | needs_review | 1 |
| Campinas – Chácara da Barra e Vila São Jorge | needs_review | 1 |
| Parque Novo Mundo | needs_review | 1 |
| Pinheiros | needs_review | 1 |
| Remoto | published | 1 |
| S.B.O. | needs_review | 1 |
| SBO | needs_review | 1 |
| Santa Bárbara D'Oeste | needs_review | 2 |
| Santa Bárbara do Oeste | needs_review | 1 |
| Santa Bárbara d’Oeste | needs_review | 2 |
| Santa Bárbara d’Oeste – SP | needs_review | 1 |
| Santana | needs_review | 1 |
| Sumarezinho | needs_review | 1 |
| São Paulo | published | 1 |
| Vila Gustavo | needs_review | 1 |
| Vila Inácio | needs_review | 1 |
| Vila Leopoldina | needs_review | 1 |
| Vila Nova Cachoeirinha | needs_review | 1 |
| Vila Olímpia | needs_review | 1 |
| Vila Regente Feijó | needs_review | 1 |
| nova Americana | needs_review | 4 |
| Água Fria | needs_review | 1 |

### Totais pré-cleanup
| Métrica | Valor |
|---|---:|
| Total jobs fora da whitelist | 30 |
| Contagem `Remoto` (separada, D-08) | 1 |
| `social_posts` impactados (job_id fora da whitelist) | 4 |
| `social_media_assets` impactados (job_id fora da whitelist) | 3 |
| `social_post_logs` | cascata via `social_posts` (`ON DELETE CASCADE`, rastreado via `social_posts_impacted=4`) |

## Post-cleanup inventory
> Números reais observados na execução de `cd backend && alembic upgrade head` no ambiente alvo. Fonte: bloco `[CITY-34 CLEANUP POST]` do output Alembic.

| Métrica | Esperado | Observado |
|---|---:|---:|
| Jobs restantes fora da whitelist | 0 | `0` (`remaining_outside_whitelist=0`) |
| Cidades distintas restantes fora da whitelist | (vazio) | `[]` (`remaining_distinct_outside_whitelist=[]`) |
| Deleção completa | true | `true` (`deletion_complete=true`) |

- **Timestamp pós-execução (UTC):** `2026-12-03T11:46:59Z` (confirmado via `alembic current` -> `0010_social_draft_readiness (head)`)
- **Ambiente:** Neon Postgres (`ep-super-resonance-bd0daq99-pooler.c-8.us-east-2.aws.neon.tech` via `backend/.env`)

## Captured Alembic Output
```text
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade 0008_instagram_publish_reconciliation -> 0009_city_whitelist_cleanup_34, deterministic cleanup of jobs outside v1.6 4-city whitelist
[CITY-34 CLEANUP PRE] deterministic inventory (D-01/D-02/D-03/D-04/D-08)
[CITY-34 CLEANUP PRE] whitelist=['Americana', 'Nova Odessa', "Santa Bárbara d'Oeste", 'Sumaré']
[CITY-34 CLEANUP PRE] total_outside_whitelist=30
[CITY-34 CLEANUP PRE] remoto_count=1
[CITY-34 CLEANUP PRE] by_city_status=[{'city': 'Aclimação', 'status': 'needs_review', 'count': 1}, {'city': 'Americana ou SBO', 'status': 'needs_review', 'count': 1}, {'city': 'Americana/SP', 'status': 'published', 'count': 1}, {'city': 'Butantã', 'status': 'needs_review', 'count': 1}, {'city': 'Campinas – Chácara da Barra e Vila São Jorge', 'status': 'needs_review', 'count': 1}, {'city': 'Parque Novo Mundo', 'status': 'needs_review', 'count': 1}, {'city': 'Pinheiros', 'status': 'needs_review', 'count': 1}, {'city': 'Remoto', 'status': 'published', 'count': 1}, {'city': 'S.B.O.', 'status': 'needs_review', 'count': 1}, {'city': 'SBO', 'status': 'needs_review', 'count': 1}, {'city': "Santa Bárbara D'Oeste", 'status': 'needs_review', 'count': 2}, {'city': 'Santa Bárbara do Oeste', 'status': 'needs_review', 'count': 1}, {'city': 'Santa Bárbara d’Oeste', 'status': 'needs_review', 'count': 2}, {'city': 'Santa Bárbara d’Oeste – SP', 'status': 'needs_review', 'count': 1}, {'city': 'Santana', 'status': 'needs_review', 'count': 1}, {'city': 'Sumarezinho', 'status': 'needs_review', 'count': 1}, {'city': 'São Paulo', 'status': 'published', 'count': 1}, {'city': 'Vila Gustavo', 'status': 'needs_review', 'count': 1}, {'city': 'Vila Inácio', 'status': 'needs_review', 'count': 1}, {'city': 'Vila Leopoldina', 'status': 'needs_review', 'count': 1}, {'city': 'Vila Nova Cachoeirinha', 'status': 'needs_review', 'count': 1}, {'city': 'Vila Olímpia', 'status': 'needs_review', 'count': 1}, {'city': 'Vila Regente Feijó', 'status': 'needs_review', 'count': 1}, {'city': 'nova Americana', 'status': 'needs_review', 'count': 4}, {'city': 'Água Fria', 'status': 'needs_review', 'count': 1}]
[CITY-34 CLEANUP PRE] social_posts_impacted=4
[CITY-34 CLEANUP PRE] social_media_assets_impacted=3
[CITY-34 CLEANUP PRE] social_post_logs_cascade=via social_posts ON DELETE CASCADE (count tracked through social_posts_impacted)
[CITY-34 CLEANUP POST] deterministic summary
[CITY-34 CLEANUP POST] remaining_outside_whitelist=0
[CITY-34 CLEANUP POST] remaining_distinct_outside_whitelist=[]
[CITY-34 CLEANUP POST] deletion_complete=true
INFO  [alembic.runtime.migration] Running upgrade 0009_city_whitelist_cleanup_34 -> 0010_social_draft_readiness, Persist provider readiness revisions and Instagram attempt identity.
```

## Migration reference
- Alembic revision: `0009_city_whitelist_cleanup_34`
- File: `backend/alembic/versions/0009_city_whitelist_cleanup_34.py`
- Down revision: `0008_instagram_publish_reconciliation`
- Head após execução: `0010_social_draft_readiness (head)`
- Comando: `cd backend && alembic upgrade head`

## Operator Runbook (target environment)

> **Estado atual:** validação automatizada em banco de teste e execução real em ambiente alvo concluídas com sucesso (`remaining_outside_whitelist=0`, `deletion_complete=true`).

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

## Execution Record
- Status: CONCLUÍDO - execução real confirmada em ambiente alvo
- Evidence captured by: AndreC (execução Alembic) / Antigravity (transcrição literal dos logs)
- Reviewed by: AndreC

## Notes
- Irreversível: `downgrade()` é no-op. Restaurar linhas removidas requer backup do banco anterior à execução.
- Sem remapeamento/backfill: nenhuma cidade antiga foi mapeada para as 4 novas; linhas fora da whitelist foram removidas.
- Evidência real registrada com 30 jobs removidos (incluindo 1 `Remoto`), 4 `social_posts` e 3 `social_media_assets` em cascata, e `remaining_outside_whitelist=0`.
