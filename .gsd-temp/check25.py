import re, pathlib
p = pathlib.Path('.planning/v1.3-MILESTONE-AUDIT.md')
t = p.read_text(encoding='utf-8')
checks = [
    ('status: passed', 'status: passed' in t),
    ('no gaps_found', 'status: gaps_found' not in t),
    ('gaps_closed_with_accepted_residuals', 'gaps_closed_with_accepted_residuals' in t),
    ('accepted_with_deferred_runtime_checks', 'accepted_with_deferred_runtime_checks' in t),
    ('CL-02 Audit-Open Formal Acceptance', 'CL-02 Audit-Open Formal Acceptance' in t),
    ('all 4 slugs', all(s in t for s in ['261110-u28-bloquear-a-expressao-jacira-chavare-ao-c','261110-uik-remover-jacira-chavare-do-texto-colado-s','261111-krt-atualizar-next-16-4-6-eslint-9','261112-ttk-escape-hatch-turnstile-teste-em-prod'])),
    ('PLAN-only', 'PLAN-only' in t),
    ('sem fabricar evidência', 'sem fabricar evidência' in t),
    ('no-new-missing', bool(re.search(r"nenhum outro .*missing.*novo/inesperado", t, re.I))),
    ('D-14/WR-02 present', 'D-14/WR-02' in t),
    ('not an open gap', ('not an open gap' in t.lower()) or ('nunca em gaps abertos' in t.lower())),
    ('ready for audit', 'pronto para `/gsd-audit-milestone`' in t),
    ('CL-01 satisfied', bool(re.search(r'CL-01.*satisfied', t, re.I))),
    ('CL-02 satisfied', bool(re.search(r'CL-02.*satisfied', t, re.I))),
    ('CL-05 satisfied', bool(re.search(r'CL-05.*satisfied', t, re.I))),
]
for name, ok in checks:
    print(f'{name}: {ok}')
print('FAILS=', [n for n,ok in checks if not ok])
