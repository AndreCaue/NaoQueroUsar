# Phase 1: Foundational Infrastructure - Research

**Research Date:** 2026-12-03  
**Phase:** 1-Foundational Infrastructure  
**Status:** Complete — research captured in CONTEXT.md

## Research Summary

Research for Phase 1 was conducted through codebase analysis, project documentation review, and stakeholder constraints. The foundational infrastructure for EmpregaNoix has been investigated across the following domains:

### 1. Frontend Stack
- **Next.js 16 (App Router)** — Major version upgrade from 15 to 16 enforced by Vercel security requirements (2026-11-11). App Router paradigm with Server Components for public read-only pages and Client Components for interactive modals (contact reveal, Turnstile widget).
- **Tailwind CSS 4.3.3** — CSS-first configuration, dark mode via `dark` class strategy on `<html>`. Primary purple `--color-primary-500: #8b5cf6`, secondary `#a78bfa`, dark backgrounds `--bg-dark-900: #0f0a1a`, `--bg-dark-800: #1a1025`, discreet yellow accent `--color-accent-yellow: #facc15` for Doações button.
- **React 19.3.0** — Bundled with Next 16; strict TypeScript mode.

### 2. Backend Stack
- **FastAPI 0.143.0** — Current stable async API framework. Pydantic v2 for request/response models and ORM mapping.
- **SQLAlchemy 2.1.4** — Async-first ORM with `Mapped[...]`, `mapped_column`, `DeclarativeBase` pattern. `async_sessionmaker` with `expire_on_commit=False`. Connection pooling via `asyncpg` for Neon (Postgres wire-compatible, PgBouncer-pooled for free tier).
- **asyncpg 0.32.0** — Fast async Postgres driver. Preferred over psycopg for high-throughput async stack.
- **Neon (Postgres gratuito)** — Serverless Postgres. Pooled connection string for web (PgBouncer) to avoid free-tier connection limits; direct connection for migrations.

### 3. LLM & Extraction Pipeline
- **Groq** — Free tier API for LLM extraction. Primary model: `openai/gpt-oss-20b` (padrão). Fallback: `openai/gpt-oss-120b`. Retired models: `llama-3.1-8b-instant`, `llama-3.3-70b` (aposentados em 2026-08-16).
- **Groq SDK 1.7.0** — Official Python SDK. JSON mode/structured outputs for reliable schema validation.
- **Extraction Schema** — Pydantic schema for job extraction covering: identification (cargo, título, empresa, categoria, área, vagas, senioridade), localização (cidade, estado, bairro, região, modalidade), remuneração (salário min/máx, moeda, periodicidade, fixo/comissão/variável, a combinar, não informado), características contratuais (CLT/PJ/Estágio/Temporário/Aprendiz/Freelancer/Outros), benefícios (VT/VR/VA/convênio médico/odontológico/Cesta básica/Seguro de vida/Bonificações/Outros), requisitos (escolaridade, experiência, conhecimentos técnicos, certificados, idiomas, CNH, disponibilidade horária, competências, requisitos obrigatórios/desejáveis), informações operacionais (jornada, horário entrada/saida, escala, turno, dias trabalho, responsabilidades, atividades, data limite candidatura, instruções candidatura), contatos (telefone, WhatsApp, e-mail, site, link_application, recruiter_contact).
- **Pre-processing** — Mechanismo para interpretar textos reais do WhatsApp: emojis, caracteres especiais, formatação Markdown/WhatsApp, abreviações, erros ortográficos, quebras de linha inconsistentes, identificações de remetentes, mensagens encaminhadas, telefones com diferentes formatações, links de candidatura, textos em maiúsculas, informações repetidas. Limpeza removes ruídos sem eliminar informações relevantes; conteúdo original preservado para rastreabilidade.
- **Semantic Normalization** — Camada centralizada para encontrar vagas com nomenclaturas distintas: `Aux. Administrativo → Auxiliar Administrativo`, `Dev Front → Desenvolvedor Frontend`, `Vendedor(a) → Vendedor`, `R$ 2.500,00 → valor numérico 2500`, `VT → Vale-transporte`, `VR → Vale-refeição`, `VA → Vale-alimentação`. Não transforma cargos semelhantes em equivalentes; preserva valor original e valor normalizado quando necessário.
- **Non-hallucination Policy** — Nunca inventa salários, benefícios, empresas, contatos, requisitos, localizações ou regime de contratação. Quando informação não está presente, retorna `null`, `desconhecido` ou estado equivalente. Campos críticos associados a trechos do texto original quando possível.

