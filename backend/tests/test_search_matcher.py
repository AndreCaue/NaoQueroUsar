"""Unit tests for deterministic two-bucket job matcher (D-04, D-05, D-07, D-08, D-09, D-12)."""

from __future__ import annotations

from types import SimpleNamespace

from app.services.intent.schema import (
    CriterionMode,
    ExperienceCriteria,
    GroupCriteria,
    SalaryCriteria,
    SalaryOp,
    SearchCriteria,
)
from app.services.search.matcher import evaluate_job_match


def _job(**kwargs):
    defaults = {
        "id": "job-1",
        "title": "",
        "company": "Empresa X",
        "activities": "",
        "requirements": "",
        "salary": None,
        "benefits": "",
        "city": "Americana",
        "search_text": None,
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def test_synonym_families_separate_equivalent_from_related() -> None:
    crit_caixa = SearchCriteria(q="operador de caixa", cities=["Americana"])
    job_atendente = _job(title="Atendente de Caixa", city="Americana")
    res = evaluate_job_match(job_atendente, crit_caixa)
    assert res.bucket == "exact"
    assert res.q_match_type == "equivalent"
    assert any("equivalente" in r.lower() for r in res.reasons_ptbr)

    crit_react = SearchCriteria(q="desenvolvedor react")
    job_front = _job(title="Desenvolvedor Frontend Jr")
    res_fe = evaluate_job_match(job_front, crit_react)
    assert res_fe.bucket == "exact"
    assert res_fe.q_match_type == "equivalent"

    crit_est = SearchCriteria(q="estoque")
    job_log = _job(title="Auxiliar de Logística")
    res_log = evaluate_job_match(job_log, crit_est)
    assert res_log.bucket == "approximate"
    assert res_log.q_match_type == "related"
    assert any("Cargo relacionado:" in r for r in res_log.reasons_ptbr)


def test_fuzzy_matching_handles_typos_and_ignores_short_queries() -> None:
    res_adm = evaluate_job_match(
        _job(title="Auxiliar Administrativo"),
        SearchCriteria(q="admistrativo"),
    )
    assert res_adm.bucket == "approximate"
    assert res_adm.q_match_type == "fuzzy"
    assert any("similaridade" in r.lower() for r in res_adm.reasons_ptbr)

    res_dev = evaluate_job_match(
        _job(title="Desenvolvedor"),
        SearchCriteria(q="desenvolvedro"),
    )
    assert res_dev.bucket == "approximate"
    assert res_dev.q_match_type == "fuzzy"
    assert any("similaridade" in r.lower() for r in res_dev.reasons_ptbr)

    # Short query (< 4 chars) must not trigger false-positive fuzzy match
    res_short = evaluate_job_match(
        _job(title="Auxiliar de Cozinha"),
        SearchCriteria(q="xyz"),
    )
    assert res_short.bucket == "excluded"
    assert res_short.q_match_type == "none"


def test_experience_negation_before_positive_guard() -> None:
    crit = SearchCriteria(
        q="atendente",
        experience=ExperienceCriteria(no_experience=True, mode=CriterionMode.REQUIRED),
    )

    job_no_exp = _job(title="Atendente", requirements="Não exige experiência prévia")
    res_ok = evaluate_job_match(job_no_exp, crit)
    assert res_ok.bucket == "exact"
    assert res_ok.experience_confirmed is True

    job_req_exp = _job(title="Atendente", requirements="Com experiência comprovada na área")
    res_excl = evaluate_job_match(job_req_exp, crit)
    assert res_excl.bucket == "excluded"

    job_unknown = _job(title="Atendente", requirements="Ensino médio completo")
    res_unk = evaluate_job_match(job_unknown, crit)
    assert res_unk.bucket == "approximate"
    assert "experience:no_experience" in res_unk.unknown


def test_field_targeted_benefits_and_abbreviations() -> None:
    crit = SearchCriteria(benefits=GroupCriteria(required=["va", "plano_saude"]))

    job_exact = _job(title="Auxiliar", benefits="VA, VT e convênio médico")
    res = evaluate_job_match(job_exact, crit)
    assert res.bucket == "exact"
    assert res.benefits_confirmed == 2

    job_fallback = _job(title="Auxiliar", benefits="", activities="Oferecemos vale-alimentação e plano de saúde")
    res_fb = evaluate_job_match(job_fallback, crit)
    assert res_fb.bucket == "exact"


def test_exclusion_and_unknown_routing() -> None:
    crit = SearchCriteria(
        q="auxiliar",
        contract_types=GroupCriteria(excluded=["pj"]),
        salary=SalaryCriteria(min_amount=3000.0, min_op=SalaryOp.GT, mode=CriterionMode.REQUIRED),
    )

    job_pj = _job(title="Auxiliar", activities="Contratação PJ", salary="R$ 3.500,00")
    assert evaluate_job_match(job_pj, crit).bucket == "excluded"

    job_clt_exact = _job(title="Auxiliar", activities="Regime CLT", salary="R$ 3.500,00")
    assert evaluate_job_match(job_clt_exact, crit).bucket == "exact"

    job_unknown_regime = _job(title="Auxiliar", activities="Horário comercial", salary="A combinar")
    res_approx = evaluate_job_match(job_unknown_regime, crit)
    assert res_approx.bucket == "approximate"
    assert "salary" in res_approx.unknown
    assert "contrato:pj" in res_approx.unknown


def test_multi_city_or_matches_any_listed_city() -> None:
    crit = SearchCriteria(cities=["Americana", "Santa Bárbara d'Oeste"])
    assert evaluate_job_match(_job(title="Vaga", city="Santa Bárbara d'Oeste"), crit).bucket == "exact"
    assert evaluate_job_match(_job(title="Vaga", city="Sumaré"), crit).bucket == "excluded"
