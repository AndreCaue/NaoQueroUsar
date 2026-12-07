# Phase 42: User Conversational Search Fundamental - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-06
**Phase:** 42-user-conversational-search-fundamental
**Areas discussed:** Critérios e filtros, Obrigatório vs desconhecido, Match e ranking básico, Contrato API e chat

---

## Critérios e filtros

### Q1: Como aplicar critérios sem coluna estruturada (salário/modalidade/regime/experiência/jornada/benefício)?

| Option | Description | Selected |
|--------|-------------|----------|
| Regras determinísticas (Recomendado) | Backend extrai sinais com regras seguras: parse determinístico de salário (faixa/min/max/"a combinar") para comparar valores; match textual normalizado por campo para VT/CLT/PJ/experiência/jornada etc. LLM só interpreta a intenção; backend decide o filtro/operador permitido. | ✓ |
| Só q/city/sort nativos | Mantém execução como hoje (q + city + sort) e converte critérios extras em palavras no q. | |
| Você decide | Claude escolhe o equilíbrio técnico, respeitando guardrails. | |

**User's choice:** Regras determinísticas (Recomendado)
**Notes:** Sem SQL do LLM; backend valida/aplica.

### Q2: Conjunto de critérios de primeira classe na Fase 42?

| Option | Description | Selected |
|--------|-------------|----------|
| Essencial robusto (Recomendado) | Primeira classe: cargo/termos (q), cidade(s) whitelist, salário (min/max/acima/a partir) por parse, regime (CLT/PJ/estágio/temporário/outro), modalidade (presencial/híbrido; remoto só sinalizado fora de cobertura), experiência (sem experiência / exige experiência), benefícios-chave explícitos (VT/VR/VA/plano). Jornada/escolaridade/CNH/bairro: sinal textual aproximado. | ✓ |
| Máximo USR-AI-02 | Tratar quase tudo como primeira classe já (jornada/turno/dias, escolaridade, CNH, bairro/região, senioridade, categoria etc.). | |
| Mínimo seguro | Só q, cidade, salário parseável e regime/benefícios por match textual explícito. | |

**User's choice:** Essencial robusto (Recomendado)

### Q3: Interpretação de salário textual da vaga?

| Option | Description | Selected |
|--------|-------------|----------|
| Parse conservador (Recomendado) | Reconhece formatos explícitos (R$ 1.800, 2.500,00, 2,5 mil/2.5k, faixa 2000-3000). Compara só com número confiável. “A combinar”/ausente/ambíguo = desconhecido. “Acima de X” = > X; “a partir de X” = >= X. | ✓ |
| Parse agressivo | Tenta inferir mais casos (números soltos, “ganhos de até…”, texto indireto). | |
| Você decide | Claude escolhe, mantendo determinismo e sem fingir compatibilidade. | |

**User's choice:** Parse conservador (Recomendado)

### Q4: Alternativas no mesmo pedido (múltiplas cidades / "CLT ou PJ")?

| Option | Description | Selected |
|--------|-------------|----------|
| OR no campo, AND entre campos (Recomendado) | Alternativas do mesmo campo viram OR (cidade A ou B; CLT ou PJ). Campos diferentes combinam com AND. Cidades limitadas à whitelist. | ✓ |
| Só primeiro valor | Usa apenas o primeiro valor detectado e ignora alternativas. | |
| Você decide | Claude define representação interna preservando alternativas explícitas. | |

**User's choice:** OR no campo, AND entre campos (Recomendado)

---

## Obrigatório vs desconhecido

### Q1: Obrigatório com dado não confirmado (ex.: CLT pedido, regime ausente; salário "A combinar")?

| Option | Description | Selected |
|--------|-------------|----------|
| Desconhecido fora do exato (Recomendado) | Match exato só com confirmação. Obrigatório ausente/ambíguo não é exato; pode ser “aproximado/dado não confirmado”. Violação explícita fica fora. Alinha USR-AI-05. | ✓ |
| Desconhecido entra com aviso | Inclui no resultado principal mesmo sem confirmar, com aviso. | |
| Obrigatório exclui desconhecido | Só mostra vagas que confirmam o obrigatório; ausentes/ambíguos descartados. | |

