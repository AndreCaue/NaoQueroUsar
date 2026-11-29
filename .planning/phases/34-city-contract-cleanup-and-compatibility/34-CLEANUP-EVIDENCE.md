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

## Notes
- **Irreversível:** `downgrade()` é no-op. Restaurar linhas removidas requer backup do banco anterior à execução.
- **Sem remapeamento/backfill:** nenhuma cidade antiga foi mapeada para as 4 novas; linhas fora da whitelist foram removidas.
- **Cascatas aceitas:** impactos em `social_posts`, `social_post_logs` (via `social_posts`) e `social_media_assets` foram inventariados antes do delete e devem ser registrados com os números reais.
- **Evidência obrigatória:** após executar em ambiente alvo, copiar/resumir o output `[CITY-34 CLEANUP PRE/POST]` neste arquivo, preenchendo timestamp e ambiente.
