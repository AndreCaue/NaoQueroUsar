# Phase 41: Admin Experience and Duplicate Detection - Context

**Gathered:** 2026-12-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 41 entrega o fechamento de experiência admin e detecção de duplicidades do milestone v1.7: tornar a revisão/admin mais clara para operar a extração assíncrona já existente e identificar possíveis vagas duplicadas antes de publicação, com revisão humana.

**Escopo desta fase (ROADMAP):** Admin Experience and Duplicate Detection — duplicate identification, editable workflow (fluxo de revisão/admin).  
**Nota de escopo:** o item "admin back button" mencionado no one-liner do roadmap já foi entregue na Fase 37 (NAV-01) e não é reaberto aqui.

**Requisitos alvo desta fase:**
- **ADM-AI-08** — Detecção de duplicidades: considerar cargo, empresa, cidade, contatos, descrição, salário, link candidatura, similaridade textual, período de publicação; determinístico para exatas e similaridade para possíveis; não depender exclusivamente da IA; apresentar possíveis duplicidades ao admin para revisão; não descartar automaticamente vagas semelhantes.
- **ADM-AI-09** — Experiência administrativa: admin visualiza contagens (identificadas, processadas, válidas, possíveis duplicidades, incompletas, campos que necessitam revisão, lotes com erros, progresso); permite edição individual, aprovação, rejeição e confirmação; preserva fluxo atual quando já satisfaz; não publica automaticamente informações ambíguas ou inválidas.

**Fora de escopo nesta fase:** busca conversacional do usuário (USR-AI-*), otimizações GROQ-* transversais, novo chatbot, merge automático de vagas, nova coluna de link de candidatura, reprocessamento em massa destrutivo, e qualquer reabertura de NAV-01 / fases 39-40.

</domain>

<decisions>
## Implementation Decisions

### Momento e escopo da detecção (ADM-AI-08)
- **D-01:** Detectar duplicidade no momento da extração ao salvar (não só na abertura da fila). A detecção DB-wide roda quando o lote/vaga é persistida no fluxo de extração, para o admin já ver o aviso na revisão.
- **D-02:** Comparar contra vagas `published` não expiradas + `pending` + `needs_review`. Ignorar `expired`, `invalid` e descartadas. Janela padrão de 30 dias (configurável por env). Base de tempo padrão: criação/publicação recente conforme campo existente mais confiável (definição exata fica a critério da implementação, mas deve respeitar a janela).
- **D-03:** Quando houver possível duplicata contra vaga existente no banco, **salvar como `needs_review`** com evidência (não descartar automaticamente). Isso cumpre ADM-AI-08 ("não automaticamente descartadas") e mantém consistência com D-05/D-16.
- **D-04:** A evidência persistida deve incluir IDs das candidatas, tipo (`exata`/`possível`), campos que bateram e score/motivo curto explicável. A duplicata óbvia dentro do mesmo texto continua seguindo D-15 da Fase 39 (sinalizada/descartada com motivo), sem comparação DB-wide.

### Como o admin resolve duplicatas
- **D-05:** UI de revisão: badge "Possível duplicata" + bloco expansível no item (ReviewQueue) com motivo, campos/score e resumo das candidatas (título, empresa, cidade, status, data) + link público quando a vaga candidata estiver publicada. Sem criar nova tela complexa.
- **D-06:** Manter ações atuais da fila: **Editar**, **Aprovar**, **Excluir**. Não adicionar "Ignorar duplicata", não adicionar merge. Aprovar/editar/excluir continuam sendo a decisão do admin; a evidência é informativa.
- **D-07:** Comparação prática para admin: resumo inline + link público (`/job/{id}`) quando publicado; para não publicada, mostrar status/identificação resumida. Não exigir modal de comparação lado a lado nesta fase.

