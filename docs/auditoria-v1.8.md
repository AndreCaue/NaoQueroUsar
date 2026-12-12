# Auditoria Técnica e Baseline de Performance — EmpregaNoix (v1.8)

**Data da auditoria:** 2026-12-07  
**Fase:** 45 — Auditoria Técnica e Planejamento (`AUDT-01`, `AUDT-02`)  
**Escopo:** Diagnóstico integral da arquitetura atual e registro do baseline de Core Web Vitals em produção (`https://empreganoix.com.br/`), **sem alterações de código de aplicação** nesta fase. Todas as implementações de analytics, consentimento, SEO técnico e instrumentação pertencem às Fases 46–52.

---

## Resumo Executivo

- **Infraestrutura atual de Analytics / GTM / Consent Mode:** Inexistente. Não há `gtag`, `dataLayer`, `gtm`, `AnalyticsProvider`, script de Consent Mode v2 ou qualquer biblioteca de rastreamento em `frontend/`.
- **Infraestrutura atual de SEO técnico:** Inexistente além de metadados básicos no layout público. Não existem `frontend/app/sitemap.ts`, `frontend/app/robots.ts`, rota individual `/vagas/[id]`, URLs canônicas dedicadas ou marcação `Schema.org JobPosting` (`application/ld+json`).
- **Política de Privacidade (`/privacidade`):** Atualizada em 3 de dezembro de 2026 para integração Meta/Facebook/Instagram; menciona Google Analytics apenas em caráter condicional ("caso o Google Analytics seja utilizado") nas seções 2, 4 e 8, sem cobertura de GTM, Consent Mode v2 (Basic, `denied` por padrão) ou mecanismo in-app de alteração/revogação de consentimento.
- **Funcionalidades `job_share` e `job_favorite` (`D-10`):** Verificadas diretamente em `JobCard.tsx` e `JobDetailDialog.tsx` — **não existem** no código atual. Ficam registradas como **N/A (não implementadas)** para a Fase 48.
- **Decisão `/vagas/[id]` vs Modal (`D-07`, `D-08`):** Na Fase 50, a rota `/vagas/[id]` (UUID exato, sem slug) será criada **coexistindo** com o modal `JobDetailDialog.tsx` na Home `/`.

---

## 1. Inventário de Rotas (`frontend/app/`)

### 1.1 Rotas Públicas e Layouts Base

| Rota | Arquivo | Tipo | Papel Atual e Estado de SEO / Metadados | Ponto de Injeção (Fases 46–50) |
|------|---------|------|-----------------------------------------|--------------------------------|
| Root layout | `frontend/app/layout.tsx` | Server Component | Define `<html lang="pt-BR" className="dark">`, `viewport` (`themeColor: "#0f0a1a"`, `colorScheme: "dark"`) e importa `globals.css`. Sem analytics ou scripts externos. | **Fases 46–47:** Injetar inicialização do Google Consent Mode v2 Basic (`denied` por padrão antes do GTM) e `AnalyticsProvider` / loader único do GTM, garantindo exclusão total em `/admin/*`. |
| Layout público | `frontend/app/(public)/layout.tsx` | Server Component | Define `metadata` (`title`, `description`, `metadataBase`, `openGraph`, `icon.svg`), header (logo + botão `Doações`) e footer (`Privacidade`, `Termos de Uso`). | **Fase 47 (`PRIV-02`):** Renderizar banner de consentimento LGPD responsivo e link no rodapé para reabrir/revogar preferências de cookies. |
| `/` (Home / Board) | `frontend/app/(public)/page.tsx` | Server Component (SSR `no-store`) | Lista vagas públicas com `searchParams` (`q`, `city`, `sort`, `page`, `vaga`); renderiza `AdSlot`, `BoardToolbar`, `JobGrid`, `Pagination` e `ChatWidget`. Sem JSON-LD ou canonical explícita. | **Fases 48–50:** Manter abertura do modal `JobDetailDialog` no clique do card; adicionar `alternates.canonical` e metadados OG na Fase 50 (`SEOO-01`). Sem `JobPosting` na listagem. |
| `/doacoes` | `frontend/app/(public)/doacoes/page.tsx` | Server Component | Página estática de doações (`title: "Doações — EmpregaNoix"`). | **Fase 50 (`SEOO-01`):** Adicionar canonical e incluir em `sitemap.ts`. |
| `/privacidade` | `frontend/app/(public)/privacidade/page.tsx` | Server Component | Política de Privacidade (LGPD + Meta/FB/IG), atualizada em 3 de dezembro de 2026. | **Fase 47 (`PRIV-03`):** Atualizar texto para cobrir GTM, GA4, Consent Mode v2, garantia de uso sem consentimento e botão/ação para gerenciar preferências. **Fase 50:** Canonical e `sitemap.ts`. |
| `/termos-de-uso` | `frontend/app/(public)/termos-de-uso/page.tsx` | Server Component | Termos de Uso, atualizados em 3 de dezembro de 2026. | **Fase 50 (`SEOO-01`):** Adicionar canonical e incluir em `sitemap.ts`. |
| Loading / Error público | `frontend/app/(public)/loading.tsx`, `frontend/app/(public)/error.tsx` | Server / Client | Esqueleto de carregamento do board e boundary de erro para cold-start. | Nenhum evento de analytics necessário (opcionalmente erro de boundary apenas se não vazar PII). |

