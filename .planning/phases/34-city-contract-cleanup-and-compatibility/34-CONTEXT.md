# Phase 34: City Contract, Cleanup, and Compatibility - Context

**Gathered:** 2026-11-29
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 34 entrega o novo contrato de cidades da v1.6: whitelist restrita a `Santa Bárbara d'Oeste`, `Americana`, `Sumaré`, `Nova Odessa` em toda a stack, com limpeza determinística e auditável de vagas fora da whitelist e feedback pt-BR claro sem coerção silenciosa. Esta fase cobre CITY-01, CITY-02 e CITY-03; não inclui normalização de salário (Phase 35), auto-prefill de drafts sociais (Phase 36) nem navegação admin (Phase 37).

</domain>

<decisions>
## Implementation Decisions

### Cleanup e evidência
- **D-01:** Executar a limpeza via **migração Alembic de dados** em `backend/alembic/versions` usando `op.execute` determinístico. A migration é versionada em git e roda no fluxo normal de deploy.
- **D-02:** Registrar evidência auditável em dois lugares: (1) artefato versionado `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md` com contagens pré/pós por cidade, por status e impacto social; (2) saída/log no `upgrade` da migration com as mesmas contagens/resumo.
- **D-03:** Aceitar cascata FK como caminho mais simples e documentar. Antes do delete, inventariar impacto em `social_posts` e `social_media_assets` (e logs dependentes por cascata de `social_posts`). Não preservar histórico social das vagas removidas; registrar o impacto na evidência.
- **D-04:** Remover vagas fora da whitelist em **todos os status** (`published`, `pending`, `needs_review`, `invalid`). A base inteira deve ficar consistente com o contrato de cidades.

### Remoto e semântica
- **D-05:** Na extração, entradas `Remoto/home office/trabalho remoto` (ou equivalentes óbvios) **não são mapeadas** para cidade válida. Quando a vaga tiver título+contato, marcar como `needs_review` com motivo pt-BR **específico** indicando que Remoto está fora da whitelist regional; sem coerção silenciosa.
- **D-06:** No intent/chat, pedidos de vaga remota **não** aplicam filtro de cidade. Tratar `remoto/home office/trabalho remoto` como aproximação textual em `q` quando útil, com status/limitação claros (não aplicado como cidade, fora da whitelist suportada).
- **D-07:** Copy de guidance/limitações do chat e mensagens de UI relacionadas ao contrato de cidade devem listar **apenas** as 4 cidades suportadas e explicitar que Remoto não está na cobertura regional atual.
- **D-08:** Jobs existentes com `city='Remoto'` estão fora da whitelist e entram no cleanup CITY-02. Inventariar contagem de `Remoto` separadamente na evidência pré/pós.

### Normalização e aliases
- **D-09:** Normalização permissiva apenas para variantes **óbvias e seguras** das 4 cidades canônicas: sem acento, caixa diferente, apóstrofo ASCII/Unicode, `d Oeste/doeste/d'oeste`, e espaços extras. Não aceitar abreviações ambíguas por padrão.
- **D-10:** Para `Santa Bárbara d'Oeste`, usar lista explícita segura de variantes; **não incluir `SBO` por padrão**. A tabela de aliases deve ser explícita, testada e documentada no código/testes.
- **D-11:** Evitar drift de contrato com fonte canônica + adapters testados: `backend/app/services/cities.py` como autoridade backend; `extractor`, frontend, intent/chat e schemas alinhados por adapters/tabelas com testes de paridade. Duplicação pequena é aceitável apenas com teste guardando.
- **D-12:** Input quase correspondente, ambíguo ou fora da whitelist **nunca** é mapeado automaticamente. Extração: `needs_review` com motivo claro. Admin/schema: erro de validação pt-BR claro. Intent/chat: ignorado/não aplicado com status claro. Preserva CITY-03.

### Filtro e compatibilidade
- **D-13:** Filtro público de cidades (home) mostra **sempre as 4 cidades** da whitelist, em ordem fixa, independentemente de haver vagas ativas no momento.
- **D-14:** URLs antigas com `city=sao-paulo|rio-de-janeiro|belo-horizonte|remoto` (ou equivalentes desconhecidos) são tratadas como cidade desconhecida: **ignorar filtro, responder 200, sem 400**. Não aplicar filtro.
- **D-15:** Ordem de exibição das 4 cidades em UI/filtros: **alfabética pt-BR** — `Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré`. Aplicar de forma consistente em público e admin.
- **D-16:** Filtro de cidade no admin (revisão/fila/listagens relevantes) segue o **mesmo contrato, fonte canônica e ordem** do público.

### OpenCode's Discretion
- Redação exata das mensagens pt-BR (desde que claras, acionáveis e sem coerção).
- Formato interno do inventário na migration (SQL/estrutura), desde que gere evidência pré/pós auditável.
- Forma de estruturar testes de paridade (unit/integration) e organização de fixtures, desde que cubram as 4 cidades e rejeição/ausência das antigas.
- Detalhes de implementação do adapter entre `cities.py` e `extractor.py` (import direto, tabela derivada ou duplicação guardada por teste).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and requirements
- `.planning/ROADMAP.md` §"Phase 34: City Contract, Cleanup, and Compatibility" — Goal, success criteria, dependency, research flags.
- `.planning/REQUIREMENTS.md` §"v1.6 Requirements / Cidades" — CITY-01, CITY-02, CITY-03 (locked).
- `.planning/PROJECT.md` — Core value, v1.6 scope, constraints, key decisions; out-of-scope: no whitelist configurável por UI, no remapeamento automático de cidades antigas.
- `.planning/STATE.md` §"Roadmap Flags (v1.6) / Phase 34" — FK audit, pre-count/export evidence, deterministic migration, city-contract checklist, no silent coercion.

