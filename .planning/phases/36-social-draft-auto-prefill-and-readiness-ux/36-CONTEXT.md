# Fase 36 — Preenchimento automático e prontidão dos rascunhos sociais

**Data da discussão** 2026-11-30  
**Status** Pronto para planejamento

<domain>
## Escopo

Preencher rascunhos de Facebook e Instagram no fluxo de extração e revisão de vagas e controlar as ações de publicação conforme a prontidão de cada plataforma. Cobre SOCL-01, SOCL-02 e SOCL-03.
</domain>

<decisions>
## Decisões

- **D-01 — Gatilhos.** Tentar garantir os dois rascunhos após persistir cada vaga extraída, ao salvar a edição na revisão e ao aprovar diretamente da fila. Cada gatilho tenta preencher os rascunhos faltantes de forma idempotente. Um rascunho criado durante a aprovação fica disponível para revisão posterior e permanece fora da fila de publicação dessa aprovação.
- **D-02 — Texto inicial.** Usar um modelo determinístico para cada plataforma com os dados disponíveis da vaga. Omitir informações ausentes. O prefill funciona sem chamada adicional à IA.
- **D-03 — Reconexão.** A prontidão armazenada é avaliada por plataforma. Quando uma integração volta a ficar pronta, o admin precisa habilitar explicitamente a publicação do rascunho nessa plataforma antes de seguir pelo fluxo manual, mesmo quando ela já havia sido habilitada antes da perda de prontidão. Reconectar atualiza apenas a prontidão. Enquanto a plataforma estiver indisponível, manter o rascunho visível com o aviso em pt-BR e os controles de publicação desabilitados.
- **Restrições do prefill.** Isolar falhas por plataforma e preservar a conclusão da operação principal da vaga. Preservar rascunhos editados, congelados ou publicados. O prefill se limita à preparação do rascunho e funciona com a prontidão armazenada, sem sondagem ao Meta Graph durante a extração ou revisão.
</decisions>

<canonical_refs>
## Referências canônicas

- `.planning/ROADMAP.md` — Escopo, critérios de sucesso e dependência da fase 36.
- `.planning/REQUIREMENTS.md` — SOCL-01, SOCL-02 e SOCL-03.
- `.planning/STATE.md` — Decisões anteriores sobre aprovação da vaga e isolamento entre plataformas.
- `.planning/phases/36-social-draft-auto-prefill-and-readiness-ux/36-UI-SPEC.md` — Contrato visual existente para avisos por plataforma, visibilidade e ações desabilitadas. O documento ainda está em rascunho.
</canonical_refs>

<code_context>
## Pontos de integração

- `backend/app/api/v1/extract.py` — Persistência de vagas extraídas em POST /extract.
- `backend/app/api/v1/admin.py` — PUT de edição, PATCH de aprovação e rotas sociais existentes. A aprovação já consulta a habilitação do Instagram. O planejamento deve verificar o controle equivalente no Facebook e aplicar a habilitação explícita aos dois fluxos.
- `backend/app/crud/social_posts.py` — Operações existentes de persistência de rascunhos sociais.
- `frontend/app/admin/review/EditJobDialog.tsx` e `frontend/app/admin/review/ReviewQueue.tsx` — Superfícies existentes de edição de rascunho e aprovação direta.
</code_context>

<deferred>
## Ideias adiadas

Nenhuma.
</deferred>
