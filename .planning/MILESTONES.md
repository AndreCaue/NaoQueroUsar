# Milestones

## v1.7 Chatbot Revisão e Melhoria (Shipped: 2026-12-07)

**Phases completed:** 7 phases, 25 plans, 47 tasks

**Key accomplishments:**

- Verified foundational infra on mature EmpregaNoix codebase; applied safe dark-mode/env/index fixes without regressing v1.6 contracts.
- Async extraction job persistence foundation with batch/discarded-item audit tables and polling-safe API contracts for high-volume admin pastes
- Deterministic WhatsApp preprocessing and lossless protected-span chunking that produce a safe normalized LLM copy without mutating the original paste.
- Per-batch Groq extraction seam with conservative multi-city split, complement-merge guardrails, same-input dedupe, and cumulative cap warnings for admin job runners.
- Async admin extraction jobs with per-batch persisted processing, cancel/retry/stale-reclaim control, and D-15/D-16 discarded-item traceability exposed by polling endpoints.
- Admin paste flow now creates async extraction jobs, polls per-batch status, and supports cancel/retry with cap and discarded-item evidence visibility.
- D-14 complement batches now update the previously saved vacancy in place (with persisted target job_id context) instead of inserting duplicate merged jobs.
- DB-leased extraction runner with orphan-job status resume, safe persist-failure stop, and overlap-safe admin polling
- D-14 complement-merge fallbacks now degrade safely to manual-review rows (no NameError/crash) and DB-layer merge updates only missing fields without overwriting existing job data.
- Deterministic pt-BR salary canonicalization/ambiguity assessment plus conservative email validation in a pure extraction semantic module, with internal salary provenance on JobCandidate.
- Grounding-first extractor validation that canonicalizes evidenced salaries, cleans invalid contacts, preserves salary provenance, and flags zero-valid batches in pt-BR.
- Runner-enforced D-15/D-13 batch outcome contract: zero-valid batches finish OK with explicit pt-BR alert and no invented rows, while invalid-schema batches fail in isolation with actionable errors.
- Deterministic duplicate-evidence foundation with additive admin/extraction contracts and ADM-AI-08 unit coverage.
- Admin review and extraction screens now expose typed duplicate evidence, review reasons, and operational counters while keeping the existing individual approve/edit/delete flow.
- JSON-safe duplicate review evidence for real JSONB saves, plus Phase 41 scope reconciliation to the delivered duplicate-review workflow.
- Stateless multi-turn intent memory with deterministic delta merge and equivalence/relation/fuzzy hybrid job matching
- Leave-one-out relaxation diagnostics, deterministic pt-BR grounded responder, follow-up Q&A/comparisons over active published IDs, and additive `/public/chat-search` orchestration
- Tab-isolated `sessionStorage` memory, removable active filter chips (`×`) + `"Nova pesquisa"`, clickable relaxation chips with real counts, explicit zero-exact warnings, separated alternatives, structured 2–3 job comparison blocks, and compactly enriched `ChatResultItem` cards
- ADM-AI-04 fechado por evidência (Opção A): auditoria dos 8 grupos de atributos confirmou cobertura do núcleo no schema atual (fases 39/40) e lacunas restantes só como representação segura/decisão de produto, sem novas colunas.

---

## v1.1 EmpregaNoix (Shipped: 2026-11-15)

**Phases:** 7–13 (7 phases) | **Plans:** 21 | **Summaries:** 22  
**Git range:** recent milestone commits through `64034b0` (see repo history)  
**Audit:** `.planning/v1.1-MILESTONE-AUDIT.md` — **gaps_found** (accepted at completion)

**Delivered (with accepted gaps):** Continued v1.0 work under EmpregaNoix brand: contact reveal/anti-spam hardening, admin review flow completion and evidence backfill, lifecycle/trust/legal contract reconciliation, rebranding, and canonical host/deploy-ops alignment (contractual/mapped evidence).

**Key accomplishments:**

