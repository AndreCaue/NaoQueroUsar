---
phase: 36-social-draft-auto-prefill-and-readiness-ux
reviewed: 2026-11-30T18:06:47Z
depth: standard
files_reviewed: 22
files_reviewed_list:
  - backend/alembic/versions/0010_social_draft_readiness.py
  - backend/app/api/v1/admin.py
  - backend/app/api/v1/extract.py
  - backend/app/api/v1/integrations.py
  - backend/app/crud/social_accounts.py
  - backend/app/crud/social_posts.py
  - backend/app/models/job.py
  - backend/app/models/social_account.py
  - backend/app/models/social_post.py
  - backend/app/schemas/job.py
  - backend/app/schemas/social_posts.py
  - backend/app/services/social/draft_prefill.py
  - backend/app/services/social/image_media.py
  - backend/app/services/social/instagram.py
  - backend/app/services/social/meta_oauth.py
  - backend/app/services/social/publish_pipeline.py
  - backend/app/services/social/readiness.py
  - frontend/app/admin/review/EditJobDialog.tsx
  - frontend/app/admin/review/ReviewQueue.tsx
  - frontend/app/admin/social-posts/SocialPostsClient.tsx
  - frontend/lib/api.ts
  - frontend/lib/socialReadiness.ts
findings:
  critical: 2
  warning: 2
  info: 0
  total: 4
status: issues_found
---

# Fase 36 — Revisão de código

## Resumo

A revisão rastreou o prefill da vaga, a entrada de consentimento, a aprovação, o registro manual, o claim do worker e a reconciliação. Duas condições podem afetar vagas ou contas alheias à ação iniciada. Há outros dois pontos de concorrência na comparação de rascunhos e nas leituras do Graph.

## Correções aplicadas

| Achado | Commit | Resultado |
| --- | --- | --- |
| CR-01 | `3335d91` | Respostas de consentimento são descartadas quando a sessão do editor muda. |
| CR-02 | `ae6a854` | Apenas uma falha definitiva nas credenciais ativas pode revogar a prontidão da conta existente. |
| WR-01 | `eec7230` | Aprovação e registro comparam o texto observado sob lock nos dois provedores. |
| WR-02 | `347df47` | A reconciliação revalida o claim antes de cada consulta de container ou mídia. |

## Narrative Findings (AI reviewer)

### CR-01 — BLOCKER — Resposta de consentimento pode substituir o rascunho de outra vaga

**Arquivo** `frontend/app/admin/review/EditJobDialog.tsx:996`

**Problema.** O diálogo de revisão permanece montado entre vagas. O fechamento pode ocorrer enquanto há alteração de consentimento em curso. Ao habilitar a vaga A sem rascunho, a rotina aguarda a geração e aplica o resultado ao estado do diálogo. Se a vaga B tiver sido aberta nesse intervalo, o texto de A passa a aparecer no editor de B e pode ser salvo nessa vaga. A resposta do PUT também pode aplicar metadados de consentimento de A sobre B.

**Correção.** Identifique cada abertura com uma geração local e confira essa identidade após cada espera, antes de atualizar rascunho, prontidão, erro ou imagem. Bloqueie o fechamento durante a mutação quando for preciso manter a confirmação visível. Cubra uma resposta atrasada de geração ou consentimento ao trocar de vaga.

### CR-02 — BLOCKER — Callback inválido revoga uma conexão ativa diferente

**Arquivo** `backend/app/services/social/meta_oauth.py:726`

**Problema.** O callback único valida o token da Página candidata. Se ele for definitivamente inválido, o código marca a Página ativa como necessitando reconexão. A comparação com o snapshot anterior verifica concorrência. Ela permite que o erro de uma Página B revogue a Página saudável A. A rota agora confirma essa mudança em uma transação, invalidando as revisões e o consentimento nos provedores de A.

**Correção.** Preserve a conta ativa diante de erro de validação de uma candidata. A verificação do token persistido continua responsável por revogar a conta ativa quando sua credencial falhar. Teste conta A conectada e callback com token inválido da Página B, conferindo que estado e revisões de A permanecem válidos.

### WR-01 — WARNING — Publicação do Facebook pode registrar texto editado durante a aprovação

**Arquivo** `backend/app/api/v1/admin.py:294`

**Problema.** A aprovação captura o texto por provedor antes de confirmar a vaga. A comparação do texto sob lock só ocorre no Instagram. Uma edição concorrente do Facebook pode mudar o conteúdo entre a captura e o lock de registro, e o novo texto é agendado na aprovação já em andamento. O registro manual do Facebook tem a mesma diferença em relação à validação aplicada ao Instagram.

**Correção.** Compare o texto observado para ambos os provedores sob lock e exija revisão quando houver alteração concorrente. Mantenha a checagem de versão do card como regra adicional do Instagram.

### WR-02 — WARNING — Reconciliação do Instagram continua consultando o destino anterior após troca

**Arquivo** `backend/app/services/social/publish_pipeline.py:505`

**Problema.** O começo do claim e a escrita no Graph validam o destino e o consentimento. As consultas de mídia e as iterações de polling entre esses pontos usam IDs e token capturados no começo. Uma troca de destino durante a espera deixa a próxima leitura consultar o container da conta anterior.

**Correção.** Revalide o claim antes de cada consulta relevante com metadados antigos, inclusive após esperar entre tentativas. Interrompa as consultas quando o destino divergir e preserve o estado ambíguo para a conta original. Cubra uma troca durante o polling com transporte Graph simulado.
