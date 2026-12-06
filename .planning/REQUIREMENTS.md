# Requirements: EmpregaNoix

**Defined:** 2026-12-03
**Core Value:** Qualquer pessoa encontra uma vaga e o contato para se candidatar em segundos — sem cadastro, sem login, sem fricção.

## v1.7 Requirements

Requirements for milestone v1.7: Chatbot Revisão e Melhoria. Each maps to roadmap phases.

### ADM — Administrative AI Extraction

#### ADM-AI-01 — Remoção de limites artificiais de caracteres

- [x] **ADM-AI-01**: Administrador pode inserir grandes volumes de texto (múltiplas mensagens WhatsApp) sem limite arbitrário de caracteres; sistema estima tokens antes do envio e divide conteúdo em lotes inteligentes quando necessário; processamento incremental com controle de concorrência; preservação integral do conteúdo original com indicadores de progresso e cancelamento/reprocessamento de lotes com falhas.

#### ADM-AI-02 — Extração de múltiplas vagas

- [x] **ADM-AI-02**: Chatbot identifica quando texto contém uma vaga, múltiplas vagas independentes, anúncio de empresa com diversos cargos, mesma vaga em diferentes cidades, informações complementares de vaga anterior, mensagens que não são vagas, anúncios duplicados, ou conteúdo incompleto/ambíguo; cada vaga independente gera registro estruturado; informações compartilhadas associadas somente quando relação está clara no texto original; nunca mistura informações de vagas diferentes.

#### ADM-AI-03 — Pré-processamento de mensagens

- [x] **ADM-AI-03**: Mecanismo interpreta textos reais do WhatsApp incluindo emojis, caracteres especiais, formatação Markdown/WhatsApp, abreviações, erros ortográficos, quebras de linha inconsistentes, horários/data de mensagens, identificações de remetentes, mensagens encaminhadas, telefones com diferentes formatações, links de candidatura, textos em maiúsculas, informações repetidas; limpeza remove ruídos sem eliminar informações relevantes; conteúdo original preservado para rastreabilidade.

#### ADM-AI-04 — Extração estruturada de informações

- [x] **ADM-AI-04**: Chatbot extrai todos os atributos relevantes do texto original compatíveis com modelo de dados existente; campos incluem: Identificação (cargo, título, empresa, categoria profissional, área atuação, número de vagas, senioridade), Localização (cidade, estado, bairro, região, modalidade presencial/remota/híbrida), Remuneração (salário mínimo/máximo, moeda, periodicidade, salário fixo/comissão/ variável, salário a combinar, não informado), Características contratuais (CLT, PJ, Estágio, Temporário, Aprendiz, Freelancer, Outros), Benefícios (VT, VR, VA, convênio médico/odontológico, Cesta básica, Seguro de vida, Bonificações, Outros), Requisitos (escolaridade, experiência, conhecimentos técnicos, certificados, idiomas, CNH, disponibilidade horária, competências, requisitos obrigatórios/desejáveis), Informações operacionais (jornada, horário entrada/saida, escala, turno, dias trabalho, responsabilidades, atividades, data limite candidatura, instruções candidatura), Contatos (telefone, WhatsApp, e-mail, site, link candidatura, contato recrutador para candidatura); informações estruturadas separadas de observações complementares; não adicionar colunas indiscriminadamente ao banco; avaliar quais atributos já existem e quais alterações são necessárias.

#### ADM-AI-05 — Política de não alucinação

- [x] **ADM-AI-05**: Chatbot administrativo segue regras rigorosas: nunca inventa salários, benefícios, empresas, contatos, requisitos, localizações ou regime de contratação; quando informação não está presente, retorna null, desconhecido ou estado equivalente; diferencia explicitamente informação confirmada, normalizada, ambígua, e ausente; associa campos críticos a trechos do texto original quando possível; inferências de classificação profissional identificadas como inferências e não como confirmadas pelo anunciante.

#### ADM-AI-06 — Structured Outputs e validação

