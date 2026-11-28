const fs=require('fs');
const p='.planning/PROJECT.md';
let s=fs.readFileSync(p,'utf8');
const idx=s.indexOf('- [ ] **Phase 23 (NEW):**');
if(idx===-1){console.log('not found'); process.exit(0);}
const end=s.indexOf('\n- [ ] (A definir)', idx);
if(end===-1){console.log('no end'); process.exit(0);}
const neu='- [x] **Phases 23-25 (closure):** Fechamento/reconciliação de débitos de auditoria e validação v1.3 — CL-01/03/04/05 reconciliados com evidência, CL-02 formalmente aceito com escopo limitado aos 4 quick tasks conhecidos (sem novos `[missing]`), 23/24 verification+UAT reconciliados, `v1.3-MILESTONE-AUDIT.md` passado com residuals aceitos (D-14/WR-02 deferido, runtime/browser por item, Nyquist 21/22 desvio aceito).';
s=s.slice(0,idx)+neu+s.slice(end);
fs.writeFileSync(p,s);
console.log('ok');