### 1.2 Rotas Administrativas (`/admin/*`)

> **Regra transversal (`PRIV-04`):** Todas as rotas abaixo são de uso exclusivo do administrador único (master) e **devem ser 100% excluídas** de qualquer disparo de GTM, GA4 ou rastreamento comportamental público, além de bloqueadas para indexação (`noindex` + `robots.txt`).

| Rota | Arquivo | Tipo | Papel Atual | Ponto de Injeção / Ação (Fases 47 e 50) |
|------|---------|------|-------------|-----------------------------------------|
| Layout admin | `frontend/app/admin/layout.tsx` | Server Component | Envolve área admin com `ToastProvider` e `AdminChrome`. Ainda sem `robots` `noindex`. | **Fase 47 (`PRIV-04`):** Garantir que GTM/AnalyticsProvider não carreguem nem disparem eventos em `/admin/*`. **Fase 50 (`SEOO-01`):** Adicionar `robots: { index: false, follow: false }` e `Disallow: /admin` em `robots.ts`. |
| `/admin` | `frontend/app/admin/page.tsx` | Client / `AdminGuard` | Painel principal administrativo. | Excluída de analytics (`PRIV-04`). |
| `/admin/login` | `frontend/app/admin/login/page.tsx` | Client Component | Login com senha master + Turnstile. | Excluída de analytics (`PRIV-04`). |
| `/admin/paste` | `frontend/app/admin/paste/page.tsx` | Client / `AdminGuard` | Extrator administrativo via LLM (Groq) a partir de textos brutos. | **Fase 49 (`CHAT-02`):** Explicitamente excluída do rastreamento de chatbot (`chatbot_*` aplica-se apenas ao chatbot público). |
| `/admin/review` | `frontend/app/admin/review/page.tsx` | Client / `AdminGuard` | Fila de curadoria, edição, aprovação e exclusão de vagas. | Excluída de analytics (`PRIV-04`). |
| `/admin/social-posts` | `frontend/app/admin/social-posts/page.tsx` | Client / `AdminGuard` | Gestão de rascunhos e status de publicação no Facebook/Instagram. | Excluída de analytics (`PRIV-04`). |
| `/admin/integracoes` | `frontend/app/admin/integracoes/page.tsx` | Client / `AdminGuard` | Configuração e verificação de OAuth/readiness da Meta. | Excluída de analytics (`PRIV-04`). |

---

## 2. Inventário de Componentes (`frontend/components/` e `frontend/app/admin/*/`)

### 2.1 Board Público (`frontend/components/board/`)