1. Hardened public contact reveal and anti-spam (server-side Turnstile-gated reveal, fail-closed/rate-limited paths) — Phase 7.
2. Completed admin review workflow and traceability/evidence backfill (JWT-protected login/queue, approve/edit/delete) — Phases 8 & 11.
3. Reconciled lifecycle/trust/legal contracts (DB-owned 14-day expiry, X-Cron-Secret-only `/admin/expire` per T-06-01, legal/report surfaces) — Phases 9 & 12.
4. Rebranded to EmpregaNoix and aligned canonical host/deploy/ops guidance with mapped evidence and handoff — Phases 10 & 13.
5. Closed audit-driven verification/traceability gaps where possible, with residual caveats explicitly documented.

**Known gaps / tech debt (accepted):**

- Unsatisfied reqs in audited scope: EXTR-10/11/12, PUBL-10/11/12/13/14, SRCH-10/11/12, UIUX-10/11/12.
- Partial/caveated reqs: ADMN-10/11/12, REVW-10/11/12, SECR-10/11/12, LIFE-10/11/12/13, TRST-11, BRND-04 (env-blocked DB tests, human/browser checks, ops handoff).
- Missing `11-VERIFICATION.md`; Phases 7–8 verifications `gaps_found`; Nyquist missing/partial.
- Canonical-host live smoke/provisioning execution pending (handoff); test DB reproducibility issues noted in audit.

**Archives:** [v1.1-ROADMAP.md](./milestones/v1.1-ROADMAP.md), [v1.1-REQUIREMENTS.md](./milestones/v1.1-REQUIREMENTS.md), [v1.1-MILESTONE-AUDIT.md](./milestones/v1.1-MILESTONE-AUDIT.md)

---

## v1.2 Integração com Facebook Pages (Shipped: 2026-11-17)

**Phases:** 14–18 (5 phases) | **Plans:** 16 | **Summaries:** 16  
**Git range:** `v1.1..HEAD` (`64034b0` baseline tag context not present locally as parent marker; 118 commits, 159 files changed in range)  
**Audit:** `.planning/v1.2-MILESTONE-AUDIT.md` — **not found** (completion proceeded anyway; gaps/handoffs accepted)

**Delivered (with known gaps/handoffs):** Implemented Facebook Pages integration foundation for approved jobs — secure social data/config, Meta OAuth/admin integrations, LLM/template social draft review/approval (site-first), async publishing worker with retry/idempotency/status/retry UI, and expanded tests/docs plus v1.1 gap-closure evidence artifacts.

**Key accomplishments:**

1. Built secure social foundation (migrations/models, Fernet token encryption, `SocialPublisher` contract, env/config docs) — Phase 14.
2. Delivered Meta OAuth connect/disconnect/status flow and admin Integrações UI with safe state handling — Phase 15.
3. Added social post draft generation/review/approval (LLM+fallback, edit/regenerate/schedule, site-first approve, policy/link handling) — Phase 16.
4. Implemented resilient async publishing pipeline (claim/lock, retry/backoff, idempotency, cron/status/retry APIs and admin visibility/actions) — Phase 17.
5. Produced automated coverage, operational docs/runbooks, and auditable gap-closure/handoff artifacts for social flow and v1.1 carry-over — Phase 18.

**Known gaps / deferred at close (accepted):**

- No `v1.2-MILESTONE-AUDIT.md`; `gsd-sdk audit-open` reported 11 open items at pre-flight (legacy verification/uat gaps and incomplete quick tasks).
- `PUB-01..PUB-08` remain unchecked/pending in archived v1.2 requirements traceability/body despite Phase 17 completion artifacts — traceability/evidence reconciliation required.
- `TEST-04`, `DOC-01`, `AUD-05` partial+handoff (real Meta dev/live execution, DB-backed reproducible runs, canonical browser/runtime smoke, and human verifications pending).
- Phase 16/17/18 verification contexts include `human_needed` items; runtime/canonical validations not fully executed in this environment.
- Carried v1.1 gaps/debt remain (EXTR/PUBL/SRCH/UIUX unsatisfied in audited scope, prior env/ops caveats).

**Archives:** [v1.2-ROADMAP.md](./milestones/v1.2-ROADMAP.md), [v1.2-REQUIREMENTS.md](./milestones/v1.2-REQUIREMENTS.md)

---

## v1.3 Chatbot Inteligente de Busca de Vagas (Shipped: 2026-11-22)

