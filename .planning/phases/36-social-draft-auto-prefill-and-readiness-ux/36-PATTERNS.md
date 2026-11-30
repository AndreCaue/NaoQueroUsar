# Fase 36 — Padrões do código

**Data** 2026-11-30

## Classificação e referências

| Arquivo ou conjunto | Papel e fluxo | Referência mais próxima |
| --- | --- | --- |
| `backend/app/api/v1/extract.py`, `admin.py` | Controller, requisição e escrita | `extract.py:127–145` e `admin.py:160–372` |
| `backend/app/services/social/post_generation.py` ou serviço adjacente | Serviço, transformação determinística | `post_generation.py:53–68`, `:183–218`, `:295–329` |
| `backend/app/crud/social_posts.py` | Repositório, escrita e claim | `social_posts.py:21–94`, `:109–169` |
| `backend/app/crud/social_accounts.py`, `backend/app/services/social/meta_oauth.py`, `backend/app/api/v1/integrations.py` | Persistência, projeção e atualização de integração | `social_accounts.py:14`; `meta_oauth.py:367`, `:436`, `:484`, `:509`, `:721` |
| `backend/app/models/social_account.py`, `social_post.py` e nova revisão Alembic | Modelos e migração | `social_post.py:92`; `backend/alembic/versions/0007_instagram_review_social_post_publish_enabled.py:23–36` |
| `backend/app/services/social/publish_pipeline.py` | Serviço, processamento agendado ou direcionado | `publish_pipeline.py:265`, `:652`, `:1102`, `:1243` |
| `backend/app/schemas/social_posts.py`, `frontend/lib/api.ts` | DTOs e chamadas HTTP do admin | `admin.py:641–665`; `api.ts:411–528`, `:550–623`, `:817–928` |
| `frontend/app/admin/review/EditJobDialog.tsx`, `ReviewQueue.tsx`, `frontend/app/admin/social-posts/SocialPostsClient.tsx` | Componentes, leitura assíncrona e comandos do admin | Diálogo `:503–561`; fila `:138`, `:206`; posts sociais `:243–311` |
| Suítes de regressão backend e frontend | Testes de API, persistência e componentes | `backend/tests/test_admin_social_publish.py:44–107`, `:143–198`; matriz em `36-RESEARCH.md` |

## Persistência e geração

Em `extract.py:131`, o roteador chama `await bulk_create_pending(session, rows)`. Capture os jobs retornados para o trabalho posterior ao commit principal. O PUT em `admin.py:337–372` mostra o padrão `Depends(get_session)`, `Depends(require_admin)`, commit explícito e rollback mapeado para mensagem pt-BR. Preserve a serialização da vaga antes do trabalho social que pode falhar. Use o factory de sessão em `backend/app/db/session.py:20–24` para separar o commit de cada provedor.

Em `social_posts.py:21–30`, o seletor usa `SocialPost.job_id == job_id` e `SocialPost.provider == provider`. A chave `uq_social_posts_job_provider` em `models/social_post.py:92` permite a nova inserção transacional que ignora conflito. O upsert manual em `social_posts.py:33–65` faz `post.text = text` para rascunhos existentes e levanta `ValueError("frozen")` nos demais. Preserve esse papel manual e use a chave única para o prefill concorrente sem sobrescrita.

As funções `generate_template_fallback(job, link=link, settings=settings)` e `generate_instagram_template(job)` já compõem texto a partir da vaga. Siga o limite de `generate_instagram_template(job)[:2200]` do resultado em `post_generation.py:323–329`. Use `build_public_job_link` para os links do Facebook e a política existente de texto e contatos. Preserve a geração com Groq associada à ação manual existente.

## Prontidão, consentimento e processamento

`meta_oauth.py:367` projeta a prontidão persistida. `replace_active_connection`, `mark_needs_reconnect`, `disconnect_meta` e `verify_current_connection` em `:436`, `:484`, `:509` e `:721` são os pontos para atualizar a geração do provedor na mesma transação da mudança observada. Em `:341`, o estado do Instagram já considera a presença de `ig_user_id`. Use o lookup ativo de `crud/social_accounts.py:14`; identificadores de geração e de consentimento ficam no servidor. A revisão 0007 mostra `op.add_column`, default compatível com dados anteriores e downgrade explícito. A nova migração deve definir a política de transição por status e prontidão em vez de aplicar indiscriminadamente o default legado.

O registro existente chama `mark_scheduled(session, post, text=..., scheduled_at=...)` em `admin.py:246` e `:301`. Reutilize essa transição e a estratégia de dispatch em `publish_pipeline.py:1243` na ação manual após a aprovação. O retry em `admin.py:468–574` fornece um modelo para resolver o provedor nominal, reportar ausência e preservar idempotência. A nova ação sobre `draft` deve exigir o provedor explícito e usar o estado da vaga publicada. O claim em `social_posts.py:109–169` filtra por provedor e estado, usa `with_for_update(skip_locked=True)` e retorna no-op para post já publicado. Some elegibilidade de consentimento atual mantendo esses filtros, inclusive na seleção por ID. Reaproveite os fluxos de reconciliação em `publish_pipeline.py`.

## Contratos e superfícies

Em `api.ts:470–528` e `:550–623`, adapte os wrappers autenticados e os DTOs por plataforma. O status do admin em `:826–847` é a superfície de leitura adequada para prontidão, estado de consentimento efetivo e motivo pt-BR. Os tipos devem acompanhar a projeção Pydantic e manter compatibilidade com consumidores de aprovação já presentes na fila.

`EditJobDialog.tsx:503–561` trata os resultados de leitura de Instagram em ramos próprios, inclusive `ApiError` com `status === 401`. Preserve essa recuperação de sessão e separe erros por plataforma. O efeito de autopreparo em `:572–576` já depende de prontidão; o rascunho precisa renderizar separadamente dessa condição. O toggle e a gravação em `:879–1003` mostram a forma atual do consentimento. Uma gravação comum de conteúdo deve omitir qualquer campo que renove consentimento.

`ReviewQueue.tsx:138` lê status da fila e `:206` é o fluxo de aprovação direta a adaptar preservando o resultado principal. Em `SocialPostsClient.tsx:300–304`, o aviso de rascunho hoje depende de aprovação futura. Reuse o card e seus estados em `:243–311` com a ação explícita apropriada para vaga já publicada. Para os labels, espaçamento, foco e alertas, consulte o contrato em `36-UI-SPEC.md` e os tokens em `frontend/app/admin/admin.css`.

## Padrões compartilhados e lacunas

- Os controladores mantêm `require_admin`, esquemas de requisição e respostas tipadas. Trabalhe com valores da conta persistida no fluxo de extração e revisão.
- Os testes em `test_admin_social_publish.py:44–107` exercitam dispatch imediato, ausência de rascunho e falha de enqueue sem retroceder a vaga. Em `:143–198`, os testes já usam dois provedores e permitem verificar os dois sentidos do isolamento.
- O código atual oferece exemplos parciais para rascunho concorrente e retomada manual após aprovação. A inserção que ignora conflito, a geração de prontidão por provedor e o registro manual de rascunhos de vaga publicada são novos comportamentos definidos na pesquisa.
