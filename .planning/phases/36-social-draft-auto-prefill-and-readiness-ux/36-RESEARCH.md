# Fase 36 — Pesquisa de preenchimento e prontidão social

**Data** 2026-11-30  
**Confiança** Alta para fluxos existentes e padrões de persistência. Média para desenho de compatibilidade que depende de validação em execução.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01 — Gatilhos.** Tentar garantir os dois rascunhos após persistir cada vaga extraída, ao salvar a edição na revisão e ao aprovar diretamente da fila. Cada gatilho tenta preencher os rascunhos faltantes de forma idempotente. Um rascunho criado durante a aprovação fica disponível para revisão posterior e permanece fora da fila de publicação dessa aprovação.
- **D-02 — Texto inicial.** Usar um modelo determinístico para cada plataforma com os dados disponíveis da vaga. Omitir informações ausentes. O prefill funciona sem chamada adicional à IA.
- **D-03 — Reconexão.** A prontidão armazenada é avaliada por plataforma. Quando uma integração volta a ficar pronta, o admin precisa habilitar explicitamente a publicação do rascunho nessa plataforma antes de seguir pelo fluxo manual, mesmo quando ela já havia sido habilitada antes da perda de prontidão. Reconectar atualiza apenas a prontidão. Enquanto a plataforma estiver indisponível, manter o rascunho visível com o aviso em pt-BR e os controles de publicação desabilitados.
- **Restrições do prefill.** Isolar falhas por plataforma e preservar a conclusão da operação principal da vaga. Preservar rascunhos editados, congelados ou publicados. O prefill se limita à preparação do rascunho e funciona com a prontidão armazenada, sem sondagem ao Meta Graph durante a extração ou revisão.

### Deferred Ideas

Nenhuma.
</user_constraints>

## Resumo

O código já oferece templates Facebook e Instagram, unicidade por vaga/plataforma, transações explícitas por rota e prontidão Meta armazenada. A mudança precisa acrescentar uma inserção exclusiva para rascunhos faltantes e distinguir a prontidão atual da última autorização humana. [VERIFIED: `post_generation.py`, `social_post.py`, `admin.py`, `meta_oauth.py`]

O caminho manual posterior à aprovação direta precisa estar acessível. A aprovação rejeita vagas publicadas e o retry atual recusa rascunhos, enquanto a página de posts sociais orienta a aprovar a vaga. O planejador deve conectar a revisão do rascunho ao fluxo explícito de publicação de uma vaga já publicada, reaproveitando registro, agendamento e dispatch existentes. [VERIFIED: `admin.py`, `crud/social_posts.py`, `SocialPostsClient.tsx`; recomendação derivada de D-01 e D-03]

## Architectural Responsibility Map

| Capacidade | Responsável | Evidência e critério |
| --- | --- | --- |
| Derivar texto inicial e invocar os três gatilhos | API e serviço social | `extract.py`, `admin.py`, `post_generation.py` [VERIFIED: repositório] |
| Garantir unicidade e isolar transações | PostgreSQL e sessão do backend | `uq_social_posts_job_provider`, `db/session.py` [VERIFIED: repositório] |
| Calcular prontidão e consentimento de cada plataforma | API a partir da conta e do rascunho persistidos | `social_account.py`, `social_post.py`, `meta_oauth.py` [VERIFIED: repositório] |
| Mostrar rascunhos, avisos e controles coerentes | Componentes cliente do admin | `EditJobDialog.tsx`, `ReviewQueue.tsx`, `SocialPostsClient.tsx` [VERIFIED: repositório] |

<phase_requirements>
## Phase Requirements

| ID | Comportamento | Suporte |
| --- | --- | --- |
| SOCL-01 | Extrair, salvar a revisão e aprovar diretamente criam rascunhos Facebook e Instagram de forma idempotente e com falhas isoladas | D-01, templates existentes, inserção com conflito ignorado | 
| SOCL-02 | Rascunhos permanecem visíveis com aviso pt-BR e ações condicionadas por plataforma | D-03, versão de prontidão, contrato de UI |
| SOCL-03 | Preenchimento preserva rascunhos existentes e não publica nem despacha | Insere apenas ausentes, consentimento explícito e separação do processo de publicação |

Fonte dos requisitos [VERIFIED: `.planning/REQUIREMENTS.md`, `36-CONTEXT.md`, `36-UI-SPEC.md`].
</phase_requirements>

## Project Constraints (from AGENTS.md)

