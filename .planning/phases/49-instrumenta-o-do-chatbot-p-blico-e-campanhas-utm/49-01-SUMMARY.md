# Plan 49-01 Summary: Contratos de Chatbot e Camada de Atribuição UTM

## Execution Highlights

- **Task 1 (Contratos de Eventos)**: Atualizados os contratos tipados em `frontend/lib/analytics/types.ts` (`ChatbotMessageSentParams`, `ChatbotResultsReturnedParams`, `ChatbotJobClickParams`, `ChatbotNoResultsParams`, `ChatbotErrorParams`, `ChatbotApplyToBoardParams`) e adicionado `"chatbot"` a `JobViewSourceType` em `viewDeduplication.ts`.
- **Task 2 (Módulo UTM)**: Criado o módulo `frontend/lib/analytics/utm.ts` com funções `parseUtmParamsFromSearch`, `getStoredUtmParams`, `captureUtmParamsFromWindow`, `clearStoredUtmParams` e constantes `UTM_STORAGE_KEY = "nqu_utm_params"`. Coberto por 8 testes unitários em `utm.test.ts`.
- **Task 3 (Integração)**: Integrada a captura passiva no `AnalyticsProvider` e enriquecimento no `AnalyticsService.trackEvent`. Exportadas funções via `index.ts`.

## Verification Results

Todos os 11 arquivos de teste em `lib/analytics` (72 testes no total) passaram sem regressões.

```bash
npm --prefix frontend test -- lib/analytics
# 11 passed (11) - 72 tests passed
```

## Commits Created

- `feat(49-01): extend chatbot event contracts and JobViewSourceType`
- `feat(49-01): create utm.ts module with tests for parsing, sanitization and last-touch persistence`
- `feat(49-01): integrate utm capture and tracking enrichment into AnalyticsProvider and AnalyticsService`
