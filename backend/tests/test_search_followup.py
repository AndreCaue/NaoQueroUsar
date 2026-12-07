"""Wave 0 unit tests for deterministic follow-up Q&A and comparisons (Phase 43)."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

from app.services.search.followup import handle_followup_question


def _make_job(
    *,
    title: str,
    company: str | None = "Empresa X",
    city: str = "Americana",
    salary: str = "A combinar",
    benefits: str = "",
    requirements: str = "",
    activities: str = "",
    schedule: str | None = None,
    contact_email: str = "secreto@empresa.com",
    contact_phone: str = "(19) 99999-8888",
) -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.uuid4(),
        title=title,
        company=company,
        city=city,
        salary=salary,
        benefits=benefits,
        requirements=requirements,
        activities=activities,
        schedule=schedule,
        contact_email=contact_email,
        contact_phone=contact_phone,
    )


def test_followup_best_salary_ranks_confirmed_and_separates_a_combinar():
    jobs = [
        _make_job(title="Auxiliar A", salary="A combinar"),
        _make_job(title="Auxiliar B", salary="R$ 2.100,00"),
        _make_job(title="Auxiliar C", salary="R$ 2.800,00"),
    ]
    res = handle_followup_question("Qual dessas vagas paga melhor?", jobs)
    assert res.subtype == "best_salary"
    assert "Auxiliar C" in res.assistant_message
    assert "A combinar" in res.assistant_message


def test_followup_most_benefits_and_no_experience():
    jobs = [
        _make_job(
            title="Atendente",
            benefits="VT, VR e plano de saúde",
            requirements="Não exige experiência",
        ),
        _make_job(
            title="Recepcionista",
            benefits="Vale-transporte",
            requirements="Com experiência prévia",
        ),
    ]
    res_ben = handle_followup_question("Qual oferece mais benefícios?", jobs)
    assert res_ben.subtype == "most_benefits"
    assert "Atendente" in res_ben.assistant_message

    res_exp = handle_followup_question("Alguma delas não exige experiência?", jobs)
    assert res_exp.subtype == "no_experience"
    assert len(res_exp.filtered_jobs) == 1
    assert res_exp.filtered_jobs[0].title == "Atendente"


def test_followup_subfilter_city_and_vt():
    jobs = [
        _make_job(title="Vaga 1", city="Americana", benefits="Vale-transporte"),
        _make_job(title="Vaga 2", city="Sumaré", benefits="Vale-transporte"),
        _make_job(title="Vaga 3", city="Americana", benefits="Vale-refeição"),
    ]
    res = handle_followup_question("Quais ficam em Americana e têm VT?", jobs)
    assert res.subtype == "subfilter"
    assert len(res.filtered_jobs) == 1
    assert res.filtered_jobs[0].title == "Vaga 1"


def test_followup_ordinal_attribute_reports_present_and_missing():
    jobs = [
        _make_job(title="Primeira Vaga", schedule="08h às 17h"),
        _make_job(title="Segunda Vaga", schedule=None),
    ]
    res_missing = handle_followup_question("Qual é o horário da segunda vaga?", jobs)
    assert res_missing.subtype == "ordinal_attribute"
    assert "não foi informado no anúncio" in res_missing.assistant_message


def test_followup_compare_two_jobs_declares_missing_fields():
    jobs = [
        _make_job(
            title="Auxiliar Adm",
            city="Americana",
            salary="R$ 2.200,00",
            benefits="VT",
            requirements="",
            schedule=None,
        ),
        _make_job(
            title="Recepcionista",
            city="Nova Odessa",
            salary="A combinar",
            benefits="",
            requirements="Ensino médio completo",
            schedule="08h às 18h",
        ),
    ]
    res = handle_followup_question("Compare as duas primeiras.", jobs)
    assert res.subtype == "compare"
    assert len(res.comparison_items) == 2
    assert res.comparison_items[0].requirements == "Não informado"
    assert res.comparison_items[0].schedule == "Não informado"
    assert res.comparison_items[1].salary == "A combinar"


def test_followup_how_to_apply_never_leaks_contacts():
    secret_email = "rh-privado@empresa.com"
    secret_phone = "(19) 98765-4321"
    jobs = [
        _make_job(
            title="Auxiliar Administrativo",
            contact_email=secret_email,
            contact_phone=secret_phone,
        )
    ]
    res = handle_followup_question("Como faço para me candidatar?", jobs)
    assert res.subtype == "how_to_apply"
    assert "Mostrar contato" in res.assistant_message
    assert f"?vaga={jobs[0].id}" in res.assistant_message
    assert secret_email not in res.assistant_message
    assert secret_phone not in res.assistant_message
