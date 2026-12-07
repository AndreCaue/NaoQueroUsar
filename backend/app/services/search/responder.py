"""Deterministic pt-BR grounded assistant_message generator (Phase 43 D-07, D-08, D-15)."""

from __future__ import annotations

from typing import Sequence

from app.services.intent.schema import SalaryOp, SearchCriteria
from app.services.search.matcher import _BENEFIT_LABELS
from app.services.search.relaxation import RelaxationOption


def _format_salary_criteria(criteria: SearchCriteria) -> str | None:
    sal = criteria.salary
    if sal is None:
        return None
    if sal.min_amount is not None and sal.max_amount is not None:
        return f"salário entre R$ {sal.min_amount:,.0f} e R$ {sal.max_amount:,.0f}".replace(",", ".")
    if sal.min_amount is not None:
        op_txt = "acima de" if sal.min_op == SalaryOp.GT else "a partir de"
        return f"salário {op_txt} R$ {sal.min_amount:,.0f}".replace(",", ".")
    if sal.max_amount is not None:
        op_txt = "abaixo de" if sal.max_op == SalaryOp.LT else "até"
        return f"salário {op_txt} R$ {sal.max_amount:,.0f}".replace(",", ".")
    return "salário especificado"


def _describe_active_criteria(criteria: SearchCriteria) -> str:
    parts: list[str] = []
    if criteria.q:
        parts.append(f"cargo \"{criteria.q}\"")
    if criteria.cities:
        parts.append(f"em {', '.join(criteria.cities)}")
    sal_txt = _format_salary_criteria(criteria)
    if sal_txt:
        parts.append(sal_txt)
    if criteria.experience is not None:
        parts.append("sem experiência")
    if criteria.contract_types.required:
        parts.append(f"contrato {', '.join(c.upper() for c in criteria.contract_types.required)}")
    if criteria.work_modes.required:
        parts.append(f"modalidade {', '.join(criteria.work_modes.required)}")
    if criteria.benefits.required:
        labels = [_BENEFIT_LABELS.get(b, b.upper()) for b in criteria.benefits.required]
        parts.append(f"com {', '.join(labels)}")
    return ", ".join(parts)


def _describe_blocking_criteria(criteria: SearchCriteria) -> str:
    blockers: list[str] = []
    if criteria.salary is not None:
        blockers.append(_format_salary_criteria(criteria) or "salário")
    if criteria.experience is not None:
        blockers.append("exigência de sem experiência")
    if criteria.benefits.required:
        labels = [_BENEFIT_LABELS.get(b, b.upper()) for b in criteria.benefits.required]
        blockers.append(f"benefício(s) ({', '.join(labels)})")
    if criteria.contract_types.required:
        blockers.append(f"contrato ({', '.join(c.upper() for c in criteria.contract_types.required)})")
    if criteria.work_modes.required:
        blockers.append(f"modalidade ({', '.join(criteria.work_modes.required)})")
    if criteria.cities:
        blockers.append(f"cidade ({', '.join(criteria.cities)})")
    if criteria.q:
        blockers.append(f"cargo (\"{criteria.q}\")")
    return ", ".join(blockers) if blockers else "os filtros informados"


def build_assistant_message(
    *,
    criteria: SearchCriteria,
    exact_total: int,
    approximate_total: int,
    relaxations: Sequence[RelaxationOption],
    alternatives_count: int = 0,
    is_reset: bool = False,
    degraded_guidance: str | None = None,
) -> str:
    """Build deterministic pt-BR assistant message grounded strictly in real DB counts."""
    if is_reset:
        return "Contexto da conversa limpo. Digite o que você procura para iniciar uma nova pesquisa."

    if degraded_guidance:
        return degraded_guidance

    criteria_desc = _describe_active_criteria(criteria)

    if exact_total > 0:
        exact_label = "1 vaga exata" if exact_total == 1 else f"{exact_total} vagas exatas"
        base = f"Encontrei {exact_label}"
        if criteria_desc:
            base += f" para {criteria_desc}"
        base += "."
        if approximate_total > 0:
            approx_label = (
                "1 vaga aproximada" if approximate_total == 1 else f"{approximate_total} vagas aproximadas"
            )
            base += f" Também há {approx_label} na seção abaixo."
        return base

    if approximate_total > 0:
        blockers = _describe_blocking_criteria(criteria)
        approx_label = (
            "1 vaga aproximada" if approximate_total == 1 else f"{approximate_total} vagas aproximadas"
        )
        msg = (
            f"Não encontrei correspondência exata com todos os filtros ({blockers}). "
            f"Abaixo estão {approx_label} com dados não confirmados ou cargo relacionado."
        )
        if relaxations:
            msg += " Você também pode clicar em uma sugestão de relaxamento para ampliar os resultados."
        return msg

    # exact_total == 0 and approximate_total == 0
    msg = (
        f"Não encontrei nenhuma vaga publicada para {criteria_desc}."
        if criteria_desc
        else "Não encontrei nenhuma vaga publicada com esses critérios."
    )
    if relaxations:
        msg += " Você pode usar as sugestões de relaxamento abaixo para liberar vagas reais."
    if alternatives_count > 0:
        msg += f" Também separei {alternatives_count} alternativa(s) em uma seção separada."
    return msg


__all__ = ["build_assistant_message"]
