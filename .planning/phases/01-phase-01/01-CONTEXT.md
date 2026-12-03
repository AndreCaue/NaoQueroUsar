# Phase 1: Foundational Infrastructure - Context

**Gathered:** 2026-12-03
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 1 entrega a infraestrutura foundation do projeto EmpregaNoix: inicialização do repositório, configuração do banco de dados Neon, setup da API FastAPI, e estabelecimento dos padrões técnicos e de segurança que toda a stack seguirá. Esta fase define o contrato mínimo para que vagas possam ser extraídas, armazenadas e exibidas publicamente sem cadastro/login. O foco é estabelecer as bases sobre as quais fases subsequentes construírem recursos mais específicos (extração LLM, admin, filtros, publicação social).

Esta fase cobre: setup do projeto Next.js 16 (App Router) + Tailwind CSS com dark mode, configuração do FastAPI com SQLAlchemy 2.x async + asyncpg em Neon, definição do modelo de dados base para Vaga, configuração do Groq LLM para extração de parâmetros, e integração do Cloudflare Turnstile anti-spam.

</domain>

<spec_lock>
## Requirements (locked via SPEC.md)

**0 requirements are locked.** No SPEC.md found for Phase 1 — discussion will focus on implementation decisions only.

</spec_lock>

<decisions>
## Implementation Decisions

### 1. Stack e Ambiente Técnico

- **D-01: Next.js 16 (App Router) + Tailwind CSS 4.3.3** — Versão fixada pelo usuário por exigência de segurança do build Vercel (major subida de 15 → 16 em 2026-11-11). Modo dark estabelecido com variáveis CSS: `--color-primary-500: #8b5cf6`, `--color-primary-400: #a78bfa`, `--bg-dark-900: #0f0a1a`, `--bg-dark-800: #1a1025`, `--color-accent-yellow: #facc15` para botão de doações. Mobile-first grid para cards.

- **D-02: FastAPI + SQLAlchemy 2.1.4 + asyncpg 0.32.0** — Backend Python com ORM async padrão da indústria. Motor de banco PostgreSQL via Neon (Postgres gratuito, serverless). Padrão async SQLAlchemy 2.0+ com `Mapped[...]`, `mapped_column`, `DeclarativeBase`. Sessões `async_sessionmaker` com `expire_on_commit=False`.

- **D-03: Neon (Postgres gratuito)** — Banco de dados serverless gratuito. String de conexão pooled para web (PgBouncer) para evitar limits no tier gratuito; conexão direta para migrations. Driver `asyncpg` para operação assíncrona.

- **D-04: Groq LLM — `openai/gpt-oss-20b` (padrão) com `openai/gpt-oss-120b` como fallback** — Via env `GROQ_MODEL`. Modelos `llama-3.1-8b-instant`/`llama-3.3-70b` aposentados em 2026-08-16. Groq escolhido por custo-benefício para extração estruturada de parâmetros de vaga de texto desestruturado (WhatsApp/Telegram). SDK `groq 1.7.0` com `response_format={"type":"json_object"}` ou `structured_outputs`.

- **D-05: Cloudflare Turnstile (gratuito)** — Anti-spam para formulários admin. Site key pública no frontend, secret key privada no backend. Verificação server-side em `https://challenges.cloudflare.com/turnstile/v0/siteverify` com `secret_key`, `response` (token), e `remoteip` opcional. Chaves `TURNSTILE_SITE_KEY` e `TURNSTILE_SECRET_KEY` em env.

- **D-06: Vercel (frontend) + local inicialmente; depois Railway/Render (backend)** — Deploy split decidido pelo usuário. Frontend em Vercel (Next.js 16 com App Router). Backend inicialmente local, depois Railway/Render para jobs long-running como cleanup de vagas expiradas.

- **D-07: Idioma/Locale — Português (Brasil)** — Todas as datas e textos em pt-BR. Validation de email via `email-validator` quando necessário. Formatação de salário e valores no padrão brasileiro (ex: `R$ 2.500,00`).

- **D-08: Operação — admin único (master); sem multiusuário** — Acesso protegido por senha via JWT gerado a partir de hash `bcrypt` direto (sem passlib, que é incompatível com bcrypt 5.0.0). Senha admin em variável de ambiente `.env`. Hash gerado com `bcrypt` direto. JWT com `PyJWT 2.15.1`, segredo em `JWT_SECRET` env.

