# Phase 35: Salary Default Normalization - Context

**Gathered:** 2026-11-29
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 35 garante que vagas novas ou tocadas nunca persistam salário ausente: normalizar para `"A combinar"` nos limites de escrita, sem mutar vagas legadas não tocadas. Esta fase cobre **SALR-01** e **SALR-02**; não inclui backfill de dados existentes, mudanças de contrato de cidades (Phase 34), auto-prefill de drafts sociais (Phase 36) nem navegação admin (Phase 37).

</domain>

<decisions>
## Implementation Decisions

### Semântica de atualização parcial (admin PUT/update)
- **D-01:** `salary` omitido no payload de `PUT /admin/jobs/{id}` (campo ausente via `exclude_unset`) **não muta** o valor atual no banco.
- **D-02:** `salary` enviado explicitamente como `null`, `""` ou string somente com espaços em branco **normaliza para `"A combinar"`** em escritas tocadas.
- **D-03:** O admin **não pode limpar** salário para `null` em vaga tocada; ação de limpar resulta em `"A combinar"`.
- **D-04:** Valor de `salary` explícito não vazio com espaços nas bordas deve receber **trim** e preservar o conteúdo significativo. (Decisão do usuário: preferir trim em vez de preservar whitespace sujo; compatível com SALR-02 ao preservar o valor informado.)

### Revisar/aprovar sem edição
- **D-05:** `PATCH /admin/jobs/{id}/approve` sem edição de campos: se `salary` estiver `null`/vazio/só espaços, **normalizar para `"A combinar"`** durante a ação de revisão/aprovação.
- **D-06:** Se `salary` já for explícito não vazio no approve sem edição, **preservar como está** (sem mutação/trim desnecessário).
- **D-07:** Boundaries de normalização em fluxos admin atuais: **`PUT /admin/jobs/{id}`** e **`PATCH /admin/jobs/{id}/approve`**. Novos endpoints de escrita de Job devem seguir a mesma regra de normalização.

### Legado não tocado na UI
- **D-08:** Sem backfill em DB. Vagas legadas não tocadas com `salary` null/vazio continuam com estado armazenado atual; UI pública (cards/detalhe/chat) e UI admin (fila/revisão/detalhes) **mantêm comportamento atual** (ocultar/não mostrar salário ou vazio), sem fallback de apresentação.
- **D-09:** Qualquer fallback visual `"A combinar"` seria apenas apresentação e **nunca deve persistir** no banco automaticamente; respeitar "sem backfill em vagas existentes não tocadas".
- **D-10:** No diálogo de edição admin, ao abrir vaga legada com `salary` null, o campo vem **vazio**. Se o admin salvar sem preencher, a escrita normaliza para `"A combinar"` conforme SALR-02.

### OpenCode's Discretion
- Forma exata de centralizar a normalização (helper/schema/service/crud) desde que aplicada nos boundaries definidos e coberta por testes.
- Mensagem/shape de erro interno não visível ao usuário, desde que comportamento externo permaneça claro e compatível.
- Estratégia de testes (unitários de schema/extractor/crud + integração API) e organização de fixtures.
- Se normalização em approve deve ocorrer por helper compartilhado com update/extraction, desde que não crie mutações fora do escopo.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Escopo e requisitos da fase
- `.planning/ROADMAP.md` §"Phase 35: Salary Default Normalization" — Goal, success criteria, dependency on Phase 34, research flags (`exclude_unset`, write-boundary only, no backfill).
- `.planning/REQUIREMENTS.md` §"SALR-01", §"SALR-02" — Requisitos travados de normalização em extração e edição/salvar/revisar.
- `.planning/PROJECT.md` — Core value, constraints, stack, operação admin-only.
- `.planning/STATE.md` §"Roadmap Flags (v1.6) / Phase 35" — Semântica `exclude_unset`; normalizar apenas em boundaries de escrita; sem backfill.

