"""Contract, resilience and safety tests for POST /api/v1/public/chat-search (API-01..03).

LLM/intent extraction is always mocked (no network). DB-backed assertions rely on
the shared test fixtures (real Postgres test DB when configured).
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import text

from app.core.config import get_settings
from app.models.job import Job, JobStatus
from app.services.intent.mapper import build_empty_intent
from app.services.intent.schema import (
    AppliedParams,
    FieldAssessment,
    FieldStatus,
    IntentContract,
    UnderstoodIntent,
)


AMERICANA = "Americana"
SANTA_BARBARA = "Santa Bárbara d'Oeste"


def _job(**overrides) -> Job:
    defaults = {
        "title": "Vaga de Teste",
        "city": AMERICANA,
        "contact_phone": "+55 11 90000-0200",
        "status": JobStatus.published,
    }
    defaults.update(overrides)
    return Job(**defaults)


async def _insert(db_session, **overrides) -> Job:
    job = _job(**overrides)
    db_session.add(job)
    await db_session.flush()
    return job


def _contract(
    *,
    q: str | None = None,
    city: str | None = None,
    sort: str | None = None,
    field_statuses: list[FieldAssessment] | None = None,
    limitations: list[str] | None = None,
    meta: dict | None = None,
) -> IntentContract:
    return IntentContract(
        understood=UnderstoodIntent(q=q, city=city, sort=sort),
        field_statuses=field_statuses or [],
        applied_params=AppliedParams(q=q, city=city, sort=sort),
        limitations=list(limitations or []),
        meta=dict(meta or {}),
    )


def _assert_no_contacts(items: list[dict]) -> None:
    for item in items:
        assert "contact_email" not in item
        assert "contact_phone" not in item


async def test_chat_search_equivalent_to_public_jobs_and_hides_contacts(
    db_session, client, monkeypatch
):
    await _insert(
        db_session,
        title="Analista de Dados",
        company="Empresa X",
        city=AMERICANA,
        contact_email="segredo@example.com",
        contact_phone="+55 11 98888-0001",
    )
    await _insert(
        db_session,
        title="Vendedor de Loja",
        company="Empresa Y",
        city=AMERICANA,
        contact_email="outro@example.com",
    )

    interpretation = _contract(q="analista", city=AMERICANA, sort="recentes")

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    chat = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "vaga analista em sao paulo", "page": 1, "limit": 20},
    )
    assert chat.status_code == 200
    body = chat.json()

    jobs = await client.get(
        "/api/v1/public/jobs",
        params={"q": "analista", "city": "americana", "sort": "recentes", "page": 1, "limit": 20},
    )
    assert jobs.status_code == 200
    jobs_body = jobs.json()

    assert body["results"]["page"] == 1
    assert body["results"]["limit"] == 20
    assert body["results"]["total"] == jobs_body["total"]
    assert [i["id"] for i in body["results"]["items"]] == [i["id"] for i in jobs_body["items"]]
    assert body["interpretation"]["applied_params"]["q"] == "analista"
    assert body["interpretation"]["applied_params"]["city"] == AMERICANA
    assert body["interpretation"]["applied_params"]["sort"] == "recentes"
    _assert_no_contacts(body["results"]["items"])


async def test_chat_search_pagination_and_total_consistent(db_session, client, monkeypatch):
    await _insert(db_session, title="Analista Um", city=AMERICANA, contact_email="a@example.com")
    await _insert(db_session, title="Analista Dois", city=AMERICANA, contact_phone="+55 11 97777-0002")
    await _insert(db_session, title="Vendedor", city=AMERICANA)

    interpretation = _contract(q="analista", city=AMERICANA, sort="recentes")

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    resp = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "analista em sp", "page": 1, "limit": 1},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["results"]["page"] == 1
    assert body["results"]["limit"] == 1
    assert len(body["results"]["items"]) == 1
    assert body["results"]["total"] >= 2
    _assert_no_contacts(body["results"]["items"])


async def test_chat_search_response_has_interpretation_and_results_contract(
    db_session, client, monkeypatch
):
    await _insert(db_session, title="Dev Backend", contact_email="c@example.com")

    interpretation = _contract(q="dev", city=None, sort="recentes", meta={})

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    resp = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "dev backend"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "interpretation" in body
    assert "results" in body
    assert set(body["results"].keys()) == {"items", "page", "limit", "total"}
    assert "field_statuses" in body["interpretation"]
    assert "applied_params" in body["interpretation"]
    assert "limitations" in body["interpretation"]
    assert "meta" in body["interpretation"]
    _assert_no_contacts(body["results"]["items"])


def _assert_safe_ptbr_text(value: str) -> None:
    assert isinstance(value, str) and value.strip()
    lowered = value.lower()
    assert "traceback" not in lowered
    assert "exception" not in lowered
    assert "groq" not in lowered


async def test_chat_search_rejects_invalid_or_too_long_message(client):
    resp_spaces = await client.post("/api/v1/public/chat-search", json={"message": "   "})
    assert resp_spaces.status_code in (400, 422)
    assert "detail" in resp_spaces.json()

    resp_empty = await client.post("/api/v1/public/chat-search", json={"message": ""})
    assert resp_empty.status_code in (400, 422)
    assert "detail" in resp_empty.json()

    from app.core.config import get_settings

    max_chars = get_settings().CHAT_SEARCH_MAX_MESSAGE_CHARS
    resp_long = await client.post(
        "/api/v1/public/chat-search", json={"message": "a" * (max_chars + 1)}
    )
    assert resp_long.status_code in (400, 422)
    assert "detail" in resp_long.json()


async def test_chat_search_rate_limit_returns_429_with_retry_after(client, monkeypatch):
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "CHAT_SEARCH_RATE_LIMIT", "1/minute")

    async def fake_extract(*args, **kwargs):
        return _contract(q="vaga", city=None, sort="recentes")

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    first = await client.post("/api/v1/public/chat-search", json={"message": "vaga remota"})
    assert first.status_code == 200
    second = await client.post("/api/v1/public/chat-search", json={"message": "outra vaga"})
    assert second.status_code == 429
    assert second.headers.get("Retry-After")
    detail = second.json().get("detail")
    _assert_safe_ptbr_text(detail)


async def test_chat_search_llm_failure_degrades_safely(client, monkeypatch):
    async def fake_extract(*args, **kwargs):
        raise Exception("boom")

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    resp = await client.post("/api/v1/public/chat-search", json={"message": "vaga dev"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["results"]["items"] == []
    assert body["results"]["total"] == 0
    assert body["interpretation"]["applied_params"] == {"q": None, "city": None, "sort": None}
    assert body["interpretation"]["meta"]["degraded"] is True
    assert body["interpretation"]["meta"]["degradation_reason"] in {"llm_unavailable", "timeout"}
    _assert_safe_ptbr_text(body["interpretation"]["meta"]["guidance"])
    _assert_no_contacts(body["results"]["items"])


async def test_chat_search_llm_timeout_degrades_with_timeout_reason(client, monkeypatch):
    async def fake_extract(*args, **kwargs):
        raise Exception("timeout while waiting for provider")

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    resp = await client.post("/api/v1/public/chat-search", json={"message": "vaga dev"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["results"]["items"] == []
    assert body["results"]["total"] == 0
    assert body["interpretation"]["meta"]["degraded"] is True
    assert body["interpretation"]["meta"]["degradation_reason"] == "timeout"
    _assert_safe_ptbr_text(body["interpretation"]["meta"]["guidance"])


async def test_chat_search_no_extractable_params_returns_degraded_guidance(client, monkeypatch):
    async def fake_extract(*args, **kwargs):
        return build_empty_intent("oi", reason_code="no_extractable_params")

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    resp = await client.post("/api/v1/public/chat-search", json={"message": "oi"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["results"]["items"] == []
    assert body["results"]["total"] == 0
    assert body["interpretation"]["applied_params"] == {"q": None, "city": None, "sort": None}
    assert body["interpretation"]["meta"]["degraded"] is True
    assert body["interpretation"]["meta"]["degradation_reason"] == "no_extractable_params"
    _assert_safe_ptbr_text(body["interpretation"]["meta"]["guidance"])


async def test_chat_search_partial_support_and_non_whitelist_city_signaled(client, monkeypatch):
    interpretation = IntentContract(
        understood=UnderstoodIntent(
            q="desenvolvedor pleno",
            city="Campinas",
            sort="recentes",
        ),
        field_statuses=[
            FieldAssessment(
                field="city",
                understood="Campinas",
                applied=None,
                status=FieldStatus.IGNORADO,
                reason_code="not_in_whitelist",
                reason="Cidade fora da whitelist suportada; não aplicada.",
            ),
            FieldAssessment(
                field="seniority",
                understood={"value": "pleno", "raw": "pleno"},
                applied={"q_terms": ["pleno"]},
                status=FieldStatus.APROXIMADO,
                reason_code="textual_approximation_in_q",
                reason="Campo sem filtro estruturado nativo; usado como aproximação textual em q.",
            ),
        ],
        applied_params=AppliedParams(q="desenvolvedor pleno", city=None, sort="recentes"),
        limitations=["not_in_whitelist", "non_native_fields_limited", "textual_approximation_in_q"],
        meta={"guidance": "Aproximação aplicada; refine na busca manual."},
    )

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    resp = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "vaga pleno em campinas"},
    )
    assert resp.status_code == 200
    body = resp.json()
    interp = body["interpretation"]
    assert interp["applied_params"]["city"] not in {"São Paulo", "Rio de Janeiro", "Belo Horizonte"}
    assert interp["applied_params"]["city"] is None
    limitations = set(interp.get("limitations") or [])
    reason_codes = {fs.get("reason_code") for fs in interp.get("field_statuses") or []}
    assert (
        "not_in_whitelist" in limitations
        or "not_in_whitelist" in reason_codes
        or "non_native_fields_limited" in limitations
        or "textual_approximation_in_q" in limitations
        or "textual_approximation_in_q" in reason_codes
    )
    # honest approximation/limitation signaling in pt-BR guidance/meta or limitations
    guidance = (interp.get("meta") or {}).get("guidance", "")
    combined = " ".join([guidance] + list(interp.get("limitations") or [])).lower()
    assert any(token in combined for token in ["aproxima", "limita", "manual", "whitelist", "suport"])
    assert body["results"]["items"] == [] or isinstance(body["results"]["items"], list)


async def test_chat_search_disabled_returns_controlled_guidance_without_contacts(
    client, monkeypatch
):
    settings = get_settings()
    monkeypatch.setattr(settings, "CHAT_SEARCH_ENABLED", False)

    resp = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "vaga dev em sp", "page": 2, "limit": 10},
    )
    assert resp.status_code == 200
    body = resp.json()

    interpretation = body["interpretation"]
    assert interpretation["meta"]["degraded"] is True
    assert interpretation["meta"]["degradation_reason"] == "chat_disabled"
    assert (
        interpretation["meta"]["guidance"]
        == "A busca por chat está indisponível no momento. Use a busca manual para encontrar vagas."
    )
    assert interpretation["applied_params"] == {"q": None, "city": None, "sort": None}
    assert "chat_disabled" in (interpretation.get("limitations") or [])
    for fs in interpretation.get("field_statuses") or []:
        assert fs["status"] == "ignorado"
        assert fs["applied"] is None
        assert fs.get("reason_code") == "chat_disabled"

    assert body["results"] == {"items": [], "page": 2, "limit": 10, "total": 0}
    _assert_no_contacts(body["results"]["items"])

    dumped = str(body).lower()
    assert "traceback" not in dumped
    assert "exception" not in dumped
    assert "groq" not in dumped


async def test_chat_search_disabled_short_circuits_intent_and_db(
    client, monkeypatch
):
    settings = get_settings()
    monkeypatch.setattr(settings, "CHAT_SEARCH_ENABLED", False)

    async def fail_extract(*args, **kwargs):
        raise AssertionError("extract_and_map_intent must not be called when chat is disabled")

    async def fail_list(*args, **kwargs):
        raise AssertionError("list_published must not be called when chat is disabled")

    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fail_extract)
    monkeypatch.setattr("app.api.v1.public.list_published", fail_list)

    resp = await client.post("/api/v1/public/chat-search", json={"message": "vaga"})
    assert resp.status_code == 200
    assert resp.json()["interpretation"]["meta"]["degradation_reason"] == "chat_disabled"


async def test_chat_search_status_endpoint_reflects_toggle(client, monkeypatch):
    settings = get_settings()

    monkeypatch.setattr(settings, "CHAT_SEARCH_ENABLED", False)
    disabled = await client.get("/api/v1/public/chat-search/status")
    assert disabled.status_code == 200
    assert disabled.json() == {"enabled": False}

    monkeypatch.setattr(settings, "CHAT_SEARCH_ENABLED", True)
    enabled = await client.get("/api/v1/public/chat-search/status")
    assert enabled.status_code == 200
    assert enabled.json() == {"enabled": True}


async def test_public_jobs_remain_independent_when_chat_disabled(
    db_session, client, monkeypatch
):
    settings = get_settings()
    monkeypatch.setattr(settings, "CHAT_SEARCH_ENABLED", False)
    await _insert(db_session, title="Analista QA", city=AMERICANA, contact_email="a@example.com")

    jobs = await client.get("/api/v1/public/jobs")
    assert jobs.status_code == 200
    body = jobs.json()
    assert body["total"] >= 1
    assert any(item["title"] == "Analista QA" for item in body["items"])
    _assert_no_contacts(body["items"])


async def test_chat_search_success_emits_structured_log_without_pii(
    db_session, client, monkeypatch, caplog
):
    await _insert(
        db_session,
        title="Analista Dados",
        city=AMERICANA,
        contact_email="segredo-log@example.com",
    )
    interpretation = _contract(q="analista", city=AMERICANA, sort="recentes")
    sentinel_message = "mensagem sensivel usuario 123"

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    with caplog.at_level(logging.INFO):
        resp = await client.post(
            "/api/v1/public/chat-search",
            json={"message": sentinel_message, "page": 1, "limit": 20},
        )

    assert resp.status_code == 200
    body = resp.json()
    records = [r for r in caplog.records if r.message == "chat_search"]
    assert records, "expected a chat_search log record"
    rec = records[-1]
    assert rec.outcome == "success"
    assert rec.reason is None
    assert isinstance(rec.latency_ms, int) and rec.latency_ms >= 0
    assert rec.results_count == len(body["results"]["items"])
    assert rec.total == body["results"]["total"]
    assert rec.page == 1
    assert rec.limit == 20

    for r in caplog.records:
        rendered = r.getMessage() + " " + " ".join(
            str(v) for v in getattr(r, "__dict__", {}).values()
        )
        assert sentinel_message not in rendered
        assert "segredo-log@example.com" not in rendered
        assert "contact_email" not in rendered
        assert "contact_phone" not in rendered


async def test_chat_search_disabled_emits_structured_log_without_pii(
    client, monkeypatch, caplog
):
    settings = get_settings()
    monkeypatch.setattr(settings, "CHAT_SEARCH_ENABLED", False)
    sentinel_message = "mensagem privada desativada"

    with caplog.at_level(logging.INFO):
        resp = await client.post(
            "/api/v1/public/chat-search",
            json={"message": sentinel_message, "page": 1, "limit": 20},
        )

    assert resp.status_code == 200
    records = [r for r in caplog.records if r.message == "chat_search"]
    assert records, "expected a chat_search log record"
    rec = records[-1]
    assert rec.outcome == "disabled"
    assert rec.reason == "chat_disabled"
    assert isinstance(rec.latency_ms, int) and rec.latency_ms >= 0
    assert rec.results_count == 0
    assert rec.total == 0
    assert rec.page == 1
    assert rec.limit == 20

    for r in caplog.records:
        rendered = r.getMessage() + " " + " ".join(
            str(v) for v in getattr(r, "__dict__", {}).values()
        )
        assert sentinel_message not in rendered
        assert "contact_email" not in rendered
        assert "contact_phone" not in rendered


async def test_chat_search_degraded_timeout_emits_structured_log(client, monkeypatch, caplog):
    async def fake_extract(*args, **kwargs):
        raise Exception("timeout while waiting for provider")

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    with caplog.at_level(logging.INFO):
        resp = await client.post("/api/v1/public/chat-search", json={"message": "vaga dev"})

    assert resp.status_code == 200
    records = [r for r in caplog.records if r.message == "chat_search"]
    assert records
    rec = records[-1]
    assert rec.outcome == "degraded"
    assert rec.reason == "timeout"
    assert rec.results_count == 0
    assert rec.total == 0


async def test_mvp_dev_pleno_sp_salary_equivalence_and_no_contacts(db_session, client, monkeypatch):
    """MVP 1: dev pleno SP salário >= 8k (QA-01) — salary not native, SP applied."""
    await _insert(
        db_session,
        title="Desenvolvedor Pleno React",
        company="Empresa MVP",
        city=AMERICANA,
        contact_email="mvp1@example.com",
        contact_phone="+55 11 90000-1001",
    )
    await _insert(
        db_session,
        title="Analista Financeiro",
        company="Outra Empresa",
        city=AMERICANA,
        contact_email="nao-mvp1@example.com",
    )

    interpretation = IntentContract(
        understood=UnderstoodIntent(
            q="dev",
            city="São Paulo",
            salary={"min": 8000, "max": None, "currency": "BRL"},
            seniority={"value": "pleno", "raw": "pleno"},
            sort=None,
        ),
        field_statuses=[
            FieldAssessment(
                field="q",
                understood="dev",
                applied="dev pleno",
                status=FieldStatus.APLICADO,
                reason_code="normalized",
                reason="Termo de busca textual composto/normalizado e aplicado.",
            ),
            FieldAssessment(
                field="city",
                understood="SP",
                applied="São Paulo",
                status=FieldStatus.APLICADO,
                reason_code="normalized",
                reason="Cidade normalizada e aplicada via whitelist segura.",
            ),
            FieldAssessment(
                field="salary",
                understood={"min": 8000, "max": None, "currency": "BRL"},
                applied=None,
                status=FieldStatus.IGNORADO,
                reason_code="unsupported_structured_filter",
                reason="Faixa salarial entendida, mas não há filtro salarial nativo; não aplicada.",
            ),
            FieldAssessment(
                field="seniority",
                understood={"value": "pleno", "raw": "pleno"},
                applied={"q_terms": ["pleno"]},
                status=FieldStatus.APROXIMADO,
                reason_code="textual_approximation_in_q",
                reason="Campo sem filtro estruturado nativo; usado como aproximação textual em q.",
            ),
            FieldAssessment(
                field="sort",
                understood=None,
                applied=None,
                status=FieldStatus.IGNORADO,
                reason_code="not_explicit",
                reason="Ordenação não informada explicitamente; nenhuma preferência aplicada.",
            ),
        ],
        applied_params=AppliedParams(q="dev pleno", city=AMERICANA, sort=None),
        limitations=["unsupported_structured_filter", "non_native_fields_limited", "textual_approximation_in_q"],
        meta={},
    )

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    chat = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "dev pleno SP salário >= 8k", "page": 1, "limit": 20},
    )
    assert chat.status_code == 200
    body = chat.json()

    jobs = await client.get(
        "/api/v1/public/jobs",
        params={"q": "dev pleno", "city": "americana", "sort": "recentes", "page": 1, "limit": 20},
    )
    assert jobs.status_code == 200
    jobs_body = jobs.json()

    assert body["interpretation"]["applied_params"] == {"q": "dev pleno", "city": AMERICANA, "sort": None}
    assert body["results"]["total"] == jobs_body["total"]
    assert [i["id"] for i in body["results"]["items"]] == [i["id"] for i in jobs_body["items"]]
    _assert_no_contacts(body["results"]["items"])

    salary_fs = next(fs for fs in body["interpretation"]["field_statuses"] if fs["field"] == "salary")
    assert salary_fs["status"] == "ignorado"
    assert salary_fs["reason_code"] == "unsupported_structured_filter"
    assert salary_fs["applied"] is None


async def test_mvp_remoto_frontend_react_clt_textual_approximation(db_session, client, monkeypatch):
    """MVP 2: remoto frontend React preferência CLT (QA-01)."""
    await _insert(
        db_session,
        title="Frontend React CLT",
        company="Empresa Remota",
        city="Remoto",
        contact_email="mvp2@example.com",
    )
    await _insert(
        db_session,
        title="Analista Presencial",
        company="Outra",
        city=AMERICANA,
        contact_phone="+55 11 90000-2002",
    )

    interpretation = IntentContract(
        understood=UnderstoodIntent(
            q="frontend React",
            city="Remoto",
            work_mode={"value": "remoto", "raw": "remoto"},
            contract_type={"value": "clt", "raw": "CLT"},
            sort=None,
        ),
        field_statuses=[
            FieldAssessment(
                field="q",
                understood="frontend React",
                applied="frontend React CLT",
                status=FieldStatus.APLICADO,
                reason_code="normalized",
                reason="Termo de busca textual composto/normalizado e aplicado.",
            ),
            FieldAssessment(
                field="city",
                understood="Remoto",
                applied="Remoto",
                status=FieldStatus.APLICADO,
                reason_code="normalized",
                reason="Cidade normalizada e aplicada via whitelist segura.",
            ),
            FieldAssessment(
                field="work_mode",
                understood={"value": "remoto", "raw": "remoto"},
                applied="Remoto",
                status=FieldStatus.APLICADO,
                reason_code="normalized",
                reason="Modalidade remota aplicada como cidade na whitelist.",
            ),
            FieldAssessment(
                field="contract_type",
                understood={"value": "clt", "raw": "CLT"},
                applied={"q_terms": ["CLT"]},
                status=FieldStatus.APROXIMADO,
                reason_code="textual_approximation_in_q",
                reason="Campo sem filtro estruturado nativo; usado como aproximação textual em q.",
            ),
        ],
        applied_params=AppliedParams(q="frontend React CLT", city="Remoto", sort=None),
        limitations=["non_native_fields_limited", "textual_approximation_in_q"],
        meta={},
    )

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    chat = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "remoto frontend React preferência CLT", "page": 1, "limit": 20},
    )
    assert chat.status_code == 200
    body = chat.json()

    jobs = await client.get(
        "/api/v1/public/jobs",
        params={"q": "frontend React CLT", "city": "remoto", "sort": "recentes", "page": 1, "limit": 20},
    )
    assert jobs.status_code == 200
    jobs_body = jobs.json()

    assert body["interpretation"]["applied_params"]["city"] == "Remoto"
    assert "react" in (body["interpretation"]["applied_params"]["q"] or "").lower()
    assert body["results"]["total"] == jobs_body["total"]
    assert [i["id"] for i in body["results"]["items"]] == [i["id"] for i in jobs_body["items"]]
    _assert_no_contacts(body["results"]["items"])


async def test_mvp_parecidas_seed_textual_limitado_no_semantic_link_id(db_session, client, monkeypatch):
    """MVP 3: vagas parecidas com uma vaga = seed textual limitado (QA-01/D-02)."""
    await _insert(
        db_session,
        title="Analista de Marketing Digital",
        company="Empresa Seed",
        city=AMERICANA,
        contact_email="seed@example.com",
    )

    interpretation = IntentContract(
        understood=UnderstoodIntent(q="analista marketing", city=None, sort=None),
        field_statuses=[
            FieldAssessment(
                field="q",
                understood="analista marketing",
                applied="analista marketing",
                status=FieldStatus.APLICADO,
                reason_code="normalized",
                reason="Termo de busca textual normalizado e aplicado.",
            ),
        ],
        applied_params=AppliedParams(q="analista marketing", city=None, sort=None),
        limitations=[],
        meta={"guidance": "Busca por termos semelhantes (seed textual limitado), sem similaridade semântica/vetorial e sem link/ID de vaga."},
    )

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    chat = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "vagas parecidas com uma vaga de analista de marketing", "page": 1, "limit": 20},
    )
    assert chat.status_code == 200
    body = chat.json()

    jobs = await client.get(
        "/api/v1/public/jobs",
        params={"q": "analista marketing", "sort": "recentes", "page": 1, "limit": 20},
    )
    assert jobs.status_code == 200
    jobs_body = jobs.json()

    assert body["interpretation"]["applied_params"]["q"] == "analista marketing"
    assert body["results"]["total"] == jobs_body["total"]
    assert [i["id"] for i in body["results"]["items"]] == [i["id"] for i in jobs_body["items"]]
    _assert_no_contacts(body["results"]["items"])

    # Seed is textual-only in q: no semantic/vector similarity and no link/ID-based seed support.
    guidance = str(((body.get("interpretation") or {}).get("meta") or {}).get("guidance", "")).lower()
    assert "seed textual" in guidance
    assert "sem" in guidance and "vet" in guidance
    assert "link/id" in guidance

    forbidden_capability_keys = {
        "seed_id",
        "seed_link",
        "seed_url",
        "reference_job_id",
        "similarity_score",
        "vector",
        "vectors",
        "embedding",
        "embeddings",
        "semantic_search",
    }
    assert forbidden_capability_keys.isdisjoint(set(body.keys()))
    assert forbidden_capability_keys.isdisjoint(set((body.get("interpretation") or {}).keys()))
    assert forbidden_capability_keys.isdisjoint(set(((body.get("interpretation") or {}).get("meta") or {}).keys()))
    applied_params_obj = (body.get("interpretation") or {}).get("applied_params") or {}
    assert isinstance(applied_params_obj, dict)
    assert forbidden_capability_keys.isdisjoint(set(applied_params_obj.keys()))


async def test_mvp_campinas_ou_remoto_salary_partial_support_signaled(db_session, client, monkeypatch):
    """MVP 4: analista de dados Campinas ou remoto 6–10k (QA-01)."""
    await _insert(
        db_session,
        title="Analista de Dados BI",
        company="Empresa Dados",
        city="Remoto",
        contact_email="mvp4@example.com",
    )

    interpretation = IntentContract(
        understood=UnderstoodIntent(
            q="analista de dados",
            city="Campinas",
            salary={"min": 6000, "max": 10000, "currency": "BRL"},
            sort=None,
        ),
        field_statuses=[
            FieldAssessment(
                field="q",
                understood="analista de dados",
                applied="analista de dados",
                status=FieldStatus.APLICADO,
                reason_code="normalized",
                reason="Termo de busca textual normalizado e aplicado.",
            ),
            FieldAssessment(
                field="city",
                understood="Campinas",
                applied=None,
                status=FieldStatus.IGNORADO,
                reason_code="not_in_whitelist",
                reason="Cidade fora da whitelist suportada; não aplicada.",
            ),
            FieldAssessment(
                field="salary",
                understood={"min": 6000, "max": 10000, "currency": "BRL"},
                applied=None,
                status=FieldStatus.IGNORADO,
                reason_code="unsupported_structured_filter",
                reason="Faixa salarial entendida, mas não há filtro salarial nativo; não aplicada.",
            ),
        ],
        applied_params=AppliedParams(q="analista de dados", city=None, sort=None),
        limitations=["not_in_whitelist", "unsupported_structured_filter", "non_native_fields_limited"],
        meta={"guidance": "Cidade fora da whitelist e faixa salarial sem filtro nativo; refine na busca manual."},
    )

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    chat = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "analista de dados Campinas ou remoto 6–10k", "page": 1, "limit": 20},
    )
    assert chat.status_code == 200
    body = chat.json()

    jobs = await client.get(
        "/api/v1/public/jobs",
        params={"q": "analista de dados", "sort": "recentes", "page": 1, "limit": 20},
    )
    assert jobs.status_code == 200
    jobs_body = jobs.json()

    assert body["interpretation"]["applied_params"]["city"] is None
    assert body["interpretation"]["applied_params"]["q"] == "analista de dados"
    assert body["results"]["total"] == jobs_body["total"]
    assert [i["id"] for i in body["results"]["items"]] == [i["id"] for i in jobs_body["items"]]
    _assert_no_contacts(body["results"]["items"])

    interp = body["interpretation"]
    reason_codes = {fs.get("reason_code") for fs in interp.get("field_statuses") or []}
    limitations = set(interp.get("limitations") or [])
    assert "not_in_whitelist" in reason_codes or "not_in_whitelist" in limitations
    assert "unsupported_structured_filter" in reason_codes or "unsupported_structured_filter" in limitations
    combined = " ".join([str((interp.get("meta") or {}).get("guidance", ""))] + list(interp.get("limitations") or [])).lower()
    assert any(token in combined for token in ["campinas", "whitelist", "sal", "manual", "suport", "aproxima", "limita"])


async def test_mvp_estagio_marketing_digital_sp_equivalence(db_session, client, monkeypatch):
    """MVP 5: estágio marketing digital em SP (QA-01)."""
    await _insert(
        db_session,
        title="Estágio Marketing Digital",
        company="Agência SP",
        city=AMERICANA,
        contact_email="mvp5@example.com",
    )
    await _insert(
        db_session,
        title="Analista de Dados Remoto",
        company="Outra Empresa",
        city="Remoto",
    )

    interpretation = IntentContract(
        understood=UnderstoodIntent(
            q="marketing digital",
            city="São Paulo",
            seniority={"value": "estagio", "raw": "estágio"},
            sort=None,
        ),
        field_statuses=[
            FieldAssessment(
                field="q",
                understood="marketing digital",
                applied="marketing digital estágio",
                status=FieldStatus.APLICADO,
                reason_code="normalized",
                reason="Termo de busca textual composto/normalizado e aplicado.",
            ),
            FieldAssessment(
                field="city",
                understood="SP",
                applied="São Paulo",
                status=FieldStatus.APLICADO,
                reason_code="normalized",
                reason="Cidade normalizada e aplicada via whitelist segura.",
            ),
            FieldAssessment(
                field="seniority",
                understood={"value": "estagio", "raw": "estágio"},
                applied={"q_terms": ["estágio"]},
                status=FieldStatus.APROXIMADO,
                reason_code="textual_approximation_in_q",
                reason="Campo sem filtro estruturado nativo; usado como aproximação textual em q.",
            ),
        ],
        applied_params=AppliedParams(q="marketing digital estágio", city=AMERICANA, sort=None),
        limitations=["non_native_fields_limited", "textual_approximation_in_q"],
        meta={},
    )

    async def fake_extract(*args, **kwargs):
        return interpretation

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)

    chat = await client.post(
        "/api/v1/public/chat-search",
        json={"message": "estágio marketing digital em SP", "page": 1, "limit": 20},
    )
    assert chat.status_code == 200
    body = chat.json()

    jobs = await client.get(
        "/api/v1/public/jobs",
        params={"q": "marketing digital estágio", "city": "americana", "sort": "recentes", "page": 1, "limit": 20},
    )
    assert jobs.status_code == 200
    jobs_body = jobs.json()

    assert body["interpretation"]["applied_params"]["city"] == AMERICANA
    assert body["results"]["total"] == jobs_body["total"]
    assert [i["id"] for i in body["results"]["items"]] == [i["id"] for i in jobs_body["items"]]
    _assert_no_contacts(body["results"]["items"])


async def test_chat_search_phase42_two_buckets_salary_and_exclusions_mocked(monkeypatch):
    import uuid
    from httpx import ASGITransport, AsyncClient
    from app.db.session import get_session
    from app.main import app
    from app.services.intent.schema import (
        CriterionMode,
        GroupCriteria,
        SalaryCriteria,
        SalaryOp,
        SearchCriteria,
    )

    now = datetime.now(timezone.utc)
    j_exact = Job(
        id=uuid.uuid4(),
        title="Operador de Caixa",
        company="Mercado A",
        city=AMERICANA,
        salary="R$ 3.500,00",
        activities="Regime CLT",
        contact_email="a@example.com",
        contact_phone="+55 19 99999-0001",
        status=JobStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=now,
    )
    j_approx = Job(
        id=uuid.uuid4(),
        title="Atendente de Caixa",
        company="Mercado B",
        city=SANTA_BARBARA,
        salary="A combinar",
        activities="Horário comercial",
        contact_email="b@example.com",
        status=JobStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=now,
    )
    j_excluded_pj = Job(
        id=uuid.uuid4(),
        title="Operador de Caixa",
        company="Mercado C",
        city=AMERICANA,
        salary="R$ 3.500,00",
        activities="Contratação PJ",
        contact_phone="+55 19 99999-0003",
        status=JobStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=now,
    )
    j_excluded_sal = Job(
        id=uuid.uuid4(),
        title="Operador de Caixa",
        company="Mercado D",
        city=AMERICANA,
        salary="R$ 2.000,00",
        activities="Regime CLT",
        status=JobStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=now,
    )

    criteria = SearchCriteria(
        q="operador de caixa",
        cities=[AMERICANA, SANTA_BARBARA],
        salary=SalaryCriteria(min_amount=3000.0, min_op=SalaryOp.GT, mode=CriterionMode.REQUIRED),
        contract_types=GroupCriteria(excluded=["pj"]),
    )
    interpretation = IntentContract(
        understood=UnderstoodIntent(q="operador de caixa", cities=[AMERICANA, SANTA_BARBARA]),
        field_statuses=[
            FieldAssessment(
                field="city",
                understood=[AMERICANA, SANTA_BARBARA],
                applied=[AMERICANA, SANTA_BARBARA],
                status=FieldStatus.APLICADO,
                reason_code="multi_city_or",
                reason="Cidades aplicadas.",
            )
        ],
        applied_params=AppliedParams(
            q="operador de caixa",
            city=None,
            cities=[AMERICANA, SANTA_BARBARA],
            sort=None,
            criteria=criteria,
        ),
        limitations=[],
        meta={},
    )

    async def fake_extract(*args, **kwargs):
        return interpretation

    async def fake_candidates(*args, **kwargs):
        return [j_exact, j_approx, j_excluded_pj, j_excluded_sal]

    async def fake_session():
        yield object()

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_map_intent", fake_extract)
    monkeypatch.setattr("app.api.v1.public.list_published_candidates", fake_candidates)
    app.dependency_overrides[get_session] = fake_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            resp = await ac.post(
                "/api/v1/public/chat-search",
                json={"message": "operador de caixa em Americana ou Santa Bárbara acima de 3 mil não quero PJ"},
            )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    body = resp.json()
    res = body["results"]
    assert res["exact_total"] == 1
    assert res["approximate_total"] == 1
    assert res["total"] == 2
    assert [i["job"]["id"] for i in res["exact_items"]] == [str(j_exact.id)]
    assert [i["job"]["id"] for i in res["approximate_items"]] == [str(j_approx.id)]
    _assert_no_contacts(res["items"])
    _assert_no_contacts([i["job"] for i in res["exact_items"]])
    _assert_no_contacts([i["job"] for i in res["approximate_items"]])


async def test_chat_search_phase43_multi_turn_refine_and_remove_filter(monkeypatch):
    import uuid
    from httpx import ASGITransport, AsyncClient
    from app.main import app
    from app.db.session import get_session
    from app.services.intent.memory import contract_with_merged_criteria, merge_turn_criteria
    from app.services.intent.mapper import map_intent
    from app.services.intent.schema import (
        IntentLLMOutput,
        IntentSalary,
        SalaryOp,
        TurnOperation,
    )

    now = datetime.now(timezone.utc)
    j1 = Job(
        id=uuid.uuid4(),
        title="Auxiliar Administrativo",
        company="Empresa A",
        city=AMERICANA,
        salary="R$ 2.800,00",
        status=JobStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=now,
    )
    j2 = Job(
        id=uuid.uuid4(),
        title="Auxiliar Administrativo",
        company="Empresa B",
        city=AMERICANA,
        salary="R$ 1.800,00",
        status=JobStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=now,
    )

    llm_outputs = iter(
        [
            IntentLLMOutput(
                q="Auxiliar Administrativo",
                cities=[AMERICANA],
                turn_operation=TurnOperation.NEW_SEARCH,
            ),
            IntentLLMOutput(
                salary=IntentSalary(min=2500, min_op=SalaryOp.GTE),
                turn_operation=TurnOperation.REFINE,
            ),
            IntentLLMOutput(
                turn_operation=TurnOperation.REMOVE_FILTER,
                remove_targets=["salary"],
            ),
        ]
    )

    async def fake_extract_merge(message, settings, *, previous_criteria=None, **kwargs):
        cand = next(llm_outputs)
        delta = map_intent(cand, raw_text=message)
        merged, op, was_reset = merge_turn_criteria(previous_criteria, cand, delta, message)
        return contract_with_merged_criteria(delta, merged, op), merged, op, was_reset

    async def fake_candidates(*args, **kwargs):
        return [j1, j2]

    async def fake_session():
        yield object()

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_merge_intent", fake_extract_merge)
    monkeypatch.setattr("app.api.v1.public.list_published_candidates", fake_candidates)
    app.dependency_overrides[get_session] = fake_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            r1 = await ac.post(
                "/api/v1/public/chat-search",
                json={"message": "Quero auxiliar administrativo em Americana"},
            )
            assert r1.status_code == 200
            c1 = r1.json()["results"]["active_criteria"]
            assert r1.json()["results"]["exact_total"] == 2

            r2 = await ac.post(
                "/api/v1/public/chat-search",
                json={"message": "Apenas acima de 2500", "previous_criteria": c1},
            )
            assert r2.status_code == 200
            b2 = r2.json()["results"]
            assert b2["exact_total"] == 1
            assert b2["exact_items"][0]["job"]["id"] == str(j1.id)
            assert b2["turn_operation"] == "refine"

            r3 = await ac.post(
                "/api/v1/public/chat-search",
                json={"message": "Esquece o salário", "previous_criteria": b2["active_criteria"]},
            )
            assert r3.status_code == 200
            b3 = r3.json()["results"]
            assert b3["exact_total"] == 2
            assert b3["active_criteria"]["salary"] is None
            assert b3["turn_operation"] == "remove_filter"
    finally:
        app.dependency_overrides.pop(get_session, None)


async def test_chat_search_phase43_apply_criteria_and_reset_bypass_llm(monkeypatch):
    import uuid
    from httpx import ASGITransport, AsyncClient
    from app.main import app
    from app.db.session import get_session

    now = datetime.now(timezone.utc)
    j1 = Job(
        id=uuid.uuid4(),
        title="Auxiliar Administrativo",
        company="Empresa A",
        city=AMERICANA,
        salary="R$ 2.200,00",
        status=JobStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=now,
    )

    llm_calls = 0

    async def fail_if_called(*args, **kwargs):
        nonlocal llm_calls
        llm_calls += 1
        raise AssertionError("Groq should be bypassed for apply_criteria and reset")

    async def fake_candidates(*args, **kwargs):
        return [j1]

    async def fake_session():
        yield object()

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_merge_intent", fail_if_called)
    monkeypatch.setattr("app.api.v1.public.list_published_candidates", fake_candidates)
    app.dependency_overrides[get_session] = fake_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            r_apply = await ac.post(
                "/api/v1/public/chat-search",
                json={
                    "action": "apply_criteria",
                    "message": "Remover salário",
                    "criteria_override": {"q": "Auxiliar Administrativo", "cities": [AMERICANA]},
                },
            )
            assert r_apply.status_code == 200
            assert r_apply.json()["interpretation"]["meta"].get("bypassed_llm") is True
            assert r_apply.json()["results"]["exact_total"] == 1

            r_reset = await ac.post(
                "/api/v1/public/chat-search",
                json={"action": "reset", "message": "Nova pesquisa"},
            )
            assert r_reset.status_code == 200
            assert r_reset.json()["results"]["turn_operation"] == "reset"
            assert "Contexto da conversa limpo" in r_reset.json()["results"]["assistant_message"]
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert llm_calls == 0


async def test_chat_search_phase43_zero_results_relaxations_and_alternatives(monkeypatch):
    import uuid
    from httpx import ASGITransport, AsyncClient
    from app.main import app
    from app.db.session import get_session
    from app.services.intent.memory import contract_with_merged_criteria
    from app.services.intent.schema import (
        CriterionMode,
        SalaryCriteria,
        SalaryOp,
        SearchCriteria,
        TurnOperation,
    )

    now = datetime.now(timezone.utc)
    j_other_city = Job(
        id=uuid.uuid4(),
        title="Auxiliar Administrativo",
        company="Empresa Americana",
        city=AMERICANA,
        salary="R$ 4.000,00",
        status=JobStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=now,
    )

    criteria = SearchCriteria(
        q="Auxiliar Administrativo",
        cities=["Nova Odessa"],
        salary=SalaryCriteria(min_amount=3500, min_op=SalaryOp.GTE, mode=CriterionMode.REQUIRED),
    )

    async def fake_extract_merge(*args, **kwargs):
        base = build_empty_intent("auxiliar em nova odessa acima de 3500", reason_code="ok")
        return contract_with_merged_criteria(base, criteria, TurnOperation.NEW_SEARCH), criteria, TurnOperation.NEW_SEARCH, False

    async def fake_candidates(session, *, cities=None, sort="recentes", max_candidates=500):
        if cities == ["Nova Odessa"]:
            return []
        return [j_other_city]

    async def fake_session():
        yield object()

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_merge_intent", fake_extract_merge)
    monkeypatch.setattr("app.api.v1.public.list_published_candidates", fake_candidates)
    app.dependency_overrides[get_session] = fake_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            resp = await ac.post(
                "/api/v1/public/chat-search",
                json={"message": "auxiliar em nova odessa acima de 3500"},
            )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    res = resp.json()["results"]
    assert res["exact_total"] == 0
    assert res["approximate_total"] == 0
    assert len(res["relaxations"]) == 1
    assert res["relaxations"][0]["id"] == "drop_cities"
    assert res["relaxations"][0]["result_count"] == 1
    assert len(res["alternatives"]) == 1
    assert res["alternatives"][0]["job"]["id"] == str(j_other_city.id)
    assert "Não encontrei nenhuma vaga publicada" in res["assistant_message"]


async def test_chat_search_phase43_followup_requeries_active_jobs_without_leaking_contacts(monkeypatch):
    import uuid
    from httpx import ASGITransport, AsyncClient
    from app.main import app
    from app.db.session import get_session
    from app.services.intent.memory import contract_with_merged_criteria
    from app.services.intent.schema import SearchCriteria, TurnOperation

    now = datetime.now(timezone.utc)
    active_id = uuid.uuid4()
    expired_id = uuid.uuid4()
    j_active = Job(
        id=active_id,
        title="Auxiliar Administrativo",
        company="Empresa Ativa",
        city=AMERICANA,
        salary="R$ 2.700,00",
        contact_email="privado@empresa.com",
        contact_phone="(19) 99999-1111",
        status=JobStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=now,
    )

    prev_criteria = SearchCriteria(q="Auxiliar Administrativo", cities=[AMERICANA])

    async def fake_extract_merge(message, settings, *, previous_criteria=None, **kwargs):
        base = build_empty_intent(message, reason_code="followup")
        return (
            contract_with_merged_criteria(base, prev_criteria, TurnOperation.FOLLOWUP_QUESTION),
            prev_criteria,
            TurnOperation.FOLLOWUP_QUESTION,
            False,
        )

    async def fake_by_ids(session, job_ids):
        # Simulates DB filtering out expired_id via _published_filters()
        assert expired_id in job_ids
        return [j_active]

    async def fake_session():
        yield object()

    monkeypatch.setattr(get_settings(), "CHAT_SEARCH_ENABLED", True)
    monkeypatch.setattr("app.api.v1.public.extract_and_merge_intent", fake_extract_merge)
    monkeypatch.setattr("app.api.v1.public.list_published_by_ids", fake_by_ids)
    app.dependency_overrides[get_session] = fake_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            r_sal = await ac.post(
                "/api/v1/public/chat-search",
                json={
                    "message": "Qual paga melhor?",
                    "previous_criteria": prev_criteria.model_dump(),
                    "shown_job_ids": [str(active_id), str(expired_id)],
                },
            )
            assert r_sal.status_code == 200
            b_sal = r_sal.json()["results"]
            assert b_sal["turn_operation"] == "followup_question"
            assert "Auxiliar Administrativo" in b_sal["assistant_message"]

            r_apply = await ac.post(
                "/api/v1/public/chat-search",
                json={
                    "message": "Como me candidatar?",
                    "previous_criteria": prev_criteria.model_dump(),
                    "shown_job_ids": [str(active_id), str(expired_id)],
                },
            )
            assert r_apply.status_code == 200
            msg_apply = r_apply.json()["results"]["assistant_message"]
            assert "Mostrar contato" in msg_apply
            assert "privado@empresa.com" not in msg_apply
            assert "(19) 99999-1111" not in msg_apply
    finally:
        app.dependency_overrides.pop(get_session, None)