### Critério exato vs similar (determinístico)
- **D-08:** **Duplicata exata** = título normalizado + cidade canônica + (telefone normalizado OU e-mail normalizado) batendo com candidata existente no escopo de D-02. Comparação determinística, usando normalizações já existentes quando possível.
- **D-09:** **Possível duplicata** = heurística determinística por pontuação, conservadora, com motivos/campos batidos explicáveis (ex.: contato igual + cidade; título muito parecido + cidade; empresa+cargo+cidade próximos). Sem IA para decidir duplicidade. Vagas semelhantes não são descartadas automaticamente.
- **D-10:** Usar apenas campos existentes no schema/fluxo atual: título, empresa, cidade, salário, `contact_email`, `contact_phone`, `activities/requirements/benefits` e metadados existentes. Não criar coluna nova para "link candidatura"; "descrição" é tratada pelos campos textuais existentes.
- **D-11:** Sensibilidade conservadora: preferir perder alguns duplicados a gerar falso positivo. O motivo exibido deve permitir decisão humana rápida.

### Painel e fluxo admin (ADM-AI-09)
- **D-12:** Resumo mínimo útil nos dois pontos: tela de paste/extração (job/lotes) e ReviewQueue. Reaproveitar contadores existentes (progresso, lotes, erros, salvas, descartadas, divergências) e adicionar visibilidade de duplicidades sinalizadas/incompletas onde couber; na revisão, mostrar contadores por status e sinalização de duplicata por item. Sem dashboard novo.
- **D-13:** Semântica de ações preservada: **Aprovar = confirmar/publicar** (somente quando válido). **Excluir = rejeitar/remover** da fila (hard delete atual). "Confirmação" é coberta pelo fluxo atual de aprovar/salvar edição; não criar status/workflow paralelo.
- **D-14:** Evidenciar `needs_review_reason`/motivos no card da fila de revisão, com destaque para duplicidade e campos faltantes. Edição individual continua no modal existente.
- **D-15:** Ações apenas individuais (sem seleção/aprovação/exclusão em lote). Preservar fluxo admin atual quando já satisfaz; não publicar automaticamente informação ambígua ou inválida.

### OpenCode's Discretion
- Formato exato de persistência da evidência de duplicidade (JSON em coluna, tabela auxiliar ou reaproveitamento de `needs_review_reason` + metadado), desde que rastreável e sem migração desnecessária arriscada.
- Fórmula/limiar exato da heurística de pontuação, desde que determinística, conservadora e explicável.
- Campo temporal usado na janela de 30 dias (`created_at`/`published_at`/outro existente) e indexação necessária para não degradar a extração.
- Texto pt-BR exato dos badges/motivos/contadores, mantendo clareza operacional.
- Como exibir contadores no paste/review sem poluir a UI mobile.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Escopo e produto
- `.planning/ROADMAP.md` — Phase 41 entry e fronteira com Phases 42-43 (não puxar busca conversacional).
- `.planning/REQUIREMENTS.md` §"ADM-AI-08" — contrato de detecção de duplicidades (campos considerados, determinístico + similaridade, revisão humana, sem descarte automático).
- `.planning/REQUIREMENTS.md` §"ADM-AI-09" — contrato de experiência admin (contadores, edição/aprovação/rejeição/confirmação, preservar fluxo, sem publicar ambíguo/inválido).
- `.planning/PROJECT.md` §"Core Value", §"Constraints" — pt-BR, admin único, stack FastAPI/Next.js, custo zero, sem login de candidato.
- `.planning/STATE.md` — contexto operacional recente (inconsistências históricas existem; usar roadmap/requirements como fonte de escopo).

### Decisões anteriores a preservar
- `.planning/phases/39-administrative-extraction-engine/39-CONTEXT.md` — D-01..D-16: job assíncrono por lotes, original preservado, D-15 same-input dedupe (sinalizar/descartar no mesmo texto, sem DB), D-16 ambíguo=>needs_review.
- `.planning/phases/40-structured-outputs-and-no-hallucination-policy/40-CONTEXT.md` — D-05/D-06/D-07/D-08/D-11/D-12: grounding, não persistir inferência como fato, ausente vs ambíguo, validação semântica centralizada, motivos agregados.

### Código de extração/revisão (pontos de mudança prováveis)
- `backend/app/services/extraction/extractor.py` — D-05/D-06/D-15 atuais, normalização de cidade, classificação needs_review/discard; ponto natural para sinal de duplicidade DB-wide.
- `backend/app/services/extraction/job_runner.py` — persistência incremental por lote/job e métricas; onde contadores de duplicidade podem ser agregados.
- `backend/app/models/extraction_job.py` — modelo de job/batch/discarded; avaliar se evidência de duplicidade entra aqui ou no job/vaga.
- `backend/app/models/job.py` — campos/status de vaga (`pending/needs_review/published/expired/invalid`), timestamps e campos comparáveis.
- `backend/app/crud/jobs.py` e `backend/app/api/v1/admin.py` — listagem/edição/aprovação/exclusão admin; contrato atual da ReviewQueue.
- `backend/app/schemas/extract.py` e `backend/app/schemas/job.py` — contratos de resposta para expor contadores/motivos/evidência ao frontend.

