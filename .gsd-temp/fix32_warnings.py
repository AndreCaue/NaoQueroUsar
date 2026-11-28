from pathlib import Path

# Fix 32-01 warning 1: self-contained acceptance criterion
p1 = Path('.planning/phases/32-hardening-regression-operations/32-01-PLAN.md')
text = p1.read_text(encoding='utf-8')
old = '    - 32-VERIFICATION.md (Plan 32-02) must record HARD-01 draft/validação IG boundary: backend-enforced rules have automated pytest evidence; ">30 hashtags" warning and "link na bio" CTA remain Phase 30 D-09 UI-only contracts (no fabricated backend enforcement)'
new = '    - 32-01 Task 1 action records HARD-01 draft/validação IG boundary: backend-enforced rules have automated pytest evidence; ">30 hashtags" warning and "link na bio" CTA remain Phase 30 D-09 UI-only contracts (no fabricated backend enforcement)'
if old not in text:
    raise SystemExit('old not found in 32-01')
p1.write_text(text.replace(old, new), encoding='utf-8')
print('32-01 ok')

# Add boundary criterion to 32-02 Task 2 acceptance criteria
p2 = Path('.planning/phases/32-hardening-regression-operations/32-02-PLAN.md')
text2 = p2.read_text(encoding='utf-8')
old2 = '    - .planning/phases/32-hardening-regression-operations/32-VERIFICATION.md contains "draft/validação Instagram"'
new2 = '''    - .planning/phases/32-hardening-regression-operations/32-VERIFICATION.md contains "draft/validação Instagram"
    - .planning/phases/32-hardening-regression-operations/32-VERIFICATION.md contains "Phase 30 D-09 UI-only contracts (no fabricated backend enforcement)"'''
if old2 not in text2:
    raise SystemExit('old2 not found in 32-02')
p2.write_text(text2.replace(old2, new2), encoding='utf-8')
print('32-02 ok')
