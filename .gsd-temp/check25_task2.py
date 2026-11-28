import re, pathlib
req = pathlib.Path('.planning/REQUIREMENTS.md').read_text(encoding='utf-8')
state = pathlib.Path('.planning/STATE.md').read_text(encoding='utf-8')
road = pathlib.Path('.planning/ROADMAP.md').read_text(encoding='utf-8')
checks = [
    ('REQ CL-02 checked', '- [x] **CL-02**' in req),
    ('REQ CL-02 Phase 25 Complete', bool(re.search(r'\|\s*CL-02\s*\|\s*Phase 25\s*\|\s*Complete\s*\|', req))),
    ('REQ has ttk slug', '261112-ttk-escape-hatch-turnstile-teste-em-prod' in req),
    ('REQ PLAN-only', 'PLAN-only' in req),
    ('REQ no-new-missing', 'nenhum outro `[missing]` novo/inesperado' in req),
    ('STATE has Phase 25', 'Phase 25' in state),
    ('STATE has CL-02', 'CL-02' in state),
    ('STATE has ttk slug', '261112-ttk-escape-hatch-turnstile-teste-em-prod' in state),
    ('STATE ttk not executed', 'ttk permanece PLAN-only deferred justificado' in state.lower() or 'sem evidência de execução' in state.lower()),
    ('ROADMAP has 25-01', '25-01-PLAN.md' in road),
    ('ROADMAP has 25-02', '25-02-PLAN.md' in road),
    ('ROADMAP 2/2', '2/2 plans complete' in road),
    ('ROADMAP Phase 25 Complete', bool(re.search(r'Phase 25.*2/2.*Complete', road, re.I|re.S)) or '| 2/2 | Complete | 2026-11-22 |' in road),
]
for n,ok in checks:
    print(f'{n}: {ok}')
print('FAILS=', [n for n,ok in checks if not ok])
