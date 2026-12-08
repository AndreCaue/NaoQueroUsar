# Phase 47: Privacidade, Consent Mode v2 e Exclusão de Tráfego Interno - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-08
**Phase:** 47-Privacidade, Consent Mode v2 e Exclusão de Tráfego Interno
**Areas discussed:** Banner de Consentimento, Consent Mode v2 Basic, Exclusão de Tráfego Interno, Política de Privacidade

---

## Banner de Consentimento

### Pergunta 1: Posicionamento na tela
| Option | Description | Selected |
|--------|-------------|----------|
| Barra fixa discreta no rodapé (bottom bar) | Ocupa pouco espaço, não bloqueia as vagas e evita sobrepor o botão do chatbot no canto inferior direito | ✓ |
| Card flutuante no canto inferior esquerdo | Compacto no desktop e largura total no mobile, mantendo o canto direito livre para o chatbot | |
| Você decide | Escolher o layout mais limpo para mobile-first sem conflito com o ChatLauncher | |

**User's choice:** Barra fixa discreta no rodapé (bottom bar)  
**Notes:** Mantém foco nas vagas e evita colisão com o `ChatLauncher`.

### Pergunta 2: Persistência e revogação
| Option | Description | Selected |
|--------|-------------|----------|
| Persistir em localStorage + link "Preferências de cookies" no rodapé e botão em /privacidade | Permite alterar/revogar a qualquer momento pelo rodapé público e pela página de privacidade | ✓ |
| Persistir em cookie próprio + link apenas no rodapé público | Alternativa baseada em cookie | |
| Você decide | Usar a abordagem padrão mais simples para client-side Next.js | |

**User's choice:** Persistir em `localStorage` + link no rodapé + botão em `/privacidade`  
**Notes:** Garante acesso fácil para alteração/revogação em qualquer página pública.

---

## Consent Mode v2 Basic

### Pergunta 1: Carregamento do script GTM quando pendente ou rejeitado
| Option | Description | Selected |
|--------|-------------|----------|
| Só injetar o script do GTM após o usuário clicar em "Aceitar" | Zero chamadas de rede para o Google enquanto pendente/rejeitado (Basic estrito), mantendo ad_* sempre 'denied' | ✓ |
| Carregar o GTM desde o início com consent default 'denied' | Facilita inspeção no Tag Assistant antes do aceite, dependendo das regras do GTM para segurar o GA4 | |
| Você decide | Seguir o padrão oficial do Basic Consent Mode v2 com menor impacto de rede/LCP | |

**User's choice:** Só injetar o script do GTM após o usuário clicar em "Aceitar" (Basic estrito)  
**Notes:** Garante zero requisições ao Google antes do consentimento explícito e preserva `ad_storage`, `ad_user_data` e `ad_personalization` sempre em `'denied'`.

### Pergunta 2: Eventos antes do aceite
| Option | Description | Selected |
|--------|-------------|----------|
| Não enviar eventos enquanto pendente/rejeitado; ao aceitar, disparar apenas page_view atual e seguintes | Sem fila retroativa, conformidade LGPD estrita | ✓ |
| Armazenar eventos da sessão em buffer na memória | Enviaria eventos passados em lote ao aceitar | |
| Você decide | Garantir conformidade LGPD estrita sem fila retroativa | |

**User's choice:** Não enviar eventos antes do aceite; ao aceitar, disparar o `page_view` atual e os eventos seguintes  
**Notes:** Evita coleta retroativa de interações prévias ao consentimento.

---

## Exclusão de Tráfego Interno

### Pergunta 1: Comportamento em dev, previews e testes automatizados
| Option | Description | Selected |
|--------|-------------|----------|
| Bloquear carregamento do GTM e push para dataLayer em dev/localhost/previews/webdriver, mantendo apenas console.debug("[Analytics]") em dev | Inspeção local preservada sem chamadas de rede ao GTM/GA4 | ✓ |
| Bloquear tudo inclusive console.debug fora de produção | Sem logs locais em dev | |
| Você decide | Manter console.debug local em dev sem nenhuma chamada de rede ao GTM/GA4 | |

**User's choice:** Bloquear GTM e `dataLayer.push` em dev/localhost/previews/webdriver, mantendo `console.debug("[Analytics]")` apenas em dev  
**Notes:** Alinhado com a decisão D-04 da Fase 46.

### Pergunta 2: Sessão admin autenticada em páginas públicas
| Option | Description | Selected |
|--------|-------------|----------|
| Se houver token admin (nqu_admin_token) ativo no navegador, bloquear GTM e eventos mesmo nas páginas públicas (/) | Garante exclusão total do tráfego do administrador | ✓ |
| Bloquear apenas nas rotas /admin/* | Permitiria rastrear o admin quando navegando no board público | |
| Você decide | Priorizar exclusão total do tráfego do admin logado | |

**User's choice:** Bloquear GTM e eventos mesmo nas páginas públicas (`/`) quando `nqu_admin_token` estiver ativo  
**Notes:** Evita poluição de métricas quando o admin confere vagas publicadas no board.

---

## Política de Privacidade

### Pergunta 1: Escopo da atualização em /privacidade
| Option | Description | Selected |
|--------|-------------|----------|
| Atualizar seções existentes + explicação objetiva de GTM, GA4, Consent Mode v2 (sem anúncios, sem PII), garantia de uso sem consentimento e botão in-page | Cobertura completa de LGPD e transparência | ✓ |
| Manter texto enxuto apenas substituindo o trecho condicional do Google Analytics por nota curta | Menor detalhamento | |
| Você decide | Manter linguagem clara, acessível e alinhada ao restante da página | |

**User's choice:** Atualização completa das seções de cookies/analytics + explicação objetiva de GTM, GA4, Consent Mode v2 e botão in-page de preferências  
**Notes:** Preserva as seções existentes de WhatsApp e Meta/Facebook/Instagram.

---

## the agent's Discretion

- Nome exato da chave de `localStorage` e estrutura do módulo de consentimento em `frontend/lib/analytics/`.
- Ajustes visuais exatos da barra fixa no rodapé no dark mode e compatibilidade de `z-index` com `ChatLauncher` e modais.
- Localização do guia de filtro de tráfego interno no GA4 em `docs/`.

## Deferred Ideas

None — discussion stayed within phase scope
