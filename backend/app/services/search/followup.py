"""Deterministic follow-up Q&A, sub-filtering, ordinal lookup, and comparison (Phase 43 D-09..D-12)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Sequence

from app.services.search.config import (
    BENEFIT_PATTERNS,
    CONTRACT_PATTERNS,
    EXPERIENCE_NO_EXP_PATTERNS,
    EXPERIENCE_REQUIRED_PATTERNS,
    WORK_MODE_PATTERNS,
)
from app.services.search.matcher import _BENEFIT_LABELS, _detect_patterns, _job_field, normalize_text
from app.services.search.salary import parse_salary_evidence

_CITY_MATCHERS: tuple[tuple[str, str], ...] = (
    ("santa barbara", "Santa Bárbara d'Oeste"),
    ("nova odessa", "Nova Odessa"),
    ("americana", "Americana"),
    ("sumare", "Sumaré"),
)

_CONTRACT_LABELS: dict[str, str] = {
    "clt": "CLT",
    "pj": "PJ",
    "estagio": "Estágio",
    "temporario": "Temporário",
    "outros": "Outros",
}

_WORK_MODE_LABELS: dict[str, str] = {
    "presencial": "Presencial",
    "hibrido": "Híbrido",
    "remoto": "Remoto",
}

_ORDINAL_MAP: tuple[tuple[re.Pattern[str], int], ...] = (
    (re.compile(r"\b(?:primeir[ao]|1[ao]?)\b"), 0),
    (re.compile(r"\b(?:segund[ao]|2[ao]?)\b"), 1),
    (re.compile(r"\b(?:terceir[ao]|3[ao]?)\b"), 2),
    (re.compile(r"\b(?:quart[ao]|4[ao]?)\b"), 3),
    (re.compile(r"\b(?:quint[ao]|5[ao]?)\b"), 4),
)

_APPLY_RE = re.compile(r"\b(?:candidat\w*|contato|whatsapp|e\s*mail|email|telefone|inscrev\w*)\b")
_COMPARE_RE = re.compile(r"\b(?:compar\w*|diferenca\s+entre)\b")
_BEST_SALARY_RE = re.compile(r"(?:paga\s+melhor|maior\s+salario|melhor\s+salario|qual\s+paga\s+mais)")
_MOST_BENEFITS_RE = re.compile(r"(?:mais\s+beneficio\w*|melhores\s+beneficio\w*|quais\s+beneficio\w*)")
_NO_EXP_RE = re.compile(r"(?:nao\s+exige\s+experiencia|sem\s+experiencia|primeiro\s+emprego)")


@dataclass(frozen=True)
class FollowupComparisonItem:
    """Structured attribute row for 2-3 job comparison without contact fields."""

    job_id: Any
    title: str
    company: str | None
    city: str
    salary: str
    work_mode: str
    contract_type: str
    benefits: list[str] = field(default_factory=list)
    requirements: str = "Não informado"
    schedule: str = "Não informado"


@dataclass(frozen=True)
class FollowupResult:
    """Deterministic outcome of a follow-up question over active shown jobs."""

    subtype: str
    assistant_message: str
    filtered_jobs: list[Any] = field(default_factory=list)
    comparison_items: list[FollowupComparisonItem] = field(default_factory=list)
    comparison_summary: str | None = None


def _job_full_norm(job: Any) -> str:
    parts = [
        _job_field(job, "title"),
        _job_field(job, "company"),
        _job_field(job, "activities"),
        _job_field(job, "requirements"),
        _job_field(job, "benefits"),
        _job_field(job, "schedule"),
    ]
    return normalize_text(" ".join(p for p in parts if p))


def _extract_benefits(job: Any) -> list[str]:
    norm = _job_full_norm(job)
    detected = _detect_patterns(norm, BENEFIT_PATTERNS)
    return [_BENEFIT_LABELS.get(code, code.upper()) for code in sorted(detected)]


def _extract_work_mode(job: Any) -> str:
    norm = _job_full_norm(job)
    detected = sorted(_detect_patterns(norm, WORK_MODE_PATTERNS))
    if not detected:
        return "Não informado"
    return ", ".join(_WORK_MODE_LABELS.get(code, code.capitalize()) for code in detected)


def _extract_contract_type(job: Any) -> str:
    norm = _job_full_norm(job)
    detected = sorted(_detect_patterns(norm, CONTRACT_PATTERNS))
    if not detected:
        return "Não informado"
    return ", ".join(_CONTRACT_LABELS.get(code, code.upper()) for code in detected)


def _handle_how_to_apply(shown_jobs: Sequence[Any]) -> FollowupResult:
    examples = []
    for job in shown_jobs[:3]:
        title = _job_field(job, "title") or "Vaga"
        job_id = getattr(job, "id", "")
        examples.append(f"• {title} (?vaga={job_id})")
    links_text = "\n".join(examples)
    msg = (
        "Para se candidatar com segurança, abra a vaga desejada clicando em \"Ver detalhes\" "
        "no card e depois clique em \"Mostrar contato\" para visualizar o telefone, WhatsApp ou e-mail:\n"
        f"{links_text}"
    )
    return FollowupResult(subtype="how_to_apply", assistant_message=msg)


def _handle_compare(msg_norm: str, shown_jobs: Sequence[Any]) -> FollowupResult:
    target_count = 3 if (re.search(r"\b(?:tres|3)\b", msg_norm) and len(shown_jobs) >= 3) else 2
    selected = list(shown_jobs[:target_count])
    items: list[FollowupComparisonItem] = []

    for job in selected:
        items.append(
            FollowupComparisonItem(
                job_id=getattr(job, "id", None),
                title=_job_field(job, "title") or "Vaga",
                company=_job_field(job, "company") or None,
                city=_job_field(job, "city") or "Não informado",
                salary=_job_field(job, "salary") or "Não informado",
                work_mode=_extract_work_mode(job),
                contract_type=_extract_contract_type(job),
                benefits=_extract_benefits(job),
                requirements=_job_field(job, "requirements") or "Não informado",
                schedule=_job_field(job, "schedule") or "Não informado",
            )
        )

    titles = " vs. ".join(item.title for item in items)
    summary = (
        f"Comparação entre {len(items)} vaga(s): {titles}. "
        "Campos sem informação no anúncio aparecem como \"Não informado\"."
    )
    return FollowupResult(
        subtype="compare",
        assistant_message=summary,
        comparison_items=items,
        comparison_summary=summary,
    )


def _detect_ordinal_index(msg_norm: str) -> int | None:
    for pattern, idx in _ORDINAL_MAP:
        if pattern.search(msg_norm):
            return idx
    return None


def _detect_requested_attribute(msg_norm: str) -> str | None:
    if re.search(r"\b(?:horario|escala|turno|jornada)\b", msg_norm):
        return "schedule"
    if re.search(r"\b(?:salario|remuneracao|paga|valor)\b", msg_norm):
        return "salary"
    if re.search(r"\b(?:beneficio|beneficios|vt|vr|va)\b", msg_norm):
        return "benefits"
    if re.search(r"\b(?:requisito|requisitos|exigencia|exige|experiencia)\b", msg_norm):
        return "requirements"
    if re.search(r"\bempresa\b", msg_norm):
        return "company"
    if re.search(r"\bcidade\b", msg_norm):
        return "city"
    if re.search(r"\b(?:contrato|regime|clt|pj)\b", msg_norm):
        return "contract_type"
    if re.search(r"\b(?:modalidade|remoto|presencial|hibrido)\b", msg_norm):
        return "work_mode"
    return None


def _handle_ordinal_attribute(idx: int, attr: str, shown_jobs: Sequence[Any]) -> FollowupResult:
    if idx >= len(shown_jobs):
        return FollowupResult(
            subtype="ordinal_attribute",
            assistant_message=(
                f"Há apenas {len(shown_jobs)} vaga(s) listada(s) no momento, "
                f"então não encontrei a {idx + 1}ª vaga."
            ),
        )

    job = shown_jobs[idx]
    title = _job_field(job, "title") or f"{idx + 1}ª vaga"
    ordinal_label = f"{idx + 1}ª vaga ({title})"

    if attr == "schedule":
        val = _job_field(job, "schedule")
        msg = f"O horário da {ordinal_label} é: {val}." if val else f"O horário da {ordinal_label} não foi informado no anúncio."
    elif attr == "salary":
        val = _job_field(job, "salary")
        msg = f"O salário da {ordinal_label} é: {val}." if val else f"O salário da {ordinal_label} não foi informado no anúncio."
    elif attr == "benefits":
        benefits = _extract_benefits(job)
        raw_benefits = _job_field(job, "benefits")
        if benefits:
            msg = f"Os benefícios da {ordinal_label} são: {', '.join(benefits)}."
        elif raw_benefits:
            msg = f"Os benefícios da {ordinal_label} são: {raw_benefits}."
        else:
            msg = f"Os benefícios da {ordinal_label} não foram informados no anúncio."
    elif attr == "requirements":
        val = _job_field(job, "requirements")
        msg = f"Os requisitos da {ordinal_label} são: {val}." if val else f"Os requisitos da {ordinal_label} não foram informados no anúncio."
    elif attr == "company":
        val = _job_field(job, "company")
        msg = f"A empresa da {ordinal_label} é: {val}." if val else f"A empresa da {ordinal_label} não foi informada no anúncio."
    elif attr == "city":
        val = _job_field(job, "city")
        msg = f"A cidade da {ordinal_label} é: {val}." if val else f"A cidade da {ordinal_label} não foi informada no anúncio."
    elif attr == "contract_type":
        val = _extract_contract_type(job)
        msg = (
            f"O regime de contratação da {ordinal_label} é: {val}."
            if val != "Não informado"
            else f"O regime de contratação da {ordinal_label} não foi informado no anúncio."
        )
    else:
        val = _extract_work_mode(job)
        msg = (
            f"A modalidade da {ordinal_label} é: {val}."
            if val != "Não informado"
            else f"A modalidade da {ordinal_label} não foi informada no anúncio."
        )

    return FollowupResult(subtype="ordinal_attribute", assistant_message=msg)


def _handle_best_salary(shown_jobs: Sequence[Any]) -> FollowupResult:
    confirmed: list[tuple[float, Any, str]] = []
    unconfirmed: list[tuple[Any, str]] = []

    for job in shown_jobs:
        raw_salary = _job_field(job, "salary") or "A combinar"
        parsed = parse_salary_evidence(raw_salary)
        if not parsed.is_unknown and (parsed.max_amount is not None or parsed.min_amount is not None):
            numeric = float(parsed.max_amount if parsed.max_amount is not None else parsed.min_amount)
            confirmed.append((numeric, job, raw_salary))
        else:
            unconfirmed.append((job, raw_salary))

    confirmed.sort(key=lambda item: item[0], reverse=True)

    if not confirmed:
        names = ", ".join(_job_field(job, "title") or "Vaga" for job in shown_jobs[:5])
        return FollowupResult(
            subtype="best_salary",
            assistant_message=(
                f"Nenhuma das vagas listadas ({names}) informa valor numérico de salário confirmado "
                "(estão como \"A combinar\" ou não informado no anúncio)."
            ),
        )

    top_numeric, top_job, top_raw = confirmed[0]
    _ = top_numeric
    lines = [f"Entre as vagas com salário confirmado, a que paga melhor é \"{ _job_field(top_job, 'title') }\" ({top_raw})."]
    if len(confirmed) > 1:
        others = "; ".join(f"{_job_field(j, 'title')} ({raw})" for _, j, raw in confirmed[1:4])
        lines.append(f"Demais com salário informado: {others}.")
    if unconfirmed:
        unconf_titles = ", ".join(_job_field(j, "title") or "Vaga" for j, _ in unconfirmed[:4])
        lines.append(f"Sem valor confirmado (\"A combinar\" / não informado): {unconf_titles}.")

    return FollowupResult(subtype="best_salary", assistant_message=" ".join(lines))


def _handle_most_benefits(shown_jobs: Sequence[Any]) -> FollowupResult:
    scored: list[tuple[int, Any, list[str]]] = []
    for job in shown_jobs:
        benefits = _extract_benefits(job)
        if benefits:
            scored.append((len(benefits), job, benefits))

    if not scored:
        return FollowupResult(
            subtype="most_benefits",
            assistant_message="Nenhuma das vagas listadas informa benefícios estruturados (como VT, VR, VA, plano de saúde ou odonto) no anúncio.",
        )

    scored.sort(key=lambda item: item[0], reverse=True)
    top_count, top_job, top_benefits = scored[0]
    msg = (
        f"A vaga com mais benefícios informados é \"{_job_field(top_job, 'title')}\" "
        f"({top_count}: {', '.join(top_benefits)})."
    )
    if len(scored) > 1:
        others = "; ".join(f"{_job_field(j, 'title')} ({', '.join(b)})" for _, j, b in scored[1:3])
        msg = f"{msg} Outras com benefícios: {others}."
    return FollowupResult(subtype="most_benefits", assistant_message=msg)


def _handle_no_experience(shown_jobs: Sequence[Any]) -> FollowupResult:
    no_exp_jobs: list[Any] = []
    req_exp_jobs: list[Any] = []
    unknown_jobs: list[Any] = []

    for job in shown_jobs:
        norm = _job_full_norm(job)
        if any(p.search(norm) for p in EXPERIENCE_NO_EXP_PATTERNS):
            no_exp_jobs.append(job)
        elif any(p.search(norm) for p in EXPERIENCE_REQUIRED_PATTERNS):
            req_exp_jobs.append(job)
        else:
            unknown_jobs.append(job)

    if no_exp_jobs:
        titles = ", ".join(_job_field(j, "title") or "Vaga" for j in no_exp_jobs[:5])
        msg = f"Sim, {len(no_exp_jobs)} vaga(s) confirma(m) que não exige(m) experiência: {titles}."
        if unknown_jobs:
            msg += f" Outras {len(unknown_jobs)} não informam esse requisito no anúncio."
        return FollowupResult(
            subtype="no_experience",
            assistant_message=msg,
            filtered_jobs=no_exp_jobs,
        )

    msg = "Nenhuma das vagas listadas confirma explicitamente que dispensa experiência."
    if req_exp_jobs:
        msg += f" {len(req_exp_jobs)} exige(m) experiência."
    if unknown_jobs:
        msg += f" {len(unknown_jobs)} não informam sobre experiência no anúncio."
    return FollowupResult(subtype="no_experience", assistant_message=msg)


def _handle_subfilter(msg_norm: str, shown_jobs: Sequence[Any]) -> FollowupResult | None:
    target_city: str | None = None
    for needle, canonical in _CITY_MATCHERS:
        if re.search(rf"\b{re.escape(needle)}\b", msg_norm):
            target_city = canonical
            break

    target_benefits = _detect_patterns(msg_norm, BENEFIT_PATTERNS)
    target_contracts = _detect_patterns(msg_norm, CONTRACT_PATTERNS)

    if not target_city and not target_benefits and not target_contracts:
        return None

    filtered: list[Any] = []
    for job in shown_jobs:
        if target_city and _job_field(job, "city") != target_city:
            continue
        job_norm = _job_full_norm(job)
        if target_benefits:
            found_benefits = _detect_patterns(job_norm, BENEFIT_PATTERNS)
            if not target_benefits.issubset(found_benefits):
                continue
        if target_contracts:
            found_contracts = _detect_patterns(job_norm, CONTRACT_PATTERNS)
            if not target_contracts.issubset(found_contracts):
                continue
        filtered.append(job)

    criteria_parts: list[str] = []
    if target_city:
        criteria_parts.append(f"cidade {target_city}")
    for code in sorted(target_benefits):
        criteria_parts.append(_BENEFIT_LABELS.get(code, code.upper()))
    for code in sorted(target_contracts):
        criteria_parts.append(_CONTRACT_LABELS.get(code, code.upper()))
    criteria_desc = " e ".join(criteria_parts)

    if filtered:
        titles = ", ".join(_job_field(j, "title") or "Vaga" for j in filtered[:5])
        msg = f"Encontrei {len(filtered)} vaga(s) da lista com {criteria_desc}: {titles}."
    else:
        msg = f"Nenhuma das vagas listadas confirma {criteria_desc} no anúncio."

    return FollowupResult(
        subtype="subfilter",
        assistant_message=msg,
        filtered_jobs=filtered,
    )


def handle_followup_question(message: str, shown_jobs: Sequence[Any]) -> FollowupResult:
    """Answer follow-up questions deterministically over active published jobs."""
    if not shown_jobs:
        return FollowupResult(
            subtype="empty_context",
            assistant_message=(
                "Não há vagas ativas listadas nesta conversa para consultar ou comparar "
                "(algumas podem ter expirado). Faça uma nova busca para ver vagas disponíveis."
            ),
        )

    msg_norm = normalize_text(message)

    if _APPLY_RE.search(msg_norm):
        return _handle_how_to_apply(shown_jobs)

    if _COMPARE_RE.search(msg_norm):
        return _handle_compare(msg_norm, shown_jobs)

    ordinal_idx = _detect_ordinal_index(msg_norm)
    attr = _detect_requested_attribute(msg_norm)
    if ordinal_idx is not None and attr is not None:
        return _handle_ordinal_attribute(ordinal_idx, attr, shown_jobs)

    if _BEST_SALARY_RE.search(msg_norm):
        return _handle_best_salary(shown_jobs)

    if _MOST_BENEFITS_RE.search(msg_norm):
        return _handle_most_benefits(shown_jobs)

    if _NO_EXP_RE.search(msg_norm):
        return _handle_no_experience(shown_jobs)

    subfilter_res = _handle_subfilter(msg_norm, shown_jobs)
    if subfilter_res is not None:
        return subfilter_res

    summary_items = [
        f"{_job_field(j, 'title') or 'Vaga'} ({_job_field(j, 'city') or 'Cidade não informada'}, {_job_field(j, 'salary') or 'A combinar'})"
        for j in shown_jobs[:5]
    ]
    return FollowupResult(
        subtype="summary",
        assistant_message=f"Vagas atualmente em tela ({len(shown_jobs)}): {'; '.join(summary_items)}.",
    )


__all__ = [
    "FollowupComparisonItem",
    "FollowupResult",
    "handle_followup_question",
]