- [x] **ADM-AI-06**: Substitui respostas textuais frágeis por saídas estruturadas e previsíveis; avalia utilização de JSON Schema Structured Outputs da Groq com strict mode; implementa schema centralizado, validação em runtime, tipagem consistente, tratamento de respostas inválidas, tentativas limitadas de recuperação, validação de valores monetários, validação de contatos, validação de campos enumerados, tratamento consistente de campos desconhecidos; utiliza bibliotecas de validação já presentes no projeto; valida semanticamente os dados antes da persistência mesmo quando resposta JSON estiver estruturalmente correta.

#### ADM-AI-07 — Normalização semântica

- [x] **ADM-AI-07**: Cria camada centralizada de normalização que permite ao chatbot do usuário encontrar vagas mesmo com nomenclaturas distintas; exemplos: Aux. Administrativo → Auxiliar Administrativo, Assist. Adm. → Assistente Administrativo, Dev Front → Desenvolvedor Frontend, Vendedor(a) → Vendedor, Americana/SP → Americana, São Paulo, R$ 2.500,00 → valor numérico 2500, 2,5 mil → valor numérico 2500, VT → Vale-transporte, VR → Vale-refeição, VA → Vale-alimentação; não transforma cargos semelhantes em equivalentes; preserva valor original e valor normalizado quando necessário.

#### ADM-AI-08 — Detecção de duplicidades

- [x] **ADM-AI-08**: Identifica vagas duplicadas considerando: cargo, empresa, cidade, contatos, descrição, salário, link candidatura, similaridade textual, período de publicação; utiliza mecanismos determinísticos para duplicidades exatas e mecanismos de similaridade para possíveis duplicidades; não depende exclusivamente da IA para identificar duplicidades; apresenta possíveis duplicidades ao administrador para revisão; vagas semelhantes não são automaticamente descartadas.

#### ADM-AI-09 — Experiência administrativa

- [x] **ADM-AI-09**: Administrador visualiza quantidade de vagas identificadas, processadas, válidas, possíveis duplicidades, vagas incompletas, campos que necessitam revisão, lotes com erros, progresso de processamento; permite edição individual, aprovação, rejeição e confirmação de vagas; preserva fluxo administrativo atual quando já satisfaz requisitos; não publica automaticamente informações ambíguas ou inválidas.

### USR — User Conversational AI

#### USR-AI-01 — Interpretação de linguagem natural

- [ ] **USR-AI-01**: Chatbot compreende pesquisas em português brasileiro incluindo linguagem informal, erros ortográficos, abreviações e solicitações com múltiplos critérios; exemplos: "Quero trabalhar como auxiliar administrativo", "Tem alguma vaga pagando mais de 3 mil?", "Procuro trabalho em Americana, mas também aceito Santa Bárbara", "Quero uma vaga que não exija experiência", "Tem alguma vaga de segunda a sexta?", "Preciso trabalhar à noite", "Quero trabalhar com TI, mas ainda não tenho experiência", "Procura uma vaga que tenha convênio médico e vale-alimentação", "Tem alguma vaga para quem possui CNH B?", "Quero trabalhar perto de casa", "Não quero trabalhar aos finais de semana", "Procuro uma vaga de manhã, porque estudo à noite"; converte solicitações em filtros estruturados; não exige que usuário conheça nomenclatura exata dos filtros disponíveis.

#### USR-AI-02 — Extração de intenção de busca

- [ ] **USR-AI-02**: Separa categorias: intenção principal, filtros obrigatórios, preferências flexíveis, exclusões, localização, cargo ou família profissional, remuneração, benefícios, escolaridade, experiência, jornada, modalidade, regime de contratação, características específicas; diferencia expressões como: "Preciso de uma vaga CLT" (requisito obrigatório), "Prefiro CLT" (preferência), "Não quero PJ" (exclusão), "Pode ser CLT ou PJ" (alternativas aceitáveis), "Acima de R$ 3.000" (condição estritamente superior), "A partir de R$ 3.000" (condição maior ou igual); preserva operadores lógicos, negações, intervalos e combinações de critérios.

#### USR-AI-03 — Busca fundamentada no banco de dados

