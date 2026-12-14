# Phase 50: SEO Técnico, Search Console e Dados Estruturados - Context

**Gathered:** 2026-12-13
**Status:** Ready for planning

<domain>
## Phase Boundary

Implementar a infraestrutura técnica de SEO no Next.js 16 App Router (`sitemap.xml` e `robots.txt` nativos excluindo `/admin/*`, URLs canônicas, meta titles/descriptions e Open Graph nas páginas públicas), criar a página individual SSR de vaga `/vagas/[id]` coexistindo com o modal `JobDetailDialog` na Home (`/`), emitir `Schema.org JobPosting` (`application/ld+json`) exclusivamente em `/vagas/[id]` usando apenas dados reais de `JobPublic` (sem `JobPosting` na listagem `/`), retornar HTTP 404 para vagas expiradas ou inexistentes, e preparar/documentar a verificação no Google Search Console.

</domain>

<decisions>
## Implementation Decisions

### Página `/vagas/[id]` e Fluxo de Entrada (`SEOO-02`)
- **D-01:** A rota `/vagas/[id]` (UUID exato, sem slug, conforme `D-07` e `D-08` da Fase 45) terá um **layout focado espelhando o modal `JobDetailDialog`** — exibindo título, empresa (quando presente), cidade, datas, seções de atividades/requisitos/benefícios/salário, `RevealContact`, `ReportJobDialog` e um link explícito de retorno `"Ver todas as vagas"` para `/`.
- **D-02:** Na Home (`/`), o clique em um `JobCard` continua abrindo o modal `JobDetailDialog` para preservar a fluidez do board, mas o `JobDetailDialog` passará a incluir um **link discreto `"Abrir página da vaga"`** apontando para `/vagas/[id]`, facilitando tanto o compartilhamento pelo usuário quanto a descoberta por crawlers internos.
- **D-03:** A página `/vagas/[id]` disparará o evento `job_view` da camada de analytics (reaproveitando `trackJobViewOnce` da Fase 48) com `source_type: "job_page"`.

### Vagas Expiradas e Inexistentes (`SEOO-02`)
- **D-04:** Quando `id` não for um UUID válido ou `fetchJob(id)` retornar `null` (HTTP 404 do backend para vaga expirada/removida ou inexistente), `/vagas/[id]` responderá com **HTTP 404 nativo do Next.js via `notFound()`** acompanhado de `not-found.tsx` em pt-BR com link de retorno para `/`. Erros transitórios de backend (`BoardError`) devem propagar para `error.tsx` (500) em vez de retornar 404 falso.

### `Schema.org JobPosting` Conservador (`SEOO-02`)
- **D-05:** O JSON-LD `Schema.org JobPosting` (`<script type="application/ld+json">`) será emitido **apenas em `/vagas/[id]`**; listagens genéricas (`/`) não devem conter `JobPosting`.
- **D-06:** Quando `company` for nulo ou vazio em `JobPublic`, a propriedade **`hiringOrganization` será omitida** do JSON-LD (100% fiel aos dados reais, sem fabricar `"Empresa confidencial"` ou placeholders).
- **D-07:** Quando `salary` (texto livre) contiver um valor numérico em BRL claramente identificável (ex.: `"R$ 2.500"`), extrair `baseSalary` (`MonetaryAmount` / `BRL`) de forma conservadora; para `"A combinar"` ou formatos ambíguos, **omitir `baseSalary`**. Em todos os casos, incluir o texto original de `salary` (quando existir) na `description` composta junto com atividades, requisitos e benefícios.
- **D-08:** Os demais campos de `JobPosting` usarão estritamente dados reais: `title`, `description`, `datePosted` (`created_at`), `validThrough` (`expires_at`), `jobLocation` (`Place` -> `PostalAddress` com `addressLocality` da cidade, `addressRegion: "SP"`, `addressCountry: "BR"`). Campos inexistentes em `JobPublic` (`employmentType`, `jobLocationType` inventado, etc.) não serão fabricados.

### `sitemap.xml`, `robots.txt`, Canonicals e Google Search Console (`SEOO-01`)
- **D-09:** `frontend/app/robots.ts` liberará rotas públicas (`/`, `/vagas/*`, `/doacoes`, `/privacidade`, `/termos-de-uso`) e bloqueará `/admin` e `/admin/*`, referenciando a URL absoluta de `sitemap.xml`.
- **D-10:** `frontend/app/sitemap.ts` listará as rotas públicas estáticas (`/`, `/doacoes`, `/privacidade`, `/termos-de-uso`) e todas as vagas publicadas não expiradas (`/vagas/[id]`), com `lastModified` baseado em `created_at`. Se o backend estiver indisponível/timeout durante a geração do sitemap, o gerador deverá degradar com segurança retornando as rotas estáticas em vez de falhar com HTTP 500.
- **D-11:** Na Home (`/`), `alternates.canonical` apontará sempre para `/` (URL raiz limpa, sem query strings). Quando a URL da Home contiver parâmetros de busca ou modal (`?q=` ou `?vaga=`), os metadados incluirão `robots: { index: false, follow: true }` para evitar indexação duplicada de buscas e deep links de modal.
- **D-12:** Todas as páginas públicas (`/`, `/doacoes`, `/privacidade`, `/termos-de-uso`, `/vagas/[id]`) terão `title`, `description`, `alternates.canonical` e `openGraph` completos e consistentes em pt-BR.
- **D-13:** O layout raiz/público suportará a variável de ambiente opcional `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` em `metadata.verification.google`, e a verificação no Google Search Console (via Meta Tag e via registro DNS TXT) será documentada para o operador.