### UX admin existente
- `frontend/app/admin/paste/ExtractForm.tsx` — painel de extração/lotes/erros/progresso (ADM-AI-09 parcial já existe).
- `frontend/app/admin/review/ReviewQueue.tsx` — fila com abas pendentes/needs_review, approve/edit/delete, polling de status social.
- `frontend/app/admin/review/EditJobDialog.tsx` — edição individual e fluxos de salvar/aprovar.
- `frontend/lib/api.ts` — tipos/chamadas admin (`listAdminJobs`, `approveJob`, `updateJob`, `deleteJob`, status social).

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `ReviewQueue.tsx`: já tem abas `pending/needs_review`, contagens por aba, paginação, refresh e ações otimistas de aprovar/excluir — estender com badge/bloco de duplicidade e resumo mínimo.
- `EditJobDialog.tsx`: já suporta edição individual completa antes de aprovar; reaproveitar para correção de vagas marcadas por duplicidade/needs_review.
- `extractor.py`: já normaliza cidade/campos, aplica D-05/D-06 e D-15 (dedupe no mesmo texto); base para inserir checagem DB-wide conservadora sem quebrar regras existentes.
- `job_runner.py` + `extraction_job.py`: já persistem métricas por lote/job (saved/discarded/errors/progress); ponto natural para contadores de duplicidade.
- `admin.py`/`crud/jobs.py`: já implementam listagem, approve com bloqueios de prontidão social, update e hard delete.

### Established Patterns
- **Duplicata same-input já tratada (D-15):** `_dedupe_same_input_candidates` descarta com motivo "vaga duplicada no mesmo texto..." — não confundir com duplicata DB-wide de ADM-AI-08.
- **Ambíguo => needs_review, nunca inventar:** D-05/D-16/Phase 40 definem que incerteza vira revisão com motivo.
- **Admin-only JWT:** endpoints sob `/admin` usam `require_admin`; manter padrão.
- **Fluxo atual preservado:** ReviewQueue usa `pending` e `needs_review`; aprovação publica, exclusão remove. ADM-AI-09 pede preservar quando já satisfaz.

### Integration Points
- **Detecção:** serviço de extração/persistência (extractor/job_runner) consulta vagas existentes via CRUD/SQLAlchemy antes de criar job final.
- **Persistência de evidência:** modelo/schema de Job (ou estrutura adjacente) precisa carregar motivo/evidência para o frontend admin.
- **API admin list/detail:** `admin.py`/schemas devem expor campos necessários para badge/contadores sem vazar contato público.
- **ReviewQueue/ExtractForm:** renderizar contadores e evidência de duplicidade; manter UX mobile-first e pt-BR.

</code_context>

<specifics>
## Specific Ideas

- O usuário quer controle operacional claro: ver o que foi identificado/processado/válido/duplicado/incompleto e o que precisa revisão.
- Duplicidade DB-wide não deve repetir o comportamento de D-15: aqui o caso é "possível duplicata contra vagas existentes" e deve ir para revisão humana.
- "Confirmação" e "rejeição" devem ser mapeadas ao fluxo atual (aprovar/publicar e excluir hard delete), sem nova máquina de estados paralela.
- Sem botão novo de "ignorar duplicata" e sem merge nesta fase.

</specifics>

<deferred>
## Deferred Ideas

- Merge/mesclagem de vaga duplicada com vaga existente (não solicitado pelo requisito; maior risco).
- Status rastreável de "rejeitado" separado de hard delete (mudança de modelo/fluxo).
- Ação em lote na revisão (aprovar/excluir/confirmar múltiplos).
- Nova coluna estruturada para "link candidatura" (schema/migração/extração/UI).
- Modal de comparação lado a lado completa.

</deferred>

---
*Phase: 41-admin-experience-and-duplicate-detection*
*Context gathered: 2026-12-05*
