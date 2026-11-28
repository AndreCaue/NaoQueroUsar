import glob, os
phase_dir='.planning/phases/31-independent-publish-pipeline'
files=set()
for p in glob.glob(os.path.join(phase_dir,'*-SUMMARY.md')):
    text=open(p,encoding='utf-8').read()
    if not text.startswith('---'):
        continue
    fm=text.split('---',2)[1]
    section=None
    for line in fm.splitlines():
        if line.startswith('  created:'):
            section='created'; continue
        if line.startswith('  modified:'):
            section='modified'; continue
        if line.startswith('key-files:'):
            continue
        if section and line.startswith('    - '):
            files.add(line.strip()[2:].strip())
        elif section and not line.startswith('    '):
            section=None
out=[]
for f in sorted(files):
    if f.startswith('.planning/') or f in ('ROADMAP.md','STATE.md') or f.endswith('-SUMMARY.md') or f.endswith('-VERIFICATION.md') or f.endswith('-PLAN.md'):
        continue
    if os.path.isfile(f):
        out.append(f)
    else:
        print('MISSING',f)
print('COUNT',len(out))
for f in out:
    print(f)