| Componente | Arquivo | Papel Atual | Ponto de Injeção (Fase 48) |
|------------|---------|-------------|----------------------------|
| `BoardToolbar` | `frontend/components/board/BoardToolbar.tsx` | Input de busca (`DEBOUNCE_MS = 300`, Enter/Escape/Limpar, resolução automática de slug de cidade), chips de cidade (`Todas` + `CITY_OPTIONS`), contador de vagas e `SortDropdown`. Atualiza URL via `router.replace`. | Disparar `job_search` (termo sanitizado sem PII, contagem de resultados), `filter_applied` (cidade/ordenação) e `search_no_results` quando `total === 0` com busca/filtro ativo. |
| `SortDropdown` | `frontend/components/board/SortDropdown.tsx` | Seletor de ordenação (`Mais recentes`, etc.). | Propagado via `BoardToolbar` para `filter_applied` (`sort_by`). |
| `JobGrid` | `frontend/components/board/JobGrid.tsx` | Renderiza lista de `JobCard`, `AdSlot` inline a cada 6 vagas e instância única de `JobDetailDialog`. Sincroniza `?vaga=<id>` via `window.history.replaceState`. | Disparar `job_view` ao abrir detalhes da vaga, com **deduplicação** contra re-renders e React StrictMode (ex.: `Set` / `useRef` por sessão/abertura). |
| `JobCard` | `frontend/components/board/JobCard.tsx` | Exibe empresa, título, selo `Vaga revisada`, cidade, salário, resumo expansível (`Ver mais`/`Ver menos`), data de publicação e botão `Ver a vaga`. | Sem botões de compartilhar/favoritar. Aciona abertura do modal no `JobGrid`. |
| `JobDetailDialog` | `frontend/components/board/JobDetailDialog.tsx` | Modal nativo `<dialog>` (`showModal()`); exibe atividades, requisitos, benefícios, salário, local, datas, `RevealContact` e `ReportJobDialog` (`Reportar vaga`). | Complementa `job_view` (se aberto via URL `?vaga=`); contém `RevealContact`. |
| `RevealContact` | `frontend/components/board/RevealContact.tsx` | Máquina de estados `idle → verifying → revealed | error`; monta widget `next-turnstile` (`action="reveal"`), chama `revealContact(job.id, token)`, armazena em cache de memória (`lib/contact-cache.ts`) e renderiza links `wa.me` e `mailto:`. | Disparar `job_apply_click` (**Key Event**) na intenção de revelação/candidatura, `whatsapp_click` ao clicar no link do WhatsApp e `email_click` ao clicar no link de e-mail — **nunca enviar `contact_phone` ou `contact_email`**. |
| `Pagination` | `frontend/components/board/Pagination.tsx` | Navegação entre páginas do board. | Opcional em `filter_applied` / mudança de página (`page`). |
| `ReportJobDialog` | `frontend/components/board/ReportJobDialog.tsx` | Modal anônimo para reportar vaga suspeita/expirada. | Sem PII/motivo livre em analytics. |
| `AdSlot` | `frontend/components/board/AdSlot.tsx` | Espaço publicitário condicional (`isAdsEnabled`). | Não confundir com analytics. |
| `icons` | `frontend/components/board/icons.tsx` | Ícones SVG do board. | Nenhum. |

#### Verificação explícita `D-10`: Key Event `job_apply_click` e Funcionalidades Ausentes (`job_share` / `job_favorite`)
- **Key Event `job_apply_click`:** Registrado formalmente como o **Key Event de intenção de candidatura** no GA4, disparado no `RevealContact` ao clicar em "Mostrar contato" / iniciar a verificação Turnstile. Representa a intenção do visitante em candidatar-se (sem garantia de resposta do recrutador ou envio concluído fora do board).
- **`job_share` e `job_favorite` (N/A):** Inspeção direta em `frontend/components/board/JobCard.tsx` e `frontend/components/board/JobDetailDialog.tsx` confirma que **não existem** botões, handlers ou estados para compartilhamento (`job_share`) ou favoritamento (`job_favorite`) de vagas no produto. Ambos os eventos ficam registrados formalmente como **N/A (Não Aplicável)**, não devendo ser criada UI artificial apenas para gerar eventos.

