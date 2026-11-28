from pathlib import Path
p = Path('.planning/ROADMAP.md')
s = p.read_text(encoding='utf-8')
old = """### Phase 28: Polimento UX da Home
**Goal**: Candidato vê apenas filtros úteis e recebe feedback visual claro nos elementos interativos da home.
**Depends on**: Phase 27
**Requirements**: CITY-01, UIUX-01
**Success Criteria** (what must be TRUE):
  1. Usuário vê no filtro de cidades somente cidades que possuem vagas publicadas/ativas no momento.
  2. Usuário recebe feedback visual de hover ao passar o mouse sobre opções do dropdown recentes/antigos.
  3. Usuário recebe feedback visual de hover ao passar o mouse sobre cards de vaga.
  4. Usuário recebe feedback visual de hover ao passar o mouse sobre filtros de cidades.
**Plans**: TBD
**UI hint**: yes"""
new = """### Phase 28: Polimento UX da Home
**Goal**: Candidato vê apenas filtros úteis e recebe feedback visual claro nos elementos interativos da home.
**Depends on**: Phase 27
**Requirements**: CITY-01, UIUX-01
**Success Criteria** (what must be TRUE):
  1. Usuário vê no filtro de cidades somente cidades que possuem vagas publicadas/ativas no momento.
  2. Usuário recebe feedback visual de hover ao passar o mouse sobre opções do dropdown recentes/antigos.
  3. Usuário recebe feedback visual de hover ao passar o mouse sobre cards de vaga.
  4. Usuário recebe feedback visual de hover ao passar o mouse sobre filtros de cidades.
**Plans:** 1/3 plans executed
**UI hint**: yes

Plans:
- [x] 28-01-PLAN.md - Contrato backend de cidades ativas no board público
- [ ] 28-02-PLAN.md - TBD
- [ ] 28-03-PLAN.md - TBD"""
if old not in s:
    raise SystemExit('old not found')
p.write_text(s.replace(old, new), encoding='utf-8')
print('ok')
