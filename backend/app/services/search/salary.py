"""Conservative salary evidence parser and operator-strict evaluator (D-03, D-05).

Reuses canonical parsing helpers from ``app.services.extraction.semantic`` so
Brazilian currency, k/mil shorthand, ranges, and ambiguity markers behave
identically across extraction and conversational search.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.services.extraction.semantic import (
    _KMIL_RE,
    _RANGE_RE,
    _canonicalize_clean_fixed,
    _canonicalize_clean_range,
    _extract_amounts_from_ambiguous,
    _fold,
    _parse_brl_number,
)
from app.services.intent.schema import SalaryCriteria, SalaryOp

SalaryMatchState = Literal["confirmed", "violated", "unknown"]


@dataclass(frozen=True)
class ParsedSalary:
    """Parsed job salary bounds; unknown when absent or unconfirmable."""

    min_amount: Decimal | None = None
    max_amount: Decimal | None = None
    is_unknown: bool = True


def parse_salary_evidence(raw_salary: str | None) -> ParsedSalary:
    """Parse a job's raw salary string conservatively into numeric bounds."""
    if not raw_salary or not str(raw_salary).strip():
        return ParsedSalary(is_unknown=True)

    raw = str(raw_salary).strip()
    folded = _fold(raw)
    if not folded or folded in {"a combinar", "nao informado", "combinar", "compatível com o mercado", "compativel com o mercado"}:
        return ParsedSalary(is_unknown=True)

    # Periodic / non-monthly rates cannot be safely compared to monthly thresholds
    if any(marker in folded for marker in ("por hora", "por dia", "por semana", "/hora", "/dia")):
        return ParsedSalary(is_unknown=True)

    # Clean range (e.g. "R$ 2.000,00 - R$ 3.000,00")
    clean_range = _canonicalize_clean_range(raw)
    if clean_range is not None:
        a, b = clean_range
        lo, hi = (min(a, b), max(a, b))
        return ParsedSalary(min_amount=lo, max_amount=hi, is_unknown=False)

    # Clean fixed (e.g. "R$ 3.000,00", "2500", "2.500,00")
    clean_fixed = _canonicalize_clean_fixed(raw)
    if clean_fixed is not None:
        return ParsedSalary(min_amount=clean_fixed, max_amount=clean_fixed, is_unknown=False)

    # Handle explicit k/mil shorthand with 1-2 decimal digits (e.g. "2.5k", "2,5 mil")
    kmil_amounts: list[Decimal] = []
    for m_kmil in _KMIL_RE.finditer(folded):
        num_str = m_kmil.group("num")
        if re.fullmatch(r"\d+[.,]\d{1,2}", num_str):
            kmil_amounts.append(Decimal(num_str.replace(",", ".")) * Decimal("1000"))
        else:
            parsed_num = _parse_brl_number(num_str)
            if parsed_num is not None:
                kmil_amounts.append(parsed_num * Decimal("1000"))

    # Ambiguous / shorthand ("2,5 mil", "2.5k", "A partir de R$ 2.500,00", "Até R$ 2.500,00")
    amounts = kmil_amounts or _extract_amounts_from_ambiguous(raw)
    if not amounts:
        return ParsedSalary(is_unknown=True)

    if len(amounts) >= 2 and ("-" in folded or " a " in folded or " ate " in folded):
        lo, hi = min(amounts[0], amounts[1]), max(amounts[0], amounts[1])
        return ParsedSalary(min_amount=lo, max_amount=hi, is_unknown=False)

    amt = amounts[0]
    if "a partir" in folded or "+" in raw:
        return ParsedSalary(min_amount=amt, max_amount=None, is_unknown=False)
    if re.search(r"\bate\b", folded):
        return ParsedSalary(min_amount=None, max_amount=amt, is_unknown=False)

    return ParsedSalary(min_amount=amt, max_amount=amt, is_unknown=False)


def _check_min_bound(parsed: ParsedSalary, target: Decimal, op: SalaryOp) -> SalaryMatchState:
    p_min = parsed.min_amount
    p_max = parsed.max_amount

    if op == SalaryOp.GT:
        if p_min is not None and p_min > target:
            return "confirmed"
        if p_max is not None and p_max <= target:
            return "violated"
        return "unknown"

    # GTE / EQ / default lower bound
    if p_min is not None and p_min >= target:
        return "confirmed"
    if p_max is not None and p_max < target:
        return "violated"
    return "unknown"


def _check_max_bound(parsed: ParsedSalary, target: Decimal, op: SalaryOp) -> SalaryMatchState:
    p_min = parsed.min_amount
    p_max = parsed.max_amount

    if op == SalaryOp.LT:
        if p_max is not None and p_max < target:
            return "confirmed"
        if p_min is not None and p_min >= target:
            return "violated"
        return "unknown"

    # LTE / default upper bound
    if p_max is not None and p_max <= target:
        return "confirmed"
    if p_min is not None and p_min > target:
        return "violated"
    return "unknown"


def evaluate_salary_criterion(parsed: ParsedSalary, criterion: SalaryCriteria) -> SalaryMatchState:
    """Evaluate parsed job salary against a SalaryCriteria strictly respecting > vs >=."""
    if parsed.is_unknown or (parsed.min_amount is None and parsed.max_amount is None):
        return "unknown"

    states: list[SalaryMatchState] = []

    if criterion.min_amount is not None:
        target_min = Decimal(str(criterion.min_amount))
        op_min = criterion.min_op or SalaryOp.GTE
        states.append(_check_min_bound(parsed, target_min, op_min))

    if criterion.max_amount is not None:
        target_max = Decimal(str(criterion.max_amount))
        op_max = criterion.max_op or SalaryOp.LTE
        states.append(_check_max_bound(parsed, target_max, op_max))

    if not states:
        return "unknown"
    if "violated" in states:
        return "violated"
    if all(s == "confirmed" for s in states):
        return "confirmed"
    return "unknown"
