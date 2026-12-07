# Phase 43: search-enhancement-memory-no-results - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-06
**Phase:** 43-search-enhancement-memory-no-results
**Areas discussed:** Memória conversacional e ciclo de sessão, Ausência de resultados e relaxamento guiado, Consultas sobre vagas e comparações, Busca híbrida e formato da resposta

---

## Memória conversacional e ciclo de sessão

### Q1: Onde o estado da conversa (filtros ativos e vagas já exibidas) deve ser mantido entre os turnos?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Estado estruturado no cliente + validação no backend | O ChatWidget envia os critérios ativos e IDs das últimas vagas no request; o backend valida e aplica sem precisar de banco/Redis para sessões. | ✓ |
| Sessão persistida no backend (Postgres com session_id + TTL) | O cliente envia apenas um session_id; o backend guarda filtros e contexto no banco. | |
| Você decide | Escolher a abordagem mais enxuta e segura para o tier gratuito. | |

**User's choice:** (Recommended) Estado estruturado no cliente + validação no backend

### Q2: Como o sistema deve distinguir entre refinar/remover um filtro ("esquece o salário") e iniciar uma nova pesquisa ("agora quero vaga de motorista")?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Operação de turno + merge determinístico no backend | A IA classifica se é refinamento, remoção de filtro específico, nova busca ou pergunta sobre vagas; o backend aplica o delta de forma determinística. | ✓ |
| Acumulação explícita até reset manual | Toda mensagem soma/altera filtros ativos até o usuário clicar em "Nova pesquisa". | |
| Você decide | Definir a regra mais natural e previsível para o usuário. | |

**User's choice:** (Recommended) Operação de turno + merge determinístico no backend

### Q3: Como os filtros em memória devem ser exibidos e manipulados na interface do chat?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Chips de filtros ativos removíveis (×) + botão "Nova pesquisa" | Mostra os critérios em memória no painel e permite remover um filtro ou limpar tudo com 1 clique. | ✓ |
| Apenas botão "Nova pesquisa" + texto interpretado | Mantém o painel mais limpo, removendo filtros só por texto ou resetando tudo. | |
| Você decide | Escolher a melhor ergonomia mobile-first. | |

**User's choice:** (Recommended) Chips de filtros ativos removíveis (×) + botão "Nova pesquisa"

### Q4: Qual deve ser o tempo de vida da memória da conversa no navegador?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Estado em sessionStorage por aba | Preserva conversa e filtros ao navegar/recarregar na mesma aba, mas isola e limpa ao fechar a aba (bom para privacidade). | ✓ |
| Apenas em memória React | Mantém enquanto o painel fecha/abre na página, mas zera ao recarregar. | |
| Persistente em localStorage | Mantém mesmo depois de fechar e reabrir o navegador. | |

**User's choice:** (Recommended) Estado em sessionStorage por aba

---

## Ausência de resultados e relaxamento guiado

### Q1: Quando não houver correspondências exatas, como o sistema deve identificar quais critérios estão restringindo os resultados?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Diagnóstico determinístico no backend (leave-one-out) | Testa no banco quais filtros estão zerando a busca e sugere apenas ajustes que realmente têm vagas disponíveis. | ✓ |
| Sugestão estática sem contagem real | Lista os filtros ativos e sugere relaxar qualquer um genericamente. | |
| Você decide | Escolher o mecanismo de diagnóstico de restrições. | |

**User's choice:** (Recommended) Diagnóstico determinístico no backend (leave-one-out)

### Q2: Como as sugestões de ajuste devem aparecer para o usuário quando não houver vagas exatas?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Mensagem explicativa + botões/chips clicáveis com contagem real | Ex.: "Remover filtro de salário (4)" aplica a mudança com 1 toque sem remover nada silenciosamente. | ✓ |
| Apenas texto explicativo | O usuário lê a sugestão e digita o ajuste no campo de mensagem. | |
| Você decide | Escolher a melhor experiência mobile-first para ausência de resultados. | |

**User's choice:** (Recommended) Mensagem explicativa + botões/chips clicáveis com contagem real

### Q3: Se nem correspondências exatas nem aproximadas existirem (0 resultados totais), o que o chat deve exibir?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Relaxamentos com contagem real + alternativas em seção separada | Informa ausência total, sugere os relaxamentos que liberam vagas e só exibe alternativas claramente rotuladas (nunca misturadas como exatas). | ✓ |
| Apenas estado vazio + botão para busca manual | Não tenta sugerir vagas de outras cidades ou cargos próximos. | |
| Você decide | Definir o fallback mais útil sem inventar compatibilidade. | |

**User's choice:** (Recommended) Relaxamentos com contagem real + alternativas em seção separada

### Q4: Quando não houver correspondências exatas, mas houver vagas aproximadas (ex.: salário não informado), como o chat deve abrir a resposta?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Aviso explícito de ausência de exatas + chips de relaxamento + seção Aproximadas | Deixa claro por que não houve match exato antes de listar as vagas com dado não confirmado. | ✓ |
| Apenas listar a seção Aproximadas | Sem destaque textual explicando quais critérios falharam. | |
| Você decide | Alinhar com USR-AI-07 e o bucket aproximado da Fase 42. | |

**User's choice:** (Recommended) Aviso explícito de ausência de exatas + chips de relaxamento + seção Aproximadas

---

## Consultas sobre vagas e comparações