### 2.2 Chatbot Público (`frontend/components/board/chat/`)

| Componente | Arquivo | Papel Atual | Ponto de Injeção (Fase 49) |
|------------|---------|-------------|----------------------------|
| `ChatWidget` | `frontend/components/board/chat/ChatWidget.tsx` | Orquestra estado (`isOpen`, `turns`, `activeCriteria`, `shownJobIds`), persiste sessão em `lib/chatSession.ts`, consulta `getChatSearchStatus()` e `chatSearch()`, aplica critérios ao board e abre `JobDetailDialog`. | Ponto central para disparar `chatbot_open`, `chatbot_message_sent`, `chatbot_results_returned`, `chatbot_job_click`, `chatbot_no_results` e `chatbot_error` — enviando **apenas métricas numéricas/estruturadas** (contagem de resultados, latência em ms, `job_id`, tipo de erro), **nunca** texto da mensagem do usuário, prompt ou resposta da IA. |
| `ChatLauncher` | `frontend/components/board/chat/ChatLauncher.tsx` | Botão flutuante para abrir/fechar o widget. | Aciona `chatbot_open` via `ChatWidget`. |
| `ChatPanel` | `frontend/components/board/chat/ChatPanel.tsx` | Container do painel de chat. | Nenhum direto (via `ChatWidget`). |
| `ChatThread` | `frontend/components/board/chat/ChatThread.tsx` | Lista de turnos da conversa. | Nenhum direto. |
| `ChatComposer` | `frontend/components/board/chat/ChatComposer.tsx` | Campo de entrada e envio da mensagem do usuário. | Aciona `chatbot_message_sent` via `ChatWidget` (sem enviar texto digitado). |
| `ChatResultsList` | `frontend/components/board/chat/ChatResultsList.tsx` | Lista de vagas retornadas pelo chatbot. | Nenhum direto. |
| `ChatResultItem` | `frontend/components/board/chat/ChatResultItem.tsx` | Card resumido de vaga dentro do chat. | Aciona `chatbot_job_click` via `ChatWidget` com `job_id` e posição. |
| `ChatInterpretation` | `frontend/components/board/chat/ChatInterpretation.tsx` | Exibe critérios estruturados entendidos pela busca. | Nenhum direto. |

### 2.3 Componentes Administrativos (Excluídos de Analytics — `PRIV-04`)

- **Shared Admin (`frontend/components/admin/`):** `AdminChrome.tsx`, `AdminGuard.tsx`, `AdminLoginForm.tsx`, `AdminBackToPanelLink.tsx`, `CityChips.tsx`, `LogoutButton.tsx`, `ReviewRow.tsx`, `ToastProvider.tsx`, `icons.tsx`.
- **Subcomponentes de páginas Admin (`frontend/app/admin/*/`):**
  - `frontend/app/admin/paste/ExtractForm.tsx` (extrator/chatbot administrativo)
  - `frontend/app/admin/review/ReviewQueue.tsx`, `EditJobDialog.tsx`, `DeleteConfirmDialog.tsx`
  - `frontend/app/admin/social-posts/SocialPostsClient.tsx`
  - `frontend/app/admin/integracoes/IntegrationsClient.tsx`
- **Diretriz:** Nenhum desses componentes deve importar `trackEvent` ou carregar scripts de analytics público.

---

## 3. Libs, Serviços e Variáveis de Ambiente

### 3.1 Módulos em `frontend/lib/`

