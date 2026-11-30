---
phase: 36-social-draft-auto-prefill-and-readiness-ux
plan: "02"
subsystem: api
tags: [fastapi, postgresql, sqlalchemy, social-drafts]
requires:
  - phase: 36-social-draft-auto-prefill-and-readiness-ux
    provides: "Colunas de prontidão, consentimento e diagnóstico do plano 36-01"
provides:
  - "Rascunhos determinísticos para Facebook e Instagram após a gravação da vaga"
  - "Indicador de falha por provedor na resposta administrativa"
affects: [36-03, 36-04, 36-05]
tech-stack:
  added: []
  patterns: [inserção condicional por provedor, transações independentes, atualização JSONB por chave]
key-files:
  created:
    - backend/app/services/social/draft_prefill.py
    - backend/tests/test_social_draft_prefill.py
  modified:
    - backend/app/crud/social_posts.py
    - backend/app/api/v1/extract.py
    - backend/app/api/v1/admin.py
    - backend/app/schemas/job.py
    - backend/tests/test_extract_api.py
    - backend/tests/test_admin_jobs.py
    - backend/tests/conftest.py
key-decisions:
  - "A aprovação considera apenas os IDs sociais que existiam antes do processamento social."
  - "A gravação manual mantém o texto revisado quando a inserção automática vence a corrida inicial."
patterns-established:
  - "Cada provedor grava em sua própria transação após a confirmação da vaga."
  - "O diagnóstico de prefill modifica apenas a chave do provedor e é limpo quando o post existe."
requirements-completed: [SOCL-01, SOCL-03]
duration: 10min
completed: 2026-11-30
---

# Fase 36 Plano 02 — Prefill dos rascunhos sociais

Extração, edição e aprovação direta tentam criar os rascunhos ausentes com os modelos existentes e deixam a publicação sob controle do fluxo administrativo.

## Entregas

- Facebook e Instagram usam sessões independentes. Rascunhos existentes, inclusive vazios, preservam seu conteúdo e seu estado durante o prefill.
- O indicador por provedor fica disponível em `JobAdmin` depois da gravação e ao reabrir a vaga.
- A aprovação direta permite revisar os novos rascunhos depois que a vaga foi publicada no site. Os IDs criados pelo prefill ficam fora da seleção de dispatch dessa aprovação.

## Commits

1. Transações e rascunhos idempotentes em `86a0910`.
2. Gatilhos após confirmação da vaga e testes das rotas em `28e4108`.

## Verificação

- `python -m pytest -xq tests/test_social_draft_prefill.py tests/test_social_post_generation.py` passou em 12 testes.
- `python -m pytest -xq -rs tests/test_extract_api.py tests/test_admin_jobs.py tests/test_admin_social_publish.py` passou em 60 testes. Um teste legado foi pulado por falta do segredo de cron na configuração de teste. Dois avisos de finalização de conexões assíncronas apareceram na suíte de publicação.
- Os testes usaram PostgreSQL local descartável em `127.0.0.1:55436`. A instalação limpa atingiu a revisão 0005, ampliou `alembic_version.version_num` para `varchar(128)` apenas nesse banco e então executou `alembic upgrade head`. O Alembic cria a coluna com limite de 32 caracteres, e a revisão histórica 0006 já excede esse limite.

## Desvios do plano

- **Regra 1.** A inserção manual de rascunho também trata o conflito de unicidade. Se o prefill gravar entre a leitura e a tentativa de inserir, a gravação manual relê o rascunho e aplica a edição.
- **Regra 3.** A fixture `app` usa a fábrica do engine do teste nas sessões independentes de prefill. Cada teste segue usando seu próprio loop e os testes que verificam visibilidade entre sessões confirmam a vaga de fato.

## Self-Check: PASSED

Os arquivos declarados e os dois commits de tarefa foram verificados no checkout.
