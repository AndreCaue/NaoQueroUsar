import os, subprocess
files = [
 '.planning/v1.3-MILESTONE-AUDIT.md',
 '.planning/REQUIREMENTS.md',
 '.planning/STATE.md',
 '.planning/ROADMAP.md',
 '.planning/phases/25-reconciliar-gates-de-fechamento-e-revalidar-auditoria-v1-3/25-02-SUMMARY.md',
]
for f in files:
    print(('FOUND' if os.path.exists(f) else 'MISSING')+': '+f)
for h in ['8927000','04961bc','75d50b4']:
    r = subprocess.run(['git','log','--oneline','--all'], capture_output=True, text=True)
    print(('FOUND' if h in r.stdout else 'MISSING')+': '+h)
