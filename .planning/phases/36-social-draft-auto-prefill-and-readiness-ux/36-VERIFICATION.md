---
phase: 36-social-draft-auto-prefill-and-readiness-ux
verified: 2026-11-30T18:11:17Z
status: passed
score: 13/13 must-haves verified
overrides_applied: 0
---

# Fase 36 — Verificação de rascunhos e prontidão social

**Objetivo** Gerar rascunhos úteis para Facebook e Instagram nos pontos previstos da revisão administrativa, preservar edições e exigir prontidão e autorização válidas antes do envio.

## Comportamentos verificados

| # | Critério | Estado | Evidência |
| --- | --- | --- | --- |
| 1 | Extração, edição e aprovação direta preenchem rascunhos ausentes por plataforma | Verificado | `extract.py:143` e `admin.py:332,382` chamam o prefill após persistir a vaga. Os templates determinísticos usam os dados disponíveis e dispensam IA. |
| 2 | O painel mostra rascunhos com prontidão independente e controles de envio protegidos | Verificado | `EditJobDialog.tsx` usa prontidão por provedor, preserva a legenda e carrega a prévia armazenada por GET. `socialReadiness.ts` bloqueia envio com prontidão ausente, desconhecida ou inválida. |
| 3 | O prefill preserva o texto e o estado anteriores, inclusive sob concorrência, sem iniciar envio | Verificado | `draft_prefill.py` só insere ausências via `insert_missing_draft`. A restrição única aceita `ON CONFLICT DO NOTHING` em `social_posts.py:54`. A aprovação reúne candidatos antes de executar o prefill. |
| 4 | Uma falha social preserva a vaga e permite preencher o outro provedor | Verificado | A gravação principal antecede transações separadas por provedor. `draft_prefill.py:51,68` captura falhas e grava o marcador quando a transação auxiliar permite. |
| 5 | Verificação da mesma conta e destino mantém autorização | Verificado | `rotate_changed_readiness_revisions` compara os estados e destinos anteriores em `readiness.py:63`. |
| 6 | Perda de prontidão ou troca de destino invalida a revisão atingida | Verificado | `meta_oauth.py` aplica a rotação de revisões na transação de integração. Publicações exigem igualdade com a revisão pronta do provedor. |
| 7 | Migração preserva histórico e exige reautorização quando falta vínculo válido | Verificado | `0010_social_draft_readiness.py` preserva estado e agenda, deixa a revisão de consentimento legada nula e altera o padrão de novas publicações para desabilitado. |
| 8 | Texto visível pode ser editado com integração indisponível conforme o estado do rascunho | Verificado | Operações de rascunho são separadas da rota de consentimento. O painel respeita o bloqueio de rascunhos congelados e permite edição dos rascunhos disponíveis. |
| 9 | Salvar ou gerar texto preserva o vínculo de autorização. Habilitar compara a revisão atual | Verificado | `admin.py` separa as rotas. O PUT de consentimento valida prontidão e revisão sob lock, e grava a revisão consentida. |
| 10 | Aprovação registra somente candidatos preexistentes e elegíveis | Verificado | A aprovação registra após reler o candidato sob lock. A pré-validação de Instagram ocorre somente para o candidato elegível. Mudanças de texto invalidam o candidato de qualquer plataforma. |
| 11 | Admin revisa e registra ou agenda um rascunho de vaga publicada por ação explícita | Verificado | `SocialPostsClient.tsx` abre o diálogo por provedor. O registro chama a rota protegida com a revisão observada. O servidor valida a vaga publicada e o consentimento. |
| 12 | Fila, retentativa e envio ficam suspensos após perda de prontidão até nova autorização | Verificado | `social_posts.py` aplica a guarda na seleção e no claim. `publish_pipeline.py` relê o vínculo antes das consultas de reconciliação e das operações de publicação. |
| 13 | Repetição e workers concorrentes preservam idempotência e reconciliação | Verificado | O claim usa lock e confirma a propriedade da tentativa. O destino e a identidade da tentativa de Instagram são persistidos antes da escrita externa. Estado ambíguo de destino divergente ou desconhecido permanece bloqueado. |

## Artefatos e conexões

| Plano | Artefato | Fluxo conferido |
| --- | --- | --- |
| 36-01 | `backend/app/services/social/readiness.py` | `meta_oauth.py` chama a rotação sobre a identidade e os destinos persistidos. As rotas e o worker consomem as revisões resultantes. |
| 36-02 | `backend/app/services/social/draft_prefill.py` | Extração e rotas administrativas chamam `ensure_social_drafts` com IDs persistidos. A função carrega a vaga e grava por provedor. |
| 36-03 | `backend/app/api/v1/admin.py` | GET de prontidão deriva o resultado da conta e dos posts persistidos. PUT atualiza o consentimento efetivo. A aprovação relê os mesmos dados antes do registro. |
| 36-04 | `backend/app/services/social/publish_pipeline.py` | Aprovação, registro manual, retentativa e worker passam pelo claim da fila e pelas guardas do provedor. O adaptador de Instagram chama as guardas durante a tentativa. |
| 36-05 | `frontend/app/admin/social-posts/SocialPostsClient.tsx` | A lista renderiza itens retornados pela API, incluindo status e prontidão, abre o editor para a vaga real e atualiza a linha do provedor afetado. O editor carrega rascunho, prontidão e prévia de rotas próprias. |

A busca textual do GSD não reconhece imports Python por módulo a partir do caminho com extensão. As ligações foram conferidas pelos imports, chamadas e resultados usados no código.

## Requisitos

| Requisito | Planos | Estado |
| --- | --- | --- |
| SOCL-01 | 36-02, 36-05 | Satisfeito pelos critérios 1 e 4. |
| SOCL-02 | 36-01, 36-03, 36-04, 36-05 | Satisfeito pelos critérios 2, 5, 6 e 8 a 12. |
| SOCL-03 | 36-01 a 36-05 | Satisfeito pelos critérios 3, 7, 9, 10, 12 e 13. |

## Validação executada

- Verificação direta de `npm test -- lib/socialReadiness.test.ts` com seis testes aprovados. A suíte do frontend totalizou 45 testes, o ESLint registrou zero erros e 13 avisos preexistentes, e o build de produção passou.
- As seleções do PostgreSQL dedicado cobriram upgrade e downgrade, autorizações legadas, concorrência do prefill, consentimento, aprovação, retentativa e reconciliação. A versão inicial dos testes usou expansão local da coluna de controle do Alembic para acomodar uma revisão anterior à fase.
- A validação pelo navegador usou API simulada. No desktop, Facebook pronto e Instagram indisponível mantiveram ações independentes e a prévia armazenada visível. Escape devolveu o foco a Editar. Em 360 px, Instagram pronto e Facebook indisponível permitiram registro independente, com alvo de 44 px e sem rolagem horizontal. Os registros simulados alteraram apenas a linha do provedor escolhido.
- A revisão de código levou a correções de isolamento de respostas do diálogo, validação do candidato OAuth, comparação do texto antes do registro e revalidação do destino durante a reconciliação. Nenhum marcador de implementação pendente foi encontrado nos fluxos verificados.

A execução ampla do backend registrou 539 aprovações e três testes ao vivo do Turnstile ignorados. O teste de configuração padrão, afetado pela URL fictícia da execução ampla, passou em execução separada sem essa variável. As duas falhas restantes estão fora da fase 36. A asserção textual da migração de cidades falha com as alterações locais da fase 34 e o teste de intenção foi reproduzido no commit anterior à fase, `daec663`.