**Phases:** 19–25 (7 phases) | **Plans:** 19 completed | **Summaries:** 20
**Git range:** `v1.2..HEAD` (159 commits, 313 files changed, +28139/-31792)
**Audit:** `.planning/v1.3-MILESTONE-AUDIT.md` — **tech_debt** (17/17 requirements satisfied, 7/7 phases, no critical blockers; accepted residuals documented)

**Delivered:** Chatbot público de busca de vagas em linguagem natural (pt-BR) no board, sem login/fricção: extração de intenção estruturada e mapeamento determinístico seguro para busca existente, endpoint público `chat-search` resiliente com fallback/guardrails, UI de chat integrada ao fluxo canônico com interpretação transparente, e fechamento/hardening de auditoria com residuals explicitamente aceitos.

**Key accomplishments:**

1. Contrato de intenção pt-BR estrito + mapper determinístico server-authoritative (`q`, cidade whitelist SP/RJ/BH/Remoto, `sort`), com classificação aplicado/ignorado/aproximado e seam Groq isolado com fallback seguro — Phases 19, 24.
2. Endpoint público `POST /api/v1/public/chat-search` reutilizando `list_published`/`JobPublic` (sem contatos), com proteções (rate limit/tamanho/timeout), erros pt-BR seguros e fallback degradado controlado — Phase 20.
3. Chat drawer/modal mobile-first no board público, sem login, com interpretação transparente, resultados públicos, detalhe/reveal canônico preservado e apply-to-board via URL/filtros existentes — Phase 21.
4. Qualidade/hardening operacional: exemplos MVP validados/documentados, testes automatizados com LLM mockado, kill-switch/status/logging sem PII sensível e 22-SECURITY.md — Phase 22.
5. Fechamento de auditoria v1.3: reconciliação CL-01..CL-05, correções CR-01/WR-03/WR-01 viável, Nyquist/audit artifacts reconciliados e aceite formal CL-02 com residuals rastreáveis — Phases 23-25.

**Known gaps / deferred at close (accepted):**

- CL-02: `gsd-sdk query audit-open` pode reportar 4 quick tasks `[missing]` por heurística (u28/uik/krt/ttk) — aceite formal limitado a esses slugs, com evidência/justificativa; `261112-ttk` permanece PLAN-only deferred sem evidência de execução fabricada. Qualquer `[missing]` novo/inesperado bloqueia.
- D-14/WR-02: focus trap completo (Tab/Shift+Tab containment) no diálogo custom do chat — residual aceito explícito, não gap crítico aberto.
- Deferimentos runtime/browser/ambiente por item em UAT/verificação (sem execução fabricada); Nyquist parcial/desvio aceito em fases 21/22/23/25.
- Processo: `23-06-PLAN.md` e `23-07-PLAN.md` existem sem SUMMARYs (rascunhos stale de gap closure supersedidas pelas Phases 24/25) — dívida de processo documental.
- Carry-over fora do escopo v1.3: v1.2/v1.1 (PUB-01..08, TEST-04/DOC-01/AUD-05, EXTR/PUBL/SRCH/UIUX, smoke canônico/live, DB-backed test reproducibility).

**Archives:** [v1.3-ROADMAP.md](./milestones/v1.3-ROADMAP.md), [v1.3-REQUIREMENTS.md](./milestones/v1.3-REQUIREMENTS.md), [v1.3-MILESTONE-AUDIT.md](./milestones/v1.3-MILESTONE-AUDIT.md)

---

## v1.4 Polimento UX e Admin (Shipped: 2026-11-23)

**Phases:** 26–28 (3 phases) | **Plans:** 6 completed | **Tasks:** 16
**Git range:** `v1.3..HEAD` (66 commits, 180 files changed, +9258/-20815)
**Audit:** `.planning/v1.4-MILESTONE-AUDIT.md` — **tech_debt** (6/6 requirements satisfied, 3/3 phases, 4/4 E2E flows, no critical blockers; tech debt accepted)

**Delivered:** Polimento da experiência pública e do fluxo admin sem perder fricção zero: login admin dedicado com redirect seguro e entrada discreta na Política de Privacidade, controles por ambiente para anúncios/doações com fallback seguro, e home com filtro de cidades dinâmico + feedback visual de hover consistente.

