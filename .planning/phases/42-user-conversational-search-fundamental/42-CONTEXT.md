# Phase 42: User Conversational Search Fundamental - Context

**Gathered:** 2026-12-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Evoluir a busca por chat para que o usuário descreva a vaga em linguagem natural (pt-BR) e o backend recupere vagas reais do banco com critérios estruturados seguros e ranking básico determinístico. A fase cobre interpretação de intenção (USR-AI-01), extração/representação de critérios (USR-AI-02), busca fundamentada no DB sem SQL gerado pelo LLM (USR-AI-03) e ranking determinístico/testável (USR-AI-05), com a parte fundamental de correspondência/relevância de USR-AI-04 que não depende de memória conversacional.

Fora desta fase: memória conversacional e refinamento incremental de filtros (USR-AI-06), tratamento completo de ausência de resultados com sugestões ricas (USR-AI-07), respostas fundamentadas/comparações detalhadas entre vagas (USR-AI-08/09), e expansão híbrida/semântica ampla de busca (parte de USR-AI-04 reservada à Fase 43).

</domain>

<decisions>
## Implementation Decisions

### Critérios e filtros (contrato estruturado)
- **D-01:** Critérios não estruturados no schema (salário, modalidade, regime, experiência, jornada, benefícios) são aplicados por regras determinísticas no backend. O LLM apenas interpreta a intenção; o backend valida e decide filtros/operadores permitidos. Sem SQL gerado pelo LLM.
- **D-02:** Conjunto de primeira classe na Fase 42: `q`/cargo-termos, cidade(s) na whitelist canônica, salário (min/max/`acima de`/`a partir de`) por parse, regime (CLT/PJ/estágio/temporário/outro), modalidade (presencial/híbrido; remoto apenas sinalizado como fora da cobertura), experiência (`sem experiência` / exige experiência) e benefícios-chave explícitos (VT/VR/VA/plano saúde/odonto). Jornada/escolaridade/CNH/bairro/região ficam como sinal textual aproximado (não filtro duro determinístico de exclusão/obrigatoriedade forte).
- **D-03:** Salário usa parse conservador com evidência. Formatos aceitos: valores explícitos (R$ 1.800, 2.500,00, 2,5 mil/2.5k, faixa 2000-3000). Comparar só com número confiável. `A combinar`/ausente/ambíguo = desconhecido. Semântica: `acima de X` = `> X`; `a partir de X` = `>= X` (conforme USR-AI-02).
- **D-04:** Alternativas no mesmo campo usam OR; campos diferentes usam AND. Ex.: "Americana, mas também aceito Santa Bárbara" ou "CLT ou PJ" = OR dentro do campo. Cidades continuam restritas à whitelist (Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré).

### Obrigatório vs preferência vs exclusão vs desconhecido
- **D-05:** Requisito obrigatório só vira match exato quando confirmado no dado. Se obrigatório estiver ausente/ambíguo, a vaga não entra como exata; pode entrar como aproximada/"dado não confirmado" (sem afirmar compatibilidade). Violação explícita de requisito obrigatório não entra como correspondência exata. (Alinha USR-AI-05.)
- **D-06:** Classificação padrão: critério afirmado diretamente = obrigatório; `prefiro/se possível/seria bom` = preferência (ranking); `não quero/sem` (negação de atributo) = exclusão; `ou/pode ser` = alternativa. Seguir os exemplos de USR-AI-02.
- **D-07:** Exclusão remove vaga somente com evidência confirmada no texto/campo (ex.: menciona PJ/fim de semana). Sem evidência = desconhecido (não afirmar violação; tratamento conforme obrigatoriedade/ bucket aproximado). `Sem experiência` / `primeiro emprego` é critério positivo detectado por sinais textuais ("não exige experiência", "primeiro emprego", equivalentes).
- **D-08:** Resultados separados em dois buckets: `exact` (confirma obrigatórios) e `approximate` (não viola obrigatório explícito, mas tem dado desconhecido/preferência parcial relevante). Exatos primeiro; aproximados apenas em seção separada rotulada como aproximado/dado não confirmado. UX completa de ausência de resultados rica fica para Fase 43.