- [ ] **USR-AI-03**: Chatbot não gera vagas utilizando conhecimento interno; fonte de verdade é o banco de dados da aplicação; fluxo esperado: 1) interpretar mensagem do usuário, 2) recuperar contexto da conversa, 3) gerar critérios estruturados de busca, 4) validar critérios, 5) executar consultas seguras no backend, 6) recuperar vagas existentes, 7) ordenar resultados por relevância, 8) construir resposta utilizando exclusivamente resultados recuperados; IA interpreta intenção do usuário; backend executa consultas e aplica regras de negócio; não permite execução direta de SQL arbitrário gerado pelo modelo; implementa filtros com campos e operadores permitidos, consultas parametrizadas ou mecanismos equivalentes; não envia todo banco de vagas para a Groq.

#### USR-AI-04 — Busca híbrida e relevância

- [ ] **USR-AI-04**: Implementa ou evolui busca combinando: filtros estruturados, correspondência exata, busca textual, sinônimos, famílias profissionais, normalização de termos, similaridade textual, ordenação por relevância; avalia busca semântica avançada somente se houver benefício demonstrável e implementação gratuita; prioriza soluções nativas do banco de dados existente; sistema compreende relações profissionais como: Operador de caixa e atendente de caixa, Desenvolvedor React e desenvolvedor frontend, Auxiliar de estoque e atividades de logística, Primeiro emprego e vagas que explicitamente não exigem experiência; não apresenta cargos relacionados como equivalentes sem informar a diferença.

#### USR-AI-05 — Ranking inteligente de vagas

- [ ] **USR-AI-05**: Cria estratégia de ranking determinística, configurável e testável; considera: compatibilidade com requisitos obrigatórios, correspondência de cargo, localização, remuneração, benefícios, jornada, regime de contratação, preferências adicionais, atualidade da vaga; requisitos obrigatórios aplicados antes do ranking; vaga que viola exigência explícita não apresentada como correspondência exata; dados desconhecidos não tratados como compatibilidade confirmada; evita apresentar pontuações percentuais de compatibilidade enganosas ou sem fundamentação.

#### USR-AI-06 — Memória conversacional

- [ ] **USR-AI-06**: Chatbot mantém filtros definidos durante a conversa; exemplo: Usuário "Quero vagas administrativas em Americana" → chatbot apresenta vagas admin em Americana → Usuário "Apenas as que pagam acima de R$ 2.500" → chatbot mantém cargo e cidade e adiciona filtro salarial → Usuário "Pode incluir Nova Odessa também" → mantém cargo e salário e amplia localização → Usuário "Esquece a exigência de salário" → remove exclusivamente filtro salarial; implementa: estado estruturado de pesquisa, adicionar/remover/alterar filtros, identificar nova pesquisa, reinicialização de contexto, isolamento de sessões e usuários; evita depender exclusivamente do envio de todo histórico conversacional à Groq.

#### USR-AI-07 — Ausência de resultados

- [ ] **USR-AI-07**: Quando não houver correspondências exatas: informa que nenhuma vaga atende integralmente aos critérios; não inventa vagas; não remove filtros silenciosamente; identifica quais critérios podem estar restringindo os resultados; sugere alterações relevantes; apresenta alternativas separadamente e identifica como resultados aproximados; exemplo: "Não encontrei vagas administrativas em Americana com salário confirmado acima de R$ 3.000. Encontrei vagas administrativas com salário não informado e vagas que atendem aos demais critérios em cidades próximas."; não afirma que vaga atende requisito quando informação não estiver disponível.

#### USR-AI-08 — Respostas fundamentadas

- [ ] **USR-AI-08**: Respostas são claras, naturais, objetivas e úteis; quando disponíveis, apresenta: cargo, empresa, cidade, salário, benefícios relevantes, requisitos, motivo da correspondência, link interno para detalhes da vaga; utiliza IDs reais recuperados do banco de dados; nunca gera links, identificadores ou informações inexistentes; quando possível, utiliza componentes de cards de vagas já existentes; não retorna grandes volumes de texto quando resultados estruturados forem mais úteis.

#### USR-AI-09 — Consultas específicas e comparações