**Key accomplishments:**

1. Login admin dedicado em `/admin/login` com Turnstile, sanitização de `next`, guard/logout/401 recovery alinhados e chrome admin oculto na rota de login — Phase 26 (ADMN-01).
2. Fluxo `/admin/paste` apenas de extração (sem login embutido), 401 handlers consistentes com return-to seguro e link discreto "Acesso administrativo" na Política de Privacidade — Phase 26 (ADMN-01, ADMN-02).
3. Controles por ambiente para anúncios (`NEXT_PUBLIC_ADS_ENABLED`) e doações (`NEXT_PUBLIC_DONATION_URL` validado http/https com fallback `/doacoes`), com gate central em `AdSlot` e verificação SSR env-aware — Phase 27 (ADS-01, DONA-01).
4. Contrato público `available_cities` derivado de vagas published/non-expired, independente de `q/city/sort`, exposto em `GET /api/v1/public/jobs` sem vazamento de contato — Phase 28 (CITY-01).
5. Home renderiza apenas chips de cidades ativas em ordem estável, com limpeza canônica de cidade obsoleta via redirect RSC — Phase 28 (CITY-01, UIUX-01).
6. `SortDropdown` acessível (listbox, teclado, Escape/outside click, foco retornado) e hover médio em cards/chips com linguagem visual accent sem layout shift — Phase 28 (UIUX-01).

**Known gaps / deferred at close (accepted):**

- Phase 26 human smoke pending: live Turnstile + backend browser login flow on `/admin/login` (`26-VERIFICATION.md` human_needed; code paths verified).
- Integration warning (ADMN-01 robustness): `frontend/app/admin/integracoes/IntegrationsClient.tsx` missing 401 handler to clear `nqu_admin_token` and redirect via `buildAdminLoginHref(path+search)`; other admin screens implement it.
- Nyquist PARTIAL in phases 26/27/28 (validation artifacts exist but not fully compliant; 27-TBD-06 manual-only browser smoke).
- Phase 28 frontmatter `human_needed` but human UIT acknowledged (2026-11-22, 5/5 passed, user confirmed proceed).
- Known deferred items at close: 7 (see STATE.md Deferred Items) — includes v1.3 CL-02 quick-task heuristic residuals and Phase 26/28 verification/UAT items.

**Archives:** [v1.4-ROADMAP.md](./milestones/v1.4-ROADMAP.md), [v1.4-REQUIREMENTS.md](./milestones/v1.4-REQUIREMENTS.md), [v1.4-MILESTONE-AUDIT.md](./milestones/v1.4-MILESTONE-AUDIT.md)

---

## v1.5 Integração Instagram na Revisão (Shipped: 2026-11-27)

**Phases:** 29–33 (5 phases) | **Plans:** 11 completed | **Tasks:** 27
**Git range:** `v1.4..HEAD` (111 commits, 161 files changed, +23804/-8922)
**Audit:** `.planning/milestones/v1.5-MILESTONE-AUDIT.md` — **tech_debt** (17/17 requirements satisfied, 5/5 phases, 17/17 integration, 4/4 E2E flows, no critical blockers; tech debt accepted)

**Delivered:** Publicação Instagram por vaga na revisão, desacoplada do Facebook e com segurança operacional: prontidão Meta/IG confirmável e base de mídia pública HTTPS com card fallback determinístico 1080x1350; seção Instagram no dialogue de revisão com toggle/legenda/validações/preview/status independente; pipeline Graph 2 passos assíncrono com isolamento FB/IG, reconciliação de ambiguidade sem retry cego, rate/content limit acionável e auditoria segura; hardening automatizado + runbook operacional com handoffs live explícitos.

**Key accomplishments:**

