"""Wave 0 unit tests for leave-one-out relaxation diagnostics and alternatives (Phase 43)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

from app.services.intent.schema import (
    CriterionMode,
    ExperienceCriteria,
    GroupCriteria,
    SalaryCriteria,
    SalaryOp,
    SearchCriteria,
)
from app.services.search.relaxation import (
    collect_zero_result_alternatives,
    diagnose_no_results,
)


def _make_job(
    *,
    title: str,
    city: str = "Americana",
    salary: str = "A combinar",
    benefits: str = "",
    requirements: str = "",
    activities: str = "",
) -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.uuid4(),
        title=title,
        company="Empresa Teste",
        city=city,
        salary=salary,
        benefits=benefits,
        requirements=requirements,
        activities=activities,
        search_text=f"{title} {activities} {requirements} {benefits}",
        created_at=datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc),
    )


def test_diagnose_no_results_returns_only_positive_real_counts():
    criteria = SearchCriteria(
        q="Auxiliar Administrativo",
        cities=["Nova Odessa"],
        salary=SalaryCriteria(min_amount=3000, min_op=SalaryOp.GTE, mode=CriterionMode.REQUIRED),
        benefits=GroupCriteria(required=["vt"]),
    )
    pool = [
        _make_job(
            title="Auxiliar Administrativo",
            city="Americana",
            salary="R$ 3.500,00",
            benefits="Vale-transporte",
        ),
        _make_job(
            title="Auxiliar Administrativo",
            city="Americana",
            salary="R$ 3.200,00",
            benefits="VT e VR",
        ),
    ]

    options = diagnose_no_results(criteria, pool)
    assert [opt.id for opt in options] == ["drop_cities"]
    assert options[0].label_ptbr == "Incluir outras cidades"
    assert options[0].result_count == 2
    assert options[0].exact_count == 2
    assert all(opt.result_count > 0 for opt in options)


def test_diagnose_no_results_drops_individual_benefit_and_salary_with_exact_counts():
    criteria = SearchCriteria(
        q="Auxiliar Administrativo",
        cities=["Americana"],
        salary=SalaryCriteria(min_amount=5000, min_op=SalaryOp.GTE, mode=CriterionMode.REQUIRED),
        benefits=GroupCriteria(required=["vr"]),
    )
    pool = [
        _make_job(
            title="Auxiliar Administrativo",
            city="Americana",
            salary="R$ 2.200,00",
            benefits="Vale-transporte e vale-refeição",
        ),
        _make_job(
            title="Auxiliar Administrativo",
            city="Americana",
            salary="R$ 5.500,00",
            benefits="Vale-transporte",
        ),
        _make_job(
            title="Auxiliar Administrativo",
            city="Americana",
            salary="R$ 5.800,00",
            benefits="Vale-transporte",
        ),
    ]

    options = diagnose_no_results(criteria, pool)
    by_id = {opt.id: opt for opt in options}

    assert "drop_benefit_vr" in by_id
    assert by_id["drop_benefit_vr"].result_count == 2
    assert by_id["drop_benefit_vr"].exact_count == 2
    assert by_id["drop_benefit_vr"].relaxed_criteria.benefits.required == []

    assert "drop_salary" in by_id
    assert by_id["drop_salary"].result_count == 1
    assert by_id["drop_salary"].exact_count == 1
    assert by_id["drop_salary"].relaxed_criteria.salary is None


def test_collect_zero_result_alternatives_separates_and_preserves_original_criteria():
    original = SearchCriteria(
        q="Auxiliar Administrativo",
        cities=["Nova Odessa"],
        experience=ExperienceCriteria(no_experience=True),
    )
    snapshot = original.model_dump()
    job_other_city = _make_job(
        title="Auxiliar Administrativo",
        city="Americana",
        requirements="Experiência na área",
    )
    job_same_city_other_role = _make_job(
        title="Operador de Produção",
        city="Nova Odessa",
    )
    pool = [job_other_city, job_same_city_other_role]

    alternatives = collect_zero_result_alternatives(original, pool, max_items=5)
    assert len(alternatives) == 2
    assert [item.job.id for item in alternatives] == [job_other_city.id, job_same_city_other_role.id]
    # Original criteria must remain completely unmutated
    assert original.model_dump() == snapshot
