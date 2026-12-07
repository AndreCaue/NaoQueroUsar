"""Deterministic leave-one-out no-results diagnosis and alternatives (Phase 43 D-05..D-08)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from app.services.intent.schema import GroupCriteria, SearchCriteria
from app.services.search.matcher import _BENEFIT_LABELS
from app.services.search.ranker import RankedJob, rank_search_results


@dataclass(frozen=True)
class RelaxationOption:
    """Single-criterion relaxation suggestion backed by real published job counts."""

    id: str
    label_ptbr: str
    result_count: int
    exact_count: int
    approximate_count: int
    relaxed_criteria: SearchCriteria


def _has_structured_filter(criteria: SearchCriteria) -> bool:
    return bool(
        criteria.cities
        or criteria.salary is not None
        or criteria.experience is not None
        or criteria.contract_types.required
        or criteria.contract_types.excluded
        or criteria.work_modes.required
        or criteria.work_modes.excluded
        or criteria.benefits.required
        or criteria.benefits.excluded
    )


def _build_relaxation_candidates(criteria: SearchCriteria) -> list[tuple[str, str, SearchCriteria]]:
    candidates: list[tuple[str, str, SearchCriteria]] = []

    if criteria.salary is not None:
        candidates.append(
            (
                "drop_salary",
                "Remover filtro de salário",
                criteria.model_copy(update={"salary": None}),
            )
        )

    if criteria.cities:
        candidates.append(
            (
                "drop_cities",
                "Incluir outras cidades",
                criteria.model_copy(update={"cities": []}),
            )
        )

    if criteria.experience is not None:
        candidates.append(
            (
                "drop_experience",
                "Remover exigência de sem experiência",
                criteria.model_copy(update={"experience": None}),
            )
        )

    if criteria.contract_types.required or criteria.contract_types.excluded:
        candidates.append(
            (
                "drop_contract",
                "Remover filtro de contrato",
                criteria.model_copy(update={"contract_types": GroupCriteria()}),
            )
        )

    if criteria.work_modes.required or criteria.work_modes.excluded:
        candidates.append(
            (
                "drop_work_mode",
                "Remover filtro de modalidade",
                criteria.model_copy(update={"work_modes": GroupCriteria()}),
            )
        )

    for code in criteria.benefits.required:
        remaining = [item for item in criteria.benefits.required if item != code]
        benefit_label = _BENEFIT_LABELS.get(code, code.upper())
        candidates.append(
            (
                f"drop_benefit_{code}",
                f"Remover filtro de {benefit_label}",
                criteria.model_copy(
                    update={"benefits": criteria.benefits.model_copy(update={"required": remaining})}
                ),
            )
        )

    if criteria.q and _has_structured_filter(criteria):
        candidates.append(
            (
                "drop_q",
                "Buscar qualquer cargo com os demais filtros",
                criteria.model_copy(update={"q": None}),
            )
        )

    return candidates


def diagnose_no_results(
    criteria: SearchCriteria,
    candidates_pool: Sequence[Any],
    *,
    sort: str = "recentes",
    max_suggestions: int = 4,
) -> list[RelaxationOption]:
    """Evaluate single-criterion relaxations and return only options with result_count > 0."""
    options: list[RelaxationOption] = []

    for opt_id, label_ptbr, relaxed in _build_relaxation_candidates(criteria):
        ranked = rank_search_results(candidates_pool, relaxed, sort=sort)
        exact_count = len(ranked.exact)
        approximate_count = len(ranked.approximate)
        result_count = exact_count if exact_count > 0 else approximate_count
        if result_count <= 0:
            continue
        options.append(
            RelaxationOption(
                id=opt_id,
                label_ptbr=label_ptbr,
                result_count=result_count,
                exact_count=exact_count,
                approximate_count=approximate_count,
                relaxed_criteria=relaxed,
            )
        )

    options.sort(key=lambda item: (-item.exact_count, -item.result_count, item.id))
    return options[:max_suggestions]


def collect_zero_result_alternatives(
    criteria: SearchCriteria,
    candidates_pool: Sequence[Any],
    *,
    sort: str = "recentes",
    max_items: int = 5,
) -> list[RankedJob]:
    """Collect separated alternative jobs when exact_total == 0 and approximate_total == 0."""
    probe_criteria: list[SearchCriteria] = []
    if criteria.q:
        probe_criteria.append(SearchCriteria(q=criteria.q, sort=criteria.sort))
    if criteria.cities:
        probe_criteria.append(SearchCriteria(cities=list(criteria.cities), sort=criteria.sort))

    collected: list[RankedJob] = []
    seen_ids: set[str] = set()

    for alt_criteria in probe_criteria:
        ranked = rank_search_results(candidates_pool, alt_criteria, sort=sort)
        for item in ranked.exact + ranked.approximate:
            raw_id = getattr(item.job, "id", None)
            dedup_key = str(raw_id) if raw_id is not None else f"obj:{id(item.job)}"
            if dedup_key in seen_ids:
                continue
            seen_ids.add(dedup_key)
            collected.append(item)
            if len(collected) >= max_items:
                return collected

    return collected


__all__ = [
    "RelaxationOption",
    "collect_zero_result_alternatives",
    "diagnose_no_results",
]