- [ ] **USR-AI-09**: Permite que usuário faça perguntas sobre vagas encontradas anteriormente; exemplos: "Qual dessas vagas paga melhor?", "Qual oferece mais benefícios?", "Alguma delas não exige experiência?", "Quais ficam em Americana?", "Qual é o horário da segunda vaga?", "Como faço para me candidatar?", "Compare as duas primeiras.", "Mostre apenas as que possuem vale-transporte"; respostas utilizam exclusivamente informações disponíveis nas vagas referenciadas; cálculos, ordenações e comparações objetivas preferencialmente no backend; não gera links, identificadores ou informações inexistentes.

### GROQ — Groq Optimization and Model Configuration

#### GROQ-01 — Preservação do plano gratuito

- [ ] **GROQ-01**: Mantém Groq como provedor principal; não contrata serviços pagos ou introduz dependências financeiras obrigatórias; consulta documentação oficial atualizada (rate limits, models, structured outputs, prompting); verifica modelos ativos disponíveis na conta atual; avalia inicialmente openai/gpt-oss-20b e openai/gpt-oss-120b; não assume que modelo maior necessariamente será mais preciso para todas as tarefas; executa benchmarks utilizando anúncios reais anonimizados e consultas representativas; seleciona modelos considerando precisão, aderência ao schema, velocidade, consumo de tokens e disponibilidade gratuita.

#### GROQ-02 — Configuração independente por chatbot

- [ ] **GROQ-02**: Permite configuração independente de modelos e parâmetros para chatbot admin e chatbot usuário; avalia variáveis de ambiente equivalentes a: GROQ_ADMIN_MODEL, GROQ_USER_MODEL, GROQ_ADMIN_FALLBACK_MODEL, GROQ_USER_FALLBACK_MODEL, GROQ_MAX_CONCURRENT_REQUESTS; adapta nomes às convenções existentes; não expõe chaves de API no frontend; não duplica infraestrutura de integração com a Groq desnecessariamente.

#### GROQ-03 — Gerenciamento de rate limits

- [ ] **GROQ-03**: Implementa estratégia centralizada de controle de consumo considerando: requisições por minuto, requisições por dia, tokens por minuto, tokens por dia, janela de contexto, tokens reservados para resposta, consumo simultâneo dos dois chatbots, headers de rate limit retornados pela API; trata erros HTTP 429 respeitando retry-after; implementa fila de processamento, exponential backoff com jitter, tentativas limitadas, controle de concorrência, retomada de processamento, prevenção de chamadas redundantes, priorização configurável das requisições interativas; grandes importações administrativas não monopolizam desnecessariamente recursos do chatbot público; quando cota diária estiver esgotada, preserva operações pendentes e comunica claramente a indisponibilidade; não contorna limites do provedor por meio de múltiplas contas ou estratégias incompatíveis com termos.

#### GROQ-04 — Eficiência de tokens

- [ ] **GROQ-04**: Reduz consumo desnecessário de tokens: não envia banco de dados integralmente, não envia históricos conversacionais ilimitados, não repete informações desnecessárias, utiliza schemas objetivos, centraliza prompts de sistema, compacta contexto conversacional, realiza operações determinísticas fora da IA, utiliza cache seguro quando aplicável, evita múltiplas chamadas para operações que podem ser resolvidas localmente; prioriza qualidade e confiabilidade sobre redução indiscriminada de tokens.

#### GROQ-05 — Processamento inteligente em lotes

- [ ] **GROQ-05**: Sistema de chunking respeita limites reais do modelo e da conta, reserva espaço para prompt, schema e resposta, prioriza divisões por vagas ou mensagens completas, evita separar salários, contatos ou benefícios da vaga correspondente, recupera informações complementares quando vaga atravessa múltiplos lotes, consolida resultados sem duplicidades, identifica respostas interrompidas por limite de tokens, permite reprocessamento individual de lotes; não utiliza divisão fixa por quantidade de caracteres apenas.

### INT — Integration Between Chatbots

#### INT-AI-01 — Contrato compartilhado de dados

