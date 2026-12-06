"""Unit tests for layered deterministic ranker (D-10, D-11, USR-AI-05)."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

from app.services.intent.schema import CriterionMode, GroupCriteria, SalaryCriteria, SalaryOp, SearchCriteria
from app.services.search import rank_search_results


def _job(job_id: str, title: str, created_day: int = 1, **kwargs):
    defaults = {
        "id": job_id,
        "title": title,
        "company": "Empresa",
        "activities": "",
        "requirements": "",
        "salary": None,
        "benefits": "",
        "city": "Americana",
        "search_text": None,
        "created_at": datetime(2026, 12, created_day, 12, 0, tzinfo=timezone.utc),
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def test_exact_bucket_always_precedes_approximate_and_drops_excluded() -> None:
    crit = SearchCriteria(
        q="caixa",
        cities=["Americana"],
        salary=SalaryCriteria(min_amount=2000.0, min_op=SalaryOp.GTE, mode=CriterionMode.REQUIRED),
    )

    j_exact = _job("1", "Operador de Caixa", salary="R$ 2.200,00")
    j_approx = _job("2", "Operador de Caixa", salary="A combinar", created_day=10)
    j_excl = _job("3", "Operador de Caixa", salary="R$ 1.500,00", created_day=15)

    out = rank_search_results([j_approx, j_excl, j_exact], crit)
    assert [r.job.id for r in out.exact] == ["1"]
    assert [r.job.id for r in out.approximate] == ["2"]


def test_preference_boost_vs_conflict_penalty_without_excluding() -> None:
    crit = SearchCriteria(
        q="auxiliar",
        contract_types=GroupCriteria(preferred=["clt"]),
        benefits=GroupCriteria(preferred=["va"]),
    )

    j_pref_match = _job("1", "Auxiliar", activities="Regime CLT", benefits="VA")
    j_pref_unknown = _job("2", "Auxiliar", activities="Horário comercial", benefits="")
    j_pref_conflict = _job("3", "Auxiliar", activities="Regime PJ", benefits="")

    out = rank_search_results([j_pref_conflict, j_pref_unknown, j_pref_match], crit)
    assert [r.job.id for r in out.exact] == ["1", "2", "3"]
    assert out.exact[0].score > out.exact[1].score > out.exact[2].score
    assert "contrato:clt" in out.exact[2].assessment.conflicting_preferences


def test_recency_and_id_tie_break_respects_sort_order() -> None:
    crit = SearchCriteria(q="analista")
    j_old = _job("a", "Analista", created_day=1)
    j_new = _job("b", "Analista", created_day=5)
    j_same_day_hi = _job("z", "Analista", created_day=5)

    out_recent = rank_search_results([j_old, j_new, j_same_day_hi], crit, sort="recentes")
    assert [r.job.id for r in out_recent.exact] == ["z", "b", "a"]

    out_old = rank_search_results([j_old, j_new, j_same_day_hi], crit, sort="antigas")
    assert [r.job.id for r in out_old.exact] == ["a", "b", "z"]
