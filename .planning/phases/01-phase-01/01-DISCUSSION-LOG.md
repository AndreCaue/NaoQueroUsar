# Phase 1: Foundational Infrastructure - Discussion Log

**Audit trail only.** Do not use as input to planning, research, or execution agents. Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-03
**Phase:** 1-Foundational Infrastructure
**Areas discussed:** All foundational infrastructure decisions for EmpregaNoix

---

## Stack e Ambiente Técnico

| Option | Description | Selected |
|--------|-------------|----------|
| **D-01: Next.js 16 + Tailwind CSS 4.3.3** | Versão fixada pelo usuário por exigência de segurança do build Vercel (major subida de 15 → 16 em 2026-11-11). Modo dark com variáveis CSS: `--color-primary-500: #8b5cf6`, `--color-primary-400: #a78bfa`, `--bg-dark-900: #0f0a1a`, `--bg-dark-800: #1a1025`, `--color-accent-yellow: #facc15` para botão de doações. Grid mobile-first para cards. | ✓ |
| **D-02: FastAPI + SQLAlchemy 2.1.4 + asyncpg 0.32.0** | Backend Python com ORM async padrão da indústria. PostgreSQL via Neon (Postgres gratuito, serverless). Padrão async SQLAlchemy 2.0+ com `Mapped[...]`, `mapped_column`, `DeclarativeBase`. Sessões `async_sessionmaker` com `expire_on_commit=False`. | ✓ |
| **D-03: Neon (Postgres gratuito)** | Banco de dados serverless gratuito. String de conexão pooled para web (PgBouncer) para evitar limits no tier gratuito; conexão direta para migrations. Driver `asyncpg` para operação assíncrona. | ✓ |
| **D-04: Groq LLM — `openai/gpt-oss-20b` (padrão) com `openai/gpt-oss-120b` como fallback** | Via env `GROQ_MODEL`. Modelos `llama-3.1-8b-instant`/`llama-3.3-70b` aposentados em 2026-08-16. Groq escolhido por custo-benefício para extração estruturada de parâmetros de vaga de texto desestruturado (WhatsApp/Telegram). SDK `groq 1.7.0` com `response_format={"type":"json_object"}`. | ✓ |
| **D-05: Cloudflare Turnstile (gratuito)** | Anti-spam para formulários admin. Site key pública no frontend, secret key privada no backend. Verificação server-side em `https://challenges.cloudflare.com/turnstile/v0/siteverify` com `secret_key`, `response` (token), e `remoteip` opcional. Chaves em env. | ✓ |
| **D-06: Vercel (frontend) + local initially; depois Railway/Render (backend)** | Deploy split decidido pelo usuário. Frontend em Vercel (Next.js 16 com App Router). Backend inicialmente local, depois Railway/Render para jobs long-running como cleanup de vagas expiradas. | ✓ |
| **D-07: Idioma/Locale — Português (Brasil)** | Todas as datas e textos em pt-BR. Validation de email via `email-validator` quando necessário. Formatação de salário e valores no padrão brasileiro (ex: `R$ 2.500,00`). | ✓ |
| **D-08: Operação — admin único (master); sem multiusuário** | Acesso protegido por senha via JWT gerado a partir de hash `bcrypt` direto (sem passlib, incompatível com bcrypt 5.0.0). Senha admin em variável de ambiente `.env`. JWT com `PyJWT 2.15.1`, segredo em `JWT_SECRET` env. | ✓ |
| **D-09: Hard delete após 14 dias** | `expires_at = created_at + 14 dias`. Job roda periodicamente para `DELETE FROM jobs WHERE expires_at < now()`. Agendamento com APScheduler (diário/hourly) no FastAPI process quando em Railway/Render. Para local dev, também funcional. Evitar reliance em Vercel cron para backend a menos que endpoint protegido exposto. | ✓ |
| **D-10: Contato revelado no clique (client-side)** | Contato não no payload público. Revelado ao clicar em card, com Turnstile server-side no reveal endpoint. Endpoint dedicado para servir contato (não no payload do chat público). Proteção contra scraping com fricção mínima ao usuário. | ✓ |
| **D-11: Servir contato via endpoint dedicado (não no payload público)** | Ocultação client-side sozinha não protege contra scraping; exigido Turnstile server-side no reveal. Endpoint `POST /api/v1/admin/reveal-contact` com verificação Turnstile. Retorno apenas ao admin logado. | ✓ |
| **D-12: Campos não nativos no chat tratados como limitado/aproximado** | Evita afirmar filtragem inexistente e mantém honestidade de produto. Quando informação não estiver presente, retorna `null`, `desconhecido` ou estado equivalente. Diferencia informação confirmada, normalizada, ambígua, e ausente. Campos críticos associados a trechos do texto original quando possível. | ✓ |
| **D-13: Extração LLM só para parâmetros — não envia corpus completo** | Evita custo/latência/alucinação de enviar todo banco de vagas para a Groq. LLM usado apenas para extração de parâmetros (cargo, título, empresa, localização, remuneração, benefícios, contatos). Busca determinística reutiliza `list_published`/`JobPublic`, sem contatos. Backend executa consultas seguras com filtros parametrizados. | ✓ |
| **D-14: Filtro de cidades restrito a São Paulo, Rio de Janeiro, Belo Horizonte, Remoto** | Whitelist de cidades enforçada em extração, filtro público, intent/chat. Cidade não-nativa tratada como limitada/aproximada. Apenas essas 4 cidades suportadas na cobertura regional atual. | ✓ |
| **D-15: Botão Doações amarelo (#facc15) discreto** | Posicionado top-right. Hover state apenas (nenhum focus ring excessivo). Sem cadastro necessário para ver doação. | ✓ |

## Padrões de Autenticação Admin

| Option | Description | Selected |
|--------|-------------|----------|
| **D-16: Login admin em `/admin/login` separado do paste/revisão** | Redirecione seguro `next`. Guard/logout/401 alinhados para `/admin/login`. Senha validada contra hash `.env`. JWT emitido em login; cookie `httpOnly` ou header `Authorization` nas requisições seguintes. | ✓ |
| **D-17: JWT para autorização em rotas protegidas** | `PyJWT 2.15.1`. Segredo `JWT_SECRET` em variável de ambiente privada. Validação `ALLOWED_ORIGINS` para prevenir CORS abuse (domínio Vercel). Refresh token não usado — modelo simples de login único session. | ✓ |
| **D-18: Password hash com bcrypt direto (sem passlib)** | `passlib 1.7.4` incompatível com `bcrypt 5.0.0` travado. Decisão de auth permite bcrypt diretamente. Instalação `bcrypt` package puro. Rotina: `hash = bcrypt.hashpw(password, bcrypt.gensalt())` no setup inicial; verificação `bcrypt.checkpw(password, hash)` no login. | ✓ |

## Modelo de Dados Base

| Option | Description | Selected |
|--------|-------------|----------|
| **D-19: Model Job com fields essenciais** | `id`, `title`, `company`, `category`, `area`, `vacancies_count`, `seniority`, `city` (String(80)), `state`, `neighborhood`, `modality` (presencial/remota/híbrida), `salary_min`, `salary_max`, `currency`, `salary_fixed`, `salary_commission`, `salary_variable`, `salary_unknown` (boolean), `contract_type` (CLT/PJ/Estágio/Temporário/Aprendiz/Freelancer/Outros), `benefits` (VT/VR/VA/convênio médico/odontológico/Cesta básica/Seguro de vida/Bonificações/Outros), `requirements` (escolaridade, experiencia, conhecimentos técnicos, certificados, idiomas, CNH, disponibilidade horária, competências, requisitos obrigatórios/desejáveis), `observations` (textos complementares), `contacts` (phone, whatsapp, email, site, link_application, recruiter_contact), `status` (published/pending/needs_review/expired), `created_at`, `updated_at`, `expires_at` (created_at + 14 dias), `source_text` (texto original da extração), `job_id` (para FK dependentes). | ✓ |
| **D-20: Índices recomendados** | `ix_jobs_city`, `ix_jobs_status`, `ix_jobs_created_at`, `ix_jobs_expires_at`, `ix_jobs_modality`. Considerar `pg_trgm` para similaridade textual de busca. | ✓ |
| **D-21: Modelo SocialPost e SocialMediaAsset** | `job_id` FK com `ondelete="CASCADE"` para cleanup de artifacts quando vaga é hard-deleted. Rastreabilidade de qual plataforma (Facebook/Instagram) e status (draft/published/failed). | ✓ |
| **D-22: Migração Alembic determinística** | Padrão `compare_type=True` se necessário. Migrations versionadas em git, rodam no fluxo normal de deploy. Migração de inicialização (`0001_initial.py`) com modelo base. Migração de cleanup de cidades (CITY-02) usa `op.execute` determinístico com contagens pré/pós auditáveis. | ✓ |

## Pipeline de Extração LLM

| Option | Description | Selected |
|--------|-------------|----------|
| **D-23: Schema Pydantic para Job extraction** | Todos os campos relevantes compatíveis com modelo de dados existente. Campos: Identificação (cargo, título, empresa, categoria profissional, área atuação, número de vagas, senioridade), Localização (cidade, estado, bairro, região, modalidade presencial/remota/híbrida), Remuneração (salário mínimo/máximo, moeda, periodicidade, salário fixo/comissão/variável, salário a combinar, não informado), Características contratuais (CLT/PJ/Estágio/Temporário/Aprendiz/Freelancer/Outros), Benefícios (VT/VR/VA/convênio médico/odontológico/Cesta básica/Seguro de vida/Bonificações/Outros), Requisitos (escolaridade, experiencia, conhecimentos técnicos, certificados, idiomas, CNH, disponibilidade horária, competências, requisitos obrigatórios/desejáveis), Informações operacionais (jornada, horário entrada/saida, escala, turno, dias trabalho, responsabilidades, atividades, data limite candidatura, instruções candidatura), Contatos (telefone, WhatsApp, e-mail, site, link candidatura, contato recrutador). | ✓ |
| **D-24: Pre-processamento de mensagens** | Mecanismo interpreta textos reais do WhatsApp incluindo emojis, caracteres especiais, formatação Markdown/WhatsApp, abreviações, erros ortográficos, quebras de linha inconsistentes, horários/data de mensagens, identificações de remetentes, mensagens encaminhadas, telefones com diferentes formatações, links de candidatura, textos em maiúsculas, informações repetidas. Limpeza removes ruídos sem eliminar informações relevantes; conteúdo original preservado para rastreabilidade. | ✓ |
| **D-25: Normalização semântica** | Camada centralizada que permite encontrar vagas mesmo com nomenclaturas distintas: `Aux. Administrativo → Auxiliar Administrativo`, `Assist. Adm. → Assistente Administrativo`, `Dev Front → Desenvolvedor Frontend`, `Vendedor(a) → Vendedor`, `Americana/SP → Americana`, `R$ 2.500,00 → valor numérico 2500`, `2,5 mil → valor numérico 2500`, `VT → Vale-transporte`, `VR → Vale-refeição`, `VA → Vale-alimentação`. Não transforma cargos semelhantes em equivalentes; preserva valor original e valor normalizado quando necessário. | ✓ |
| **D-26: Detecção de duplicidades** | Considera: cargo, empresa, cidade, contatos, descrição, salário, link candidatura, similaridade textual, período de publicação. Mecanismos determinísticos para duplicidades exatas e mecanismos de similaridade para possíveis duplicidades. Não depende exclusivamente da IA para identificar duplicidades; apresenta possíveis duplicidades ao administrador para revisão; vagas semelhantes não são automaticamente descartadas. | ✓ |
| **D-27: Política de não alucinação** | Nunca inventa salários, benefícios, empresas, contatos, requisitos, localizações ou regime de contratação. Quando informação não está presente, retorna `null`, `desconhecido` ou estado equivalente. Diferencia explicitamente informação confirmada, normalizada, ambígua, e ausente. Campos críticos associados a trechos do texto original quando possível. Classificações profissionais identificadas como inferências e não como confirmadas pelo anunciante. | ✓ |
| **D-28: Estrutured Outputs e validação** | Substitui respostas textuais frágeis por saídas estruturadas e previsíveis. Schema centralizado, validação em runtime, tipagem consistente, tratamento de respostas inválidas, tentativas limitadas de recuperação, validação de valores monetários, validação de contatos, validação de campos enumerados, tratamento consistente de campos desconhecidos. Bibliotecas de validação já presentes no projeto utilizadas. Validação semanticamente dos dados antes da persistência mesmo quando resposta JSON estiver estruturalmente correta. | ✓ |

## Padrões de UI/UX

| Option | Description | Selected |
|--------|-------------|----------|
| **D-29: Dark mode minimalista** | `<html>` com classe `dark` (strategy class). Tailwind v4 usa `@theme` e variáveis CSS. Cores: roxo primary `#8b5cf6` / `#a78bfa`, fundos escuros `#0f0a1a` / `#1a1025`, amarelo doações `#facc15` (discreto). | ✓ |
| **D-30: Cards responsivos grid mobile-first** | Grid que se adapta de 1 coluna (mobile) a 3-4 colunas (desktop). Sombra e variantes arredondadas consistentes. Card fallback determinístico 1080x1350 JPEG para mídia Instagram. | ✓ |
| **D-31: Modal para reveal contact** | Componente Client Only para "Mostrar contato". Estado aberto/fechado. Turnstile widget dentro do modal para verificação antes de revelar. API endpoint dedicada serve o contato após verificação. | ✓ |
| **D-32: Filtros de cidade na home** | Apenas cidades com vagas publicadas/ativas no momento. Whitelist de 4 cidades: `São Paulo`, `Rio de Janeiro`, `Belo Horizonte`, `Remoto`. Ordem alfabética pt-BR: `Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré` (contrato CITY-01). | ✓ |
| **D-33: Hover/feedback visual em dropdowns, cards e filtros** | States visuais consistentes em todos os componentes interativos. | ✓ |
| **D-34: Botão Doações amarelo (#facc15) top-right** | Discreto, hover state apenas. | ✓ |

## Padrões de Deploy e Operação

| Option | Description | Selected |
|--------|-------------|----------|
| **D-35: Variáveis de ambiente por ambiente** | Frontend (Vercel): vars públicas `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_TURNSTILE_SITE_KEY`. Backend (Railway/Render): vars privadas `DATABASE_URL` (Neon pooled), `GROQ_API_KEY`, `TURNSTILE_SECRET_KEY`, `ADMIN_PASSWORD` (hash bcrypt), `JWT_SECRET`, `ALLOWED_ORIGINS`. | ✓ |
| **D-36: `.env` local (gitignored)** | Nunca commitar secrets. Usar `python-dotenv 1.2.4` apenas dev. Platform env vars em Vercel/Railway/Render production. | ✓ |
| **D-37: Rate limit e observabilidade** | Métricas: modelo utilizado, latência, tokens de entrada e saída, quantidade de requisições, respostas inválidas, falhas de extração, erros 429, vagas processadas. Logs sem PII sensível, sem chaves de API, mensagens de erro compreensíveis. | ✓ |
| **D-38: Kill-switch e status logging** | Status/logging sem PII sensível. 22-SECURITY.md como referência de hardening operacional. | ✓ |

---

## OpenCode's Discretion

- Redação exata das mensagens pt-BR (desde que claras, acionáveis e sem coerção).
- Formato interno do inventário na migration (SQL/estrutura), desde que gere evidência pré/pós auditável.
- Forma de estruturar testes de paridade (unit/integration) e organização de fixtures, desde que cubram as 4 cidades e rejeição/ausência das antigas.
- Detalhes de implementação do adapter entre `cities.py` e `extractor.py` (import direto, tabela derivada ou duplicação guardada por teste).
- Forma exata da nota curta de visibilidade operacional em STATE/roadmap/blockers (desde que o handoff não se perca).

## Deferred Ideas

- **Whitelist de cidades configurável por admin** — v2 por escopo/risco (já fora de escopo em REQUIREMENTS.md; contrato CITY-01 fixado em 4 cidades).
- **Normalização de salário "A combinar" em vagas existentes** — backfill não realizado (D-20 define que apenas writes scoped touchpoints são normalizadas). Phase 35 (SALR) trata disso depois.
- **Social draft auto-prefill/readiness UX** — Phase 36 (SOCL-01/02/03). Auto-preenchimento de postagens Facebook/Instagram ao extrair/criar vaga revisada.
- **Admin back-to-panel navigation polish** — Phase 37 (NAV-01). Botão "Voltar para Painel admin" em todas as telas admin com contrato automatizado.
- **Execução operacional real da migration CITY-02 no ambiente alvo** — handoff explícito; não bloqueia Phase 1 mas requer evidência real antes de declarar cleanup operacional fechado.
- **Rate limiting configurado por ambiente** — Definitivo em production; local dev usa limites mais brandos ou None.
- **Integração Instagram Graph API completa** — Fase 29+ já cobre; Phase 1 apenas estabelece infraestrutura base para futura integração.