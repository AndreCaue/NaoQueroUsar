---
phase: 36-social-draft-auto-prefill-and-readiness-ux
plan: "05"
subsystem: admin-social
tags: [nextjs, admin, facebook, instagram, consent]
dependency-graph:
  requires: [36-03, 36-04]
  provides: [provider-readiness-ui, manual-social-registration]
  affects: [review, social-posts]
tech-stack:
  added: []
  patterns: [stored-readiness, explicit-consent, provider-local-state]
key-files:
  created:
    - frontend/lib/socialReadiness.ts
    - frontend/lib/socialReadiness.test.ts
  modified:
    - frontend/lib/api.ts
    - frontend/app/admin/review/EditJobDialog.tsx
    - frontend/app/admin/review/ReviewQueue.tsx
    - frontend/app/admin/social-posts/SocialPostsClient.tsx
key-decisions:
  - O editor permanece aberto após salvar a vaga para mostrar rascunhos ausentes que foram preenchidos.
  - O diálogo da lista social reutiliza o editor de um único provedor e atualiza apenas o item registrado.
  - A prévia existente é carregada com GET autenticado e a preparação explícita tem prioridade sobre leitura atrasada.
requirements-completed: [SOCL-01, SOCL-02, SOCL-03]
completed: 2026-11-30
---

# Fase 36 Plano 05 — Revisão e publicação social por plataforma

As telas de revisão e publicações sociais exibem prontidão e consentimento efetivo de Facebook e Instagram. Rascunhos continuam visíveis quando uma integração está indisponível. O registro para vaga publicada requer revisão e ação explícita no provedor escolhido.

## Tarefas

| Tarefa | Entrega | Commit |
| --- | --- | --- |
| 36-05-01 | Contratos da API, estados independentes, consentimento explícito, textos e avisos de prefill na revisão | `c03c8bb` |
| 36-05-02 | Diálogo social, agendamento/registro manual, reautorização e bloqueios na lista | `dcf6fcf` |
| Ajuste após navegação | Aviso de IA só com falha sinalizada pela API e texto de registro manual para vaga publicada | `72900fc` |

## Verificação

- `npm test` — 45 testes aprovados, incluindo seis guardas sociais.
- `npm run lint` — zero erros, 13 avisos da linha de base.
- `npx --no-install tsc --noEmit --incremental false` — aprovado.
- O orquestrador executa o build e a verificação no navegador com respostas simuladas e registra o resultado na verificação da fase.

## Desvios

- O contrato inicial expunha somente a preparação da imagem do Instagram por POST. O editor consome o novo GET autenticado incluído pelo orquestrador para exibir uma prévia já armazenada quando a integração está indisponível.

## Self-Check: PASSED

Os arquivos criados e os commits das duas tarefas foram conferidos no checkout.
