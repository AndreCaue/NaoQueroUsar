"""Unit tests for conservative salary evidence parsing and operator-strict comparison."""

from __future__ import annotations

from decimal import Decimal

from app.services.intent.schema import SalaryCriteria, SalaryOp
from app.services.search.salary import evaluate_salary_criterion, parse_salary_evidence


def test_parse_salary_evidence_handles_brl_shorthand_ranges_and_unknown() -> None:
    assert parse_salary_evidence(None).is_unknown is True
    assert parse_salary_evidence("").is_unknown is True
    assert parse_salary_evidence("A combinar").is_unknown is True
    assert parse_salary_evidence("R$ 20/hora").is_unknown is True

    fixed = parse_salary_evidence("R$ 3.000,00")
    assert fixed.is_unknown is False
    assert fixed.min_amount == Decimal("3000.00")
    assert fixed.max_amount == Decimal("3000.00")

    kmil = parse_salary_evidence("2,5 mil")
    assert kmil.is_unknown is False
    assert kmil.min_amount == Decimal("2500.0")

    k_short = parse_salary_evidence("2.5k")
    assert k_short.is_unknown is False
    assert k_short.min_amount == Decimal("2500.0")

    rng = parse_salary_evidence("R$ 2.000,00 - R$ 3.500,00")
    assert rng.is_unknown is False
    assert rng.min_amount == Decimal("2000.00")
    assert rng.max_amount == Decimal("3500.00")

    partir = parse_salary_evidence("A partir de R$ 2.500,00")
    assert partir.is_unknown is False
    assert partir.min_amount == Decimal("2500.00")
    assert partir.max_amount is None

    ate = parse_salary_evidence("Até R$ 2.500,00")
    assert ate.is_unknown is False
    assert ate.min_amount is None
    assert ate.max_amount == Decimal("2500.00")


def test_evaluate_salary_criterion_strictly_respects_gt_vs_gte() -> None:
    gt_3000 = SalaryCriteria(min_amount=3000.0, min_op=SalaryOp.GT)
    gte_3000 = SalaryCriteria(min_amount=3000.0, min_op=SalaryOp.GTE)

    exact_3000 = parse_salary_evidence("R$ 3.000,00")
    assert evaluate_salary_criterion(exact_3000, gt_3000) == "violated"
    assert evaluate_salary_criterion(exact_3000, gte_3000) == "confirmed"

    above_3000 = parse_salary_evidence("R$ 3.200,00")
    assert evaluate_salary_criterion(above_3000, gt_3000) == "confirmed"

    partir_2500 = parse_salary_evidence("A partir de R$ 2.500,00")
    assert evaluate_salary_criterion(partir_2500, gt_3000) == "unknown"

    ate_2500 = parse_salary_evidence("Até R$ 2.500,00")
    assert evaluate_salary_criterion(ate_2500, gt_3000) == "violated"

    a_combinar = parse_salary_evidence("A combinar")
    assert evaluate_salary_criterion(a_combinar, gt_3000) == "unknown"
    assert evaluate_salary_criterion(a_combinar, gte_3000) == "unknown"
