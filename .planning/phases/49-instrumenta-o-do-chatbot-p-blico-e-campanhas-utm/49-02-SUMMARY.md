# Plan 49-02 Summary: Instrumentação do Chatbot Público e Isolamento Administrativo

## Execution Highlights

- **Task 1 (Encaminhamento de Match Bucket)**: Atualizadas as interfaces e repasse de `matchBucket` em `ChatResultItem.tsx`, `ChatResultsList.tsx` e `ChatThread.tsx` para sinalizar explicitamente o bucket (`"exact" | "approximate" | "alternative"`) no clique das vagas do chat.
- **Task 2 (Instrumentação do ChatWidget)**:
  - Adicionado envio do evento `chatbot_open` com `trigger_location: "floating_launcher"` ao abrir o chat.
  - Adicionado envio do evento `chatbot_message_sent` nas ações de nova mensagem, retry, carregar mais e filtros, registrando metadados (`message_length`, `turn_number`, `has_active_filters`, `action_type`) sem expor prompts ou texto do usuário.
  - Medida latência (`performance.now()`) e disparados `chatbot_results_returned` e `chatbot_no_results` em respostas bem-sucedidas.
  - Implementado helper `classifyChatError` e envio de `chatbot_error` com códigos técnicos padronizados e tempo de resposta.
  - Adicionado envio de `chatbot_job_click` e `chatbot_apply_to_board` e repasse de `sourceType="chatbot"` ao `JobDetailDialog`.
- **Task 3 (Testes de Suíte e Contrato)**: Criado `frontend/lib/analytics/chatbotEvents.test.ts` cobrindo todos os 7 eventos do chatbot, verificação de contrato estático e isolamento de tráfego/rotas administrativas.

## Verification Results

Todos os 12 arquivos de teste em `lib/analytics` (82 testes no total) passaram sem regressões.

```bash
npm --prefix frontend test -- lib/analytics
# 12 passed (12) - 82 tests passed
```

## Commits Created

- `feat(49-02): instrument public chatbot events and enforce admin isolation`
