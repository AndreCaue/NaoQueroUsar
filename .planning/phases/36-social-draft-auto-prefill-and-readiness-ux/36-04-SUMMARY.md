---
phase: 36-social-draft-auto-prefill-and-readiness-ux
plan: "04"
subsystem: social-publishing
tags: [facebook, instagram, readiness, worker, reconciliation]
requires:
  - phase: 36
    provides: Revisões de prontidão, consentimento por provedor e aprovação protegida
provides:
  - Claim e execução vinculados à revisão e ao destino autorizados
  - Registro manual e reautorização explícita após publicação da vaga
affects: [36-05, admin-social, social-worker]
tech-stack:
  added: []
  patterns: [advisory lock before row locks, external effect checkpoints]
key-files:
  created: []
  modified:
    - backend/app/crud/social_posts.py
    - backend/app/services/social/publish_pipeline.py
    - backend/app/services/social/instagram.py
    - backend/app/api/v1/admin.py
    - backend/app/schemas/social_posts.py
key-decisions:
  - Filas obsoletas são filtradas antes de aplicar o limite do worker.
  - A intenção e o destino do Instagram são persistidos antes de escrever no Graph, e o ID do container é persistido antes de publicar.
  - A reconciliação ambígua exige que os dois identificadores do destino coincidam, com a revisão de prontidão vigente.
requirements-completed: [SOCL-02, SOCL-03]
completed: 2026-11-30
---

# Fase 36 Plano 04 — Publicação autorizada e continuação manual

O worker valida consentimento e destino no claim e antes de cada efeito de publicação. O admin pode registrar um rascunho de vaga publicada ou reautorizar uma fila congelada elegível. Uma tentativa ambígua do Instagram preserva o destino e os identificadores anteriores.

## Tarefas

| Tarefa | Entrega | Commit |
| --- | --- | --- |
| 36-04-01 | Filtro e guarda no pipeline, persistência da intenção do Instagram e interrupção segura quando o consentimento muda | `b010c0b` |
| 36-04-02 | Registro autenticado, idempotência e reautorização por provedor com bloqueio de destino acionável | `0ee56e5` |

O commit `f9b9c2a` registra a conferência do destino desde o claim e estende a regressão do worker ao ciclo completo.

## Contrato

- `POST /admin/jobs/{job_id}/social-post/{provider}/register` aceita `readiness_revision`, `mode` (`publish_now` ou `schedule`), `scheduled_date`, `scheduled_time` e a confirmação opcional `reauthorize`.
- O retorno é `SocialPostStatusItem`, com `can_reauthorize` e `registration_block_reason`. A razão de bloqueio orienta a conferência na conta original sem expor a identidade do destino da tentativa.
- O registro de uma fila congelada preserva a agenda futura. Um registro repetido de fila autorizada devolve o estado atual. O retry existente continua sujeito às guardas de consentimento, destino e falha.

## Verificação

- 68 testes no PostgreSQL 17 local dedicado. A seleção incluiu claim, pipeline, idempotência, retry, adaptador Instagram, aprovação, status e rotas Instagram.
- Os casos cobrem rascunho após aprovação, autenticação da rota, agenda em horário de Brasília, revisão obsoleta, filtro antes do limite, revogação entre efeitos e recuperação de uma escrita ambígua sem ID do container.
- Os testes de reautorização distinguem reconexão ao mesmo destino, mudança isolada de Página ou usuário e tentativa legada sem identidade.

## Desvios

- A regressão das rotas Instagram legadas foi atualizada para exigir prontidão vigente e destino conhecido para o retry. A auditoria continua disponível quando o destino legado não pode ser identificado.
- Os testes de aprovação passaram a simular o dispatch porque os savepoints do fixture mantêm o lock transacional até o fim do teste. A API em produção encerra a transação antes do worker.

## Self-Check: PASSED

Os arquivos da implementação e os dois commits de tarefa foram conferidos no Git.
