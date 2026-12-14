# Phase 50: SEO Técnico, Search Console e Dados Estruturados - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-13
**Phase:** 50-SEO Técnico, Search Console e Dados Estruturados
**Areas discussed:** Página /vagas/[id] e UX, Vagas expiradas (404 vs 410), Schema.org JobPosting, Sitemap, robots.txt e canonicals

---

## Página /vagas/[id] e UX

### Estrutura visual da página individual `/vagas/[id]`
| Option | Description | Selected |
|--------|-------------|----------|
| Layout focado espelhando o modal + link 'Ver todas as vagas' | Reaproveita `RevealContact` e `ReportJobDialog` | ✓ |
| Layout de página completa com vagas relacionadas da mesma cidade abaixo | Adiciona listagem secundária | |
| Você decide | — | |

**User's choice:** Layout focado espelhando o modal + link 'Ver todas as vagas'

### Link visível no modal `JobDetailDialog` para `/vagas/[id]`
| Option | Description | Selected |
|--------|-------------|----------|
| Adicionar link discreto 'Abrir página da vaga' no modal | Ajuda crawlers internos e compartilhamento | ✓ |
| Manter `/vagas/[id]` apenas como rota direta/sitemap | Sem alterar o modal | |
| Você decide | — | |

**User's choice:** Adicionar link discreto 'Abrir página da vaga' no modal `JobDetailDialog` apontando para `/vagas/[id]`

### Telemetria `job_view` em `/vagas/[id]`
| Option | Description | Selected |
|--------|-------------|----------|
| Disparar `job_view` ao abrir `/vagas/[id]` com `source_type: 'job_page'` | Usa o mesmo `trackJobViewOnce` deduplicado | ✓ |
| Não disparar `job_view` em `/vagas/[id]` | Apenas `page_view` automático | |
| Você decide | — | |

**User's choice:** Disparar `job_view` ao abrir `/vagas/[id]` com `source_type: 'job_page'`

---

## Vagas expiradas (404 vs 410)

| Option | Description | Selected |
|--------|-------------|----------|
| HTTP 404 nativo via `notFound()` + página `not-found.tsx` em pt-BR | Google trata 404 e 410 igualmente para remover vagas expiradas, mantendo o layout Next.js | ✓ |
| HTTP 410 Gone via Route Handler/Middleware customizado | Para UUIDs válidos não encontrados | |
| Você decide | — | |

**User's choice:** HTTP 404 nativo via `notFound()` + página `not-found.tsx` em pt-BR

---

## Schema.org JobPosting

### `company` nulo/vazio em `hiringOrganization`
| Option | Description | Selected |
|--------|-------------|----------|
| Omitir `hiringOrganization` quando `company` for nulo/vazio | 100% fiel aos dados reais, sem fabricar nome | ✓ |
| Usar `'Empresa confidencial'` como fallback | Placeholder genérico em `hiringOrganization` | |
| Você decide | — | |

**User's choice:** Omitir `hiringOrganization` quando `company` for nulo/vazio

### Campo `salary` (texto livre) e `baseSalary`
| Option | Description | Selected |
|--------|-------------|----------|
| Extrair `baseSalary` (BRL) apenas quando houver valor numérico claro | Ex: `'R$ 2.500'`; omitir em `'A combinar'` ou formatos ambíguos; sempre incluir texto do salário na `description` | ✓ |
| Sempre omitir `baseSalary` no JSON-LD | Deixar texto do salário apenas na `description` | |
| Você decide | — | |

**User's choice:** Extrair `baseSalary` (BRL) apenas quando houver valor numérico claro e omitir em formatos ambíguos

---

## Sitemap, robots.txt e canonicals

### Política de canonical e indexação para query params na Home (`/`)
| Option | Description | Selected |
|--------|-------------|----------|
| Canonical de `/` sempre aponta para `/` + `noindex` quando houver `?q=` ou `?vaga=` | Evita indexação duplicada de buscas e deep links | ✓ |
| Canonical de `/` inclui `?city=` e `?page=` quando ativos | Apenas `?q=` e `?vaga=` apontam para `/` | |
| Você decide | — | |

**User's choice:** Canonical de `/` sempre aponta para `/` + `noindex` quando houver `?q=` ou `?vaga=`

### Verificação do Google Search Console
| Option | Description | Selected |
|--------|-------------|----------|
| Suportar env var opcional `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` na tag meta `verification.google` + documentar DNS e Meta Tag | Permite verificação via meta tag sem novo deploy de código além da env var | ✓ |
| Apenas documentar verificação via registro DNS (TXT) | Sem env var nova no frontend | |
| Você decide | — | |

**User's choice:** Suportar env var opcional `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` na tag meta `verification.google` + documentar verificação via DNS e Meta Tag

---

## the agent's Discretion

- Organização dos helpers de geração de JSON-LD (`JobPosting`), parser conservador de salário (`baseSalary`) e paginação do `sitemap.ts` junto ao endpoint `/api/v1/public/jobs`.
- Detalhes visuais do breadcrumb/link de volta e formatação de metadados Open Graph dinâmicos em `/vagas/[id]`.
- Inclusão da seção de verificação do Search Console e envio do sitemap na documentação do projeto.

## Deferred Ideas

None — discussion stayed within phase scope.