### 4. Authentication & Authorization
- **Admin-only access** — Single master (no multiusuário). Login em `/admin/login` separado do paste/revisão. Senha validada contra hash bcrypt direto em variável de ambiente `.env`. JWT emitido em login via `PyJWT 2.15.1` com segredo `JWT_SECRET`. Cookie `httpOnly` ou header `Authorization` nas requisições seguintes.
- **Password hash** — bcrypt direto (sem passlib, incompatível com bcrypt 5.0.0). Rotina: `hash = bcrypt.hashpw(password, bcrypt.gensalt())` no setup inicial; verificação `bcrypt.checkpw(password, hash)` no login.
- **CORS** — Validação `ALLOWED_ORIGINS` para prevenir abuse (domínio Vercel).
- **Refresh token** — Não usado; modelo simples de login único session.

### 5. Cloudflare Turnstile (Anti-spam)
- **Client** — `next-turnstile 1.0.7` React component in "use client" pages. Widget renders with public site key.
- **Server verification** — `POST /api/v1/admin/reveal-contact` (and other admin endpoints) verifies token against `https://challenges.cloudflare.com/turnstile/v0/siteverify` with `secret_key`, `response` (token), and `remoteip` (optional). Reject if invalid.
- **Env keys** — `TURNSTILE_SITE_KEY` (public, frontend), `TURNSTILE_SECRET_KEY` (private, backend).

### 6. Job Model & Database
- **Job model** — SQLAlchemy 2.x `Job` with `Mapped[...]`, `mapped_column`. Essential fields: id, title, company, category, area, vacancies_count, seniority, city (String(80)), state, neighborhood, modality (presencial/remota/híbrida), salary_min, salary_max, currency, salary_fixed, salary_commission, salary_variable, salary_unknown (boolean), contract_type (CLT/PJ/Estágio/Temporário/Aprendiz/Freelancer/Outros), benefits (VT/VR/VA/convênio médico/odontológico/Cesta básica/Seguro de vida/Bonificações/Outros), requirements (escolaridade, experiencia, conhecimentos técnicos, certificados, idiomas, CNH, disponibilidade horária, competências, requisitos obrigatórios/desejáveis), observations, contacts (phone, whatsapp, email, site, link_application, recruiter_contact), status (published/pending/needs_review/expired), created_at, updated_at, expires_at (created_at + 14 dias), source_text, job_id (para FK dependentes).
- **Indexes recommended** — `ix_jobs_city`, `ix_jobs_status`, `ix_jobs_created_at`, `ix_jobs_expires_at`, `ix_jobs_modality`. Considerar `pg_trgm` para similaridade textual de busca.
- **Social models** — `SocialPost` and `SocialMediaAsset` with `job_id` FK `ondelete="CASCADE"` for cleanup quando vaga é hard-deleted.

### 7. 14-Day Expiry & Hard Delete
- **expires_at** = created_at + 14 dias. Job é hard-deleted do banco (DELETE FROM jobs WHERE expires_at < now()).
- **Scheduling** — APScheduler with daily/hourly job no FastAPI process quando em Railway/Render. Para local dev, também funcional. Evitar reliance em Vercel cron para backend a menos que endpoint protegido exposto.