- Conservar Next.js App Router 16.4.6, Tailwind, FastAPI e Neon Postgres conforme as decisões do projeto. Usar a arquitetura atual e o admin único. [VERIFIED: `AGENTS.md`, `frontend/package.json`, `backend/pyproject.toml`]
- Usar pt-BR e tokens existentes do admin, com aparência escura e layout responsivo. O contrato define os avisos e a visibilidade por plataforma. [VERIFIED: `AGENTS.md`, `36-UI-SPEC.md`]
- Manter mudanças dentro do fluxo GSD. A fase preserva os limites dos fluxos de extração existentes e usa templates determinísticos. [VERIFIED: `AGENTS.md`, `36-CONTEXT.md`]

## Standard Stack

| Componente já declarado | Versão do projeto | Uso |
| --- | --- | --- |
| FastAPI | 0.143.0 | Rotas autenticadas e DTOs |
| SQLAlchemy | 2.1.4 | Sessão async e comandos PostgreSQL |
| Next.js | 16.4.6 | Cliente admin existente |
| Vitest e pytest | ^2.1.9 e 9.1.1 | Regressões de contrato, estado e integração |

Versões verificadas em `backend/pyproject.toml` e `frontend/package.json`. A estratégia proposta reutiliza essas dependências.

## Architecture Patterns

### Operação principal e preenchimento