**User's choice:** Desconhecido fora do exato (Recomendado)

### Q2: Força padrão do critério quando não há palavra explícita?

| Option | Description | Selected |
|--------|-------------|----------|
| Afirmado = obrigatório (Recomendado) | Critério afirmado diretamente vira obrigatório. “Prefiro/se possível/seria bom” = preferência. “Não quero/sem” = exclusão. “Ou/pode ser” = alternativa. | ✓ |
| Afirmado = preferência | Só “preciso/obrigatório/somente” vira obrigatório; resto preferência. | |
| Você decide | Claude define heurística seguindo exemplos USR-AI-02. | |

**User's choice:** Afirmado = obrigatório (Recomendado)

### Q3: Exclusões/negações quando dado é desconhecido; "sem experiência/primeiro emprego"?

| Option | Description | Selected |
|--------|-------------|----------|
| Exclui só com evidência (Recomendado) | Remove só quando texto confirma termo proibido. Sem evidência = desconhecido (não afirmar violação). “Sem experiência/primeiro emprego” vira critério positivo por sinais textuais. | ✓ |
| Desconhecido também exclui | Na dúvida, exclui. | |
| Desconhecido nunca exclui | Mantém vagas sem evidência no resultado exato. | |

**User's choice:** Exclui só com evidência (Recomendado)

### Q4: Como separar exato vs aproximado na Fase 42?

| Option | Description | Selected |
|--------|-------------|----------|
| Dois buckets internos+API (Recomendado) | Backend retorna/classifica `exact` e `approximate`. UI mostra exatos primeiro; aproximados em seção separada “aproximado/dado não confirmado”. Sem mensagem rica automática (Fase 43). | ✓ |
| Lista única com rótulo por item | Uma lista ordenada por score, cada item com selo. | |
| Só exatos na Fase 42 | Retorna apenas matches exatos; aproximados ficam para Fase 43. | |

**User's choice:** Dois buckets internos+API (Recomendado)

---

## Match e ranking básico

### Q1: Nível de correspondência textual na Fase 42 (USR-AI-04 dividido 42/43)?

| Option | Description | Selected |
|--------|-------------|----------|
| Normalização + sinônimos curados (Recomendado) | Normalização (acento/caixa), siglas (VT/VR/VA/CLT/PJ), salário (“2 mil/2k”), e mapa pequeno versionado de sinônimos/famílias para casos críticos. Determinístico, sem embeddings. Fase 43 amplia. | ✓ |
| Só normalização textual | Apenas unaccent/lower/termos literais. | |
| Híbrido amplo já na 42 | Trigram/fuzzy + mapa amplo de sinônimos já na Fase 42. | |

**User's choice:** Normalização + sinônimos curados (Recomendado)

### Q2: Como funciona o ranking básico?

| Option | Description | Selected |
|--------|-------------|----------|
| Score por camadas (Recomendado) | Gate: obrigatórios/exclusões antes do ranking. Score: cargo/termo (maior), cidade, salário compatível, regime/modalidade/experiência, benefícios/preferências, recência como desempate. Sem % fake. Pesos/config testáveis. | ✓ |
| Filtro + recência | Após filtrar obrigatórios, ordena só por mais recente. | |
| Você decide | Claude define pesos/ordem com guardrails. | |

**User's choice:** Score por camadas (Recomendado)

### Q3: Preferência com dado desconhecido afeta ranking como?

| Option | Description | Selected |
|--------|-------------|----------|
| Neutro + boost confirmado (Recomendado) | Preferência confirmada soma pontos; desconhecido neutro; conflito explícito reduz score mas não exclui (salvo obrigatório). | ✓ |
| Desconhecido penaliza | Vagas sem dado explícito perdem pontos. | |
| Você decide | Claude calibra, mantendo “desconhecido não é compatibilidade confirmada”. | |