### Decisões prévias relacionadas
- `.planning/phases/34-city-contract-cleanup-and-compatibility/34-CONTEXT.md` — Padrões de contrato determinístico, sem coerção silenciosa, evidência/testes de paridade (referência de disciplina, não escopo de cidade).

### Contrato e escrita de dados (backend)
- `backend/app/schemas/job.py` — `JobUpdate.salary` atual (`str | None`, `max_length=80`, sem normalizador), validações/`exclude_unset` parcial.
- `backend/app/crud/jobs.py` — `update_job` (`model_dump(exclude_unset=True)`), `bulk_create_pending` (persiste `salary=row.get("salary")`), `approve_job` (toca status/`expires_at`).
- `backend/app/models/job.py` — `Job.salary` nullable `String(80)`.
- `backend/app/api/v1/admin.py` — `PUT /admin/jobs/{id}` e `PATCH /admin/jobs/{id}/approve` (boundaries de revisão/admin).
- `backend/app/api/v1/extract.py` — Montagem de rows de extração antes de `bulk_create_pending`.
- `backend/app/services/extraction/extractor.py` — Extração/clip de `salary`; ponto candidato para normalização SALR-01.
- `backend/app/services/extraction/schema.py` — Schema de extração aceita `salary` null/string.

### Exibição/UI (comportamento legado)
- `frontend/lib/api.ts` — Tipos `JobPublic`/`JobAdmin` com `salary: string | null`.
- `frontend/components/public/JobCard.tsx` — Oculta linha de salário quando ausente.
- `frontend/components/public/JobDetailDialog.tsx` — Oculta seção de salário quando ausente.
- `frontend/components/public/chat/ChatResultItem.tsx` — Oculta salário quando ausente.
- `frontend/components/admin/review/ReviewRow.tsx` — Exibe salário apenas quando presente.
- `frontend/components/admin/review/EditJobDialog.tsx` — Campo `salary` inicializa vazio para null; submit envia `trim() || null`.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/schemas/job.py` (`JobUpdate`): já centraliza validação/normalização de campos admin; extensão natural para normalização de `salary` em updates.
- `backend/app/crud/jobs.py`: `update_job` já usa `exclude_unset=True`; `approve_job` é ponto único de aprovação/publicação.
- `backend/app/services/extraction/extractor.py`: já normaliza/clipa campos e produz `needs_review_reasons`; ponto natural para SALR-01 no pipeline de extração.
- `frontend/components/admin/review/EditJobDialog.tsx`: já trata `salary` como string opcional no form e envia `trim() || null`; comportamento de UI legado vazio já existe.

### Established Patterns
- **Write boundaries explícitos:** regras de negócio críticas são aplicadas em pontos de escrita/validação, não por backfill implícito.
- **Sem coerção silenciosa/inconsistente:** Phase 34 reforçou contrato determinístico e testes de paridade; normalização de salário deve ser igualmente explícita e testável.
- **Partial update com `exclude_unset`:** updates admin não devem sobrescrever campos omitidos.
- **UI reflete estado armazenado:** frontend já oculta salário ausente em superfícies públicas/admin.

### Integration Points
- **Extração → persistência:** `api/v1/extract.py` + `services/extraction/extractor.py` + `crud.bulk_create_pending`.
- **Admin edit/save:** `api/v1/admin.py` PUT update + `schemas/job.py` + `crud.update_job`.
- **Admin review/approve:** `api/v1/admin.py` approve + `crud.approve_job` (e possivelmente helper compartilhado de normalização).
- **Frontend admin/public:** tipos em `frontend/lib/api.ts` e componentes de exibição/edição de salário.

</code_context>

<specifics>
## Specific Ideas

- Manter consistência com o requisito textual SALR-02, mas com decisão explícita de **trim** para valores não vazios com espaços externos.
- "Revisar" em SALR-02 foi interpretado pelo usuário como incluindo approve no fluxo admin atual; evitar ampliar para mutações não relacionadas.
- Não criar fallback visual que pareça dado persistido; legados permanecem visualmente ausentes até serem tocados.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 35-salary-default-normalization*
*Context gathered: 2026-11-29*