| Módulo | Papel Atual | Relevância para Fases 46–51 |
|--------|-------------|-----------------------------|
| `api.ts` | Cliente HTTP tipado para endpoints públicos, auth, extração, admin, social e `chatSearch`. | Origem de latência/status para `chatbot_error` e `chatbot_results_returned`. |
| `auth.ts` | Gerenciamento de sessão/token JWT do admin. | **Fase 47 (`PRIV-04`):** Usado para detectar sessão admin autenticada e suprimir rastreamento público. |
| `blocklist.ts` | Validação/filtro de termos bloqueados. | Referência auxiliar. |
| `chatApply.ts` | Aplicação de critérios do chatbot aos filtros do board. | Mantido intacto; não confundir com `filter_applied` manual se necessário distinguir origem. |
| `chatFocus.ts` | Gerenciamento de foco acessível no chatbot. | Mantido intacto. |
| `chatSession.ts` | Persistência de sessão do chatbot público no browser. | Mantido intacto (funciona sem consentimento de analytics). |
| `cities.ts` | Lista canônica das 4 cidades suportadas em SP e resolução de slugs. | Usado para normalizar `city` em eventos GA4 e `JobPosting`. |
| `contact-cache.ts` | Cache em memória (por aba) de contatos já revelados. | Mantido intacto; garante que `RevealContact` não exponha PII em `localStorage`. |
| `contacts.ts` | Formatação/montagem de links `wa.me` e `mailto:`. | **Atenção (`ANLY-04` / `JOBS-03`):** Contatos retornados nunca devem entrar em parâmetros de analytics. |
| `filters.ts` | Parse/serialização de filtros e `searchParams` da URL. | Referência para `job_search` / `filter_applied`. |
| `format.ts` | Formatação de datas e textos em `pt-BR`. | Referência para exibição. |
| `jobs.ts` | Fetch SSR (`fetchBoard`, `fetchJob`) com `cache: "no-store"` e timeout de 15s. | **Fase 50 (`SEOO-02`):** Reutilizado por `/vagas/[id]/page.tsx` e `sitemap.ts`. |
| `publicEnv.ts` | Leitura segura de flags públicas (`isAdsEnabled`, `getDonationUrl`). | Padrão de referência para leitura de `NEXT_PUBLIC_GTM_ID` e `NEXT_PUBLIC_ANALYTICS_ENABLED` na Fase 46. |
| `adminReturnTo.ts` | Sanitização de redirect pós-login admin. | Excluído de analytics. |
| `socialReadiness.ts` | Regras de prontidão para publicação Meta/FB/IG. | Excluído de analytics. |

### 3.2 Variáveis de Ambiente (`frontend/.env.example`)

> Apenas os **nomes** das variáveis estão listados abaixo (sem leitura ou cópia de valores de `.env` reais).

- **Existentes em `frontend/.env.example`:**
  - `NEXT_PUBLIC_API_URL`
  - `BACKEND_API_URL`
  - `NEXT_PUBLIC_SITE_URL`
  - `NEXT_PUBLIC_TURNSTILE_SITE_KEY`
  - `NEXT_PUBLIC_ADS_ENABLED`
  - `NEXT_PUBLIC_DONATION_URL`
- **Novas variáveis a adicionar na Fase 46 (`ANLY-02`):**
  - `NEXT_PUBLIC_GTM_ID` (ID do container único do Google Tag Manager, ex.: `GTM-XXXXXXX`)
  - `NEXT_PUBLIC_ANALYTICS_ENABLED` (flag booleana explícita para habilitar/desabilitar analytics por ambiente)

---

## 4. Auditoria de Privacidade e Gaps LGPD (`frontend/app/(public)/privacidade/page.tsx`)

