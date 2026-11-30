---
phase: 36
slug: social-draft-auto-prefill-and-readiness-ux
status: verified
nyquist_compliant: true
wave_0_complete: true
created: 2026-11-30
---

# Fase 36 — Estratégia de validação

## Infraestrutura

| Propriedade | Configuração |
| --- | --- |
| Backend | pytest e pytest-asyncio em `backend/pyproject.toml`, fixtures em `backend/tests/conftest.py` |
| Banco | PostgreSQL dedicado por `TEST_DATABASE_URL`. Confirme destino descartável antes de migração/testes. Configure a URL dedicada também para processos de migração que leem `DATABASE_URL`. |
| Frontend | Vitest, ESLint e build Next.js conforme `frontend/package.json` |
| Integrações | Mocks controlados no teste para Meta e Groq. Use relógio fixo para agendamento e transições. |

Execute comandos backend a partir de `backend` e comandos npm a partir de `frontend`, com o ambiente local do projeto. A pesquisa identificou os executáveis e fixtures. Verifique a conectividade do banco antes do primeiro caso dependente de PostgreSQL.

## Amostragem

- Após cada tarefa, rode a seleção da linha correspondente abaixo.
- Ao terminar cada onda, rode as seleções acumuladas da mesma superfície. Se a seleção ultrapassar um minuto, rode primeiro os casos alterados e depois a regressão completa da onda.
- Antes da verificação da fase, rode `python -m pytest -q` no backend e `npm test`, `npm run lint` e `npm run build` no frontend. Rode verificação visual com dados e respostas controlados.
- Registre saídas correspondentes aos requisitos nos sumários. Não converta ausência de banco ou de asserção executada em resultado verde.

## Matriz por tarefa

| Tarefa | Onda | Requisito | Cenário | Comando | Estado |
| --- | --- | --- | --- | --- | --- |
| 36-01-01 | 1 | SOCL-02/03 | Upgrade/downgrade e preservação de posts legados | `python -m pytest -x tests/test_social_readiness_migration.py tests/test_social_models.py` | Aprovado |
| 36-01-02 | 1 | SOCL-02/03 | Rotação isolada, reconexão, verify estável ou transitório e concorrência | `python -m pytest -x tests/test_meta_oauth_instagram.py tests/test_integrations_instagram.py` | Aprovado |
| 36-02-01 | 2 | SOCL-01/03 | Inserção duplicada, disputa com gravação manual, falha independente e zero dispatch | `python -m pytest -x tests/test_social_draft_prefill.py tests/test_social_post_generation.py` | Aprovado |
| 36-02-02 | 2 | SOCL-01/03 | Extração múltipla, PUT, PATCH direto e persistência primária | `python -m pytest -x tests/test_extract_api.py tests/test_admin_jobs.py tests/test_admin_social_publish.py` | Aprovado |
| 36-03-01 | 3 | SOCL-02/03 | Consentimento explícito, token obsoleto, edição segura e prontidão separada | `python -m pytest -x tests/test_admin_social_posts.py tests/test_admin_instagram_social_posts.py tests/test_admin_social_status_api.py` | Aprovado |
| 36-03-02 | 3 | SOCL-02/03 | Aprovação apenas de drafts elegíveis preexistentes, incluindo pré-validação IG | `python -m pytest -x tests/test_admin_social_publish.py tests/test_admin_jobs.py` | Aprovado |
| 36-04-01 | 4 | SOCL-02/03 | Revogação em lote, claim ou dispatch, crash após intenção, reconexão ao mesmo destino, troca de destino e legado ambíguo sem identidade | `python -m pytest -x tests/test_social_worker_claim.py tests/test_social_publish_pipeline.py tests/test_social_idempotency.py tests/test_admin_social_retry_api.py tests/test_instagram_publisher.py` | Aprovado |
| 36-04-02 | 4 | SOCL-02/03 | Ação manual autenticada, registro repetido e 409 para tentativa IG ambígua de destino divergente ou desconhecido | `python -m pytest -x tests/test_admin_social_publish.py tests/test_admin_social_retry_api.py tests/test_admin_social_status_api.py` | Aprovado |
| 36-05-01 | 5 | SOCL-01/02/03 | Estado efetivo por provedor, erro/ausência, atualização sem perda do texto | `npm test` e `npm run lint` | Aprovado |
| 36-05-02 | 5 | SOCL-02/03 | Registro manual, ação congelada e bloqueio por destino | `npm test -- lib/socialReadiness.test.ts` | Aprovado |

## Preparação dos testes

O harness existente sustenta a fase. Cada tarefa deve criar ou estender os seus casos de regressão antes de declarar concluída a entrega. Os novos arquivos são `backend/tests/test_social_readiness_migration.py`, `backend/tests/test_social_draft_prefill.py` e `frontend/lib/socialReadiness.test.ts`. Rode esses casos como parte das tarefas 36-01-01, 36-02-01 e 36-05-01, respectivamente. Nenhuma configuração adicional de conta Meta é necessária para os testes automatizados.

## Verificações de interface

| Cenário | Procedimento e resultado |
| --- | --- |
| Somente FB pronto e somente IG pronto | Abra revisão e lista social em 360px e desktop, com rascunho nos dois provedores. Confira banner e motivo apenas no lado indisponível. O outro mantém seus próprios controles. |
| Rascunho ausente, falha, status desconhecido e editor sujo | Simule as respostas de cada provedor. Confira aviso apenas para falha comprovada, texto preservado e publicação indisponível enquanto a prontidão estiver desconhecida. |
| Aprovação direta e reconexão | Aprove vaga com drafts ausentes usando integração simulada. Abra os drafts na lista social. Confira que reconectar não habilita a publicação. Revise, habilite e acione manualmente um provedor. O outro permanece disponível para revisão. |
| Tentativa IG sem confirmação de envio | Simule uma reconexão para o mesmo destino, para um destino diferente e sem identidade histórica. O primeiro pode prosseguir após reautorizar. Os outros permanecem consultáveis com mensagem de resolução na conta original, sem ação de envio. |
| Acessibilidade | Use Tab e Escape e confira ordem de foco, foco visível, alertas, área acionável de 44px, copy pt-BR e ausência de scroll horizontal. |

## Aprovação da estratégia

- [x] Requisitos e decisões rastreados aos comandos e cenários.
- [x] Cada tarefa referencia verificação automatizada.
- [x] Infraestrutura e regressões executadas.
- [x] Superfícies verificadas visualmente.
- [x] Cobertura das tarefas confirmada.

## Resultado

As seleções automatizadas das cinco ondas passaram. O frontend passou em 45 testes e no build de produção. A checagem visual com API simulada cobriu prontidão invertida entre os provedores, prévia armazenada, registro manual, alvo de 44 px, foco por teclado e largura de 360 px. A [verificação](36-VERIFICATION.md) descreve a cobertura e as duas falhas preexistentes de cidades da regressão ampla.