### Match e ranking básico
- **D-09:** Correspondência da Fase 42 = normalização determinística (acento/caixa/pontuação), siglas comuns (VT/VR/VA/CLT/PJ), expressões salariais ("2 mil", "2k") e mapa pequeno versionado de sinônimos/famílias críticas (ex.: caixa/atendente, React/frontend, estoque/logística, primeiro emprego/sem experiência). Sem embeddings/semântica. Busca híbrida/semântica ampla e expansão maior de sinônimos ficam para Fase 43 (USR-AI-04).
- **D-10:** Ranking determinístico por camadas: gate pré-ranking (obrigatórios confirmados; exclusões explícitas fora). Score por cargo/termo (peso maior), cidade confirmada, salário compatível, regime/modalidade/experiência, benefícios/preferências confirmadas, com recência como desempate. Sem porcentagem fake. Pesos/config versionados e testáveis.
- **D-11:** Preferências: confirmação soma pontos; desconhecido é neutro (não soma, não penaliza); conflito explícito reduz score mas não exclui, salvo quando o critério for obrigatório.
- **D-12:** Matching por campo quando o sinal tiver origem clara: salário em `salary`; benefícios em `benefits` (+ fallback textual controlado); regime/experiência/modalidade/jornada em `title/activities/requirements/benefits` conforme o sinal. `q` textual continua usando `search_text`. Estratégia determinística e auditável.

### Contrato API e chat
- **D-13:** Evoluir `POST /public/chat-search` e o `IntentContract` atual de forma aditiva/compatível (preservar `applied_params.q/city/sort` e `results` existentes). Adicionar campos opcionais para critérios estruturados, classificação exato/aproximado e metadados de match. Não quebrar `ChatWidget/Panel/Composer` atuais.
- **D-14:** UI da Fase 42 mostra interpretação (aplicado/ignorado/aproximado + motivo) e resultados em duas seções: "Correspondências exatas" e "Aproximadas / dados não confirmados" (quando houver). Mobile-first, sem fluxo multi-turn/memória/comparação (Fase 43).
- **D-15:** API expõe metadados estruturados de match por item (critérios confirmados/aproximados/desconhecidos, motivos/códigos). Sem dados sensíveis/contato. Facilita testes e prepara USR-AI-08.
- **D-16:** Localização fora da cobertura segue regra atual: cidade fora da whitelist ou "remoto"/"perto de casa" (sem cidade suportada explícita) não viram filtro aplicado; interpretação marca ignorado/fora da cobertura com mensagem clara. Busca segue com demais critérios válidos. Não inferir cobertura regional.

### OpenCode's Discretion
- Formato interno exato do schema de critérios/operadores (nomes de campos/códigos), desde que cubra D-01..D-08 e seja validado no backend.
- Implementação concreta do parser de salário e do mapa de sinônimos (estrutura de arquivo/config), desde que determinísticos, versionados e testáveis.
- Pesos iniciais do ranking e fórmula de desempate (mantendo recência como desempate e sem porcentagem fake).
- Forma de paginação/contagem com dois buckets, preservando compatibilidade do contrato atual.
- Redação pt-BR dos labels/motivos na UI, mantendo clareza e acessibilidade mobile.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Escopo e requisitos (Phase 42)
- `.planning/ROADMAP.md` — Phase 42 goal/boundary ("User Conversational Search Fundamental - NL intent, DB search, basic ranking") e fronteira com Phase 43.
- `.planning/REQUIREMENTS.md` §"USR — User Conversational AI" / `USR-AI-01`..`USR-AI-05` — contrato funcional da fase (interpretação NL, critérios/operadores, busca DB-grounded, relevância/ranking, sem invenção).
- `.planning/REQUIREMENTS.md` §"USR-AI-06".."USR-AI-09" — escopo explícito da Phase 43 (não antecipar memória/comparação/resposta rica completa).
- `.planning/REQUIREMENTS.md` §"INT-AI-01".."INT-AI-03", §"SEC-01" — guardrails transversais: contrato compartilhado, fonte única de verdade, isolamento/safe handling (sem SQL do LLM, sem vazamento).

### Produto e restrições
- `.planning/PROJECT.md` — core value (vaga + contato em segundos, sem cadastro), stack/constraints (FastAPI/Next.js/Neon/Groq free), idioma pt-BR, 4 cidades.
- `.planning/STATE.md` — decisões acumuladas: cidade canônica/whitelist (v1.6), salário default "A combinar" (Phase 35), guardrails operacionais.