- **Estado atual:** Última atualização registrada em **3 de dezembro de 2026** (focada na integração Meta/Facebook/Instagram).
- **Menções existentes a analytics:** As seções 2, 4 e 8 mencionam o Google Analytics apenas em caráter condicional (*"caso o Google Analytics seja utilizado"*, *"gerenciar suas preferências de cookies por meio das configurações do seu navegador"*).
- **Gaps mapeados para a Fase 47 (`PRIV-01`..`PRIV-04`):**
  1. **Ausência de Google Consent Mode v2 Basic (`PRIV-01`):** Não existe script inicial antes do GTM definindo os 4 sinais (`analytics_storage`, `ad_storage`, `ad_user_data`, `ad_personalization`) como `'denied'` por padrão.
  2. **Ausência de Banner de Consentimento (`PRIV-02`):** Não há banner responsivo com botões "Aceitar" e "Rejeitar" de mesma proeminência visual, persistência da escolha e opção no rodapé/privacidade para alterar ou revogar consentimento a qualquer momento.
  3. **Atualização da Política de Privacidade (`PRIV-03`):** `/privacidade` precisa passar a descrever explicitamente o uso do Google Tag Manager (GTM), Google Analytics 4 (GA4), Consent Mode v2, finalidade de medição anônima/agregada, direitos do titular na LGPD e garantia explícita de que todas as funcionalidades essenciais (busca, filtros, visualização de vagas, revelação de contato e chatbot) funcionam integralmente mesmo com consentimento negado.
  4. **Exclusão de Tráfego Interno (`PRIV-04`):** Garantir bloqueio técnico de GTM/GA4 em `/admin/*`, em sessões autenticadas como admin, em desenvolvimento/testes automatizados e quando `NEXT_PUBLIC_ANALYTICS_ENABLED` estiver desativado.

---

## 5. Auditoria de SEO Técnico e Decisão `/vagas/[id]` vs Modal (`D-07`, `D-08`)

### 5.1 Gaps de SEO Técnico Identificados
- Ausência de `frontend/app/sitemap.ts` (`sitemap.xml` dinâmico listando rotas públicas estáticas e vagas publicadas não expiradas).
- Ausência de `frontend/app/robots.ts` (`robots.txt` liberando rotas públicas e bloqueando `/admin` e endpoints internos).
- Ausência de página dedicada de vaga para indexação individual em mecanismos de busca (atualmente vagas existem apenas na Home `/` via modal `JobDetailDialog` e query param `?vaga=<id>`).
- Ausência de tags `alternates.canonical` explícitas por rota e de dados estruturados `Schema.org JobPosting` (`application/ld+json`).

### 5.2 Decisão Arquitetural: `/vagas/[id]` Coexistindo com o Modal (`D-07`, `D-08`)
- **Formato oficial da URL (`D-08`):** `/vagas/[id]` (utilizando exatamente o UUID da vaga, **sem slug**), garantindo estabilidade de URL mesmo que o título da vaga seja editado pelo administrador.
- **Coexistência com o Modal (`D-07`):**
  - Na Home (`/`), o clique em um `JobCard` **continua abrindo o modal `JobDetailDialog.tsx`** para preservar a fluidez de navegação do board.
  - A nova rota SSR `frontend/app/(public)/vagas/[id]/page.tsx` (a ser criada na Fase 50, `SEOO-02`) servirá HTML indexável completo com metadados dinâmicos, canonical, botão de revelação de contato (`RevealContact`) e JSON-LD `Schema.org JobPosting` usando apenas campos reais de `JobPublic`.
  - Para vagas expiradas ou inexistentes (quando `fetchJob(id)` retornar `null` / `404`), `/vagas/[id]` deverá retornar HTTP `404` (`notFound()`) ou `410` para evitar soft-404 no Google Search Console.

---

## 6. Contratos do Backend FastAPI Relevantes para Analytics e SEO (`D-09`)

### 6.1 Endpoints Públicos (`backend/app/api/v1/public.py`)

| Endpoint | Método | Contrato / Comportamento Relevante |
|----------|--------|------------------------------------|
| `/api/v1/public/jobs` | `GET` | Retorna `JobListResponse` (`items: JobPublic[]`, `page`, `limit`, `total`, `available_cities`). Base para listagem SSR e futura geração de `sitemap.xml`. |
| `/api/v1/public/jobs/{job_id}` | `GET` | Retorna `JobPublic` se publicada e não expirada. Retorna **`404 {"detail": "Vaga não encontrada"}`** para vagas expiradas ou inexistentes — contrato direto para o tratamento 404/410 de `/vagas/[id]` na Fase 50. |
| `/api/v1/public/jobs/{job_id}/reveal-contact` | `POST` | Recebe `RevealRequest` (`cf_token`), valida Turnstile server-side e aplica rate limit (`10/minute`). Retorna `ContactRevealResponse` (`job_id`, `contact_email`, `contact_phone`). |
| `/api/v1/public/jobs/{job_id}/report` | `POST` | Recebe `ReportRequest` (`reason` opcional, até 500 chars); registra log anônimo sem persistência em tabela. |
| `/api/v1/public/chat-search/status` | `GET` | Informa disponibilidade do chatbot público (`CHAT_SEARCH_ENABLED`). |
| `/api/v1/public/chat-search` | `POST` | Busca conversacional pública (`20/minute`). |

