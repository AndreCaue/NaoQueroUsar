# Phase 45: Auditoria Técnica e Planejamento - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-07
**Phase:** 45-Auditoria Técnica e Planejamento
**Areas discussed:** Destino e formato da auditoria, Baseline de Core Web Vitals, Decisão /vagas/[id] vs modal, Profundidade no backend e features futuras

---

## Destino e formato da auditoria

| Option | Description | Selected |
|--------|-------------|----------|
| docs/ no repositório (ex: docs/auditoria-v1.8.md) | Fica versionado e acessível junto a docs/DEPLOY.md e docs/TESTING-DB.md | ✓ |
| Apenas em .planning/phases/45-.../ | Mantém docs/ limpo, focado só no planejamento interno do GSD | |
| Você decide | Deixar a critério do planejador/executor | |

| Option | Description | Selected |
|--------|-------------|----------|
| Documento único consolidado (ex: docs/auditoria-v1.8.md) | Inventário de rotas/componentes, gaps e baseline CWV no mesmo arquivo para consulta rápida | ✓ |
| Dois arquivos separados | Auditoria técnica em docs/auditoria-v1.8.md e baseline em docs/performance-baseline.md (facilita diff na Fase 51) | |
| Você decide | Escolher a estrutura mais prática para as Fases 46–52 | |

| Option | Description | Selected |
|--------|-------------|----------|
| Inventário completo com papel de cada item | Lista todas as rotas, componentes do board/chatbots, libs, env vars e pontos exatos de injeção para Fases 46–50 | ✓ |
| Resumo arquitetural focado apenas em gaps | Agrupa componentes por módulo sem listar arquivo por arquivo | |
| Você decide | Equilibrar completude com legibilidade | |

**User's choice:** Documento único consolidado em `docs/auditoria-v1.8.md` com inventário completo de rotas, componentes, libs, env vars e pontos de injeção.
**Notes:** Decisões D-01, D-02, D-03.

---

## Baseline de Core Web Vitals

| Option | Description | Selected |
|--------|-------------|----------|
| Produção (URL pública na Vercel via PageSpeed Insights) | Garante comparativo justo com dados reais de rede/CDN na Fase 51 | ✓ |
| Build de produção local (next build + next start via Lighthouse CLI) | Útil se não houver acesso à URL de produção ou se ela não estiver atualizada | |
| Ambos (PageSpeed Insights em produção + Lighthouse local) | Mais completo, porém exige mais tempo de coleta | |

| Option | Description | Selected |
|--------|-------------|----------|
| Apenas Home (/) em Mobile e Desktop | É a página principal de entrada e onde ficam board + chatbot | ✓ |
| Home (/) + /privacidade (Mobile e Desktop) | Cobre a página principal e a página que receberá mais texto/revisão na Fase 47 | |
| Todas as 4 rotas públicas (/, /privacidade, /doacoes, /termos-de-uso) | Cobertura total, porém mais demorado para recoletar na Fase 51 | |

| Option | Description | Selected |
|--------|-------------|----------|
| API do PageSpeed Insights (ou coleta manual assistida) + registrar explicitamente 'dados de campo indisponíveis (CrUX)' se não houver volume | Mantém metodologia 100% honesta | ✓ |
| Coletar apenas dados de laboratório via PSI/Lighthouse e exigir pausa para o usuário colar os números do PageSpeed Insights | Garante execução 100% pelo usuário no PSI web | |
| Você decide | Usar API PSI automática se disponível, com fallback para checkpoint humano caso bloqueado | |

**User's choice:** Produção (Vercel via PageSpeed Insights) na Home (`/`) Mobile e Desktop, via API PSI ou coleta manual assistida, registrando explicitamente "dados de campo indisponíveis (CrUX)" se não houver volume.
**Notes:** Decisões D-04, D-05, D-06.

---

## Decisão /vagas/[id] vs modal

| Option | Description | Selected |
|--------|-------------|----------|
| Recomendar criação de /vagas/[id] coexistindo com o modal na Home | Mantém a fluidez atual no board (clique abre modal) e cria URLs indexáveis com JobPosting e 404/410 para expiradas na Fase 50 | ✓ |
| Recomendar substituição do modal por /vagas/[id] | Clique no card navega direto para a página da vaga (muda o fluxo atual do board) | |
| Recomendar manter apenas o modal (sem /vagas/[id]) | Abre mão de Schema.org JobPosting e Google for Jobs na Fase 50 | |

| Option | Description | Selected |
|--------|-------------|----------|
| Padrão exato /vagas/[id] (sem slug) | Mais simples, imune a mudanças de título e alinhado literalmente ao SEOO-02 | ✓ |
| Padrão /vagas/[id]-[slug] com redirect canônico | Melhor para leitura humana da URL, mas exige tratamento de slug na Fase 50 | |
| Você decide | Avaliar na auditoria conforme o tipo de ID usado no backend (int vs UUID) | |

**User's choice:** Recomendar `/vagas/[id]` (sem slug) coexistindo com o modal `JobDetailDialog` na Home.
**Notes:** Decisões D-07, D-08.

---

## Profundidade no backend e features futuras

| Option | Description | Selected |
|--------|-------------|----------|
| Backend focado em contratos e SEO | Mapear apenas endpoints públicos, campos do Job (para JobPosting/parâmetros GA4), comportamento de expiradas (404/410) e endpoint do chatbot público/admin | ✓ |
| Auditoria completa de todo o backend | Mapear todos os routers, modelos, services, migrations e jobs agendados | |
| Apenas frontend | Focar só em Next.js, já que GTM/GA4/Consent rodam no cliente | |

| Option | Description | Selected |
|--------|-------------|----------|
| Verificar no código e marcar como N/A (não implementadas) para a Fase 48 | Não criar UI de compartilhar/favoritar só para gerar evento | ✓ |
| Documentar como gap a implementar antes da Fase 48 | Incluir sugestão de adicionar botões de share/favorite na Fase 48 | |
| Documentar apenas o estado real no código e decidir na Fase 48 | Deixar em aberto para o discuss-phase da Fase 48 | |

**User's choice:** Backend focado em contratos públicos/SEO/chatbots; verificar `job_share` e `job_favorite` no código e marcar como N/A para a Fase 48 se não existirem.
**Notes:** Decisões D-09, D-10.

---

## Claude's Discretion

- Organização interna de `docs/auditoria-v1.8.md` e estratégia de fallback entre API PSI e coleta manual assistida.

## Deferred Ideas

None — discussion stayed within phase scope.