### Decisões prévias relacionadas
- `.planning/phases/39-administrative-extraction-engine/39-CONTEXT.md` — pipeline/admin LLM e separação de responsabilidades (contexto de integração, não escopo desta fase).
- `.planning/phases/40-structured-outputs-and-no-hallucination-policy/40-CONTEXT.md` — política de não-alucinação/validação/normalização salarial no pipeline admin (reusar princípio de evidência; não duplicar lógica ad-hoc).
- `.planning/phases/41-admin-experience-and-duplicate-detection/41-CONTEXT.md` — estado admin atual e campos existentes; sem impacto direto no contrato público.

No external specs — requirements are fully captured in the decisions above and REQUIREMENTS.md.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/services/intent/schema.py`: `IntentContract`/`AppliedParams`/`FieldAssessment` atuais (q/city/sort) — base para evolução aditiva do contrato.
- `backend/app/services/intent/parser.py` + `client.py`: orquestração de extração LLM com degradação segura; preservar timeout/fallback/sem vazamento.
- `backend/app/services/intent/mapper.py`: mapeamento determinístico e whitelist de cidades/cobertura ("Remoto" fora). Contém regras canônicas de cidade e sort explícito — estender, não reimplementar ad-hoc.
- `backend/app/api/v1/public.py` (`POST /public/chat-search`): envelope atual, degradação, rate limit, logging seguro e chamada a `list_published`.
- `backend/app/crud/jobs.py` (`_published_filters`, `list_published`): busca publicada com `search_text` unaccent/lower + filtros city/sort e paginação; ponto de extensão para critérios seguros.
- `backend/app/services/cities.py`: resolução canônica de cidade/ordenação — fonte única para whitelist.
- `frontend/components/board/chat/*` (`ChatWidget.tsx`, `ChatPanel.tsx`, `ChatComposer.tsx`, `ChatLauncher.tsx`): UI de chat existente; evoluir aditivamente.
- `frontend/app/(public)/page.tsx` e `frontend/lib/api.ts`: integração de busca pública/chat.

### Established Patterns
- LLM interpreta; backend valida/aplica (determinístico, server-authoritative).
- Degradação segura: em falha/timeout/entrada vazia, retorna contrato sem resultados automáticos e orientação pt-BR.
- Busca pública sem contato (`JobPublic`) e rate limit no endpoint público.
- Whitelist de 4 cidades canônicas; "Remoto" não é filtro de cidade.
- Salário textual com default "A combinar" (Phase 35); normalização admin conservadora (Phase 40).

### Integration Points
- `backend/app/services/intent/*`: novo schema de critérios + parser/mapper/validador para USR-AI-01/02.
- `backend/app/crud/jobs.py` (ou serviço de busca dedicado): aplicar critérios permitidos/parametrizados e ranking determinístico.
- `backend/app/api/v1/public.py`: compor interpretação + buckets de resultados + metadados.
- `backend/app/schemas/chat.py`: contrato de request/response compatível.
- `frontend/lib/api.ts` + componentes `board/chat`: renderizar interpretação e duas seções (exatas/aproximadas).

</code_context>

<specifics>
## Specific Ideas

- Exemplos de requisito do produto que a Fase 42 deve cobrir bem: "vaga pagando mais de 3 mil", "trabalho em Americana, mas também aceito Santa Bárbara", "vaga que não exija experiência", "vaga de segunda a sexta / à noite" (como sinal), "convênio médico e vale-alimentação", "não quero PJ / pode ser CLT ou PJ", "a partir de R$ 3.000".
- "Perto de casa" não deve inferir localização sem cidade suportada explícita.
- O usuário confirmou as recomendações em todos os blocos discutidos (critérios determinísticos, semântica conservadora para desconhecido, evolução aditiva de contrato/UI, ranking por camadas).

</specifics>

<deferred>
## Deferred Ideas

- Memória conversacional / refinamento incremental multi-turn (USR-AI-06) — Phase 43.
- Ausência de resultados com sugestões ricas e relaxamento guiado (USR-AI-07) — Phase 43.
- Resposta fundamentada rica e comparação entre vagas encontradas (USR-AI-08/09) — Phase 43.
- Busca híbrida/semântica ampla e expansão grande de sinônimos/famílias (restante USR-AI-04) — Phase 43.

</deferred>

---

*Phase: 42-user-conversational-search-fundamental*
*Context gathered: 2026-12-06*
