# Phase 51: Performance, Testes e Prevenção de Regressões - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-14
**Phase:** 51-Performance, Testes e Prevenção de Regressões
**Areas discussed:** Coleta e formato do comparativo PageSpeed, Tratamento de desvios nas metas CWV, Profundidade da suíte Vitest (Node vs jsdom/DOM), Lacunas de regressão e gate de CI/scripts

---

## Coleta e formato do comparativo PageSpeed

### Pergunta 1: URLs avaliadas
| Option | Description | Selected |
|--------|-------------|----------|
| Home (/) + uma página real de vaga (/vagas/[id]) | Compara o baseline da Home e valida também a nova rota SSR criada na Fase 50. | ✓ |
| Apenas a Home (https://empreganoix.com.br/) | Foco estrito na mesma URL do baseline registrado na Fase 45. | |
| Home (/), /vagas/[id] e /privacidade | Cobertura mais ampla incluindo a página atualizada de privacidade. | |

**User's choice:** Home (/) + uma página real de vaga (/vagas/[id])

### Pergunta 2: Método de coleta
| Option | Description | Selected |
|--------|-------------|----------|
| API PSI v5 com fallback para coleta manual guiada em pagespeed.web.dev | Tenta automatizar se possível; se der 429, pausa com instruções exatas dos campos a copiar (LCP, FCP, CLS, TBT e CrUX). | ✓ |
| Coleta exclusivamente manual em pagespeed.web.dev | Repete exatamente o método da Fase 45, sem tentar chamada de API. | |
| Lighthouse CLI local em build de produção como fallback do PSI | Gera métricas de laboratório locais caso o PSI falhe. | |

**User's choice:** API PSI v5 com fallback para coleta manual guiada em pagespeed.web.dev

### Pergunta 3: Local de registro
| Option | Description | Selected |
|--------|-------------|----------|
| Novo documento docs/performance-v1.8.md referenciando docs/auditoria-v1.8.md | Mantém a auditoria da Fase 45 intacta como registro histórico e dedica um doc claro ao comparativo Lab vs Campo. | ✓ |
| Atualizar diretamente a Seção 8 de docs/auditoria-v1.8.md | Centraliza baseline e pós-implementação no mesmo arquivo. | |
| Você decide | Deixar a organização do arquivo de comparativo para o planejamento. | |

**User's choice:** Novo documento docs/performance-v1.8.md referenciando docs/auditoria-v1.8.md

---

## Tratamento de desvios nas metas CWV

### Pergunta 1: Critério de ação em caso de degradação
| Option | Description | Selected |
|--------|-------------|----------|
| Corrigir desvios que violem as metas (LCP > 2,5s, TBT/INP > 200ms ou CLS > 0,1) | Se tudo estiver dentro das metas, apenas registrar; se alguma métrica estourar por causa de GTM/Banner/SEO, corrigir nesta fase e re-medir. | ✓ |
| Apenas diagnosticar e registrar sem alterar código de UI/GTM | Qualquer otimização iria para um plano/fase posterior. | |
| Exigir manutenção do score 95/99 do baseline além das metas CWV | Tratar qualquer queda de score Lighthouse como bloqueio que exige otimização. | |

**User's choice:** Corrigir desvios que violem as metas (LCP > 2,5s, TBT/INP > 200ms ou CLS > 0,1)

### Pergunta 2: Avaliação de INP sem dados de campo (CrUX)
| Option | Description | Selected |
|--------|-------------|----------|
| Usar TBT de laboratório como proxy de responsividade quando CrUX estiver indisponível | Mantém separação explícita Lab vs Campo e não falsifica INP real. | ✓ |
| Marcar INP como "aguardando tráfego CrUX" sem usar TBT como proxy | Avalia apenas LCP e CLS no laboratório. | |
| Você decide | Deixar o tratamento de proxy Lab/Campo para o planejamento. | |

**User's choice:** Usar TBT de laboratório como proxy de responsividade quando CrUX estiver indisponível

---

## Profundidade da suíte Vitest (Node vs jsdom/DOM)

### Pergunta 1: Ambiente de execução para componentes React
| Option | Description | Selected |
|--------|-------------|----------|
| Híbrido: Node para lib/ + jsdom por arquivo (@vitest-environment jsdom) para componentes críticos | Mantém os 182 testes atuais rápidos e adiciona testes reais de DOM para AnalyticsProvider, ConsentBanner e Chatbots. | ✓ |
| Apenas Node (como está hoje em vitest.config.ts) | Sem instalar jsdom/@testing-library/react; cobre fluxos e contratos via unit tests e leitura de código. | |
| Migrar toda a suíte para jsdom globalmente | Uniformiza o ambiente, embora deixe a suíte mais lenta. | |

**User's choice:** Híbrido: Node para lib/ + jsdom por arquivo (@vitest-environment jsdom) para componentes críticos

### Pergunta 2: Organização dos novos arquivos de teste
| Option | Description | Selected |
|--------|-------------|----------|
| Expandir include no vitest.config.ts para lib/**/*.test.ts e components/**/*.test.tsx | Mantém testes de componentes ao lado dos componentes e testes unitários em lib/. | ✓ |
| Centralizar novos testes em frontend/tests/ | Separa testes de integração/regressão da Fase 51 dos unitários em lib/. | |
| Você decide | Deixar a organização dos arquivos de teste a critério do planejamento. | |

**User's choice:** Expandir include no vitest.config.ts para lib/**/*.test.ts e components/**/*.test.tsx

---

## Lacunas de regressão e gate de CI/scripts

### Pergunta 1: Escopo de não-regressão dos chatbots
| Option | Description | Selected |
|--------|-------------|----------|
| Ambos os chatbots (Público + Admin) | Valida que o público envia eventos sem PII/prompts e mantém busca/clique funcionando, e que o admin nunca dispara analytics público nem quebra. | ✓ |
| Apenas chatbot público | Foca na instrumentação pública sem testar o componente de chatbot admin em DOM. | |
| Você decide | Definir os casos de não-regressão dos chatbots durante o planejamento. | |

**User's choice:** Ambos os chatbots (Público + Admin)

### Pergunta 2: Gate consolidado de verificação
| Option | Description | Selected |
|--------|-------------|----------|
| Script consolidado no package.json (vitest run + tsc --noEmit + lint) | Garante gate local/Vercel rápido sem adicionar infraestrutura de CI não solicitada. | ✓ |
| Script no package.json + workflow GitHub Actions (.github/workflows/) | Automatiza o gate também em PRs/pushes. | |
| Manter apenas npm test (vitest run) | Sem criar scripts compostos no package.json. | |

**User's choice:** Script consolidado no package.json (vitest run + tsc --noEmit + lint)

---

## the agent's Discretion

- Nome do script consolidado no `frontend/package.json` e organização detalhada dos casos de teste `.test.tsx`
- Formatação das tabelas comparativas Lab vs Campo em `docs/performance-v1.8.md`

## Deferred Ideas

None — discussion stayed within phase scope