1. Prontidão Meta/IG aditiva no fluxo Meta existente, com persistência de readiness `ig-user-id`, contratos pt-BR seguros de status/verify e base de mídia (schemas/migration) — Phase 29 (META-01, META-02).
2. Card IG determinístico 1080x1350 com serving público HTTPS versionado, validação/proveniência IMAG-01 e UX admin de Integrações com estados acionáveis + documentação operacional META-03 — Phase 29 (IMAG-01..03, META-03).
3. Contratos de review IG por vaga (`publish_enabled`), legenda Template C determinística/editável com guards server-side isolados do Facebook, e UI de revisão com toggle readiness-gated, contador/validações, preview exato e status IG independente — Phase 30 (REVW-01..04).
4. Publisher Instagram Graph 2 passos com polling limitado, pipeline provider-aware FB/IG isolado, reconciliação segura de ambiguidade, rate/content limit sem retry storm e status/auditoria segura por plataforma — Phase 31 (PUBL-01..05).
5. Hardening pytest HARD-01 + gate de regressão Facebook green e runbook operacional Meta/IG/Facebook canônico separando evidência automatizada de handoffs live Meta — Phase 32 (HARD-01, HARD-02).
6. Reconciliação de auditoria/bookkeeping (REVW-01, 32-VERIFICATION/UAT, 31-VALIDATION, traceability) com evidência objetiva, sem execução fabricada — Phase 33.

**Known gaps / deferred at close (accepted):**

- Live Meta confirmations pending: IG readiness real em `/admin/integracoes`, reachability pública HTTPS da mídia pela Meta (`MEDIA_PUBLIC_BASE_URL`), e OAuth reconnect para escopos IG em conta previamente conectada.
- Nyquist PARTIAL/MISSING: fases 30/31/32 partial, 33 missing (advisory; não bloqueador).
- Phase 32 live Meta/App Review/roles/tasks/Advanced Access handoff remains by design; 32-HUMAN-UAT 4/4 recorded, no new live Meta execution in Phase 33.
- Known deferred items at close: 7 (see STATE.md Deferred Items) — includes v1.3 CL-02 quick-task heuristic residuals re-acknowledged and Phase 29/31 UAT/verification gaps.

**Archives:** [v1.5-ROADMAP.md](./milestones/v1.5-ROADMAP.md), [v1.5-REQUIREMENTS.md](./milestones/v1.5-REQUIREMENTS.md), [v1.5-MILESTONE-AUDIT.md](./milestones/v1.5-MILESTONE-AUDIT.md)

---

## v1.6 Ajustes Admin, Cidades e Social (Shipped: 2026-12-03)

**Phases:** 34–38 (5 phases) | **Plans:** 12 completed | **Tasks:** 18
**Git range:** (not specified)
**Audit:** `.planning/milestones/v1.6-MILESTONE-AUDIT.md` — **gaps_found** (accepted at completion)

**Delivered:** Polimento do fluxo administrativo e padronização de regras operacionais de cidades, salário e rascunhos sociais na extração/revisão. Botão "Voltar para Painel admin" em todas as telas admin: Colar vagas, Revisar vagas, Publicações no Facebook e Integrações; Whitelist de cidades restrita a Santa Bárbara d'Oeste, Americana, Sumaré e Nova Odessa (extração/filtro/validação/UI); vagas existentes fora da nova whitelist removidas pela opção mais simples; Preenchimento automático de rascunhos de postagem Facebook e Instagram ao extrair/criar vaga revisada, respeitando prontidão de cada plataforma (rascunho mantido; desabilitado com tag/indicador quando não pronto); Salário ausente preenchido com "A combinar" na extração de novas vagas e ao editar/salvar/revisar (sem backfill em vagas existentes).

**Key accomplishments:**

- Backend canonical contract switched to 4 regional cities with no silent coercion in extraction/intent/admin validation.
- Public/admin API, fixtures, seeds, and backend tests now enforce the 4-city regional contract with lenient public legacy-city handling and explicit pt-BR admin validation.
- 4-city frontend whitelist with fixed pt-BR city chips and URL parsing that ignores legacy/unknown city slugs without breaking the public board
- Deterministic Alembic cleanup removes all out-of-whitelist jobs across statuses with pre/post FK impact evidence and a DB-backed regression test preserving whitelisted rows.
- Chat composer quick suggestions and placeholder now present only the four supported regional cities in pt-BR, removing São Paulo/BH/Remoto presentation drift
- Auditable CITY-02 target-environment runbook added to cleanup evidence, with real execution still PENDENTE pending human operator capture
- Salary write-boundary normalization for admin and extraction paths so touched jobs persist `"A combinar"` when salary is missing, while preserving omitted and explicit non-empty values without backfill.
- Shared explicit "Voltar para Painel admin" link added above h1 on four admin screens with NAV-01 static contract coverage
- Auditable NAV-01 desktop/mobile smoke checklist created with targeted v1.6 regression sweep results, D-07 active-path drift scan, and explicit env-blocked backend schema findings

