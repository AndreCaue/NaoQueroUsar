# Requirements: EmpregaNoix

**Defined:** 2026-11-29
**Core Value:** Qualquer pessoa encontra uma vaga e o contato para se candidatar em segundos — sem cadastro, sem login, sem fricção.

## v1.6 Requirements

Requirements for milestone v1.6: Ajustes Admin, Cidades e Social. Each maps to roadmap phases.

### Admin Navigation

- [x] **NAV-01**: Admin vê botão/link “Voltar para Painel admin” apontando para `/admin` nas telas `/admin/paste`, `/admin/review`, `/admin/social-posts` e `/admin/integracoes`, com rótulo claro e acessibilidade de teclado/foco visível (sem `router.back()`).

### Cidades

- [x] **CITY-01**: Whitelist de cidades restrita a `Santa Bárbara d'Oeste`, `Americana`, `Sumaré`, `Nova Odessa` em toda a stack (canônico backend, extração/normalização, validação admin/schemas, opções/filtros frontend, intent/chat e testes/fixtures afetados).
- [x] **CITY-02**: Vagas existentes fora da nova whitelist são removidas pelo caminho mais simples e seguro (operação determinística, com awareness de FKs/cascatas), com evidência auditável de contagem/critério.
- [x] **CITY-03**: Cidade fora da whitelist não é coercida silenciosamente; extração/admin retorna estado de revisão/erro de validação claro em pt-BR conforme o fluxo.

### Salário

- [x] **SALR-01**: Na extração de novas vagas, salário ausente/vazio/em branco é normalizado para `"A combinar"`.
- [x] **SALR-02**: Ao editar/salvar/revisar vaga no admin, salário ausente/vazio/em branco é normalizado para `"A combinar"`; valores explícitos não vazios são preservados; sem backfill em vagas existentes não tocadas.

### Social Drafts

- [x] **SOCL-01**: Ao extrair vaga e ao criar/salvar vaga revisada no fluxo admin, o sistema preenche automaticamente rascunhos Facebook e Instagram de forma best-effort e idempotente, sem bloquear a operação principal.
- [x] **SOCL-02**: O prefill respeita prontidão por plataforma: rascunho é mantido, mas publicação/ação fica desabilitada com tag/indicador pt-BR claro quando a plataforma não estiver pronta; Facebook e Instagram permanecem independentes.
- [x] **SOCL-03**: Auto-fill nunca publica automaticamente, nunca dispara dispatch e não sobrescreve rascunho editado/congelado/publicado sem ação explícita do admin.

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Administração / Cidades

- **ADM2-01**: Whitelist de cidades configurável pelo admin sem mudança de código.
- **CITY2-01**: UI de remapeamento/migração assistida de cidades antigas para novas.

### Social

- **SOCL2-01**: Política configurável de regeneração automática de drafts sociais.
- **SOCL2-02**: Auto-publicação quando plataforma ficar pronta (rejeitado por segurança/review-first; só reconsiderar com controles explícitos).

## Out of Scope

| Feature | Reason |
|---------|--------|
| Backfill de salário em vagas existentes | Decisão explícita v1.6: normalizar apenas em extração nova e edição/salvamento/revisão tocada |
| Auto-publicar drafts sociais ao preencher/ficar pronto | Viola segurança review-first; auto-fill é conveniência, publicação continua explícita |
| Sobrescrever drafts sociais editados pelo admin | Destrói curadoria manual; auto-fill deve ser idempotente e não destrutivo |
| Whitelist de cidades configurável por UI | Escopo fixo regional nesta milestone; adiciona governança/complexidade desnecessária |
| Remapeamento automático de cidades antigas para as 4 novas | Novo conjunto geográfico não é renomeação direta; risco de mapeamento errado; usuário aprovou remoção pelo caminho mais simples |
| Probing live da Meta/Graph durante extração para decidir prefill | Adiciona latência/custo/acoplamento; usar prontidão persistida |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| NAV-01 | Phase 37 | Complete |
| CITY-01 | Phase 34 | Complete |
| CITY-02 | Phase 38 | Complete |
| CITY-03 | Phase 34 | Complete |
| SALR-01 | Phase 35 | Complete |
| SALR-02 | Phase 35 | Complete |
| SOCL-01 | Phase 36 | Complete |
| SOCL-02 | Phase 36 | Complete |
| SOCL-03 | Phase 36 | Complete |

**Coverage:**
- v1.6 requirements: 9 total
- Mapped to phases: 9
- Unmapped: 0 ✓

---
*Requirements defined: 2026-11-29*
*Last updated: 2026-12-03 after Phase 38 CITY-02 completion*