- `bulk_create_pending` retorna `list[Job]` após flush. A extração ignora esse retorno hoje e confirma todas as vagas de uma vez. Capture os identificadores e confirme a operação principal primeiro. No PUT de edição, confirme e serialize a resposta de vaga antes de entrar na etapa social. Um rollback social posterior não pode invalidar uma instância ainda necessária para a resposta. [VERIFIED: `extract.py`, `crud/jobs.py`, `admin.py`, `db/session.py`]
- Reaproveite `generate_template_fallback` com `build_public_job_link` para Facebook e `generate_instagram_template` para Instagram. A geração sob demanda existente de Facebook chama Groq e pode continuar sendo usada pelo botão explícito. Preserve as regras de sanitização e omissão de campos vazios. [VERIFIED: `post_generation.py`, `admin.py`; proposta para D-02]
- Use `insert(SocialPost).values(...).on_conflict_do_nothing(constraint="uq_social_posts_job_provider")`. A gravação inicial usa `status=draft`, `publish_enabled=false`, sem agendamento ou consentimento. O `upsert_draft` existente pode substituir texto de um rascunho e é apropriado para ação manual. [VERIFIED: `crud/social_posts.py`, `models/social_post.py`] [CITED: https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#insert-on-conflict-upsert]
- Isole cada vaga/plataforma em sua própria transação social depois do commit principal, ou use SAVEPOINT por par com commit social separado. Uma falha de consulta ou geração de um provedor não deve impedir a tentativa do outro. Prefira transações separadas para abranger falhas de commit por provedor. Serialize operações na mesma `AsyncSession` ou abra sessões distintas seguindo `db/session.py`. [CITED: https://docs.sqlalchemy.org/en/20/orm/session_transaction.html#using-savepoint]

### Prontidão e autorização persistida

- A conta ativa Meta é armazenada como `SocialAccount(provider="facebook")`. Facebook pronto é `status == connected`; Instagram exige a conta ativa conectada, `ig_readiness_state == "ready"` e `ig_user_id`. Estado Instagram não pronto não desabilita Facebook. Conserve a semântica de falha transitória da verificação existente. [VERIFIED: `social_account.py`, `crud/social_accounts.py`, `meta_oauth.py`]
- Recomenda-se persistir uma geração de prontidão por plataforma na conta e a geração consentida por rascunho. Compare identidade da conta ou uma geração globalmente única, geração da plataforma e readiness atual além de `publish_enabled`. Uma conta substituída por OAuth invalida os consentimentos antigos. Em verificação na mesma conta, renove somente a geração afetada quando sair de pronta, recuperar prontidão ou mudar de destino. A verificação repetida de conta pronta e do mesmo destino mantém a geração. Não use `*_checked_at` como geração. [VERIFIED: `meta_oauth.py` atualiza os relógios em `verify_current_connection`, troca a conta em `replace_active_connection` e pode recuperar na mesma linha; recomendação derivada de D-03]
- Aplique a mudança de geração junto da transação da transição de conta. Callback conectado, seleção de página, verificação e desconexão já têm commits no router. Cubra também `mark_needs_reconnect`, que centraliza erros definitivos. Nunca faça escrita ou dispatch de rascunhos na reconexão. Proteja a captura de consentimento contra uma troca concorrente da prontidão com leitura atual e validação do mesmo identificador de geração. [VERIFIED: `integrations.py`, `meta_oauth.py`; proposta para D-03]
- Na migração, preserve compatibilidade apenas onde o estado anterior permite: atribua a geração da conta pronta aplicável aos consentimentos legados que devam continuar válidos, preserve o histórico de posts já publicados, deixe consentimento ausente para rascunhos sem autorização verificável e trate explicitamente as filas legadas com testes de upgrade. Nenhuma migração ou reconexão realiza dispatch. [VERIFIED: `0007_instagram_review_social_post_publish_enabled.py`, `models/social_post.py`; proposta]

### Aprovação e manual posterior

- Capture a elegibilidade dos posts preexistentes antes do preenchimento da aprovação. Consulte prontidão/consentimento antes de validar mídia e comprimento da legenda do IG. O código atual testa apenas o bit antes da validação e o ramo Facebook nem verifica o bit. Preserve a validação existente para IG efetivamente autorizado. Revalide a prontidão atual no registro/claim e mantenha códigos de resultado compatíveis com `JobApproveResponse` ou atualize seus consumidores explicitamente. [VERIFIED: `admin.py`, `schemas/social_posts.py`, `publish_pipeline.py`]
- Um draft de vaga já publicada precisa de continuação manual acessível. Preserve retry/reconciliação para as transições existentes de posts processados. A ação explícita para rascunho deve validar vaga publicada, plataforma solicitada, estado, consentimento atual e validações existentes, e reaproveitar `mark_scheduled` e o pipeline. Cubra concorrência e repetição no caminho manual. [VERIFIED: `admin.py`, `crud/social_posts.py`, `SocialPostsClient.tsx`; proposta derivada de D-01/D-03]
- O worker seleciona elegíveis por `publish_enabled`, e o retry delega ao mesmo ciclo. Avalie a autorização vigente nos caminhos de claim e dispatch imediato para impedir que a recuperação de prontidão reative silenciosamente posts da geração anterior. Preserve histórico, posts publicados e garantias existentes de idempotência/reconciliação. [VERIFIED: `crud/social_posts.py`, `publish_pipeline.py`, `admin.py`; proposta derivada de D-03]

## Don't Hand-Roll

| Problema | Reuso |
| --- | --- |
| Unicidade concorrente | Restrição existente e `ON CONFLICT DO NOTHING` [VERIFIED: `social_post.py`] |
| Copy social e sanitização | Templates e funções de política de `post_generation.py` [VERIFIED: repositório] |
| Claims, logging, agendamento e reconciliação | Pipeline e CRUD atuais [VERIFIED: `publish_pipeline.py`, `social_posts.py`] |
| UI e indicadores | Contrato da fase, tokens admin e componentes atuais [VERIFIED: `36-UI-SPEC.md`] |

## Common Pitfalls

- O prefill inicialmente desligado deve continuar visível. No diálogo existe um ramo Instagram condicionado à habilitação. Separe visibilidade, prontidão e consentimento na carga e no rendering. Independência inclui falha de leitura de um único rascunho e erro ao buscar prontidão, sem inferência de disponibilidade. [VERIFIED: `EditJobDialog.tsx`, `36-UI-SPEC.md`]
- O contrato do backend deve distinguir salvar texto de habilitar publicação. Em rascunho já habilitado mas atualmente vencido, omitir o campo num PUT não pode renovar consentimento, e geração de texto não pode habilitar ou renovar consentimento incidentalmente. [VERIFIED: `admin.py` resolve `publish_enabled` em generate/save do IG; proposta derivada de D-03]
- Rascunho novo precisa persistir sempre sem agendamento e sem side effects, mesmo com conta pronta. Na aprovação direta, só ações de publicação explicitamente elegíveis antes da criação de faltantes entram na lista de dispatch. [VERIFIED: `36-CONTEXT.md`, `admin.py`]

## Runtime State Inventory

| Categoria | Inventário e ação |
| --- | --- |
| Dados | `social_accounts` e `social_posts` precisam representar geração/consentimento com migração e testes de linhas legadas. [VERIFIED: modelos e Alembic] |
| Configuração de serviço | Mesmas contas Meta, destinos e verificações armazenadas. A mudança atua na persistência da prontidão. [VERIFIED: `meta_oauth.py`, `integrations.py`] |
| Sistema operacional | Nenhuma alteração prevista. O worker existente é acionado pelo pipeline e rotas do app. [VERIFIED: `publish_pipeline.py`, `admin.py`] |
| Segredos e env | Reusar `Settings` e credenciais existentes sem exposição nos DTOs ou diagnósticos. [VERIFIED: `meta_oauth.py`, `social_account.py`] |
| Build | Normalização dos tipos no cliente e regeneração normal pelo build existente. Nenhum artefato persistido do protocolo Meta precisa ser copiado. [VERIFIED: `frontend/package.json`, `social_account.py`] |

## Environment Availability

Python 3.13.3, Node 22.23.4, npm 10.9.9, `backend/.venv` com pytest 9.1.1 e `frontend/node_modules` foram detectados. O harness usa PostgreSQL e pode cair para `DATABASE_URL`; execute testes de integração com um `TEST_DATABASE_URL` dedicado e schema migrado, sem sondar credenciais ou Meta nesta pesquisa. A conectividade do banco de testes não foi verificada. [VERIFIED: comandos locais, `backend/tests/conftest.py`]

## Validation Architecture

Use `backend/pyproject.toml`, `backend/tests/conftest.py` e script Vitest de `frontend/package.json`. As regressões abaixo nomeiam seleções existentes, com novas asserções pontuais no trabalho da fase. Datas de execução alvo devem usar relógio controlado. [VERIFIED: repositório]

| ID | Cobertura automatizada proposta | Comando (executar no diretório do app) | Estado |
| --- | --- | --- | --- |
| SOCL-01 | Extração multivaga, PUT e PATCH, repetição, falha de flush/commit de um provedor, dupla inserção | `python -m pytest -x tests/test_extract_api.py tests/test_admin_jobs.py tests/test_admin_social_publish.py` | Arquivos existentes, adicionar casos |
| SOCL-02 | Matriz Facebook/Instagram, permanência do texto, reconexão da mesma conta, troca da conta/destino, verify ready→ready, falha transitória e consentimento explícito | `python -m pytest -x tests/test_admin_social_posts.py tests/test_admin_instagram_social_posts.py tests/test_integrations_instagram.py tests/test_meta_oauth_instagram.py` | Arquivos existentes, adicionar casos |
| SOCL-03 | Preservar post existente inclusive concorrência, zero dispatch do helper, fora da aprovação direta, guardas de worker e retry, continuação manual | `python -m pytest -x tests/test_admin_social_publish.py tests/test_social_worker_claim.py tests/test_admin_social_retry_api.py tests/test_social_idempotency.py` | Arquivos existentes, adicionar casos |
| SOCL-02/03 | Estados de controle no cliente, aviso pt-BR, duas superfícies independentes e comportamento móvel/desktop | `npm test` e `npm run lint` | Vitest disponível. Checagem visual e teclado conforme `36-UI-SPEC.md` |

**Amostragem.** Rode a seleção da tarefa a cada alteração e `python -m pytest` no backend após integrar os fluxos, com o banco dedicado. No frontend rode `npm test`, `npm run lint` e `npm run build` antes do gate. Verifique upgrade de uma base preparada com linhas legadas, downgrade e novo upgrade quando a migração estiver presente. [VERIFIED: ferramentas e convenções do repositório; critérios propostos]

**Wave 0.** Infraestrutura de testes já existe. Faltam casos de regressão específicos da fase nas seleções existentes, além da validação de upgrade e do teste de autorização revogada entre registro e claim. [VERIFIED: arquivo de configuração e inventário de testes]

## Security Domain

| ASVS | Controle aplicado na fase |
| --- | --- |
| Autenticação e sessão | `require_admin` permanece nas rotas do admin, incluindo nova ação manual se necessária. [VERIFIED: `admin.py`] |
| Controle de acesso | Prontidão e geração verificadas no servidor antes de registrar e executar ações que possam publicar. Nunca confiar apenas nos controles do cliente. [Proposta para D-03] |
| Validação | Reaproveitar DTOs, restrição de provedor, política de texto e validação de mídia e legenda no ponto de ação apropriado. [VERIFIED: `schemas/social_posts.py`, `admin.py`, `post_generation.py`] |
| Criptografia | Manter o armazenamento criptografado de token e payloads seguros. [VERIFIED: `meta_oauth.py`, `crypto.py`] |

Os casos prioritários são acionamento indevido após reconexão, corrida entre upsert manual e prefill, seleção do provedor errado quando já existem dois posts e vazamento de contato ou de token em texto/log. Use guardas no servidor, inserção sem atualização e sanitizadores existentes. [VERIFIED: `36-CONTEXT.md`, `admin.py`, `post_generation.py`, `social_post.py`]

## Sources

- [SQLAlchemy — PostgreSQL INSERT ON CONFLICT](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#insert-on-conflict-upsert)
- [SQLAlchemy — manejo de transações e SAVEPOINT](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html#using-savepoint)
- Fontes do projeto citadas em cada seção. Context7 MCP e CLI ctx7 estavam indisponíveis nesta sessão. [VERIFIED: inventário de ferramentas e `Get-Command`]