**Known gaps / accepted residuals:**

- Live Meta confirmations pending: IG readiness real em `/admin/integracoes`, reachability pública HTTPS da mídia pela Meta (`MEDIA_PUBLIC_BASE_URL`), e OAuth reconnect para escopos IG em conta previamente conectada.
- Nyquist PARTIAL/MISSING: fases 30/31/32 partial, 33 missing (advisory; não bloqueador).
- Phase 32 live Meta/App Review/roles/tasks/Advanced Access handoff remains by design; 32-HUMAN-UAT 4/4 recorded, no new live Meta execution in Phase 33.
- Known deferred items at close: 7 (see STATE.md Deferred Items) — includes v1.3 CL-02 quick-task heuristic residuals re-acknowledged and Phase 29/31 UAT/verification gaps.

**Archives:** [v1.6-ROADMAP.md](./milestones/v1.6-ROADMAP.md), [v1.6-REQUIREMENTS.md](./milestones/v1.6-REQUIREMENTS.md), [v1.6-MILESTONE-AUDIT.md](./milestones/v1.6-MILESTONE-AUDIT.md)

---

## v1.7 Chatbot Revisão e Melhoria (Shipped: 2026-12-06)

**Phases:** 39–44 (6 phases) | **Plans:** 23 | **Tasks:** 47
**Git range:** `4f2ace0..HEAD` (129 commits, 190 files changed, +31,534/-1,458; 2026-12-03 → 2026-12-06)
**Audit:** `.planning/milestones/v1.7-MILESTONE-AUDIT.md` — **gaps_found** (accepted at completion; 13/18 in-scope requirements satisfied, 5 partial)

**Delivered (with accepted gaps):** Overhauled both administrative extraction and public conversational search chatbots on the free Groq tier — async chunked WhatsApp extraction without character limits, grounding-first structured outputs and pt-BR salary/contact normalization, deterministic duplicate evidence in admin review, two-bucket ranked NL search, stateless multi-turn intent memory with leave-one-out relaxation diagnostics and follow-up Q&A/comparisons, plus evidence-backed ADM-AI-04 schema ownership audit.

**Key accomplishments:**

1. **Async WhatsApp Extraction Engine (Phase 39):** Removed character limits with lossless protected-span chunking, deterministic preprocessing, DB-leased per-batch processing, cancel/retry/stale-reclaim controls, and safe in-place D-14 complement merges.
2. **Structured Outputs & Grounding Policy (Phase 40):** Enforced strict JSON schema validation, deterministic pt-BR salary canonicalization with provenance, conservative contact cleaning, and zero-valid/invalid-schema batch isolation.
3. **Admin Duplicate Detection & Review UX (Phase 41):** Added deterministic duplicate-evidence matching, typed review reasons, and operational counters without breaking the existing individual approve/edit/delete workflow.
4. **Two-Bucket Conversational Search (Phase 42):** Built NL intent extraction/mapping and deterministic two-bucket (`exact` + `approximate`) ranked DB search with pt-BR match explanations.
5. **Conversational Memory, Relaxation & Comparisons (Phase 43):** Implemented stateless multi-turn delta memory (`sessionStorage` tab-isolated), removable filter chips, leave-one-out relaxation counts, grounded zero-exact warnings, and structured 2–3 job comparisons.
6. **ADM-AI-04 Schema Ownership Audit (Phase 44):** Closed ADM-AI-04 by objective evidence across 8 attribute groups using existing schema and safe representations without adding columns.

**Known gaps / accepted residuals:**

