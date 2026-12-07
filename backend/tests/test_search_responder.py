"""Wave 0 unit tests for deterministic pt-BR grounded responder (Phase 43)."""

from __future__ import annotations

from app.services.intent.schema import CriterionMode, SalaryCriteria, SalaryOp, SearchCriteria
from app.services.search.relaxation import RelaxationOption
from app.services.search.responder import build_assistant_message


def test_responder_exact_summary():
    criteria = SearchCriteria(q="Auxiliar Administrativo", cities=["Americana"])
    msg = build_assistant_message(
        criteria=criteria,
        exact_total=3,
        approximate_total=1,
        relaxations=[],
    )
    assert "3 vagas exatas" in msg
    assert "Auxiliar Administrativo" in msg
    assert "Americana" in msg
    assert "1 vaga aproximada" in msg


def test_responder_exact_zero_approximate_positive_explicit_warning():
    criteria = SearchCriteria(
        q="Auxiliar Administrativo",
        cities=["Americana"],
        salary=SalaryCriteria(min_amount=3000, min_op=SalaryOp.GT, mode=CriterionMode.REQUIRED),
    )
    relax = [
        RelaxationOption(
            id="drop_salary",
            label_ptbr="Remover filtro de salário",
            result_count=4,
            exact_count=4,
            approximate_count=0,
            relaxed_criteria=SearchCriteria(q="Auxiliar Administrativo", cities=["Americana"]),
        )
    ]
    msg = build_assistant_message(
        criteria=criteria,
        exact_total=0,
        approximate_total=2,
        relaxations=relax,
    )
    assert "Não encontrei correspondência exata" in msg
    assert "2 vagas aproximadas" in msg
    assert "relaxamento" in msg


def test_responder_total_zero_and_alternatives():
    criteria = SearchCriteria(q="Soldador", cities=["Nova Odessa"])
    msg = build_assistant_message(
        criteria=criteria,
        exact_total=0,
        approximate_total=0,
        relaxations=[],
        alternatives_count=3,
    )
    assert "Não encontrei nenhuma vaga publicada" in msg
    assert "3 alternativa(s)" in msg


def test_responder_reset_message():
    msg = build_assistant_message(
        criteria=SearchCriteria(),
        exact_total=0,
        approximate_total=0,
        relaxations=[],
        is_reset=True,
    )
    assert "Contexto da conversa limpo" in msg
