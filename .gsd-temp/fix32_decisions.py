from pathlib import Path

repls = [
    (
        '.planning/phases/32-hardening-regression-operations/32-01-PLAN.md',
        '''must_haves:
  truths:
    - "Cada cenário HARD-01 nomeado (draft/validação IG, idempotência, retry, ambiguidade, rate limit, mapeamento de erros, caracterização/regressão FB) está mapeado para teste automatizado rastreável com comando e resultado."
    - "Facebook Regression Gate cobre o ciclo completo FB (draft/geração, aprovação/site-first, publish assíncrono, status/logs seguros, retry/idempotência, reconexão/erro seguro) sem regressão causada por IG."
    - "Testes HARD-01 são backend-first pytest, usam contratos comportamentais e não expõem segredos/tokens."''',
        '''must_haves:
  truths:
    - "Cada cenário HARD-01 nomeado (draft/validação IG, idempotência, retry, ambiguidade, rate limit, mapeamento de erros, caracterização/regressão FB) está mapeado para teste automatizado rastreável com comando e resultado."
    - "Facebook Regression Gate cobre o ciclo completo FB (draft/geração, aprovação/site-first, publish assíncrono, status/logs seguros, retry/idempotência, reconexão/erro seguro) sem regressão causada por IG."
    - "Testes HARD-01 são backend-first pytest, usam contratos comportamentais e não expõem segredos/tokens."
    - "Decisões travadas cobertas neste plano: D-01, D-02, D-03, D-04, D-05, D-06, D-07, D-08, D-15, D-16."'''
    ),
    (
        '.planning/phases/32-hardening-regression-operations/32-02-PLAN.md',
        '''must_haves:
  truths:
    - "Operador encontra em uma única fonte operacional as orientações de env vars, checklist manual Meta, expiração/reconexão/rotação de token e troubleshooting de estados de publicação Instagram."
    - "Evidência de Phase 32 separa claramente cobertura automatizada de handoff manual Meta, sem afirmar execução manual não realizada."
    - "Facebook Regression Gate aparece como bloco explícito na verificação com arquivos, comando e resultado."''',
        '''must_haves:
  truths:
    - "Operador encontra em uma única fonte operacional as orientações de env vars, checklist manual Meta, expiração/reconexão/rotação de token e troubleshooting de estados de publicação Instagram."
    - "Evidência de Phase 32 separa claramente cobertura automatizada de handoff manual Meta, sem afirmar execução manual não realizada."
    - "Facebook Regression Gate aparece como bloco explícito na verificação com arquivos, comando e resultado."
    - "Decisões travadas cobertas neste plano: D-04, D-09, D-10, D-11, D-12, D-13, D-14, D-15, D-16."'''
    ),
]

for path, old, new in repls:
    p = Path(path)
    text = p.read_text(encoding='utf-8')
    if old not in text:
        raise SystemExit(f'MISS {path}')
    p.write_text(text.replace(old, new), encoding='utf-8')
    print('OK', path)