- [ ] **INT-AI-01**: Garante que informações extraídas pelo chatbot administrativo estejam disponíveis para busca do chatbot do usuário; audita todos os campos extraídos e identifica quais podem ser pesquisados, filtrados ou utilizados no ranking; exemplo: se chatbot admin extrai informações sobre escala, benefícios, experiência, jornada e salário, chatbot usuário deverá conseguir utilizar essas informações em suas pesquisas; evita campos extraídos que são persistidos apenas como texto quando poderiam ser representados de maneira estruturada; cria contrato consistente entre: extração, normalização, validação, persistência, indexação, busca, apresentação.

#### INT-AI-02 — Compatibilidade com dados existentes

- [ ] **INT-AI-02**: Alterações preservam vagas já cadastradas; caso seja necessário modificar schemas: cria migrations seguras, preserva informações existentes, avalia necessidade de backfill, mantém compatibilidade com registros antigos, trata campos desconhecidos, evita perda de dados, documenta estratégias de rollback; não executa operações destrutivas ou reprocessamentos em massa sem aprovação administrativa.

#### INT-AI-03 — Fonte única de verdade

- [ ] **INT-AI-03**: Chatbot administrativo e chatbot do usuário não mantêm bases de informações divergentes; vagas publicadas, editadas, expiradas, removidas ou desativadas refletem corretamente nas pesquisas; somente vagas elegíveis para exibição pública retornadas ao usuário; implementa invalidação de cache quando necessária.

### Security and Observability

#### SEC-01 — Segurança contra prompt injection

- [ ] **SEC-01**: Trata textos de vagas, mensagens copiadas do WhatsApp e solicitações dos usuários como dados não confiáveis; implementa mecanismos para impedir que conteúdos externos alterem instruções de sistema, solicitem exposição de prompts internos, acessem variáveis de ambiente, revelem chaves de API, executem consultas não autorizadas, acessem informações administrativas, acessem dados de outros usuários, ou publiquem/alterem vagas sem autorização; separa permissões e responsabilidades dos dois chatbots; limita ferramentas e operações disponibilizadas à IA; implementa controles de uso no chatbot público para prevenir abuso da cota compartilhada; minimiza envio e armazenamento de dados pessoais desnecessários; não considera identificações de remetentes de WhatsApp automaticamente como contatos autorizados para divulgação; avalia conformidade com políticas de privacidade e proteção de dados do projeto.

#### OBS-01 — Observabilidade e métricas

- [ ] **OBS-01**: Implementa ou aprimora métricas para acompanhar: modelo utilizado, latência, tokens de entrada e saída, quantidade de requisições, respostas inválidas, falhas de extração, erros 429, erros de infraestrutura, vagas processadas, duplicidades detectadas, pesquisas sem resultados, falhas de validação, uso de fallback; evita armazenar dados pessoais, conteúdos sensíveis e chaves de API em logs; cria mensagens de erro compreensíveis para administradores e usuários; não apresenta detalhes internos da infraestrutura ao usuário final.

#### TST-01 — Testes e benchmark de qualidade

- [ ] **TST-01**: Cria suíte de testes dedicada aos chatbots; testes extração administrativa: vaga simples, texto com múltiplas vagas, vagas de empresas diferentes, textos extensos, salário ausente, faixas salariais, salário mais comissão, benefícios abreviados, informações contraditórias, contatos inválidos, vagas duplicadas, vagas incompletas, mensagens que não são anúncios, tentativas de prompt injection, falhas parciais durante processamento em lote; testes busca conversacional: busca exata por cargo, busca por sinônimos, busca por categoria, múltiplas cidades, faixas salariais, salário desconhecido, combinação de filtros, exclusão de critérios, alteração de filtros durante conversa, preferências flexíveis, requisitos obrigatórios, ausência de resultados, comparação de vagas, vagas expiradas, tentativas de acesso não autorizado; métricas de qualidade: estabelece baseline e compara resultados antes/after alterações; metas iniciais sugeridas: 100% respostas aceitas pela aplicação válidas conforme schema, zero vagas inventadas nos testes de busca, zero informações críticas inventadas no conjunto de avaliação, zero vazamento de vagas não publicadas nos testes, pelo menos 95% de precisão nos campos críticos explicitamente informados em anúncios representativos, pelo menos 95% de interpretação correta de filtros obrigatórios no conjunto de avaliação, processamento de textos extensos sem truncamento silencioso, recuperação consistente de falhas transitórias; avalia precisão e recall separadamente; documenta tamanho, limitações e representatividade do conjunto de testes; utiliza mocks para testes automatizados e chamadas reais controladas para benchmarks de integração, respeitando cota gratuita.

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Reconstruir o projeto indiscriminadamente | Alterações devem evoluir a implementação existente, não reescrever funcionalidades |
| Introduzir serviços pagos | Manter operação inicialmente gratuita usando tiers gratuitos (Neon, Groq, Vercel, Turnstile) |
| Adicionar banco vetorial apenas por tendência tecnológica | Apenas se houver benefício demonstrável e custo-zero |
| Criar abstrações desnecessárias | Priorizar soluções simples, escaláveis, testáveis e sustentáveis |
| Substituir funcionalidades estáveis sem justificativa | Preservar stack tecnológica existente e identidade visual/acessibilidade do sistema |

