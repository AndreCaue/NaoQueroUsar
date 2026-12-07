"""Wave 0 unit tests for stateless conversational turn memory and delta merge (Phase 43)."""

from __future__ import annotations

from app.services.intent.client import INTENT_JSON_SCHEMA, build_messages
from app.services.intent.mapper import map_intent
from app.services.intent.memory import (
    contract_with_merged_criteria,
    merge_turn_criteria,
    sanitize_criteria,
    summarize_active_filters,
)
from app.services.intent.schema import (
    CriterionMode,
    GroupCriteria,
    IntentLLMOutput,
    IntentSalary,
    SalaryCriteria,
    SalaryOp,
    SearchCriteria,
    TurnOperation,
)


def _base_criteria() -> SearchCriteria:
    return SearchCriteria(
        q="auxiliar administrativo",
        cities=["Americana"],
        salary=SalaryCriteria(min_amount=2500.0, min_op=SalaryOp.GT, mode=CriterionMode.REQUIRED),
        benefits=GroupCriteria(required=["vt"]),
    )


def test_new_search_discards_previous_criteria():
    prev = _base_criteria()
    raw = "Vagas de motorista em Sumaré"
    cand = IntentLLMOutput(
        q="motorista",
        city="Sumaré",
        cities=["Sumaré"],
        turn_operation=TurnOperation.NEW_SEARCH,
    )
    delta_contract = map_intent(cand, raw_text=raw)
    merged, op, was_reset = merge_turn_criteria(prev, cand, delta_contract, raw)

    assert op == TurnOperation.NEW_SEARCH
    assert was_reset is False
    assert merged.q == "motorista"
    assert merged.cities == ["Sumaré"]
    assert merged.salary is None
    assert merged.benefits.required == []


def test_refine_preserves_q_and_cities_and_adds_salary():
    prev = SearchCriteria(q="administrativo", cities=["Americana"])
    raw = "Apenas as que pagam acima de R$ 2.500"
    cand = IntentLLMOutput(
        salary=IntentSalary(min=2500, min_op=SalaryOp.GT, raw="acima de R$ 2.500"),
        turn_operation=TurnOperation.REFINE,
    )
    delta_contract = map_intent(cand, raw_text=raw)
    merged, op, was_reset = merge_turn_criteria(prev, cand, delta_contract, raw)

    assert op == TurnOperation.REFINE
    assert was_reset is False
    assert merged.q == "administrativo"
    assert merged.cities == ["Americana"]
    assert merged.salary is not None
    assert merged.salary.min_amount == 2500.0
    assert merged.salary.min_op == SalaryOp.GT


def test_refine_appends_city_with_flag_or_ptbr_cue():
    prev = SearchCriteria(
        q="administrativo",
        cities=["Americana"],
        salary=SalaryCriteria(min_amount=2500.0, min_op=SalaryOp.GT),
    )
    raw = "Pode incluir Nova Odessa também"
    cand = IntentLLMOutput(
        city="Nova Odessa",
        cities=["Nova Odessa"],
        turn_operation=TurnOperation.REFINE,
        cities_append=True,
    )
    delta_contract = map_intent(cand, raw_text=raw)
    merged, op, _ = merge_turn_criteria(prev, cand, delta_contract, raw)

    assert op == TurnOperation.REFINE
    assert merged.q == "administrativo"
    assert merged.cities == ["Americana", "Nova Odessa"]
    assert merged.salary is not None and merged.salary.min_amount == 2500.0

    # Also works via pt-BR cue even when cities_append is None
    cand_no_flag = IntentLLMOutput(
        city="Nova Odessa",
        cities=["Nova Odessa"],
        turn_operation=TurnOperation.REFINE,
        cities_append=None,
    )
    merged2, _, _ = merge_turn_criteria(prev, cand_no_flag, delta_contract, raw)
    assert merged2.cities == ["Americana", "Nova Odessa"]


