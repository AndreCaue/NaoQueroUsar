# Phase 46: Infraestrutura Centralizada de Analytics e Integração GTM/GA4 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-07
**Phase:** 46-Infraestrutura Centralizada de Analytics e Integração GTM/GA4
**Areas discussed:** Resiliência e Fallback a Bloqueadores

---

## Resiliência e Fallback a Bloqueadores

| Option | Description | Selected |
|--------|-------------|----------|
| (Recomendado) No-op silencioso com try/catch global e log em dev | Executa sem quebrar a UI nem poluir o console do usuário final em produção | ✓ |
| Fila em memória / Buffer | Guarda até 50 eventos recentes para reenviar se o GTM carregar posteriormente | |
| Console.warn em produção | Registra alertas de carregamento/bloqueio no console do navegador | |

**User's choice:** (Recomendado) No-op silencioso com try/catch global e log em dev (Executa sem quebrar a UI nem poluir o console do usuário final em produção)
**Notes:** Definido no-op silencioso em produção com try/catch global e logging apenas via console.debug em dev.

---

| Option | Description | Selected |
|--------|-------------|----------|
| (Recomendado) Garantir array inicial window.dataLayer = window.dataLayer || [] antes do push | Evita perda de eventos pré-hidratação | ✓ |
| Descartar se dataLayer não existir | Apenas rastrear se o script do GTM já estiver totalmente ativo | |
| Você decide | Critério do builder | |

**User's choice:** (Recomendado) Garantir array inicial window.dataLayer = window.dataLayer || [] antes do push (Evita perda de eventos pré-hidratação)
**Notes:** Garante que o dataLayer é inicializado com array antes do envio se o script do GTM ainda não estiver totalmente pronto.

---

| Option | Description | Selected |
|--------|-------------|----------|
| (Recomendado) Fallback seguro enviando valor sanitizado neutro (ex: '[sanitized]' / '[invalid_url]') sem cancelar o evento | Preserva a contagem de disparos sem expor PII ou falhar a execução | ✓ |
| Cancelar o disparo do evento inteiro | Previne vazamento acidental de PII em caso de falha no parser | |
| Você decide | Critério do builder | |

**User's choice:** (Recomendado) Fallback seguro enviando valor sanitizado neutro (ex: '[sanitized]' / '[invalid_url]') sem cancelar o evento
**Notes:** Fallback neutro sem descartar o evento inteiro.

---

| Option | Description | Selected |
|--------|-------------|----------|
| (Recomendado) console.debug formatado com prefixo [Analytics] e payload sanitizado | Apenas em ambiente de desenvolvimento | ✓ |
| Sem logs no console em ambiente nenhum | Silênio total em dev e prod | |
| Você decide | Critério do builder | |

**User's choice:** (Recomendado) console.debug formatado com prefixo [Analytics] e payload sanitizado (Apenas em ambiente de desenvolvimento)
**Notes:** Logs de depuração via console.debug apenas em desenvolvimento.

---

## Claude's Discretion

- Organização dos arquivos em `frontend/lib/analytics/`.
- Regras de expressões regulares para sanitização de PII (e-mail, telefone BR, tokens e truncamento em 100 caracteres GA4).

## Deferred Ideas

None — discussion stayed within phase scope