### Prior research (context, not new scope)
- `.planning/research/SUMMARY.md` — v1.6 stack/architecture/pitfall synthesis; Phase 1 recommendations.
- `.planning/research/PITFALLS.md` — Pitfalls 1-3,7 relevant to Phase 34 (destructive cleanup cascades, whitelist drift, alias normalization, admin nav handled in Phase 37).
- `.planning/research/ARCHITECTURE.md` — Component boundaries and city contract integration points.

### Current city contract implementation (must be updated consistently)
- `backend/app/services/cities.py` — Canonical backend whitelist/aliases/slug/order; `resolve_city`, `canonical_to_slug`, `resolve_sort`.
- `backend/app/services/extraction/extractor.py` — `ALLOWED_CITIES`, `CITY_MAP`, `normalize_city`, `_process_row` city grounding/needs_review reasons.
- `backend/app/schemas/job.py` — `JobUpdate` city validation via `resolve_city`; admin/public schemas.
- `frontend/lib/cities.ts` — `CitySlug`, `CITY_OPTIONS`, `cityLabel`, `cityBySlug`, `resolveCitySlugFromText`, aliases.
- `backend/app/services/intent/mapper.py` — `_RAW_TEXT_CITY_PATTERNS`, `_resolve_city_safe`, whitelist conflict handling, work_mode remoto mapping, city status reasons.
- `backend/app/services/intent/schema.py` — Intent contract field/status shapes (city field semantics remain).
- `backend/app/api/v1/public.py` — Chat guidance copy listing supported cities; `resolve_city`/`resolve_sort` usage in public list/chat.
- `backend/app/api/v1/admin.py` — Admin city filter/validation surfaces (verify during planning).
- `backend/app/crud/jobs.py` — `list_active_cities`, published/admin filters, any city-dependent queries.

### Data model / cleanup safety
- `backend/app/models/job.py` — `Job.city` required String(80); status/expiry/indexes.
- `backend/app/models/social_post.py` — `job_id` FK `ondelete="CASCADE"` (cleanup impact).
- `backend/app/models/social_media_asset.py` — `job_id` FK `ondelete="CASCADE"` (cleanup impact).
- `backend/alembic/versions/0004_social_foundation.py` — `social_posts.job_id` cascade reference.
- `backend/alembic/versions/0006_ig_readiness_media_foundation.py` — `social_media_assets.job_id` cascade reference.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/services/cities.py`: centralized city resolve/slug/order helpers already used by public/admin routes — extend/replace as canonical authority for the 4 new cities.
- `frontend/lib/cities.ts`: single frontend city map with fold/alias resolution — update to 4-city contract and keep helper API stable where possible.
- `backend/app/services/extraction/extractor.py`: existing `normalize_city`, grounding, and `needs_review` classification flow — adapt city table/reasons without changing the D-05 discard/needs_review contract.
- `backend/app/services/intent/mapper.py`: deterministic whitelist/alias/conflict handling and per-field status reasons — update patterns and messages to 4-city contract; keep server-authoritative mapping behavior.

### Established Patterns
- **Canonical DB value + slug/label adapters:** DB stores canonical accented city; API/URL use slugs; UI renders labels. Preserve this pattern for the 4 new cities.
- **No silent coercion:** out-of-whitelist/ambiguous city becomes needs_review or clear validation/ignored status, never remapped to a valid city.
- **Deterministic, auditable ops:** destructive changes should be reproducible and evidenced (migration/script evidence pattern from research).
- **Provider-independent safety:** cleanup cascades affect social artifacts; document impact explicitly rather than hiding it.

### Integration Points
- **Extraction pipeline:** `extractor.py` + extraction schema/tests/fixtures; city normalization and needs_review reason for Remoto/out-of-whitelist.
- **Admin review/edit:** `JobUpdate` validation, review filters/dialogs, and any city dropdowns/chips.
- **Public board/chat:** `public.py` list filters and chat guidance; `frontend/components/public/*` and filter chips/options.
- **Intent/chat:** `mapper.py` raw-text patterns, alias map, conflict logic, and supported-city guidance.
- **Database migration:** new Alembic data migration for cleanup + evidence capture; verify FK dependents before delete.

</code_context>

<specifics>
## Specific Ideas

- Cleanup evidence file should be easy to audit in-repo: `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md`.
- UI/filter order fixed as pt-BR alphabetical: `Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré`.
- Remoto must be treated as removed from regional coverage: explicit in extraction reason/copy, not silently converted.

</specifics>

<deferred>
## Deferred Ideas

- **ADM2-01 / CITY2-01:** whitelist de cidades configurável por admin e remapeamento/migração assistida de cidades antigas — v2 por escopo/risco (já fora de escopo em REQUIREMENTS.md).
- **Salary normalization (`"A combinar"`)** — Phase 35 (SALR-01/SALR-02).
- **Social draft auto-prefill/readiness UX** — Phase 36 (SOCL-01/02/03).
- **Admin back-to-panel navigation polish** — Phase 37 (NAV-01).

</deferred>

---

*Phase: 34-city-contract-cleanup-and-compatibility*
*Context gathered: 2026-11-29*