**User's choice:** Neutro + boost confirmado (Recomendado)

### Q4: Match por campo ou texto único?

| Option | Description | Selected |
|--------|-------------|----------|
| Match por campo (Recomendado) | Salário em `salary`; benefícios em `benefits` (+fallback texto); regime/experiência/modalidade/jornada em title/activities/requirements/benefits. `q` textual segue em `search_text`. | ✓ |
| Tudo em search_text | Concentrar tudo num blob textual. | |
| Você decide | Claude define, mantendo determinismo e origem do sinal. | |

**User's choice:** Match por campo (Recomendado)

---

## Contrato API e chat

### Q1: Como evoluir API/contrato do chat-search existente?

| Option | Description | Selected |
|--------|-------------|----------|
| Evoluir aditivamente (Recomendado) | Manter endpoint/campos atuais, adicionar campos opcionais (critérios estruturados, match_class/buckets, reasons/meta). Preserva ChatWidget/Panel atuais. | ✓ |
| Novo contrato v2 | Criar endpoint/shape novo e migrar frontend. | |
| Você decide | Claude escolhe priorizando compatibilidade. | |

**User's choice:** Evoluir aditivamente (Recomendado)

### Q2: O que a UI do chat deve mostrar na Fase 42?

| Option | Description | Selected |
|--------|-------------|----------|
| Duas seções + interpretação (Recomendado) | Interpretação (aplicado/ignorado/aproximado + motivo) e resultados separados: “Correspondências exatas” e “Aproximadas / dados não confirmados” (quando houver). Mobile-first. | ✓ |
| Lista única com badges | Uma lista só ordenada, com selo por item. | |
| Mínimo: interpretação atual | Mantém UI quase como hoje. | |

**User's choice:** Duas seções + interpretação (Recomendado)

### Q3: Expor motivos de match na API na Fase 42?

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, metadados estruturados (Recomendado) | Reasons/match evidence por item (estruturado, pt-BR/códigos+label). Facilita testes e prepara USR-AI-08. | ✓ |
| Não, só buckets/results | Não expor motivos agora. | |
| Você decide | Claude decide formato, determinístico e sem dados sensíveis. | |

**User's choice:** Sim, metadados estruturados (Recomendado)

### Q4: Localização fora da cobertura (Campinas/remoto/"perto de casa")?

| Option | Description | Selected |
|--------|-------------|----------|
| Manter regra de cobertura (Recomendado) | Fora da whitelist ou “remoto”/“perto de casa” sem cidade suportada explícita não vira filtro aplicado; interpretação marca ignorado/fora da cobertura com mensagem clara. Busca segue com demais critérios válidos. | ✓ |
| Bloquear busca sem cidade válida | Se detectar localização fora da cobertura, não executa busca. | |
| Você decide | Claude define mantendo whitelist canônica. | |

**User's choice:** Manter regra de cobertura (Recomendado)

---

## OpenCode's Discretion

- Formato interno exato do schema de critérios/operadores (nomes/códigos), desde que cubra D-01..D-08 e seja validado no backend.
- Implementação concreta do parser de salário e do mapa de sinônimos (estrutura/config), determinísticos, versionados e testáveis.
- Pesos iniciais do ranking e fórmula de desempate (recência como desempate; sem porcentagem fake).
- Forma de paginação/contagem com dois buckets, preservando compatibilidade do contrato atual.
- Redação pt-BR dos labels/motivos na UI, mantendo clareza e acessibilidade mobile.

## Deferred Ideas

- Memória conversacional / refinamento incremental multi-turn (USR-AI-06) — Phase 43.
- Ausência de resultados com sugestões ricas e relaxamento guiado (USR-AI-07) — Phase 43.
- Resposta fundamentada rica e comparação entre vagas encontradas (USR-AI-08/09) — Phase 43.
- Busca híbrida/semântica ampla e expansão grande de sinônimos/famílias (restante USR-AI-04) — Phase 43.