### 8. UI/UX Patterns
- **Dark mode minimalista** — `<html>` com classe `dark` (class strategy). Tailwind v4 usa `@theme` e variáveis CSS. Cores: roxo primary `#8b5cf6` / `#a78bfa`, fundos escuros `#0f0a1a` / `#1a1025`, amarelo doações `#facc15` (discreto).
- **Responsive grid mobile-first** — Grid que se adapta de 1 coluna (mobile) a 3-4 colunas (desktop). Sombra e variantes arredondadas consistentes. Card fallback determinístico 1080x1350 JPEG para mídia Instagram.
- **Modal para reveal contact** — Componente Client Only para "Mostrar contato". Estado open/close. Turnstile widget dentro do modal para verificação antes de revelar. API endpoint dedicada serve o contato após verificação Turnstile.
- **Filtros de cidade na home** — Apenas cidades com vagas publicadas/ativas. Whitelist de 4 cidades: São Paulo, Rio de Janeiro, Belo Horizonte, Remoto. Ordem alfabética pt-BR: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré (contrato CITY-01).
- **Hover/feedback visual** — States visuais consistentes em todos os componentes interativos.
- **Botão Doações** — Amarelo `#facc15`, top-right, hover state apenas (nenhum focus ring excessivo).

### 9. Deploy & Operation
- **Vercel (frontend)** — Next.js 16 com App Router. Variáveis públicas: `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_TURNSTILE_SITE_KEY`.
- **Railway/Render (backend)** — Inicialmente local; depois Railway/Render para jobs long-running como cleanup de vagas expiradas e APScheduler.
- **`.env` local** — Gitignored. Nunca commitar secrets. Usar `python-dotenv 1.2.4` apenas dev. Platform env vars em Vercel/Railway/Render production.
- **Rate limit e observabilidade** — Métricas: modelo utilizado, latência, tokens de entrada e saída, quantidade de requisições, respostas inválidas, falhas de extração, erros 429, vagas processadas. Logs sem PII sensível, sem chaves de API, mensagens de erro compreensíveis.
- **Kill-switch e status logging** — Status/logging sem PII sensível.

### 10. Canonical References (from CONTEXT.md)
- `.planning/PROJECT.md` — Core value, tech stack constraints, key decisions table, design system
- `.planning/REQUIREMENTS.md` — Requisitos v1.7 (ADM-AI-01 a ADM-AI-09, USR-AI-01 a USR-AI-09), GROQ-01 a GROQ-05
- `.planning/STATE.md` — Estado atual: milestone v1.7, performance metrics por fase
- `.planning/ROADMAP.md` — Roadmap completo: v1.1 a v1.7, progress table
- `.planning/research/SUMMARY.md` — Se existir, síntese de stack/architecture/pitfalls
- Backend: `backend/app/models/job.py`, `backend/app/crud/jobs.py`, `backend/alembic/versions/`
- Frontend: `frontend/lib/cities.ts`, `frontend/components/public/job-card.tsx`, `frontend/components/public/modal-contact.tsx`, `frontend/components/admin/`
- Extractor: `backend/app/services/extraction/extractor.py`
- Security: `22-SECURITY.md`, Cloudflare Turnstile verification flow

## Research Gaps & Open Items
- **Whitelist de cidades configuráveis por admin** — v2 por escopo/risco (já fora de escopo; contrato CITY-01 fixado em 4 cidades)
- **Normalização de salário "A combinar" em vagas existentes** — backfill não realizado (D-20 define que apenas writes scoped touchpoints são normalizadas). Phase 35 (SALR) trata disso depois.
- **Social draft auto-prefill/readiness UX** — Phase 36 (SOCL-01/02/03)
- **Admin back-to-panel navigation polish** — Phase 37 (NAV-01)
- **Execução operacional real da migration CITY-02** — handoff explícito; requer evidência real antes de declarar cleanup operacional fechado
- **Rate limiting configurado por ambiente** — Definitivo em production; local dev usa limites mais brandos ou None
- **Integração Instagram Graph API completa** — Fase 29+ já cobre; Phase 1 apenas estabelece infraestrutura base

## Research Methodology
- Codebase analysis: reviewed backend/models, backend/crud, backend/services, frontend components, alembic migrations, test files
- Documentation review: CONTEXT.md, DISCUSSION-LOG.md, STATE.md, ROADMAP.md, PROJECT.md
- Constraint validation: user-mandated tech stack, version constraints, deployment split, anti-spam requirements
- Pattern identification: established conventions across existing codebase (SQLAlchemy 2.x async, bcrypt auth, Turnstile integration, dark mode variables)

---
*This research was synthesized from the existing CONTEXT.md (25582 bytes) and project state analysis. No additional researcher spawn was required since all implementation decisions are already captured in the phase context.*