- **D-09: Hard delete após 14 dias** — `expires_at = created_at + 14 dias`. Job roda periodicamente para `DELETE FROM jobs WHERE expires_at < now()`. Agendamento com APScheduler (diário/hourly) no FastAPI process quando em Railway/Render. Para local dev, também funcional. Evitar reliance em Vercel cron para backend a menos que endpoint protegido exposto.

- **D-10: Contato revelado no clique (client-side)** — Contato não no payload público. Revelado ao clicar em card, com Turnstile server-side no reveal endpoint. Endpoint dedicado para servir contato (não no payload do chat público). Proteção contra scraping com fricção mínima ao usuário.

- **D-11: Servir contato via endpoint dedicado (não no payload público)** — Ocultação client-side sozinha não protege contra scraping; exigido Turnstile server-side no reveal. Endpoint `POST /api/v1/admin/reveal-contact` com verificação Turnstile. Retorno apenas ao admin logado.

- **D-12: Campos não nativos no chat tratados como limitado/aproximado** — Evita afirmar filtragem inexistente e mantém honestidade de produto. Quando informação não estiver presente, retorna `null`, `desconhecido` ou estado equivalente. Diferencia informação confirmada, normalizada, ambígua, e ausente. Campos críticos associados a trechos do texto original quando possível.

- **D-13: Extração LLM só para parâmetros — não envia corpus completo** — Evita custo/latência/alucinação de enviar todo banco de vagas para a Groq. LLM usado apenas para extração de parâmetros (cargo, título, empresa, localização, remuneração, benefícios, contatos). Busca determinística reutiliza `list_published`/`JobPublic`, sem contatos. Backend executa consultas seguras com filtros parametrizados.

- **D-14: Filtro de cidades restrito a São Paulo, Rio de Janeiro, Belo Horizonte, Remoto** — Whitelist de cidades enforçada em extração, filtro público, intent/chat. Cidade não-nativa tratada como limitada/aproximada. Apenas essas 4 cidades suportadas na cobertura regional atual.

