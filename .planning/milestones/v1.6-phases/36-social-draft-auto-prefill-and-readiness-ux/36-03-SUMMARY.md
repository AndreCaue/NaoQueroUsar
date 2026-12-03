---
phase: 36-social-draft-auto-prefill-and-readiness-ux
plan: "03"
subsystem: api
tags: [fastapi, postgresql, social, readiness, consent]
requires:
  - phase: "36-01"
    provides: Revisões de prontidão e lock transacional
  - phase: "36-02"
    provides: Preenchimento idempotente e isolado por provedor
provides:
  - Prontidão e consentimento efetivo por plataforma no admin
  - Edição de rascunho independente de consentimento
  - Registro social na aprovação com revalidação de identidade e revisão
affects: [36-04, 36-05]
tech-stack:
  added: []
  patterns: [row lock, provider-scoped consent, eligibility snapshot]
key-files:
  created: []
  modified:
    - backend/app/api/v1/admin.py
    - backend/app/schemas/social_posts.py
    - backend/app/crud/social_posts.py
    - backend/tests/test_admin_social_posts.py
    - backend/tests/test_admin_instagram_social_posts.py
    - backend/tests/test_admin_social_status_api.py
    - backend/tests/test_admin_social_publish.py
key-decisions:
  - A revisão corrente é obrigatória para habilitar um rascunho.
  - A validação de mídia usa os dados normalizados da vaga na mesma transação da aprovação.
requirements-completed: [SOCL-02, SOCL-03]
completed: 2026-11-30
---

# Fase 36 Plano 03

O admin pode consultar a prontidão armazenada e habilitar separadamente Facebook e Instagram por vaga. A edição de texto preserva o consentimento gravado. A aprovação só agenda rascunhos elegíveis já existentes e revalida cada provedor antes de registrar.

| Tarefa | Entrega | Commit |
| --- | --- | --- |
| 36-03-01 | Contratos de prontidão e consentimento, edição com lock do rascunho | `e2e754b` |
| 36-03-02 | Aprovação com revalidação de identidade, consentimento e conteúdo do Instagram | `81c0190` |

## Contratos

- `GET /admin/jobs/{job_id}/social-readiness` devolve `facebook` e `instagram`, cada um com `ready`, `reason`, `readiness_revision` e `publish_enabled` efetivo.
- `PUT /admin/jobs/{job_id}/social-post/{provider}/consent` recebe `enabled` e `readiness_revision`. O retorno usa os mesmos dados de prontidão por plataforma.
- A lista social e os detalhes expõem esses campos no nível do item e incluem `job_status`.

## Verificação

No PostgreSQL local dedicado, 68 testes passaram em `test_admin_social_posts.py`, `test_admin_instagram_social_posts.py`, `test_admin_social_status_api.py`, `test_admin_social_publish.py` e `test_admin_jobs.py`. Um caso de cron ficou sem executar porque o segredo de teste estava ausente. A suíte emitiu quatro avisos de cancelamento assíncrono do driver de banco.

## Ajustes durante a execução

- A normalização de salário feita na aprovação pode alterar a versão do card do Instagram. O preparo passou a usar o conteúdo normalizado antes do commit da vaga. Uma imagem inválida ainda resulta em 422 e rollback.
- A aprovação bloqueia a linha da vaga do Instagram durante a comparação da versão do card, na mesma transação do registro, para preservar a comparação diante de edição concorrente.

## Self-Check: PASSED

Os dois commits de tarefa e os arquivos entregues foram conferidos no repositório.