def test_remove_filter_drops_only_salary_keeping_q_and_cities():
    prev = _base_criteria()
    raw = "Esquece a exigência de salário"
    cand = IntentLLMOutput(
        turn_operation=TurnOperation.REMOVE_FILTER,
        remove_targets=["salary"],
    )
    delta_contract = map_intent(cand, raw_text=raw)
    merged, op, was_reset = merge_turn_criteria(prev, cand, delta_contract, raw)

    assert op == TurnOperation.REMOVE_FILTER
    assert was_reset is False
    assert merged.salary is None
    assert merged.q == "auxiliar administrativo"
    assert merged.cities == ["Americana"]
    assert merged.benefits.required == ["vt"]


def test_reset_clears_all_criteria():
    prev = _base_criteria()
    raw = "nova pesquisa"
    cand = IntentLLMOutput(turn_operation=TurnOperation.RESET)
    delta_contract = map_intent(cand, raw_text=raw)
    merged, op, was_reset = merge_turn_criteria(prev, cand, delta_contract, raw)

    assert op == TurnOperation.RESET
    assert was_reset is True
    assert merged == SearchCriteria()


def test_followup_question_preserves_previous_criteria_unchanged():
    prev = _base_criteria()
    raw = "Qual dessas vagas paga melhor?"
    cand = IntentLLMOutput(turn_operation=TurnOperation.FOLLOWUP_QUESTION)
    delta_contract = map_intent(cand, raw_text=raw)
    merged, op, was_reset = merge_turn_criteria(prev, cand, delta_contract, raw)

    assert op == TurnOperation.FOLLOWUP_QUESTION
    assert was_reset is False
    assert merged == prev


def test_safety_override_refine_or_remove_without_previous_degrades_to_new_search():
    raw = "Apenas as que pagam acima de R$ 2.500"
    cand = IntentLLMOutput(
        salary=IntentSalary(min=2500, min_op=SalaryOp.GT, raw="acima de R$ 2.500"),
        turn_operation=TurnOperation.REFINE,
    )
    delta_contract = map_intent(cand, raw_text=raw)
    merged, op, _ = merge_turn_criteria(None, cand, delta_contract, raw)
    assert op == TurnOperation.NEW_SEARCH
    assert merged.salary is not None

    cand_rm = IntentLLMOutput(turn_operation=TurnOperation.REMOVE_FILTER, remove_targets=["salary"])
    delta_rm = map_intent(cand_rm, raw_text="esquece o salário")
    _, op_rm, _ = merge_turn_criteria(None, cand_rm, delta_rm, "esquece o salário")
    assert op_rm == TurnOperation.NEW_SEARCH


def test_sanitize_criteria_strips_non_whitelist_city_and_deduplicates():
    tampered = SearchCriteria(
        q="  dev react  ",
        cities=["São Paulo", "americana", "Campinas", "Americana", "Nova Odessa"],
        benefits=GroupCriteria(required=["vt", "vt", "vr"]),
    )
    clean = sanitize_criteria(tampered)

    assert clean.q == "dev react"
    assert clean.cities == ["Americana", "Nova Odessa"]
    assert clean.benefits.required == ["vt", "vr"]


def test_contract_with_merged_criteria_updates_applied_params_and_meta():
    prev = SearchCriteria(q="administrativo", cities=["Americana"])
    cand = IntentLLMOutput(turn_operation=TurnOperation.REFINE)
    delta = map_intent(cand, raw_text="com vt")
    updated = contract_with_merged_criteria(delta, prev, TurnOperation.REFINE)

    assert updated.applied_params.q == "administrativo"
    assert updated.applied_params.cities == ["Americana"]
    assert updated.applied_params.city == "Americana"
    assert updated.applied_params.criteria == prev
    assert updated.meta["turn_operation"] == "refine"


def test_summarize_active_filters_and_build_messages_compact_context():
    keys = summarize_active_filters(_base_criteria())
    assert keys == ["q", "cities", "salary", "benefits"]

    msgs = build_messages("acima de 2500", active_filters=keys)
    assert "<FILTROS_ATIVOS>q, cities, salary, benefits</FILTROS_ATIVOS>" in msgs[1]["content"]
    assert "<CONSULTA_BUSCA>" in msgs[1]["content"]


def test_intent_json_schema_strict_required_matches_properties():
    props = set(INTENT_JSON_SCHEMA["properties"].keys())
    req = set(INTENT_JSON_SCHEMA["required"])
    assert props == req
    assert {"turn_operation", "remove_targets", "cities_append"}.issubset(props)