### the agent's Discretion
- Organização dos helpers de geração de JSON-LD (`JobPosting`), parser conservador de salário (`baseSalary`) e paginação do `sitemap.ts` junto ao endpoint `/api/v1/public/jobs`.
- Detalhes visuais do breadcrumb/link de volta e formatação de metadados Open Graph dinâmicos em `/vagas/[id]`.
- Inclusão da seção de verificação do Search Console e envio do sitemap em `docs/analytics-setup.md` (ou doc dedicado referenciado na Fase 52).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Planejamento e Auditoria da Milestone v1.8
- `.planning/PROJECT.md` — Visão do EmpregaNoix, core value e constraints de stack/idioma
- `.planning/REQUIREMENTS.md` — Requisitos `SEOO-01`, `SEOO-02`
- `.planning/ROADMAP.md` — Objetivo e critérios de sucesso da Fase 50
- `docs/auditoria-v1.8.md` — Seções 5.1, 5.2 e 6.3 (`D-07`, `D-08`, gaps de SEO e contrato `JobPublic` vs `JobPosting`)

### Frontend — App Router, Metadados e Vagas
- `frontend/app/layout.tsx` — Root layout (`lang="pt-BR"`, `AnalyticsProvider`)
- `frontend/app/(public)/layout.tsx` — Layout público atual (`metadataBase`, `SITE_URL`, `metadata`, `openGraph`)
- `frontend/app/(public)/page.tsx` — Home SSR (`searchParams`, `fetchBoard`, `fetchJob`)
- `frontend/app/(public)/doacoes/page.tsx` — Página pública estática de doações
- `frontend/app/(public)/privacidade/page.tsx` — Página pública de Política de Privacidade
- `frontend/app/(public)/termos-de-uso/page.tsx` — Página pública de Termos de Uso
- `frontend/lib/jobs.ts` — Fetch SSR (`fetchBoard`, `fetchJob`, `BoardError`) com `cache: "no-store"`
- `frontend/lib/filters.ts` — `isUuid`, `normalizeFilters`, `PAGE_SIZE`
- `frontend/lib/cities.ts` — `cityLabel` para as 4 cidades suportadas em SP
- `frontend/components/board/JobDetailDialog.tsx` — Modal atual de vaga (`RevealContact`, `ReportJobDialog`, `trackJobViewOnce`)
- `frontend/lib/analytics/viewDeduplication.ts` — `trackJobViewOnce` e `JobViewSourceType`

### Backend — Contrato Público
- `backend/app/api/v1/public.py` — Endpoints `/api/v1/public/jobs` e `/api/v1/public/jobs/{job_id}` (404 para expiradas/inexistentes)
- `backend/app/schemas/job.py` — Contrato `JobPublic`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/lib/jobs.ts` (`fetchBoard`, `fetchJob`) — Já trata `cache: "no-store"`, timeout de 15s e retorna `null` em HTTP 404.
- `frontend/components/board/RevealContact.tsx` e `frontend/components/board/ReportJobDialog.tsx` — Componentes client reutilizáveis diretamente dentro da página SSR `/vagas/[id]`.
- `frontend/lib/analytics/viewDeduplication.ts` (`trackJobViewOnce`) — Já faz deduplicação em memória por `job_id` e aceita `sourceType`.
- `frontend/lib/cities.ts` (`cityLabel`) e `frontend/lib/format.ts` (`formatDateBR`) — Formatação consistente em pt-BR.

### Established Patterns
- `frontend/app/(public)/layout.tsx` já define `SITE_URL` (`NEXT_PUBLIC_SITE_URL` com fallback `https://empreganoix.com.br`) e `metadataBase: new URL(SITE_URL)`.
- Server Components são o padrão nas rotas públicas (`(public)/page.tsx`), isolando interações de cliente em subcomponentes `'use client'`.

### Integration Points
- `frontend/app/sitemap.ts` e `frontend/app/robots.ts` — Rotas nativas do Next.js 16 App Router na raiz de `app/`.
- `frontend/app/(public)/vagas/[id]/page.tsx` e `not-found.tsx` — Nova rota SSR individual da vaga com `generateMetadata`, JSON-LD `JobPosting` e 404 nativo.
- `frontend/components/board/JobDetailDialog.tsx` — Adição do link discreto para `/vagas/[id]`.
- `frontend/lib/analytics/types.ts` e `viewDeduplication.ts` — Inclusão de `"job_page"` em `JobViewSourceType`.

</code_context>

<specifics>
## Specific Ideas

- Garantir que o `JobPosting` nunca invente dados ausentes (`hiringOrganization` omitido se `company` vazio; `baseSalary` omitido se `salary` não tiver valor numérico claro).
- Garantir que `sitemap.ts` não quebre a aplicação ou retorne 500 se o backend estiver temporariamente fora do ar.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 50-SEO Técnico, Search Console e Dados Estruturados*
*Context gathered: 2026-12-13*
