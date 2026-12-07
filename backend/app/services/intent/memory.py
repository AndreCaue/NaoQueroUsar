"""Stateless conversational turn memory & deterministic delta merge (Phase 43, D-01, D-02, SEC-01).

Maintains structured SearchCriteria across turns without sending full conversation
history to Groq. Validates/sanitizes all client-supplied criteria against strict
Pydantic schemas and the 4-city whitelist.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from app.services.cities import resolve_city
from app.services.intent.schema import (
    BenefitCode,
    GroupCriteria,
    IntentContract,
    IntentLLMOutput,
    SearchCriteria,
    TurnOperation,
)

_CITIES_APPEND_RE = re.compile(
    r"\b(?:inclu\w*|tamb[eé]m|aceito|al[eé]m\s+de)\b",
    re.IGNORECASE,
)

_REMOVE_SALARY_RE = re.compile(r"\b(?:sal[aá]rio|remunera\w*)\b", re.IGNORECASE)
_REMOVE_EXPERIENCE_RE = re.compile(r"\bexperi[eê]ncia\b", re.IGNORECASE)
_REMOVE_CONTRACT_RE = re.compile(r"\b(?:contrato|clt|pj|est[aá]gio|tempor[aá]rio)\b", re.IGNORECASE)
_REMOVE_WORK_MODE_RE = re.compile(r"\b(?:modalidade|presencial|h[ií]brido|remoto)\b", re.IGNORECASE)
_REMOVE_BENEFITS_GENERIC_RE = re.compile(r"\bbenef[ií]cios?\b", re.IGNORECASE)
_REMOVE_CITIES_GENERIC_RE = re.compile(r"\bcidades?\b", re.IGNORECASE)
_REMOVE_Q_RE = re.compile(r"\bcargo\b", re.IGNORECASE)
_REMOVE_SORT_RE = re.compile(r"\bordena\w*\b", re.IGNORECASE)

_BENEFIT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (BenefitCode.VT.value, re.compile(r"\b(?:vt|vale[\s-]?transporte)\b", re.IGNORECASE)),
    (BenefitCode.VR.value, re.compile(r"\b(?:vr|vale[\s-]?refei[cç][aã]o)\b", re.IGNORECASE)),
    (BenefitCode.VA.value, re.compile(r"\b(?:va|vale[\s-]?alimenta[cç][aã]o)\b", re.IGNORECASE)),
    (
        BenefitCode.PLANO_SAUDE.value,
        re.compile(r"\b(?:plano\s+de\s+sa[uú]de|conv[eê]nio\s+m[eé]dico|sa[uú]de)\b", re.IGNORECASE),
    ),
    (
        BenefitCode.ODONTO.value,
        re.compile(r"\b(?:odonto|plano\s+odontol[oó]gico)\b", re.IGNORECASE),
    ),
)

_CITY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Americana", re.compile(r"\bamericana\b", re.IGNORECASE)),
    ("Nova Odessa", re.compile(r"\bnova\s+odessa\b", re.IGNORECASE)),
    (
        "Santa Bárbara d'Oeste",
        re.compile(r"\bsanta\s+b[aá]rbara(?:\s+d\s*['\u2019]?\s*oeste|\s+doeste)?\b", re.IGNORECASE),
    ),
    ("Sumaré", re.compile(r"\bsumar[eé]\b", re.IGNORECASE)),
)


def _strip_accents_lower(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value)
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn").lower()


def _dedup_preserve(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        val = str(item).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out


def _dedup_group(group: GroupCriteria | None) -> GroupCriteria:
    if group is None:
        return GroupCriteria()
    return GroupCriteria(
        required=_dedup_preserve(group.required),
        preferred=_dedup_preserve(group.preferred),
        excluded=_dedup_preserve(group.excluded),
    )


def _merge_group(base: GroupCriteria, delta: GroupCriteria) -> GroupCriteria:
    return GroupCriteria(
        required=_dedup_preserve([*base.required, *delta.required]),
        preferred=_dedup_preserve([*base.preferred, *delta.preferred]),
        excluded=_dedup_preserve([*base.excluded, *delta.excluded]),
    )


def _remove_from_group(group: GroupCriteria, value: str) -> GroupCriteria:
    target = value.strip().lower()
    return GroupCriteria(
        required=[x for x in group.required if x.strip().lower() != target],
        preferred=[x for x in group.preferred if x.strip().lower() != target],
        excluded=[x for x in group.excluded if x.strip().lower() != target],
    )


def _has_active_filters(criteria: SearchCriteria | None) -> bool:
    if criteria is None:
        return False
    if criteria.q or criteria.cities or criteria.salary is not None or criteria.experience is not None:
        return True
    if criteria.sort is not None or criteria.soft_signals:
        return True
    for grp in (criteria.contract_types, criteria.work_modes, criteria.benefits):
        if grp.required or grp.preferred or grp.excluded:
            return True
    return False


def sanitize_criteria(criteria: SearchCriteria | None) -> SearchCriteria:
    """Validate and normalize SearchCriteria against 4-city whitelist and deduplication rules."""
    if criteria is None:
        return SearchCriteria()

    clean_q = re.sub(r"\s+", " ", criteria.q).strip() if criteria.q else None
    if clean_q == "":
        clean_q = None

    clean_cities: list[str] = []
    for city_raw in criteria.cities:
        resolved = resolve_city(city_raw)
        if resolved and resolved not in clean_cities:
            clean_cities.append(resolved)

    clean_soft = {
        str(k).strip(): str(v).strip()
        for k, v in (criteria.soft_signals or {}).items()
        if str(k).strip() and str(v).strip()
    }

    return SearchCriteria(
        q=clean_q,
        cities=clean_cities,
        salary=criteria.salary.model_copy(deep=True) if criteria.salary is not None else None,
        contract_types=_dedup_group(criteria.contract_types),
        work_modes=_dedup_group(criteria.work_modes),
        benefits=_dedup_group(criteria.benefits),
        experience=criteria.experience.model_copy(deep=True) if criteria.experience is not None else None,
        soft_signals=clean_soft,
        sort=criteria.sort,
    )


def summarize_active_filters(criteria: SearchCriteria | None) -> list[str]:
    """Return compact active filter keys (< 30 tokens) for Groq turn classification."""
    clean = sanitize_criteria(criteria)
    keys: list[str] = []
    if clean.q:
        keys.append("q")
    if clean.cities:
        keys.append("cities")
    if clean.salary is not None:
        keys.append("salary")
    if clean.benefits.required or clean.benefits.preferred or clean.benefits.excluded:
        keys.append("benefits")
    if clean.contract_types.required or clean.contract_types.preferred or clean.contract_types.excluded:
        keys.append("contract_types")
    if clean.work_modes.required or clean.work_modes.preferred or clean.work_modes.excluded:
        keys.append("work_modes")
    if clean.experience is not None:
        keys.append("experience")
    if clean.sort is not None:
        keys.append("sort")
    return keys


def _apply_remove_targets(merged: SearchCriteria, targets: list[str] | None, raw_message: str) -> SearchCriteria:
    raw = raw_message or ""
    folded = _strip_accents_lower(raw)

    for raw_target in targets or []:
        t = str(raw_target).strip()
        if not t:
            continue
        lower_t = t.lower()
        if ":" in lower_t:
            field, val = lower_t.split(":", 1)
            val_orig = t.split(":", 1)[1].strip()
            if field in {"city", "cities"}:
                resolved = resolve_city(val_orig)
                if resolved:
                    merged.cities = [c for c in merged.cities if c != resolved]
            elif field in {"benefit", "benefits"}:
                merged.benefits = _remove_from_group(merged.benefits, val)
            elif field in {"contract", "contract_type", "contract_types"}:
                merged.contract_types = _remove_from_group(merged.contract_types, val)
            elif field in {"work_mode", "work_modes"}:
                merged.work_modes = _remove_from_group(merged.work_modes, val)
            continue

        if lower_t in {"salary", "salario"}:
            merged.salary = None
        elif lower_t in {"experience", "experiencia"}:
            merged.experience = None
        elif lower_t in {"contract", "contract_type", "contract_types"}:
            merged.contract_types = GroupCriteria()
        elif lower_t in {"work_mode", "work_modes"}:
            merged.work_modes = GroupCriteria()
        elif lower_t in {"benefit", "benefits"}:
            merged.benefits = GroupCriteria()
        elif lower_t in {"city", "cities"}:
            merged.cities = []
        elif lower_t == "q":
            merged.q = None
        elif lower_t == "sort":
            merged.sort = None
        else:
            resolved_city = resolve_city(t)
            if resolved_city:
                merged.cities = [c for c in merged.cities if c != resolved_city]

    # Deterministic pt-BR regex fallbacks for remove_filter
    if _REMOVE_SALARY_RE.search(folded):
        merged.salary = None
    if _REMOVE_EXPERIENCE_RE.search(folded):
        merged.experience = None
    if _REMOVE_CONTRACT_RE.search(folded):
        merged.contract_types = GroupCriteria()
    if _REMOVE_WORK_MODE_RE.search(folded):
        merged.work_modes = GroupCriteria()
    if _REMOVE_Q_RE.search(folded):
        merged.q = None
    if _REMOVE_SORT_RE.search(folded):
        merged.sort = None

    matched_specific_benefit = False
    for code, pattern in _BENEFIT_PATTERNS:
        if pattern.search(raw):
            merged.benefits = _remove_from_group(merged.benefits, code)
            matched_specific_benefit = True
    if not matched_specific_benefit and _REMOVE_BENEFITS_GENERIC_RE.search(folded):
        merged.benefits = GroupCriteria()

    matched_specific_city = False
    for canonical, pattern in _CITY_PATTERNS:
        if pattern.search(raw):
            merged.cities = [c for c in merged.cities if c != canonical]
            matched_specific_city = True
    if not matched_specific_city and _REMOVE_CITIES_GENERIC_RE.search(folded):
        merged.cities = []

    return merged


def merge_turn_criteria(
    previous_criteria: SearchCriteria | None,
    candidate: IntentLLMOutput,
    delta_contract: IntentContract,
    raw_message: str,
) -> tuple[SearchCriteria, TurnOperation, bool]:
    """Deterministically merge delta criteria onto previous_criteria per turn_operation.

    Returns ``(merged_criteria, effective_operation, was_reset)``.
    """
    prev = sanitize_criteria(previous_criteria)
    delta = sanitize_criteria(delta_contract.applied_params.criteria)

    op = candidate.turn_operation or TurnOperation.NEW_SEARCH
    if not _has_active_filters(prev) and op in {TurnOperation.REFINE, TurnOperation.REMOVE_FILTER}:
        op = TurnOperation.NEW_SEARCH

    if op == TurnOperation.RESET:
        return SearchCriteria(), TurnOperation.RESET, True

    if op == TurnOperation.FOLLOWUP_QUESTION:
        return prev, TurnOperation.FOLLOWUP_QUESTION, False

    if op == TurnOperation.REMOVE_FILTER:
        merged = prev.model_copy(deep=True)
        merged = _apply_remove_targets(merged, candidate.remove_targets, raw_message)
        return sanitize_criteria(merged), TurnOperation.REMOVE_FILTER, False

    if op == TurnOperation.REFINE:
        merged = prev.model_copy(deep=True)
        if delta.q is not None:
            merged.q = delta.q
        if delta.cities:
            should_append = bool(candidate.cities_append) or bool(_CITIES_APPEND_RE.search(raw_message or ""))
            if should_append:
                merged.cities = _dedup_preserve([*merged.cities, *delta.cities])
            else:
                merged.cities = list(delta.cities)
        if delta.salary is not None:
            merged.salary = delta.salary.model_copy(deep=True)
        if delta.experience is not None:
            merged.experience = delta.experience.model_copy(deep=True)
        if delta.sort is not None:
            merged.sort = delta.sort
        if delta.soft_signals:
            merged.soft_signals = {**merged.soft_signals, **delta.soft_signals}

        merged.contract_types = _merge_group(merged.contract_types, delta.contract_types)
        merged.work_modes = _merge_group(merged.work_modes, delta.work_modes)
        merged.benefits = _merge_group(merged.benefits, delta.benefits)
        return sanitize_criteria(merged), TurnOperation.REFINE, False

    return delta, TurnOperation.NEW_SEARCH, False


def contract_with_merged_criteria(
    delta_contract: IntentContract,
    merged: SearchCriteria,
    operation: TurnOperation,
) -> IntentContract:
    """Return updated IntentContract whose applied_params and meta reflect merged criteria."""
    clean = sanitize_criteria(merged)
    updated = delta_contract.model_copy(deep=True)
    updated.applied_params.q = clean.q
    updated.applied_params.cities = list(clean.cities)
    updated.applied_params.city = clean.cities[0] if len(clean.cities) == 1 else None
    updated.applied_params.sort = clean.sort
    updated.applied_params.criteria = clean
    updated.meta["turn_operation"] = operation.value
    return updated


__all__ = [
    "contract_with_merged_criteria",
    "merge_turn_criteria",
    "sanitize_criteria",
    "summarize_active_filters",
]
