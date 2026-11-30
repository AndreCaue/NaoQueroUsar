---
phase: 36-social-draft-auto-prefill-and-readiness-ux
plan: "01"
subsystem: backend
tags: [postgresql, alembic, meta-oauth, social-publishing]
requires: []
provides:
  - Revisões persistidas de prontidão por provedor
  - Vínculo de consentimento e identificação de tentativa Instagram
  - Lock transacional para mutações de conta e publicação
affects: [36-02, 36-03, 36-04, 36-05]
tech-stack:
  added: []
  patterns: [advisory lock transacional do PostgreSQL, validação de snapshot pós-sondagem]
key-files:
  created:
    - backend/alembic/versions/0010_social_draft_readiness.py
    - backend/app/services/social/readiness.py
    - backend/tests/test_social_readiness_migration.py
  modified:
    - backend/app/models/job.py
    - backend/app/models/social_account.py
    - backend/app/models/social_post.py
    - backend/app/crud/social_accounts.py
    - backend/app/services/social/meta_oauth.py
    - backend/app/api/v1/integrations.py
    - backend/tests/test_meta_oauth_instagram.py
    - backend/tests/test_integrations_instagram.py
key-decisions:
  - Consentimento efetivo exige revisão idêntica à revisão pronta do provedor.
  - Sondagens externas precedem o lock. Resultado obsoleto é descartado após releitura.
  - Falha transitória preserva a prontidão conhecida do mesmo destino.
requirements-completed: [SOCL-02, SOCL-03]
completed: 2026-11-30
---

# Fase 36 Plano 01 — Prontidão persistida por provedor

A prontidão de Facebook e Instagram usa revisões independentes. Perdas e recuperações de prontidão ou trocas de destino invalidam a autorização afetada. A migração mantém estados, flags, agendas e metadados históricos e deixa o consentimento legado sem revisão vinculada.

## Tarefas

| Tarefa | Entrega | Commit |
| --- | --- | --- |
| 36-01-01 | Migração reversível, modelos e teste com histórico legado em esquema isolado | `df202ff` |
| 36-01-02 | Estado persistido, revogação seletiva e releitura após sondagens OAuth | `30cf650` |

## Verificação

- 29 testes passaram no PostgreSQL 17 local dedicado. A seleção incluiu migração, modelos, OAuth, integrações e regressões de autenticação Meta.
- O teste de migração executou upgrade, downgrade e novo upgrade, verificando os estados legados e o default de publicação em cada revisão.
- Os testes de OAuth cobriram verificação equivalente, troca de destino apenas no Instagram, perda e recuperação de prontidão, falhas transitórias e resultado de callback obsoleto.

## Desvios

- **Regra 1.** A rota de callback executava rollback antes de tentar persistir a falha definitiva. O commit passou a anteceder o redirecionamento de reconexão. O teste da rota verifica a chamada de commit e a ausência de rollback nesse ramo.
- A regressão histórica de OAuth emite um aviso de chave HMAC curta no fixture preexistente.

## Self-Check: PASSED

Os arquivos criados existem, e os dois commits de tarefa foram conferidos no histórico local.