- `ADM-AI-04`, `USR-AI-01`, `USR-AI-02`, `USR-AI-03`, `USR-AI-05` marked partial in audit (`SUMMARY.md` `requirements-completed` frontmatter omitted; `REQUIREMENTS.md` checkboxes for `USR-AI-01..09` left `[ ] Pending` at close).
- Integration gap: `backend/app/api/v1/extract.py` (`_serialize_job`) omits `duplicate_flagged_count`, so `ExtractForm.tsx` always renders `Duplicatas sinalizadas: 0`.
- Test suite drift: 13 legacy Phase 41/42 tests in `backend/tests/test_chat_search_api.py` fail after Phase 43 `extract_and_merge_intent` / response contract changes; 21 live-Postgres DB-backed tests skipped locally.
- Unmapped v1.7 backlog requirements (`GROQ-01..05`, `INT-AI-01..03`, `SEC-01`, `OBS-01`, `TST-01`) remain outside v1.7 audited scope for future milestone planning.
- Nyquist non-compliant (41 compliant; 39/40/42/43 partial; 44 missing) and Phase 39/41 tech debt items documented in audit.
- Known deferred items at close: 6 (see `STATE.md` Deferred Items) — Phase 01 `01-VERIFICATION.md [human_needed]` and 5 legacy quick tasks (`261110-u28`, `261110-uik`, `261111-krt`, `261112-ttk`, `261203-igy`).

**Archives:** [v1.7-ROADMAP.md](./milestones/v1.7-ROADMAP.md), [v1.7-REQUIREMENTS.md](./milestones/v1.7-REQUIREMENTS.md), [v1.7-MILESTONE-AUDIT.md](./milestones/v1.7-MILESTONE-AUDIT.md), [v1.7-phases/](./milestones/v1.7-phases/)

---

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 19. Contrato de intenção e mapeamento seguro | v1.3 | 2/2 | Complete | 2026-11-17 |
| 20. API pública de chat-search resiliente | v1.3 | 2/2 | Complete | 2026-11-18 |
| 21. Interface de chat e integração no board | v1.3 | 2/2 | Complete | 2026-11-18 |
| 22. Qualidade, hardening e validação operacional | v1.3 | 3/3 | Complete | 2026-11-18 |
| 23. Fechamento de débitos de auditoria e validação v1.3 | v1.3 | 5/5 | Complete | 2026-11-20 |
| 24. Corrigir conflito crítico de cidade e resíduos de review | v1.3 | 3/3 | Complete | 2026-11-22 |
| 25. Reconciliar gates de fechamento e revalidar auditoria v1.3 | v1.3 | 2/2 | Complete | 2026-11-22 |
| 26. Acesso Admin Dedicado | v1.4 | 2/2 | Complete | 2026-11-22 |
| 27. Controles por Ambiente | v1.4 | 1/1 | Complete | 2026-11-22 |
| 28. Polimento UX da Home | v1.4 | 3/3 | Complete | 2026-11-23 |
| 29. Meta/IG Readiness & Media Foundation | v1.5 | 3/3 | Complete | 2026-11-23 |
| 30. Instagram Review Experience | v1.5 | 3/3 | Complete | 2026-11-25 |
| 31. Independent Publish Pipeline | v1.5 | 2/2 | Complete | 2026-11-25 |
| 32. Hardening, Regression & Operations | v1.5 | 2/2 | Complete | 2026-11-26 |
| 33. v1.5 Verification & Traceability Reconciliation | v1.5 | 1/1 | Complete | 2026-11-27 |
| 34. City Contract, Cleanup, and Compatibility | v1.6 | 4/4 | Complete | 2026-11-29 |
| 35. Salary Default Normalization | v1.6 | 1/1 | Complete | 2026-11-29 |
| 36. Social Draft Auto-Prefill and Readiness UX | v1.6 | 5/5 | Complete | 2026-11-30 |
| 37. Admin Navigation Polish and Regression Sweep | v1.6 | 2/2 | Complete | 2026-12-02 |
| 38. CITY-02 Cleanup Evidence & Operational Closure | v1.6 | 2/2 | Complete | 2026-12-03 |
| 39. Administrative Extraction Engine | v1.7 | 5/5 | Pending | — |
| 40. Structured Outputs and No-Hallucination Policy | v1.7 | 3/3 | Pending | — |
| 41. Admin Experience and Duplicate Detection | v1.7 | 4/4 | Pending | — |
| 42. User Conversational Search Fundamental | v1.7 | 4/4 | Pending | — |
| 43. Search Enhancement, Memory & No-Results | v1.7 | 4/4 | Pending | — |