### 6.2 Endpoints Administrativos de Extração/Chatbot (`backend/app/api/v1/extract.py`)
- Rotas `/api/v1/extractions`, `/api/v1/extract`, `/api/v1/extractions/{job_id}`, `/api/v1/extractions/{job_id}/cancel`, `/api/v1/extractions/{job_id}/batches/{batch_id}/retry` são protegidas por autenticação admin e **totalmente excluídas** de qualquer instrumentação de analytics público.

### 6.3 Schema `JobPublic` (`backend/app/schemas/job.py`) vs GA4 (`JOBS-02`) e `Schema.org JobPosting` (`SEOO-02`)
- **Campos presentes em `JobPublic`:** `id` (UUID), `title`, `company` (opcional), `activities` (opcional), `requirements` (opcional), `salary` (texto livre opcional), `benefits` (opcional), `city` (obrigatório, 4 cidades suportadas em SP), `status` (`published`), `created_at`, `expires_at` (`created_at + 14 dias`). Campos de contato (`contact_email`, `contact_phone`) são estruturalmente excluídos de `JobPublic`.
- **Campos ausentes no contrato atual:** `job_category`, `employment_type`, `work_model`, `job_state` (todas as 4 cidades atendidas pertencem a `SP`) e `salary_range` numérico estruturado.
- **Diretriz para Fases 48 e 50:** Nunca fabricar ou inferir valores falsos. Na Fase 48 (`JOBS-02`), omitir parâmetros indisponíveis no payload do GA4. Na Fase 50 (`SEOO-02`), preencher `JobPosting` apenas com campos reais (`title`, `description` composta de atividades/requisitos/benefícios, `datePosted`, `validThrough`, `jobLocation` com cidade/SP/BR, `hiringOrganization` quando `company` existir e `baseSalary` apenas se houver valor numérico seguramente extraível).

---

## 7. Matriz de Gaps e Dependências (Fases 46–52)

| Fase | Escopo Principal | Dependência Direta desta Auditoria |
|------|------------------|--------------------------------------|
| **46** | Camada centralizada (`AnalyticsProvider`, `AnalyticsService`, `AnalyticsEventMap`, `AnalyticsConsent`, `trackEvent`, `trackPageView`) + `.env.example` + sanitizador PII | `frontend/app/layout.tsx`, `frontend/.env.example`, `frontend/lib/publicEnv.ts` |
| **47** | Consent Mode v2 Basic (`denied` default), banner LGPD, atualização `/privacidade`, exclusão `/admin/*`, dev e testes | `frontend/app/layout.tsx`, `(public)/layout.tsx`, `(public)/privacidade/page.tsx`, `admin/layout.tsx`, `lib/auth.ts` |
| **48** | Eventos do board (`job_view` deduplicado, `job_search`, `filter_applied`, `search_no_results`, `job_apply_click`, `whatsapp_click`, `email_click`; `job_share`/`job_favorite` = `N/A`) | `BoardToolbar.tsx`, `JobGrid.tsx`, `RevealContact.tsx`, contrato `JobPublic` |
| **49** | Eventos do chatbot público (sem texto/PII), exclusão do chatbot admin (`/admin/paste`), atribuição UTM | `ChatWidget.tsx`, `ChatComposer.tsx`, `ChatResultItem.tsx` |
| **50** | `sitemap.ts`, `robots.ts`, canonicals, `/vagas/[id]` SSR + `JobPosting` + 404/410 para expiradas | `backend/app/api/v1/public.py` (404), `JobPublic`, `lib/jobs.ts`, coexistência com `JobDetailDialog.tsx` |
| **51** | Comparativo Core Web Vitals (antes/depois) e suíte Vitest de regressão | Baseline registrado na Seção 8 abaixo |
| **52** | `docs/analytics-setup.md`, template GTM JSON, especificação Looker Studio e validação final | Consolidação de todas as fases anteriores |