## Traceability

Which phases cover which requirements. Updated by milestone audit gap-closure planning (2026-12-06).

| Requirement | Phase | Status |
|-------------|-------|--------|
| ADM-AI-01 | Phase 39 | Complete |
| ADM-AI-02 | Phase 39 | Complete |
| ADM-AI-03 | Phase 39 | Complete |
| ADM-AI-04 | Phases 39/40/44 | Complete (evidence: 39-VERIFICATION ADM-AI-01..03, 40-VERIFICATION ADM-AI-05..07, 44-COVERAGE-AUDIT.md; existing schema + safe representations, no new columns) |
| ADM-AI-05 | Phase 40 | Complete |
| ADM-AI-06 | Phase 40 | Complete |
| ADM-AI-07 | Phase 40 | Complete |
| ADM-AI-08 | Phase 41 | Complete (UAT 3/3 passed 2026-12-06) |
| ADM-AI-09 | Phase 41 | Complete (UAT 3/3 passed 2026-12-06) |
| USR-AI-01 | Phase 42 | Pending |
| USR-AI-02 | Phase 42 | Pending |
| USR-AI-03 | Phase 42 | Pending |
| USR-AI-04 | Phase 42/43 | Pending |
| USR-AI-05 | Phase 42 | Pending |
| USR-AI-06 | Phase 43 | Pending |
| USR-AI-07 | Phase 43 | Pending |
| USR-AI-08 | Phase 43 | Pending |
| USR-AI-09 | Phase 43 | Pending |
| GROQ-01 | Unmapped (not in v1.7 audit scope) | Pending |
| GROQ-02 | Unmapped (not in v1.7 audit scope) | Pending |
| GROQ-03 | Unmapped (not in v1.7 audit scope) | Pending |
| GROQ-04 | Unmapped (not in v1.7 audit scope) | Pending |
| GROQ-05 | Unmapped (not in v1.7 audit scope) | Pending |
| INT-AI-01 | Unmapped (not in v1.7 audit scope) | Pending |
| INT-AI-02 | Unmapped (not in v1.7 audit scope) | Pending |
| INT-AI-03 | Unmapped (not in v1.7 audit scope) | Pending |
| SEC-01 | Unmapped (not in v1.7 audit scope) | Pending |
| OBS-01 | Unmapped (not in v1.7 audit scope) | Pending |
| TST-01 | Unmapped (not in v1.7 audit scope) | Pending |

**Coverage:**
- v1.7 requirements: 29 total
- Mapped to phases (39-44): 18
- Unmapped (declared, outside v1.7 audit scope): 11
- Audit-gapped (v1.7): 0 unsatisfied after mapping (ADM-AI-04 closed by evidence in Phase 44 audit -> Phases 39/40/44; USR-AI-01..09 -> Phases 42-43 pending planning)

---

**Requirements defined:** 2026-12-03
**Last updated:** 2026-12-06 after `/gsd-plan-milestone-gaps` (v1.7 audit gap closure planning)