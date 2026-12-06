"""Deterministic intent mapper tests (INT-03, D-01..D-12,D-15, Phase 34 D-06).

Covers 4-city contract: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré
Remoto/home office are outside regional coverage and must never be applied as city.
"""

from __future__ import annotations

from app.services.intent import IntentLLMOutput, build_empty_intent, map_intent


def _field(contract, name: str):
    for fs in contract.field_statuses:
        if fs.field == name:
            return fs
    raise AssertionError(f"missing field status: {name}")


def test_build_empty_intent_returns_valid_contract_with_clear_statuses() -> None:
    contract = build_empty_intent("")

    assert contract.applied_params.q is None
    assert contract.applied_params.city is None
    assert contract.applied_params.sort is None

    assert contract.understood.q is None
    assert contract.understood.city is None
    assert contract.understood.salary is None
    assert contract.understood.work_mode is None
    assert contract.understood.contract_type is None
    assert contract.understood.seniority is None
    assert contract.understood.sort is None

    expected_fields = {"q", "city", "salary", "work_mode", "contract_type", "seniority", "sort"}
    assert expected_fields.issubset({fs.field for fs in contract.field_statuses})

    for name in expected_fields:
        fs = _field(contract, name)
        assert fs.understood is None
        assert fs.applied is None
        assert fs.status == "ignorado"
        assert fs.reason_code in {"empty_input", "no_extractable_params"}
        assert "Nenhum parâmetro extraível" in fs.reason or "extraível" in fs.reason.lower()

    assert "no_extractable_params" in contract.limitations


def test_city_whitelist_mapping_4_cities_and_safe_rejections() -> None:
    c1 = map_intent(IntentLLMOutput.model_validate({"city": "Americana"}))
    assert c1.applied_params.city == "Americana"
    assert _field(c1, "city").status == "aplicado"

    c2 = map_intent(IntentLLMOutput.model_validate({"city": "nova odessa"}))
    assert c2.applied_params.city == "Nova Odessa"

    c3 = map_intent(IntentLLMOutput.model_validate({"city": "Sumaré"}))
    assert c3.applied_params.city == "Sumaré"

    c4 = map_intent(IntentLLMOutput.model_validate({"city": "Santa Bárbara d'Oeste"}))
    assert c4.applied_params.city == "Santa Bárbara d'Oeste"

    # Remote outside coverage (D-06): never applied as city
    c5 = map_intent(IntentLLMOutput.model_validate({"city": "home office"}))
    assert c5.applied_params.city is None
    fs_home = _field(c5, "city")
    assert fs_home.status == "ignorado"
    assert fs_home.reason_code == "remote_outside_coverage"

    c6 = map_intent(IntentLLMOutput.model_validate({"city": "Remoto"}))
    assert c6.applied_params.city is None
    assert _field(c6, "city").reason_code == "remote_outside_coverage"

    # Old capitals and non-whitelist rejected
    for old in ("São Paulo", "Rio de Janeiro", "Belo Horizonte", "Campinas", "SBO"):
        c = map_intent(IntentLLMOutput.model_validate({"city": old}))
        assert c.applied_params.city is None
        fs = _field(c, "city")
        assert fs.status == "ignorado"
        assert fs.reason_code in {"not_in_whitelist", "remote_outside_coverage", "conflict_resolved"}


def test_remote_home_office_does_not_apply_city_filter_d06() -> None:
    # D-06: remote inputs do not produce an applied city (ignored) with clear status/reason.
    for raw in ("vaga remota", "vaga home office", "trabalho remoto em ti"):
        contract = map_intent(IntentLLMOutput.model_validate({}), raw_text=raw)
        assert contract.applied_params.city is None
        fs_city = _field(contract, "city")
        assert fs_city.status == "ignorado"
        assert fs_city.reason_code in {"remote_outside_coverage", "missing", "no_extractable_params"}

    # Explicit work_mode remoto should also not apply city
    contract = map_intent(
        IntentLLMOutput.model_validate({"work_mode": {"value": "remoto", "raw": "remoto"}}),
        raw_text="vaga home office",
    )
    assert contract.applied_params.city is None
    assert _field(contract, "city").reason_code == "remote_outside_coverage"


def test_sort_is_applied_only_when_explicit_and_conflicts_do_not_apply() -> None:
    s1 = map_intent(IntentLLMOutput.model_validate({"sort": "antigas", "q": "vagas"}), raw_text="vagas mais antigas")
    assert s1.applied_params.sort == "antigas"
    assert _field(s1, "sort").status == "aplicado"

    s2 = map_intent(IntentLLMOutput.model_validate({"q": "vagas dev"}), raw_text="vagas dev")
    assert s2.applied_params.sort is None
    fs_sort = _field(s2, "sort")
    assert fs_sort.status == "ignorado"
    assert fs_sort.reason_code == "not_explicit"

    s3 = map_intent(IntentLLMOutput.model_validate({"q": "dev"}), raw_text="quero vagas mais recentes e mais antigas")
    assert s3.applied_params.sort is None
    assert _field(s3, "sort").reason_code == "conflict_resolved"


def test_structured_criteria_do_not_pollute_q_and_populate_criteria() -> None:
    contract = map_intent(
        IntentLLMOutput.model_validate(
            {
                "q": "React",
                "seniority": {"value": "pleno", "raw": "pleno"},
                "contract_type": {"value": "clt", "raw": "CLT"},
                "salary": {"min": 8000, "max": None, "currency": "BRL"},
            }
        ),
        raw_text="vaga dev react pleno clt salario 8000",
    )

    assert contract.applied_params.q == "React"
    assert contract.applied_params.criteria is not None
    assert contract.applied_params.criteria.contract_types.required == ["clt"]
    assert contract.applied_params.criteria.salary is not None
    assert contract.applied_params.criteria.salary.min_amount == 8000.0

    assert _field(contract, "contract_type").status == "aplicado"
    assert _field(contract, "salary").status == "aplicado"


