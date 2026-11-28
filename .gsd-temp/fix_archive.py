from pathlib import Path
p = Path(r"C:\Users\AndreC\Desktop\Teste\NaoQueroUsar\.planning\milestones\v1.5-ROADMAP.md")
text = p.read_text(encoding="utf-8")
text = text.replace(
    "- 🚧 **v1.5 Integração Instagram na Revisão** — Phases 29–32 (in progress)",
    "- ✅ **v1.5 Integração Instagram na Revisão** — Phases 29–33 (shipped 2026-11-27, audit `tech_debt` accepted) — [Archive](./v1.5-ROADMAP.md)",
    1
)
text = text.replace(
    "### 🚧 v1.5 Integração Instagram na Revisão (In Progress)",
    "## ✅ v1.5 Integração Instagram na Revisão (Shipped 2026-11-27)",
    1
)
p.write_text(text, encoding="utf-8")
print("ok")