### Q1: Como o sistema deve processar perguntas sobre vagas já exibidas ("Qual paga melhor?", "Qual o horário da segunda?", "Compare as duas primeiras")?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Reconsulta no DB por ID + cálculos/comparações determinísticas no backend | Garante vagas ainda ativas, ordenação/comparação exata de salário e benefícios sem alucinação. | ✓ |
| Enviar os dados completos das vagas para a Groq responder livremente | Mais flexível no texto, mas maior risco de erro numérico/alucinação e maior custo de tokens. | |
| Você decide | Escolher a abordagem mais segura e econômica em tokens. | |

**User's choice:** (Recommended) Reconsulta no DB por ID + cálculos/comparações determinísticas no backend

### Q2: Quando o usuário perguntar "Como faço para me candidatar?" sobre uma vaga no chat, como a resposta deve tratar o contato?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Orientação + link/botão para abrir o modal da vaga (?vaga=id) | Mantém a regra atual de não expor contato bruto no chat e leva o usuário direto ao botão "Mostrar contato". | ✓ |
| Exibir o contato diretamente no texto do chat | Pula o clique no modal quando o usuário pergunta como se candidatar. | |
| Você decide | Respeitar a política atual de privacidade/exposição de contato. | |

**User's choice:** (Recommended) Orientação + link/botão para abrir o modal da vaga (?vaga=id)

### Q3: Como comparações ("Compare as duas primeiras") e sub-filtros ("Quais ficam em Americana?") devem ser exibidos no chat?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Resumo objetivo + visualização estruturada | Claro no celular e reutiliza os cards/links reais das vagas. | ✓ |
| Apenas resposta em texto corrido | Sem bloco comparativo estruturado nem reexibição dos cards filtrados. | |
| Você decide | Escolher a melhor apresentação mobile-first. | |

**User's choice:** (Recommended) Resumo objetivo + visualização estruturada

### Q4: Se o usuário perguntar sobre um atributo (salário, horário, experiência) que não está informado em uma das vagas referenciadas, como responder?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Declarar explicitamente quando o dado não foi informado | Ex.: "A vaga X informa R$ 2.500; a vaga Y está com salário 'A combinar' / não informado", nunca inventando. | ✓ |
| Omitir vagas sem o dado na comparação | Mostra apenas as que têm o campo preenchido. | |
| Você decide | Seguir a política de não-alucinação. | |

**User's choice:** (Recommended) Declarar explicitamente quando o dado não foi informado

---

## Busca híbrida e formato da resposta

### Q1: Como evoluir a busca híbrida (sinônimos, famílias profissionais e similaridade) mantendo custo zero no Postgres/Neon?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Expansão de sinônimos/famílias + similaridade textual (pg_trgm/fuzzy com fallback seguro) | Cobre erros de digitação e termos próximos no Postgres gratuito sem banco vetorial. | ✓ |
| Apenas expandir o dicionário estático de sinônimos e famílias | Mais simples, mas não tolera erros de digitação ou variações não mapeadas. | |
| Você decide | Escolher a evolução híbrida com melhor custo-benefício no tier gratuito. | |

**User's choice:** (Recommended) Expansão de sinônimos/famílias + similaridade textual (pg_trgm/fuzzy com fallback seguro)

### Q2: Como cargos relacionados por família profissional ou similaridade textual devem ser classificados entre Exatas e Aproximadas?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Sinônimos diretos em exact; família relacionada/fuzzy em approximate com motivo explícito | Informa claramente a diferença quando o cargo for relacionado e não equivalente. | ✓ |
| Todos os sinônimos e famílias entram em exact | Trata tudo como equivalente sem diferenciar no bucket. | |
| Você decide | Garantir transparência conforme USR-AI-04. | |

**User's choice:** (Recommended) Sinônimos diretos em exact; família relacionada/fuzzy em approximate com motivo explícito

### Q3: Como a resposta textual do assistente que acompanha os cards deve ser gerada?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Mensagem concisa e natural montada no backend com dados reais (zero alucinação e zero chamada extra à Groq) | Apresenta resumo direto + cards existentes com cargo, cidade, salário, motivo e link. | ✓ |
| Segunda chamada à Groq para redigir o resumo | Texto mais variado, porém dobra latência/custo de tokens e exige validação anti-alucinação. | |
| Você decide | Priorizar precisão, velocidade e economia de cota Groq. | |

**User's choice:** (Recommended) Mensagem concisa e natural montada no backend com dados reais (zero alucinação e zero chamada extra à Groq)

### Q4: O card de vaga no chat (ChatResultItem) deve passar a exibir empresa e resumo curto de benefícios/requisitos relevantes?
| Option | Description | Selected |
|--------|-------------|----------|
| (Recommended) Enriquecer o card de forma enxuta (empresa, benefícios/requisitos relevantes + motivos + link) | Mantém visual mobile-first compacto e atende USR-AI-08 sem texto longo. | ✓ |
| Manter o card exatamente como na Fase 42 | Benefícios/requisitos ficam visíveis só ao abrir o modal de detalhes. | |
| Você decide | Equilibrar densidade de informação e leitura rápida no celular. | |

**User's choice:** (Recommended) Enriquecer o card de forma enxuta (empresa, benefícios/requisitos relevantes + motivos + link)

---

## the agent's Discretion

- Estrutura exata dos novos campos aditivos em `ChatSearchRequest`, `IntentContract` e `ChatSearchResponse`.
- Limite máximo de `shown_job_ids` trafegados no contexto do turno e heurística de desempate `refine` vs `new_search`.
- Thresholds numéricos da similaridade textual (`pg_trgm` / fallback fuzzy) e organização das famílias profissionais.
- Redação final das mensagens pt-BR determinísticas e layout responsivo do bloco comparativo.

## Deferred Ideas

None — discussion stayed within phase scope.
