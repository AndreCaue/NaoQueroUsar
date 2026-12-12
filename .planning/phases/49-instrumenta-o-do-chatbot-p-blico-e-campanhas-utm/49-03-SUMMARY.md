# Plan 49-03 Summary: Documentação de Taxonomia UTM e Garantia de Links Internos Limpos

## Execution Highlights

- **Task 1 (Documentação de Taxonomia UTM)**: Criado `docs/analytics-setup.md` com a seção oficial de Taxonomia de Campanhas e Parâmetros UTM, definindo padronização estrita em `kebab-case` minúsculas, sanitização contra PII no cliente, persistência *last-touch* em `sessionStorage` (`nqu_utm_params`), tabela de referência dos 5 parâmetros e URLs prontas para Instagram, Facebook, WhatsApp e Google.
- **Task 2 (Contrato de Links Internos Limpos)**: Adicionado bloco de teste em `frontend/lib/analytics/utm.test.ts` comprovando que `buildBoardHref` gera URLs limpas sem anexar ou propagar parâmetros `utm_*`, mesmo quando `sessionStorage` e `window.location.search` contêm UTMs ativas.

## Verification Results

- `npm --prefix frontend test -- lib/analytics`: 12 test files passed, 83 tests passed.
- `npx tsc --noEmit` (em `frontend/`): passou com 0 erros de tipagem.

## Commits Created

- `feat(49-03): document UTM taxonomy and verify clean internal board links`
