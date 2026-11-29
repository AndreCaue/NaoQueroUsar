"""Phase 34 parity/contract guard for the 4-city whitelist.

Locks CITY-01/CITY-03 decisions: only Americana, Nova Odessa,
Santa Bárbara d'Oeste, Sumarére supported. Remoto/SBO/old capitals
must never resolve as supported cities and must not be silently coerced.
"""

from __future__ import annotations

from app.services.cities import (
    ACTIVE_CITY_SLUG_ORDER,
    CANONICAL_TO_SLUG,
    CITY_ALIASES,
    canonical_to_slug,
    resolve_city,
)
from app.services.extraction import extractor
from app.services.extraction.extractor import normalize_city
from app.services.intent import IntentLLMOutput, map_intent


def _field(contract, name: str):
    for fs in contract.field_statuses:
        if fs.field == name:
            return fs
    raise AssertionError(name)


def test_resolve_city_accepts_only_4_canonical_cities_and_safe_variants() -> None:
    assert resolve_city("americana") == "Americana"
    assert resolve_city("nova-odessa") == "Nova Odessa"
    assert resolve_city("nova odessa") == "Nova Odessa"
    assert resolve_city("santa-barbara-doeste") == "Santa Bárbara d'Oeste"
    assert resolve_city("santa barbara d'oeste") == "Santa Bárbara d'Oeste"
    assert resolve_city("santa barbara d oeste") == "Santa Bárbara d'Oeste"
    assert resolve_city("sumare") == "Sumaré"
    assert resolve_city("sumaré") == "Sumaré"

    for bad in ("sbo", "SBO", "remoto", "home office", "trabalho remoto", "sao-paulo", "rio-de-janeiro", "belo-horizonte", "São Paulo", "Rio de Janeiro", "Belo Horizonte"):
        assert resolve_city(bad) is None


def test_city_order_and_slug_mapping() -> None:
    assert ACTIVE_CITY_SLUG_ORDER == (
        "americana",
        "nova-odessa",
        "santa-barbara-doeste",
        "sumare",
    )
    assert CANONICAL_TO_SLUG == {
        "Americana": "americana",
        "Nova Odessa": "nova-odessa",
        "Santa Bárbara d'Oeste": "santa-barbara-doeste",
        "Sumaré": "sumare",
    }
    assert canonical_to_slug("Americana") == "americana"
    assert "remoto" not in CITY_ALIASES
    assert "sbo" not in CITY_ALIASES


def test_extractor_alignment_and_reasons() -> None:
    assert tuple(extractor.ALLOWED_CITIES) == (
        "Americana",
        "Nova Odessa",
        "Santa Bárbara d'Oeste",
        "Sumaré",
    )
    for old in ("São Paulo", "Rio de Janeiro", "Belo Horizonte", "Remoto"):
        assert old not in extractor.ALLOWED_CITIES

    # remote-like should not normalize to supported city
    assert normalize_city("Remoto").lower() == "remoto"
    assert normalize_city("home office").lower() == "home office"

    import inspect
    from app.services.extraction.extractor import _process_row, CandidateOutcome

    src = inspect.getsource(extractor._process_row)
    assert "cidade 'Remoto' fora da cobertura regional atual" in src
    assert "Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré" in src
    assert "cidades suportadas:" in src
    assert "cidade fora da whitelist regional" in src

    # process a remote-like row: needs_review, no coercion (D-05)
    paste = "Vaga Remota\nRemoto\nrh@empresa.com\n"
    row = extractor.ExtractedJobRaw.model_validate(
        {
            "title": "Vaga Remota",
            "company": None,
            "activities": None,
            "requirements": None,
            "salary": None,
            "benefits": None,
            "city": "Remoto",
            "contact_email": "rh@empresa.com",
            "contact_phone": None,
        }
    )
    candidate, outcome, discard_reason = _process_row(row, paste)
    assert outcome == CandidateOutcome.save_needs_review
    assert discard_reason is None
    assert candidate is not None
    assert candidate.city not in extractor.ALLOWED_CITIES

    # out-of-whitelist non-remote
    paste2 = "Vaga X\nCampinas\nrh@empresa.com\n"
    row2 = extractor.ExtractedJobRaw.model_validate(
        {
            "title": "Vaga X",
            "company": None,
            "activities": None,
            "requirements": None,
            "salary": None,
            "benefits": None,
            "city": "Campinas",
            "contact_email": "rh@empresa.com",
            "contact_phone": None,
        }
    )
    candidate2, outcome2, _ = _process_row(row2, paste2)
    assert outcome2 == CandidateOutcome.save_needs_review
    assert candidate2.city == "Campinas"


def test_intent_alignment_remote_not_applied_and_4_cities_map() -> None:
    for remote in ("remoto", "home office", "trabalho remoto"):
        c = map_intent(IntentLLMOutput.model_validate({"city": remote}), raw_text=f"vaga {remote}")
        assert c.applied_params.city is None
        fs = _field(c, "city")
        assert fs.status == "ignorado"
        assert fs.reason_code in {"remote_outside_coverage", "not_in_whitelist"}

    assert map_intent(IntentLLMOutput.model_validate({"city": "americana"})).applied_params.city == "Americana"
    assert map_intent(IntentLLMOutput.model_validate({"city": "nova odessa"})).applied_params.city == "Nova Odessa"
    assert map_intent(IntentLLMOutput.model_validate({"city": "santa barbara d'oeste"})).applied_params.city == "Santa Bárbara d'Oeste"
    assert map_intent(IntentLLMOutput.model_validate({"city": "sumare"})).applied_params.city == "Sumaré"
    assert resolve_city("SBO") is None