- **D-15: Botão Doações amarelo (#facc15) discreto** — Posicionado top-right. Hover state apenas (nenhum focus ring excessivo). Sem cadastro necessário para ver doação.

### 2. Padrões de Autenticação Admin

- **D-16: Login admin em `/admin/login` separado do paste/revisão** — Redirecione seguro `next`. Guard/logout/401 alinhados para `/admin/login`. Senha validada contra hash `.env`. JWT emitido em login; cookie `httpOnly` ou header `Authorization` nas requisições seguintes.

- **D-17: JWT para autorização em rotas protegidas** — `PyJWT 2.15.1`. Segredo `JWT_SECRET` em variável de ambiente privada. Validação `ALLOWED_ORIGINS` para prevenir CORS abuse (domínio Vercel). Refresh token não usado — modelo simples de login único session.

- **D-18: Password hash com bcrypt direto (sem passlib)** — `passlib 1.7.4` incompatível com `bcrypt 5.0.0` travado. Decisão de auth permite bcrypt diretamente. Instalação `bcrypt` package puro. Rotina: `hash = bcrypt.hashpw(password, bcrypt.gensalt())` no setup inicial; verificação `bcrypt.checkpw(password, hash)` no login.

### 3. Modelo de Dados Base

- **D-19: Model Job com fields essenciais** — `id`, `title`, `company`, `category`, `area`, `vacancies_count`, `seniority`, `city` (String(80)), `state`, `neighborhood`, `modality` (presencial/remota/híbrida), `salary_min`, `salary_max`, `currency`, `salary_fixed`, `salary_commission`, `salary_variable`, `salary_unknown` (boolean), `contract_type` (CLT/PJ/Estágio/Temporário/Aprendiz/Freelancer/Outros), `benefits` (VT/VR/VA/convênio médico/odontológico/Cesta básica/Seguro de vida/Bonificações/Outros), `requirements` (escolaridade, experiencia, conhecimentos técnicos, certificados, idiomas, CNH, disponibilidade horária, competências, requisitos obrigatórios/desejáveis), `observations` (textos complementares), `contacts` (phone, whatsapp, email, site, link_application, recruiter_contact), `status` (published/pending/needs_review/expired), `created_at`, `updated_at`, `expires_at` (created_at + 14 dias), `source_text` (texto original da extração), `job_id` (para FK dependentes).

- **D-20: Índices recomendados** — `ix_jobs_city`, `ix_jobs_status`, `ix_jobs_created_at`, `ix_jobs_expires_at`, `ix_jobs_modality`. Considerar `pg_trgm` para similaridade textual de busca.

- **D-21: Modelo SocialPost e SocialMediaAsset** — `job_id` FK com `ondelete="CASCADE"` para cleanup de artifacts quando vaga é hard-deleted. Rastreabilidade de qual plataforma (Facebook/Instagram) e status (draft/published/failed).

- **D-22: Migração Alembic determinística** — Padrão `compare_type=True` se necessário. Migrations versionadas em git, rodam no fluxo normal de deploy. Migração de inicialização (`0001_initial.py`) com modelo base. Migração de cleanup de cidades (CITY-02) usa `op.execute` determinístico com contagens pré/pós auditáveis.

### 4. Pipeline de Extração LLM

- **D-23: Schema Pydantic para Job extraction** — Todos os campos relevantes compatíveis com modelo de dados existente. Campos incluem: Identificação (cargo, título, empresa, categoria profissional, área atuação, número de vagas, senioridade), Localização (cidade, estado, bairro, região, modalidade presencial/remota/híbrida), Remuneração (salário mínimo/máximo, moeda, periodicidade, salário fixo/comissão/variável, salário a combinar, não informado), Características contratuais (CLT, PJ, Estágio, Temporário, Aprendiz, Freelancer, Outros), Benefícios (VT, VR, VA, convênio médico/odontológico, Cesta básica, Seguro de vida, Bonificações, Outros), Requisitos (escolaridade, experiência, conhecimentos técnicos, certificados, idiomas, CNH, disponibilidade horária, competências, requisitos obrigatórios/desejáveis), Informações operacionais (jornada, horário entrada/saida, escala, turno, dias trabalho, responsabilidades, atividades, data limite candidatura, instruções candidatura), Contatos (telefone, WhatsApp, e-mail, site, link candidatura, contato recrutador).

- **D-24: Pre-processamento de mensagens** — Mecanismo interpreta textos reais do WhatsApp incluindo emojis, caracteres especiais, formatação Markdown/WhatsApp, abreviações, erros ortográficos, quebras de linha inconsistentes, horários/data de mensagens, identificações de remetentes, mensagens encaminhadas, telefones com diferentes formatações, links de candidatura, textos em maiúsculas, informações repetidas. Limpeza removes ruídos sem eliminar informações relevantes; conteúdo original preservado para rastreabilidade.

- **D-25: Normalização semântica** — Camada centralizada que permite encontrar vagas mesmo com nomenclaturas distintas: `Aux. Administrativo → Auxiliar Administrativo`, `Assist. Adm. → Assistente Administrativo`, `Dev Front → Desenvolvedor Frontend`, `Vendedor(a) → Vendedor`, `Americana/SP → Americana`, `R$ 2.500,00 → valor numérico 2500`, `2,5 mil → valor numérico 2500`, `VT → Vale-transporte`, `VR → Vale-refeição`, `VA → Vale-alimentação`. Não transforma cargos semelhantes em equivalentes; preserva valor original e valor normalizado quando necessário.

- **D-26: Detecção de duplicidades** — Considera: cargo, empresa, cidade, contatos, descrição, salário, link candidatura, similaridade textual, período de publicação. Mecanismos determinísticos para duplicidades exatas e mecanismos de similaridade para possíveis duplicidades. Não depende exclusivamente da IA para identificar duplicidades; apresenta possíveis duplicidades ao administrador para revisão; vagas semelhantes não são automaticamente descartadas.

- **D-27: Política de não alucinação** — Nunca inventa salários, benefícios, empresas, contatos, requisitos, localizações ou regime de contratação. Quando informação não está presente, retorna `null`, `desconhecido` ou estado equivalente. Diferencia explicitamente informação confirmada, normalizada, ambígua, e ausente. Campos críticos associados a trechos do texto original quando possível. Classificações profissionais identificadas como inferências e não como confirmadas pelo anunciante.

- **D-28: Estrutured Outputs e validação** — Substitui respostas textuais frágeis por saídas estruturadas e previsíveis. Schema centralizado, validação em runtime, tipagem consistente, tratamento de respostas inválidas, tentativas limitadas de recuperação, validação de valores monetários, validação de contatos, validação de campos enumerados, tratamento consistente de campos desconhecidos. Bibliotecas de validação já presentes no projeto utilizadas. Validação semanticamente dos dados antes da persistência mesmo quando resposta JSON estiver estruturalmente correta.

### 5. Padrões de UI/UX

- **D-29: Dark mode minimalista** — `<html>` com classe `dark` (strategy class). Tailwind v4 usa `@theme` e variáveis CSS. Cores: roxo primary `#8b5cf6` / `#a78bfa`, fundos escuros `#0f0a1a` / `#1a1025`, amarelo doações `#facc15` (discreto).

- **D-30: Cards responsivos grid mobile-first** — Grid que se adapta de 1 coluna (mobile) a 3-4 colunas (desktop). Sombra e variantes arredondadas consistentes. Card fallback determinístico 1080x1350 JPEG para mídia Instagram.

- **D-31: Modal para reveal contact** — Componente Client Only para "Mostrar contato". Estado aberto/fechado. Turnstile widget dentro do modal para verificação antes de revelar. API endpoint dedicada serve o contato após verificação.

- **D-32: Filtros de cidade na home** — Apenas cidades com vagas publicadas/ativas no momento. Whitelist de 4 cidades: `São Paulo`, `Rio de Janeiro`, `Belo Horizonte`, `Remoto`. Ordem alfabética pt-BR: `Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré` (contrato CITY-01).

- **D-33: Hover/feedback visual em dropdowns, cards e filtros** — States visuais consistentes em todos os componentes interativos.

- **D-34: Botão Doações amarelo (#facc15) top-right** — Discreto, hover state apenas.

### 6. Padrões de Deploy e Operação

- **D-35: Variáveis de ambiente por ambiente** — Frontend (Vercel): vars públicas `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_TURNSTILE_SITE_KEY`. Backend (Railway/Render): vars privadas `DATABASE_URL` (Neon pooled), `GROQ_API_KEY`, `TURNSTILE_SECRET_KEY`, `ADMIN_PASSWORD` (hash bcrypt), `JWT_SECRET`, `ALLOWED_ORIGINS`.

- **D-36: `.env` local (gitignored)** — Nunca commitar secrets. Usar `python-dotenv 1.2.4` apenas dev. Platform env vars em Vercel/Railway/Render production.

- **D-37: Rate limit e observabilidade** — Métricas: modelo utilizado, latência, tokens de entrada e saída, quantidade de requisições, respostas inválidas, falhas de extração, erros 429, vagas processadas. Logs sem PII sensível, sem chaves de API, mensagens de erro compreensíveis.

- **D-38: Kill-switch e status logging** — Status/logging sem PII sensível. 22-SECURITY.md como referência de hardening operacional.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project-Level Foundations

- `.planning/PROJECT.md` — Core value "Qualquer pessoa encontra uma vaga e o contato para se candidatar em segundos — sem cadastro, sem login, sem fricção.", tech stack constraints, key decisions table, design system (roxo #8b5cf6, amarelo #facc15), operação admin único, idioma pt-BR.
- `.planning/REQUIREMENTS.md` — Requisitos v1.7 (ADM-AI-01 a ADM-AI-09, USR-AI-01 a USR-AI-09), GROQ-01 a GROQ-05, rastreabilidade requirement↔phase. Mapped: ADM-AI-01, ADM-AI-02 → Phase 1 (Pending).
- `.planning/STATE.md` — Estado atual: milestone v1.7 Chatbot Revisão e Melhoria, foco em defining requirements. Performance metrics por fase (v1.3: phases 19-25, v1.6: phases 34-38). Posição atual: Phase não iniciada.
- `.planning/ROADMAP.md` — Roadmap completo: v1.1 (Phases 7-13 shipped), v1.2 (Phases 14-18), v1.3 (Phases 19-25 shipped), v1.4 (Phases 26-28 shipped), v1.5 (Phases 29-33 shipped), v1.6 (Phases 34-38 shipped), v1.7 (Phases 39-43 in progress). Progress table with phase completion status.

### LLM & Extraction

- `.planning/research/SUMMARY.md` — Se existir (synthesis of stack/architecture/pitfalls). Referência para pipelines de extração LLM.
- Decisões Key Decisions da PROJECT.md — tabela completa com 15 decisões validadas (sem cadastro, hard delete 14d, LLM Groq, bcrypt, contato no clique, etc.).

### Database & Schema

- `backend/app/models/job.py` — Modelo SQLAlchemy 2.x `Job` com `Mapped[...]`, `mapped_column`, tipos de field definidos, indexes on `city`, `status`, `created_at`, `expires_at`, `modality`.
- `backend/app/models/social_post.py` — `job_id` FK `ondelete="CASCADE"`.
- `backend/app/models/social_media_asset.py` — `job_id` FK `ondelete="CASCADE"`.
- `backend/alembic/versions/0001_initial.py` — Migração inicial determinística.
- `backend/alembic/versions/0002_salary_normalization.py` — Padrão `exclude_unset` semantics: omitted salary não muta; blank/null/whitespace normaliza a `"A combinar"` (Phase 35).
- `backend/alembic/versions/0003_city_whitelist.py` — Whitelist de 4 cidades canônicas com aliases e ordem alfabética (Phase 34).

### Backend Services & APIs

- `backend/app/services/extraction/extractor.py` — Pipeline de extração LLM Groq com schema Pydantic, pre-processamento, normalização semântica, detecção de duplicidades. Point of integration for Phase 1 extraction logic.
- `backend/app/services/cities.py` — Autoridade canonical da whitelist de 4 cidades: `resolve_city`, `canonical_to_slug`, `resolve_sort`, `ALLOWED_CITIES`, `CITY_MAP`. Atualização para contrato de 4 cidades.
- `backend/app/services/intent/mapper.py` — `_RAW_TEXT_CITY_PATTERNS`, `_resolve_city_safe`, handling whitelist conflict, work_mode remoto mapping, city status reasons. Integração com intent/chat do chatbot.
- `backend/app/api/v1/public.py` — Endpoint público `list_published`, filtros de cidade, orientação de copy listing cidades suportadas. `resolve_city`/`resolve_sort` usage.
- `backend/app/api/v1/admin.py` — Rotas protegidas JWT: `/admin/paste`, `/admin/review`, `/admin/login`. Validação city no admin segue mesmo contrato do público.
- `backend/app/crud/jobs.py` — `list_active_cities`, published/admin filters, queries dependentes de city. `create_job`, `update_job`, `soft_delete`/`hard_delete` com verificação `expires_at`.

### Frontend Components

- `frontend/lib/cities.ts` — `CitySlug`, `CITY_OPTIONS`, `cityLabel`, `cityBySlug`, `resolveCitySlugFromText`, aliases. Single frontend city map com fold/alias resolution — update para contrato de 4 cidades.
- `frontend/components/public/job-card.tsx` — Card responsivo com dark mode, fallback image 1080x1350 JPEG para Instagram, botão "Mostrar contato" com modal Turnstile.
- `frontend/components/public/modal-contact.tsx` — Modal client-only para reveal contact. Estado open/close. Turnstile widget verification flow.
- `frontend/components/admin/login.tsx` — Login admin com senha de .env, JWT generation, redirect seguro next.
- `frontend/components/admin/paste.tsx` — Formulário admin para colar texto WhatsApp/Telegram. Widget Turnstile na submissão. POST para FastAPI extração LLM.
- `frontend/components/admin/review.tsx` — Tabela de vagas extraídas com ação de revisão/editar/salvar. Status badges, city validation.

### Configuração de Ambiente

- `.env.example` — Example vars (sem valores reais). `DATABASE_URL`, `GROQ_API_KEY`, `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY`, `ADMIN_PASSWORD`, `JWT_SECRET`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_TURNSTILE_SITE_KEY`, `ALLOWED_ORIGINS`.
- `alembic/env.py` — Configuração para migrations assíncronas com engine async. `run_migrations_async` ou wrapper sync. `compare_type=True`.

### Segurança e Anti-spam

- `22-SECURITY.md` — Documentação/checklist operacional Meta/Instagram/Facebook: permissões/escopos, App Review/roles/tasks, setup/verificação, expiração/reconexão/rotação, troubleshooting IG acionável.
- Cloudflare Turnstile verification flow: server-side token verification com `secret_key`, `response`, `remoteip`. Rejeitar se inválido. Padrão FastAPI dep para verificação `/siteverify`.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- `backend/app/models/job.py`: modelo SQLAlchemy 2.x base para todas as vagas — extensão com fields específicas por phase sem mudar contrato base.
- `backend/app/services/cities.py`: helpers centralizados de resolve/slug/order já usados por rotas públicas/admin — extensão para 4 cidades contratuais mantendo API estável.
- `backend/app/services/extraction/extractor.py`: pipeline existente de extração LLM Groq com schema Pydantic, pre-processamento, normalização, deduplication — adaptar lógica de extração sem mudar schema central.
- `backend/app/services/intent/mapper.py`: whitelist/alias/conflict handling e reasons por field — atualizar padrões e messages para contrato de 4 cidades; manter comportamento server-authoritative mapping.
- `frontend/lib/cities.ts`: single frontend city map com fold/alias resolution — update para contrato de 4 cidades e manter helper API estável onde possível.
- `frontend/components/public/job-card.tsx`: card responsivo com dark mode, fallback image Instagram, botão "Mostrar contato" — adaptar para Turnstile no modal e whitelist de 4 cidades.
- `frontend/components/public/modal-contact.tsx`: modal client-only reveal com Turnstile verification flow — component template base para Phase 1.
- `backend/app/api/v1/public.py`: list pública com filtros de cidade e copy guidance — patterns de integração para novo endpoint.
- `backend/app/api/v1/admin.py`: rotas protegidas JWT e city validation surfaces — patterns existentes para auth admin Phase 1.
- `backend/app/crud/jobs.py`: list_active_cities, published/admin filters, create/update/hard delete — CRUD base para Phase 1.

### Established Patterns

- **Canonical DB value + slug/label adapters**: DB stores canonical accented city; API/URL use slugs; UI renders labels. Preserve this pattern para as 4 cidades novas.
- **No silent coercion**: Fora da whitelist/ambiguous city becomes needs_review ou clear validation/ignored status, never remapped to valid city.
- **Deterministic, auditable ops**: Mudanças destrutivas devem ser reproduzíveis e evidenciadas (padrão migration/script evidence da research).
- **Provider-independent safety**: cleanup cascades afetam artifacts sociais; documentar impacto explicitamente rather than hiding it.
- **LLM as parameter extractor, not corpus sender**: LLM usado apenas para extrair parâmetros, não enviar todo banco de vagas. Busca determinística reutiliza `list_published`/`JobPublic`.

### Integration Points

- **Extraction pipeline**: `extractor.py` + extraction schema/tests/fixtures; city normalization e needs_review reason para Remoto/out-of-whitelist.
- **Admin review/edit**: `JobUpdate` validation, review filters/dialogs, e any city dropdowns/chips na interface admin.
- **Public board/chat**: `public.py` list filters e chat guidance; `frontend/components/public/*`, filter chips/options, e chat composer examples.
- **Intent/chat**: `mapper.py` raw-text patterns, alias map, conflict logic, e supported-city guidance.
- **Database migration**: nova Alembic data migration for cleanup + evidence capture; verify FK dependents antes delete.
- **Auth flow**: login `/admin/login` → JWT → protected routes para paste/revisão/social-posts/integracoes.

</code_context>

<specifics>
## Specific Ideas

- Estrutura de pasta `backend/app/jobs/` vs flat `backend/app/` — open to standard FastAPI layout; keep initial flat for Phase 1 simplicity, reorganize quando volume justificar.
- Formato de salário no banco: `salary_min`/`salary_max` como `DECIMAL(10,2)` ou `NUMERIC`, ou `VARCHAR` com validação `email-validator`? Padrão `NUMERIC(10,2)` para consistência de queries de ranking.
- Ordem exata de campos no schema Pydantic de extração — open to discussion, but manter consistência com schema central definido em `extractor.py`.
- Padrão de commit messages git para decisions — convenção `docs(${padded_phase}): {message}` para rastreabilidade.

</specifics>

<deferred>
## Deferred Ideas

- **Whitelist de cidades configurável por admin** — v2 por escopo/risco (já fora de escopo em REQUIREMENTS.md; contrato CITY-01 fixado em 4 cidades).
- **Normalização de salário "A combinar" em vagas existentes** — backfill não realizado (D-20 define que apenas writes scoped touchpoints são normalizadas). Phase 35 (SALR) trata disso depois.
- **Social draft auto-prefill/readiness UX** — Phase 36 (SOCL-01/02/03). Auto-preenchimento de postagens Facebook/Instagram ao extrair/criar vaga revisada.
- **Admin back-to-panel navigation polish** — Phase 37 (NAV-01). Botão "Voltar para Painel admin" em todas as telas admin com contrato automatizado.
- **Execução operacional real da migration CITY-02 no ambiente alvo** — handoff explícito; não bloqueia Phase 1 mas requer evidência real antes de declarar cleanup operacional fechado.
- **Rate limiting configurado por ambiente** — Definitivo em production; local dev usa limites mais brandos ou None.
- **Integração Instagram Graph API completa** — Fase 29+ já cobre; Phase 1 apenas estabelece infraestrutura base para futura integração.

</deferred>

---

*Phase: 1-Foundational Infrastructure*
*Context gathered: 2026-12-03*