---

## 8. Baseline de Core Web Vitals (AUDT-02)

- **URL avaliada:** `https://empreganoix.com.br/` (produção Vercel, Home `/`)
- **Data da coleta:** `2026-12-07`
- **Metodologia:** Coleta manual via PageSpeed Insights (`https://pagespeed.web.dev/analysis?url=https%3A%2F%2Fempreganoix.com.br`), após a API PageSpeed Insights v5 sem `PAGESPEED_API_KEY` retornar `429 Too Many Requests`. Distinção explícita entre dados de laboratório (**Lighthouse Lab**) e dados de campo (**CrUX Field Data**).
- **Dados de campo (CrUX):** **dados de campo indisponíveis (CrUX)** (*"Discover what your real users are experiencing = No Data"*).
- **Observação sobre valores de laboratório:** Na coleta manual realizada, foram informados os Performance Scores de **Mobile (`95`)** e **Desktop (`99`)** e os pesos da pontuação Lighthouse (`LCP: +25`, `FCP: +10`, `CLS: +25`, `TBT: +30`, `SI: +9`). Os valores individuais em `s`/`ms` e `TTFB` não foram informados na coleta e permanecem registrados como *não informado na coleta manual* (sem fabricação de métricas).
- **Metas de referência para a Fase 51:** `LCP ≤ 2,5s`, `INP ≤ 200ms`, `CLS ≤ 0,1`.

### Mobile

| Métrica | Tipo | Valor | Observação |
|---------|------|-------|------------|
| Performance Score | Lab (Lighthouse) | **95** / 100 | Coleta manual em `pagespeed.web.dev` |
| LCP | Lab / Campo | Não informado na coleta manual (peso `+25`) / **dados de campo indisponíveis (CrUX)** | Meta Fase 51: ≤ 2,5s |
| INP (Campo) / TBT (Lab) | Campo / Lab | **dados de campo indisponíveis (CrUX)** / Não informado na coleta manual (peso `+30`) | Meta Fase 51: INP ≤ 200ms |
| CLS | Lab / Campo | Não informado na coleta manual (peso `+25`) / **dados de campo indisponíveis (CrUX)** | Meta Fase 51: ≤ 0,1 |
| FCP | Lab / Campo | Não informado na coleta manual (peso `+10`) / **dados de campo indisponíveis (CrUX)** | — |
| TTFB | Campo / Lab | **dados de campo indisponíveis (CrUX)** / Não informado na coleta manual | — |
| Status CrUX | Campo (CrUX) | **dados de campo indisponíveis (CrUX)** | `No Data` |

### Desktop

| Métrica | Tipo | Valor | Observação |
|---------|------|-------|------------|
| Performance Score | Lab (Lighthouse) | **99** / 100 | Coleta manual em `pagespeed.web.dev` |
| LCP | Lab / Campo | Não informado na coleta manual (peso `+25`) / **dados de campo indisponíveis (CrUX)** | Meta Fase 51: ≤ 2,5s |
| INP (Campo) / TBT (Lab) | Campo / Lab | **dados de campo indisponíveis (CrUX)** / Não informado na coleta manual (peso `+30`) | Meta Fase 51: INP ≤ 200ms |
| CLS | Lab / Campo | Não informado na coleta manual (peso `+25`) / **dados de campo indisponíveis (CrUX)** | Meta Fase 51: ≤ 0,1 |
| FCP | Lab / Campo | Não informado na coleta manual (peso `+10`) / **dados de campo indisponíveis (CrUX)** | — |
| TTFB | Campo / Lab | **dados de campo indisponíveis (CrUX)** / Não informado na coleta manual | — |
| Status CrUX | Campo (CrUX) | **dados de campo indisponíveis (CrUX)** | `No Data` |
