# Phase 48: Instrumentação Comportamental das Vagas e Pesquisas - Validation Strategy

**Created:** 2026-12-11
**Phase:** 48 (instrumenta-o-comportamental-das-vagas-e-pesquisas)
**Status:** Active

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Vitest 5.0.4 |
| Config file | `frontend/vitest.config.ts` |
| Quick run command | `npx vitest run frontend/lib/analytics/` |
| Full suite command | `npx vitest run` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| JOBS-01 | Eventos `job_view`, `job_search`, `filter_applied`, `job_apply_click`, `whatsapp_click`, `email_click`, `search_no_results` disparam nos momentos corretos | unit / integration | `npx vitest run frontend/lib/analytics/events.test.ts` | ❌ Wave 0 |
| JOBS-02 | Todos os eventos passam pela sanitização e enviam apenas parâmetros permitidos sem PII | unit | `npx vitest run frontend/lib/analytics/sanitizer.test.ts` | ✅ |
| JOBS-03 | `job_view` é deduplicado contra re-renders e `job_apply_click` é registrado como Key Event | unit / integration | `npx vitest run frontend/lib/analytics/viewDeduplication.test.ts` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `npx vitest run frontend/lib/analytics/`
- **Per wave merge:** `npx vitest run`
- **Phase gate:** Full suite green before `$gsd-verify-work`

### Wave 0 Gaps
- [ ] `frontend/lib/analytics/viewDeduplication.ts` & `viewDeduplication.test.ts` — Utilitário deduplicador para `job_view` e testes unitários.
- [ ] `frontend/lib/analytics/events.test.ts` — Testes cobrindo os disparos de busca, filtro e contato.
