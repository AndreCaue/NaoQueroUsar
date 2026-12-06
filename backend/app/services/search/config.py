"""Versioned deterministic search configuration, weights, synonyms, and patterns.

All rules are pure Python constants (Phase 42 D-09, D-10, D-11, D-12) so
ranking behavior is auditable, versioned, and testable without DB/LLM.
"""

from __future__ import annotations

import re
from typing import Final

CONFIG_VERSION: Final[str] = "42.1"

# Layered weights (D-10, D-11):
# role/q > city > salary > contract/work_mode/experience > benefits > soft_signals
# Unknown stays neutral (0.0); conflicting soft preferences subtract without excluding.
RANKING_WEIGHTS: Final[dict[str, float]] = {
    "q_exact": 120.0,
    "q_tokens": 90.0,
    "q_synonym": 55.0,
    "city": 40.0,
    "salary": 30.0,
    "contract_type": 20.0,
    "work_mode": 20.0,
    "experience": 20.0,
    "benefit": 12.0,
    "preferred_bonus": 8.0,
    "soft_signal": 5.0,
    "preference_conflict_penalty": -15.0,
}

# Controlled synonym families (D-09, USR-AI-04) - normalized lowercase unaccented phrases
SYNONYM_FAMILIES: Final[tuple[tuple[str, ...], ...]] = (
    ("operador de caixa", "atendente de caixa", "caixa", "atendente"),
    ("desenvolvedor react", "react", "desenvolvedor frontend", "frontend", "front-end", "front end"),
    ("auxiliar de estoque", "estoquista", "estoque", "logistica", "almoxarifado", "auxiliar de logistica"),
    ("auxiliar administrativo", "assistente administrativo", "aux administrativo", "aux. administrativo", "administrativo", "adm"),
    ("primeiro emprego", "sem experiencia", "jovem aprendiz", "aprendiz"),
)

# Benefit patterns (normalized lowercase unaccented) - D-09, D-12
BENEFIT_PATTERNS: Final[dict[str, tuple[re.Pattern[str], ...]]] = {
    "vt": (
        re.compile(r"\bvt\b"),
        re.compile(r"\bvale[\s-]?transporte\b"),
    ),
    "vr": (
        re.compile(r"\bvr\b"),
        re.compile(r"\bvale[\s-]?refeicao\b"),
    ),
    "va": (
        re.compile(r"\bva\b"),
        re.compile(r"\bvale[\s-]?alimentacao\b"),
        re.compile(r"\bcesta\s+basica\b"),
    ),
    "plano_saude": (
        re.compile(r"\bplano\s+(?:de\s+)?saude\b"),
        re.compile(r"\bconvenio\s+medico\b"),
        re.compile(r"\bassistencia\s+medica\b"),
        re.compile(r"\bplano\s+medico\b"),
    ),
    "odonto": (
        re.compile(r"\bodonto\b"),
        re.compile(r"\bplano\s+odontologico\b"),
        re.compile(r"\bconvenio\s+odontologico\b"),
        re.compile(r"\bassistencia\s+odontologica\b"),
    ),
}

CONTRACT_PATTERNS: Final[dict[str, tuple[re.Pattern[str], ...]]] = {
    "clt": (re.compile(r"\bclt\b"), re.compile(r"\bcarteira\s+assinada\b")),
    "pj": (re.compile(r"\bpj\b"), re.compile(r"\bpessoa\s+juridica\b"), re.compile(r"\bmei\b")),
    "estagio": (re.compile(r"\bestagio\b"), re.compile(r"\bestagiario\b")),
    "temporario": (re.compile(r"\btemporari[oa]\b"),),
    "outros": (re.compile(r"\bfreelancer\b"), re.compile(r"\bautonomo\b")),
}

WORK_MODE_PATTERNS: Final[dict[str, tuple[re.Pattern[str], ...]]] = {
    "presencial": (re.compile(r"\bpresencial\b"), re.compile(r"\bno\s+local\b")),
    "hibrido": (re.compile(r"\bhibrid[oa]\b"),),
    "remoto": (re.compile(r"\bremoto\b"), re.compile(r"\bhome[\s-]?office\b")),
}

# Negation-before-positive guard for experience (checked BEFORE positive requirement patterns)
EXPERIENCE_NO_EXP_PATTERNS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(r"\bnao\s+(?:exige|precisa(?:\s+de)?|necessita(?:\s+de)?)\s+experiencia\b"),
    re.compile(r"\bsem\s+experiencia\b"),
    re.compile(r"\bprimeiro\s+emprego\b"),
    re.compile(r"\bexperiencia\s+nao\s+obrigatoria\b"),
    re.compile(r"\bnao\s+e\s+necessario\s+experiencia\b"),
)

EXPERIENCE_REQUIRED_PATTERNS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(r"\bexperiencia\s+(?:comprovada|minima|previa|na\s+area|em\s+)\b"),
    re.compile(r"\bcom\s+experiencia\b"),
    re.compile(r"\bexige\s+experiencia\b"),
    re.compile(r"\bnecessario\s+experiencia\b"),
    re.compile(r"\bminimo\s+de\s+\d+\s+anos?\b"),
)
