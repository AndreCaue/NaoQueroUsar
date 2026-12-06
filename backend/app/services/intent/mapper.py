"""Deterministic, server-authoritative intent mapping (INT-03, Phase 42 D-01..D-16).

LLM output is treated as an untrusted candidate ("understood" proposal). This
module computes the final contract: normalized understood intent, per-field
statuses (aplicado/ignorado/aproximado + reason), and safe `applied_params`
with structured `SearchCriteria` (zero LLM SQL).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.services.cities import resolve_city
from app.services.extraction.semantic import (
    _KMIL_RE,
    _RANGE_RE,
    _extract_amounts_from_ambiguous,
    _fold,
    _parse_brl_number,
)
from app.services.intent.schema import (
    AppliedParams,
    BenefitCode,
    ContractType,
    CriterionMode,
    ExperienceCriteria,
    FieldAssessment,
    FieldStatus,
    GroupCriteria,
    IntentContract,
    IntentLLMOutput,
    IntentSalary,
    SalaryCriteria,
    SalaryOp,
    SearchCriteria,
    UnderstoodIntent,
    WorkMode,
)


_ALL_FIELDS = (
    "q",
    "city",
    "salary",
    "work_mode",
    "contract_type",
    "benefits",
    "experience",
    "seniority",
    "sort",
)

_SORT_RECENT_RE = re.compile(r"\b(mais\s+recentes?|recentes?|mais\s+novas?|novas?)\b", re.IGNORECASE)
_SORT_OLD_RE = re.compile(r"\b(mais\s+antigas?|antigas?|mais\s+velhas?|velhas?)\b", re.IGNORECASE)

_GENERIC_Q_TERMS = {"vaga", "vagas", "emprego", "empregos", "trabalho", "trabalhos"}

_RAW_TEXT_CITY_PATTERNS: tuple[tuple[str, tuple[re.Pattern[str], ...]], ...] = (
    ("Americana", (re.compile(r"\bamericana\b"),)),
    ("Nova Odessa", (re.compile(r"\bnova\s+odessa\b"),)),
    (
        "Santa Bárbara d'Oeste",
        (
            re.compile(r"\bsanta\s+barbara\s+d\s*['\u2019]?\s*oeste\b"),
            re.compile(r"\bsanta\s+barbara\s+doeste\b"),
            re.compile(r"\bsanta\s+barbara\b"),
        ),
    ),
    ("Sumaré", (re.compile(r"\bsumare\b"),)),
)

_REMOTE_TEXT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bremoto\b"),
    re.compile(r"\bhome[\s-]?office\b"),
    re.compile(r"\btrabalho\s+remoto\b"),
)

_NEARBY_TEXT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bperto\s+de\s+casa\b"),
    re.compile(r"\bproximo\s+a\s+mim\b"),
    re.compile(r"\bna\s+minha\s+regiao\b"),
)

_BENEFIT_ALIASES: tuple[tuple[str, tuple[re.Pattern[str], ...]], ...] = (
    (BenefitCode.VT.value, (re.compile(r"\bvt\b"), re.compile(r"\bvale[\s-]?transporte\b"))),
    (BenefitCode.VR.value, (re.compile(r"\bvr\b"), re.compile(r"\bvale[\s-]?refeicao\b"))),
    (BenefitCode.VA.value, (re.compile(r"\bva\b"), re.compile(r"\bvale[\s-]?alimentacao\b"))),
    (
        BenefitCode.PLANO_SAUDE.value,
        (
            re.compile(r"\bplano\s+de\s+saude\b"),
            re.compile(r"\bconvenio\s+medico\b"),
            re.compile(r"\bassistencia\s+medica\b"),
            re.compile(r"\bplano_saude\b"),
        ),
    ),
    (
        BenefitCode.ODONTO.value,
        (
            re.compile(r"\bodonto\b"),
            re.compile(r"\bplano\s+odontologico\b"),
            re.compile(r"\bconvenio\s+odonto\b"),
        ),
    ),
)

_NO_EXPERIENCE_RE = re.compile(
    r"\b(sem\s+experiencia|primeiro\s+emprego|nao\s+exige\s+experiencia|sem\s+exp)\b"
)

SUPPORTED_CITIES_PTBR = "Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré"


def _strip_accents_lower(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value)
    without = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
    return without.lower()


def _normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _detect_explicit_sort(raw_text: str) -> tuple[str | None, str | None]:
    """Return (sort, conflict_reason_code_or_none) based on explicit signals only."""
    text = raw_text or ""
    recent = bool(_SORT_RECENT_RE.search(text))
    old = bool(_SORT_OLD_RE.search(text))
    if recent and old:
        return None, "conflict_resolved"
    if old:
        return "antigas", None
    if recent:
        return "recentes", None
    return None, None


def _is_remote_text(value: str | None) -> bool:
    normalized = _strip_accents_lower(value or "")
    if not normalized.strip():
        return False
    return any(pattern.search(normalized) for pattern in _REMOTE_TEXT_PATTERNS)


def _is_nearby_text(value: str | None) -> bool:
    normalized = _strip_accents_lower(value or "")
    if not normalized.strip():
        return False
    return any(pattern.search(normalized) for pattern in _NEARBY_TEXT_PATTERNS)


def _resolve_city_token(token: str | None) -> tuple[str | None, str]:
    """Resolve a single city candidate against the 4-city whitelist."""
    if not token or not str(token).strip():
        return None, "missing"
    raw_val = _normalize_whitespace(str(token))
    norm = _strip_accents_lower(raw_val)
    if norm in {"home office", "home-office", "trabalho remoto", "remoto"} or _is_remote_text(raw_val):
        return None, "remote_outside_coverage"
    if _is_nearby_text(raw_val):
        return None, "not_in_whitelist"
    if norm in {"hibrido", "presencial"}:
        return None, "not_in_whitelist"

    resolved = resolve_city(raw_val)
    if resolved:
        return resolved, "normalized"
    # Safe Santa Bárbara shorthand (e.g. "Santa Bárbara" without "d'Oeste")
    if norm in {"santa barbara", "sta barbara"}:
        return resolve_city("santa barbara d'oeste"), "normalized"
    return None, "not_in_whitelist"


def _detect_cities_from_raw_text(raw_text: str) -> list[str]:
    """Detect all 4-city whitelist mentions from raw text (accent-insensitive, order-preserving)."""
    normalized = _strip_accents_lower(raw_text or "")
    if not normalized.strip():
        return []
    matches: list[str] = []
    for canonical, patterns in _RAW_TEXT_CITY_PATTERNS:
        if any(pattern.search(normalized) for pattern in patterns):
            if canonical not in matches:
                matches.append(canonical)
    return matches


def _clean_q_terms(q: str | None) -> str | None:
    if q is None:
        return None
    value = _normalize_whitespace(q)
    if not value:
        return None
    tokens = value.split(" ")
    filtered: list[str] = []
    for tok in tokens:
        key = _strip_accents_lower(tok)
        if key in _GENERIC_Q_TERMS:
            continue
        if re.fullmatch(r"r?\$?\d+([.,]\d+)?k?", key):
            continue
        filtered.append(tok)
    result = _normalize_whitespace(" ".join(filtered))
    return result or None


def _build_field_status(
    field: str,
    understood: Any,
    applied: Any,
    status: FieldStatus | str,
    reason_code: str,
    reason: str,
) -> FieldAssessment:
    status_value = status.value if isinstance(status, FieldStatus) else status
    return FieldAssessment(
        field=field,
        understood=understood,
        applied=applied,
        status=status_value,
        reason_code=reason_code,
        reason=reason,
    )


def _infer_mode_from_text(folded_text: str, terms: list[str], default: CriterionMode) -> CriterionMode:
    """Reinforce CriterionMode using deterministic pt-BR negation/preference cues."""
    if not folded_text:
        return default
    for term in terms:
        t = _fold(term)
        if not t:
            continue
        escaped = re.escape(t)
        if re.search(rf"\b(nao\s+quero|sem|exceto|menos|dispenso)\s+(?:\w+\s+){{0,2}}{escaped}\b", folded_text):
            return CriterionMode.EXCLUDED
        if re.search(rf"\b(prefiro|de\s+preferencia|se\s+possivel|seria\s+bom|desejavel)\s+(?:\w+\s+){{0,2}}{escaped}\b", folded_text):
            return CriterionMode.PREFERRED
    return default


def _parse_salary_criteria(candidate: IntentLLMOutput, raw_text: str) -> tuple[SalaryCriteria | None, IntentSalary | None]:
    sal = candidate.salary
    sal_raw = sal.raw if sal and sal.raw else ""
    folded_sal = _fold(sal_raw or raw_text)
    folded_all = _fold(raw_text)

    min_val: float | None = float(sal.min) if sal and sal.min is not None else None
    max_val: float | None = float(sal.max) if sal and sal.max is not None else None

    if min_val is None and max_val is None and sal_raw:
        m_range = _RANGE_RE.match(sal_raw)
        if m_range:
            a = _parse_brl_number(m_range.group("a"))
            b = _parse_brl_number(m_range.group("b"))
            if a is not None and b is not None:
                min_val, max_val = float(min(a, b)), float(max(a, b))
        else:
            amounts = _extract_amounts_from_ambiguous(sal_raw)
            if len(amounts) >= 2:
                min_val, max_val = float(min(amounts[0], amounts[1])), float(max(amounts[0], amounts[1]))
            elif len(amounts) == 1:
                amt = float(amounts[0])
                if re.search(r"\b(ate|no\s+maximo|maximo\s+de|abaixo\s+de|menos\s+de)\b", folded_sal):
                    max_val = amt
                else:
                    min_val = amt

    if min_val is None and max_val is None:
        return None, sal

    # Determine operators strictly (> vs >=, < vs <=)
    min_op = sal.min_op if sal and sal.min_op else None
    max_op = sal.max_op if sal and sal.max_op else None

    if min_val is not None and min_op is None:
        if re.search(r"\b(acima\s+de|mais\s+de|maior\s+que|superior\s+a)\b", folded_sal):
            min_op = SalaryOp.GT
        elif re.search(r"\b(a\s+partir\s+de|pelo\s+menos|no\s+minimo|minimo\s+de)\b", folded_sal):
            min_op = SalaryOp.GTE
        else:
            min_op = SalaryOp.GTE

    if max_val is not None and max_op is None:
        if re.search(r"\b(abaixo\s+de|menos\s+de|menor\s+que)\b", folded_sal):
            max_op = SalaryOp.LT
        else:
            max_op = SalaryOp.LTE

    mode = sal.mode if sal and sal.mode else CriterionMode.REQUIRED
    if re.search(r"\b(prefiro|se\s+possivel|seria\s+bom|desejavel)\b[^.,;]{0,25}(salario|r\$|\d+\s*(?:mil|k)|acima|partir)", folded_all):
        mode = CriterionMode.PREFERRED

    understood_sal = IntentSalary(
        min=min_val,
        max=max_val,
        currency=(sal.currency if sal and sal.currency else "BRL"),
        min_op=min_op,
        max_op=max_op,
        mode=mode,
        raw=sal_raw or None,
    )
    criteria_sal = SalaryCriteria(
        min_amount=min_val,
        max_amount=max_val,
        min_op=min_op,
        max_op=max_op,
        mode=mode,
    )
    return criteria_sal, understood_sal


def _add_to_group(group: GroupCriteria, value: str, mode: CriterionMode) -> None:
    target = getattr(group, mode.value)
    if value not in target:
        target.append(value)


def _normalize_benefit_code(item: Any) -> str | None:
    val = getattr(item, "value", None)
    if val is not None:
        return val.value if hasattr(val, "value") else str(val)
    raw_val = getattr(item, "raw", None)
    if not raw_val:
        return None
    folded = _fold(str(raw_val))
    for code, patterns in _BENEFIT_ALIASES:
        if any(p.search(folded) for p in patterns):
            return code
    return None


def build_empty_intent(raw_text: str | None = None, reason_code: str = "empty_input") -> IntentContract:
    """Return a valid empty/clear intent contract with no applied filters (D-15)."""
    understood = UnderstoodIntent()
    applied_params = AppliedParams(q=None, city=None, cities=[], sort=None, criteria=None)
    reason = "Nenhum parâmetro extraível informado."
    statuses = [
        _build_field_status(
            field=name,
            understood=None,
            applied=None,
            status=FieldStatus.IGNORADO,
            reason_code=reason_code if name == "q" else "no_extractable_params",
            reason=reason,
        )
        for name in _ALL_FIELDS
    ]
    return IntentContract(
        understood=understood,
        field_statuses=statuses,
        applied_params=applied_params,
        limitations=["no_extractable_params"],
        meta={},
    )


def map_intent(candidate: IntentLLMOutput, raw_text: str = "") -> IntentContract:
    """Deterministically normalize/map candidate intent to safe applied params + SearchCriteria."""
    raw = raw_text or ""
    folded_raw = _fold(raw)

    understood = UnderstoodIntent(
        q=_clean_q_terms(candidate.q),
        city=candidate.city.strip() if isinstance(candidate.city, str) and candidate.city.strip() else candidate.city,
        cities=candidate.cities,
        salary=candidate.salary,
        work_mode=candidate.work_mode,
        work_modes=candidate.work_modes,
        contract_type=candidate.contract_type,
        contract_types=candidate.contract_types,
        benefits=candidate.benefits,
        experience=candidate.experience,
        seniority=candidate.seniority,
        schedule=candidate.schedule,
        education=candidate.education,
        cnh=candidate.cnh,
        neighborhood=candidate.neighborhood,
        sort=candidate.sort,
    )

    statuses: list[FieldAssessment] = []
    limitations: list[str] = []

    # ----- SORT (explicit only) -----
    explicit_sort, sort_conflict = _detect_explicit_sort(raw)
    if sort_conflict:
        applied_sort = None
        sort_status = FieldStatus.IGNORADO
        sort_reason_code = "conflict_resolved"
        sort_reason = "Pedido de ordenação conflitante; nenhuma ordenação aplicada."
    elif explicit_sort in {"recentes", "antigas"}:
        applied_sort = explicit_sort
        sort_status = FieldStatus.APLICADO
        sort_reason_code = "normalized"
        sort_reason = "Ordenação explícita aplicada com segurança."
        understood.sort = explicit_sort
    else:
        applied_sort = None
        sort_status = FieldStatus.IGNORADO
        sort_reason_code = "not_explicit"
        sort_reason = "Ordenação não informada explicitamente; nenhuma preferência aplicada."
        understood.sort = None
    statuses.append(
        _build_field_status(
            "sort",
            understood.sort if explicit_sort or sort_conflict else None,
            applied_sort,
            sort_status,
            sort_reason_code,
            sort_reason,
        )
    )

    # ----- CITIES (4-city whitelist, multi-city OR supported per D-04/D-16) -----
    valid_cities: list[str] = []
    rejected_reasons: list[str] = []

    candidate_city_tokens: list[str] = []
    if candidate.cities:
        candidate_city_tokens.extend(c for c in candidate.cities if c and str(c).strip())
    if candidate.city and str(candidate.city).strip():
        candidate_city_tokens.append(candidate.city)

    for tok in candidate_city_tokens:
        canon, reason_c = _resolve_city_token(tok)
        if canon:
            if canon not in valid_cities:
                valid_cities.append(canon)
        elif reason_c != "missing":
            rejected_reasons.append(reason_c)

    raw_cities = _detect_cities_from_raw_text(raw)
    for rc in raw_cities:
        if rc not in valid_cities:
            valid_cities.append(rc)

    if _is_remote_text(raw):
        rejected_reasons.append("remote_outside_coverage")
    if _is_nearby_text(raw):
        rejected_reasons.append("not_in_whitelist")

    if len(valid_cities) == 1:
        applied_city: str | None = valid_cities[0]
        city_status = FieldStatus.APLICADO
        city_reason_code = "normalized"
        city_reason = "Cidade normalizada e aplicada via whitelist segura."
    elif len(valid_cities) >= 2:
        applied_city = None
        city_status = FieldStatus.APLICADO
        city_reason_code = "multi_city_or"
        city_reason = f"Cidades aplicadas (alternativa OU): {', '.join(valid_cities)}."
    else:
        applied_city = None
        city_status = FieldStatus.IGNORADO
        if "remote_outside_coverage" in rejected_reasons:
            city_reason_code = "remote_outside_coverage"
            city_reason = (
                "Modalidade 'Remoto' fora da cobertura regional atual; não aplicada como cidade. "
                f"Cidades suportadas: {SUPPORTED_CITIES_PTBR}."
            )
            limitations.append("remote_outside_coverage")
        elif "not_in_whitelist" in rejected_reasons:
            city_reason_code = "not_in_whitelist"
            city_reason = (
                "Cidade ou localização fora da whitelist regional; não aplicada. "
                f"Cidades suportadas: {SUPPORTED_CITIES_PTBR}."
            )
            limitations.append("not_in_whitelist")
        else:
            city_reason_code = "missing"
            city_reason = "Cidade não informada; nenhum filtro de cidade aplicado."

    statuses.append(
        _build_field_status(
            "city",
            candidate.cities or candidate.city,
            valid_cities if len(valid_cities) >= 2 else applied_city,
            city_status,
            city_reason_code,
            city_reason,
        )
    )

    # ----- Q (clean role/keywords only, no dumping structured criteria into q) -----
    applied_q = _clean_q_terms(candidate.q)
    if applied_q:
        q_status = FieldStatus.APLICADO
        q_reason_code = "normalized"
        q_reason = "Termo de busca textual normalizado e aplicado."
    else:
        q_status = FieldStatus.IGNORADO
        q_reason_code = "missing"
        q_reason = "Nenhum termo textual útil para busca."
    statuses.append(
        _build_field_status("q", understood.q or candidate.q, applied_q, q_status, q_reason_code, q_reason)
    )

    # ----- SALARY (structured operator-aware criteria per D-03) -----
    salary_criteria, understood_salary = _parse_salary_criteria(candidate, raw)
    understood.salary = understood_salary
    if salary_criteria is not None:
        sal_status = (
            FieldStatus.APROXIMADO
            if salary_criteria.mode == CriterionMode.PREFERRED
            else FieldStatus.APLICADO
        )
        statuses.append(
            _build_field_status(
                "salary",
                understood_salary.model_dump() if understood_salary else None,
                salary_criteria.model_dump(),
                sal_status,
                "structured_criteria",
                "Critério salarial estruturado validado e aplicado na avaliação.",
            )
        )
    else:
        statuses.append(
            _build_field_status(
                "salary",
                candidate.salary.model_dump() if candidate.salary else None,
                None,
                FieldStatus.IGNORADO,
                "missing",
                "Faixa salarial não informada.",
            )
        )

    # ----- WORK MODES (D-06, D-16: remoto ignored with remote_outside_coverage) -----
    work_modes_group = GroupCriteria()
    remote_ignored = False
    wm_items = list(candidate.work_modes or [])
    if not wm_items and candidate.work_mode and (candidate.work_mode.value or candidate.work_mode.raw):
        from app.services.intent.schema import IntentWorkModeItem

        wm_items = [
            IntentWorkModeItem(
                value=candidate.work_mode.value,
                mode=CriterionMode.REQUIRED,
                raw=candidate.work_mode.raw,
            )
        ]

    for item in wm_items:
        val_str = item.value.value if item.value else None
        if not val_str:
            continue
        if val_str == WorkMode.REMOTO.value:
            remote_ignored = True
            continue
        mode = _infer_mode_from_text(
            folded_raw,
            [val_str, item.raw or ""],
            item.mode or CriterionMode.REQUIRED,
        )
        _add_to_group(work_modes_group, val_str, mode)

    if work_modes_group.required or work_modes_group.preferred or work_modes_group.excluded:
        wm_status = (
            FieldStatus.APLICADO
            if (work_modes_group.required or work_modes_group.excluded)
            else FieldStatus.APROXIMADO
        )
        statuses.append(
            _build_field_status(
                "work_mode",
                [i.model_dump() for i in wm_items] if wm_items else None,
                work_modes_group.model_dump(),
                wm_status,
                "structured_criteria",
                "Modalidade de trabalho estruturada aplicada.",
            )
        )
    elif remote_ignored or _is_remote_text(raw):
        statuses.append(
            _build_field_status(
                "work_mode",
                [i.model_dump() for i in wm_items] if wm_items else "remoto",
                None,
                FieldStatus.IGNORADO,
                "remote_outside_coverage",
                "Modalidade remota fora da cobertura regional atual; não aplicada. "
                f"Cidades suportadas: {SUPPORTED_CITIES_PTBR}.",
            )
        )
        limitations.append("remote_outside_coverage")
    else:
        statuses.append(
            _build_field_status(
                "work_mode",
                None,
                None,
                FieldStatus.IGNORADO,
                "missing",
                "Modalidade de trabalho não informada.",
            )
        )

    # ----- CONTRACT TYPES (required OR, preferred, excluded) -----
    contract_group = GroupCriteria()
    ct_items = list(candidate.contract_types or [])
    if not ct_items and candidate.contract_type and (candidate.contract_type.value or candidate.contract_type.raw):
        from app.services.intent.schema import IntentContractItem

        ct_items = [
            IntentContractItem(
                value=candidate.contract_type.value,
                mode=CriterionMode.REQUIRED,
                raw=candidate.contract_type.raw,
            )
        ]

    for item in ct_items:
        val_str = item.value.value if item.value else None
        if not val_str:
            continue
        mode = _infer_mode_from_text(
            folded_raw,
            [val_str, item.raw or ""],
            item.mode or CriterionMode.REQUIRED,
        )
        _add_to_group(contract_group, val_str, mode)

    if contract_group.required or contract_group.preferred or contract_group.excluded:
        ct_status = (
            FieldStatus.APLICADO
            if (contract_group.required or contract_group.excluded)
            else FieldStatus.APROXIMADO
        )
        statuses.append(
            _build_field_status(
                "contract_type",
                [i.model_dump() for i in ct_items] if ct_items else None,
                contract_group.model_dump(),
                ct_status,
                "structured_criteria",
                "Tipo de contrato estruturado aplicado.",
            )
        )
    else:
        statuses.append(
            _build_field_status(
                "contract_type",
                None,
                None,
                FieldStatus.IGNORADO,
                "missing",
                "Tipo de contrato não informado.",
            )
        )

    # ----- BENEFITS (vt, vr, va, plano_saude, odonto) -----
    benefits_group = GroupCriteria()
    for item in candidate.benefits or []:
        code = _normalize_benefit_code(item)
        if not code:
            continue
        mode = _infer_mode_from_text(
            folded_raw,
            [code, item.raw or ""],
            item.mode or CriterionMode.REQUIRED,
        )
        _add_to_group(benefits_group, code, mode)

    if benefits_group.required or benefits_group.preferred or benefits_group.excluded:
        ben_status = (
            FieldStatus.APLICADO
            if (benefits_group.required or benefits_group.excluded)
            else FieldStatus.APROXIMADO
        )
        statuses.append(
            _build_field_status(
                "benefits",
                [i.model_dump() for i in (candidate.benefits or [])],
                benefits_group.model_dump(),
                ben_status,
                "structured_criteria",
                "Benefícios estruturados aplicados na avaliação.",
            )
        )
    else:
        statuses.append(
            _build_field_status(
                "benefits",
                None,
                None,
                FieldStatus.IGNORADO,
                "missing",
                "Benefícios não informados.",
            )
        )

    # ----- EXPERIENCE (sem experiência / primeiro emprego) -----
    exp_criteria: ExperienceCriteria | None = None
    if candidate.experience and candidate.experience.no_experience:
        exp_mode = _infer_mode_from_text(
            folded_raw,
            ["sem experiencia", "primeiro emprego", candidate.experience.raw or ""],
            candidate.experience.mode or CriterionMode.REQUIRED,
        )
        exp_criteria = ExperienceCriteria(no_experience=True, mode=exp_mode)
    elif _NO_EXPERIENCE_RE.search(folded_raw):
        exp_mode = _infer_mode_from_text(
            folded_raw,
            ["sem experiencia", "primeiro emprego"],
            CriterionMode.REQUIRED,
        )
        exp_criteria = ExperienceCriteria(no_experience=True, mode=exp_mode)

    if exp_criteria is not None:
        statuses.append(
            _build_field_status(
                "experience",
                candidate.experience.model_dump() if candidate.experience else {"no_experience": True},
                exp_criteria.model_dump(),
                FieldStatus.APLICADO if exp_criteria.mode == CriterionMode.REQUIRED else FieldStatus.APROXIMADO,
                "structured_criteria",
                "Critério de experiência aplicado na avaliação.",
            )
        )
    else:
        statuses.append(
            _build_field_status(
                "experience",
                None,
                None,
                FieldStatus.IGNORADO,
                "missing",
                "Critério de experiência não informado.",
            )
        )

    # ----- SENIORITY (legacy informational status) -----
    if candidate.seniority and (candidate.seniority.value or candidate.seniority.raw):
        statuses.append(
            _build_field_status(
                "seniority",
                candidate.seniority.model_dump(),
                None,
                FieldStatus.IGNORADO,
                "unsupported_structured_filter",
                "Senioridade entendida, sem filtro estruturado dedicado.",
            )
        )
    else:
        statuses.append(
            _build_field_status(
                "seniority",
                None,
                None,
                FieldStatus.IGNORADO,
                "missing",
                "Senioridade não informada.",
            )
        )

    # ----- SOFT TEXTUAL SIGNALS (D-02) -----
    soft_signals: dict[str, str] = {}
    for sig_name in ("schedule", "education", "cnh", "neighborhood"):
        val = getattr(candidate, sig_name, None)
        if val and str(val).strip():
            clean_val = _normalize_whitespace(str(val))
            soft_signals[sig_name] = clean_val
            statuses.append(
                _build_field_status(
                    sig_name,
                    clean_val,
                    clean_val,
                    FieldStatus.APROXIMADO,
                    "soft_signal",
                    "Sinal complementar usado para ranqueamento aproximado.",
                )
            )

    seen_lim: set[str] = set()
    uniq_limits: list[str] = []
    for lim in limitations:
        if lim not in seen_lim:
            seen_lim.add(lim)
            uniq_limits.append(lim)

    criteria = SearchCriteria(
        q=applied_q,
        cities=valid_cities,
        salary=salary_criteria,
        contract_types=contract_group,
        work_modes=work_modes_group,
        benefits=benefits_group,
        experience=exp_criteria,
        soft_signals=soft_signals,
        sort=applied_sort,
    )

    applied_params = AppliedParams(
        q=applied_q,
        city=applied_city,
        cities=valid_cities,
        sort=applied_sort,
        criteria=criteria,
    )

    if applied_params.city is not None:
        canon = resolve_city(applied_params.city)
        if canon != applied_params.city:
            applied_params.city = None

    return IntentContract(
        understood=understood,
        field_statuses=statuses,
        applied_params=applied_params,
        limitations=uniq_limits,
        meta={},
    )