def test_applied_params_never_invent_city_or_sort() -> None:
    c = map_intent(IntentLLMOutput.model_validate({"city": "Campinas", "q": "analista"}), raw_text="analista em campinas")
    assert c.applied_params.city is None
    assert c.applied_params.city not in {"Americana", "Nova Odessa", "Santa Bárbara d'Oeste", "Sumaré"}

    s = map_intent(IntentLLMOutput.model_validate({"q": "vaga"}), raw_text="vaga urgente")
    assert s.applied_params.sort is None
    assert s.applied_params.sort in {None, "recentes", "antigas"}
    assert s.applied_params.sort != "recentes"


def test_valid_4_city_requests_map_correctly_via_safe_variants() -> None:
    cases = [
        ("americana", "Americana"),
        ("NOVA ODESSA", "Nova Odessa"),
        ("santa barbara d'oeste", "Santa Bárbara d'Oeste"),
        ("sumaré", "Sumaré"),
        ("sumare", "Sumaré"),
    ]
    for raw, canonical in cases:
        contract = map_intent(IntentLLMOutput.model_validate({"city": raw}), raw_text=f"vaga em {raw}")
        assert contract.applied_params.city == canonical
        assert _field(contract, "city").status == "aplicado"


def test_remote_city_never_applied_even_with_supported_conflict_text() -> None:
    contract = map_intent(
        IntentLLMOutput.model_validate({"city": "Remoto"}),
        raw_text="vaga remoto ou americana",
    )
    # Remoto is never applied as a city; valid whitelist city Americana can still apply while remoto is flagged
    assert contract.applied_params.city != "Remoto"
    assert contract.applied_params.city == "Americana"
    assert "remote_outside_coverage" in contract.limitations


def test_multi_city_or_resolves_to_cities_list() -> None:
    contract = map_intent(
        IntentLLMOutput.model_validate({"cities": ["Americana", "Santa Bárbara"]}),
        raw_text="Americana, mas também aceito Santa Bárbara",
    )
    assert contract.applied_params.city is None
    assert contract.applied_params.cities == ["Americana", "Santa Bárbara d'Oeste"]
    fs_city = _field(contract, "city")
    assert fs_city.status == "aplicado"
    assert fs_city.reason_code == "multi_city_or"

    contract2 = map_intent(
        IntentLLMOutput.model_validate({"city": "Americana"}),
        raw_text="vaga em americana ou nova odessa",
    )
    assert contract2.applied_params.city is None
    assert contract2.applied_params.cities == ["Americana", "Nova Odessa"]
    assert _field(contract2, "city").reason_code == "multi_city_or"


def test_phase42_salary_operators_modes_benefits_experience_and_coverage() -> None:
    from app.services.intent.schema import CriterionMode, SalaryOp

    # Salary > vs >=
    c_gt = map_intent(
        IntentLLMOutput.model_validate({"salary": {"raw": "acima de 3 mil"}}),
        raw_text="vaga acima de 3 mil",
    )
    assert c_gt.applied_params.criteria is not None
    assert c_gt.applied_params.criteria.salary is not None
    assert c_gt.applied_params.criteria.salary.min_amount == 3000.0
    assert c_gt.applied_params.criteria.salary.min_op == SalaryOp.GT

    c_gte = map_intent(
        IntentLLMOutput.model_validate({"salary": {"min": 3000, "raw": "a partir de R$ 3.000"}}),
        raw_text="salário a partir de R$ 3.000",
    )
    assert c_gte.applied_params.criteria is not None
    assert c_gte.applied_params.criteria.salary is not None
    assert c_gte.applied_params.criteria.salary.min_op == SalaryOp.GTE

    # Exclusions, OR within field, preferences, benefits, no_experience
    c_multi = map_intent(
        IntentLLMOutput.model_validate(
            {
                "q": "auxiliar administrativo",
                "contract_types": [
                    {"value": "clt", "mode": "required", "raw": "CLT"},
                    {"value": "pj", "mode": "excluded", "raw": "não quero PJ"},
                ],
                "work_modes": [{"value": "presencial", "mode": "preferred", "raw": "prefiro presencial"}],
                "benefits": [
                    {"value": "plano_saude", "mode": "required", "raw": "convênio médico"},
                    {"value": "va", "mode": "required", "raw": "vale-alimentação"},
                ],
                "experience": {"no_experience": True, "mode": "required", "raw": "sem experiência"},
                "schedule": "manhã",
            }
        ),
        raw_text="auxiliar administrativo sem experiência, não quero PJ, prefiro presencial, com convênio médico e vale-alimentação",
    )
    crit = c_multi.applied_params.criteria
    assert crit is not None
    assert crit.contract_types.required == ["clt"]
    assert crit.contract_types.excluded == ["pj"]
    assert crit.work_modes.preferred == ["presencial"]
    assert crit.benefits.required == ["plano_saude", "va"]
    assert crit.experience is not None and crit.experience.no_experience is True
    assert crit.experience.mode == CriterionMode.REQUIRED
    assert crit.soft_signals == {"schedule": "manhã"}

    # Out-of-coverage "perto de casa" does not break other criteria
    c_nearby = map_intent(
        IntentLLMOutput.model_validate({"q": "caixa", "city": "perto de casa"}),
        raw_text="caixa perto de casa",
    )
    assert c_nearby.applied_params.city is None
    assert c_nearby.applied_params.q == "caixa"
    assert _field(c_nearby, "city").status == "ignorado"
    assert _field(c_nearby, "city").reason_code == "not_in_whitelist"
