"""Unit tests for deterministic duplicate detection (ADM-AI-08 / D-02,D-08-D-11).

No DB, no network, no LLM. Uses a fake session that returns scripted Job rows.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.models.job import Job, JobStatus
from app.services.duplicate_detection import build_duplicate_evidence, find_duplicate_candidate


class _FakeScalars:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return list(self._rows)


class _FakeSession:
    def __init__(self, rows):
        self.rows = list(rows)
        self.statements = []

    async def scalars(self, stmt):
        self.statements.append(stmt)
        return _FakeScalars(self.rows)


def _job(**overrides):
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    base = {
        "id": uuid.uuid4(),
        "title": "Operador de Produção",
        "company": "Empresa X",
        "city": "Americana",
        "contact_email": "rh@empresa.com",
        "contact_phone": "+5519991112233",
        "status": JobStatus.published,
        "created_at": now - timedelta(days=2),
        "expires_at": now + timedelta(days=10),
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def _candidate(**overrides):
    base = {
        "title": "Operador de Produção",
        "company": "Empresa X",
        "city": "Americana",
        "contact_email": "rh@empresa.com",
        "contact_phone": "+5519991112233",
        "activities": "Operar máquina",
        "requirements": "Ensino médio",
        "benefits": "VT",
        "salary": "R$ 2000",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_schema_contract_duplicate_evidence_shape():
    evidence = build_duplicate_evidence(
        duplicate_type="exact",
        score=1.0,
        matched_fields=["title", "city", "contact_email"],
        reason="Duplicata exata",
        candidates=[{"job_id": str(uuid.uuid4()), "status": "published", "title": "A", "company": None, "city": "Americana", "created_at": None, "public_url": "/job/1"}],
    )
    assert set(evidence.keys()) == {"kind", "duplicate_type", "score", "matched_fields", "reason", "candidates"}
    assert evidence["kind"] == "duplicate"
    assert evidence["duplicate_type"] == "exact"
    assert evidence["score"] == 1.0
    assert evidence["matched_fields"] == ["title", "city", "contact_email"]
    assert evidence["reason"] == "Duplicata exata"
    assert isinstance(evidence["candidates"], list)


@pytest.mark.asyncio
async def test_exact_duplicate_same_title_city_and_phone():
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    existing = _job(title="Operador de Produção", city="Americana", contact_phone="+5519991112233", contact_email=None)
    session = _FakeSession([existing])
    candidate = _candidate(title="Operador de Producao", city="Americana", contact_phone="+55 (19) 99111-2233", contact_email=None)

    evidence = await find_duplicate_candidate(session, candidate=candidate, lookback_days=30, now=now)

    assert evidence is not None
    assert evidence["kind"] == "duplicate"
    assert evidence["duplicate_type"] == "exact"
    assert evidence["score"] == 1.0
    assert "title" in evidence["matched_fields"]
    assert "city" in evidence["matched_fields"]
    assert "contact_phone" in evidence["matched_fields"]
    assert evidence["candidates"][0]["public_url"] == f"/job/{existing.id}"


@pytest.mark.asyncio
async def test_exact_duplicate_same_title_city_and_email():
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    existing = _job(title="Auxiliar", city="Sumaré", contact_phone=None, contact_email="RH@EMPRESA.COM")
    session = _FakeSession([existing])
    candidate = _candidate(title="auxiliar", city="Sumaré", contact_phone=None, contact_email="rh@empresa.com")

    evidence = await find_duplicate_candidate(session, candidate=candidate, lookback_days=30, now=now)

    assert evidence is not None
    assert evidence["duplicate_type"] == "exact"
    assert "contact_email" in evidence["matched_fields"]


@pytest.mark.asyncio
async def test_possible_duplicate_same_contact_and_city_different_title():
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    existing = _job(title="Operador de Máquinas", city="Americana", contact_phone="+5519991112233")
    session = _FakeSession([existing])
    candidate = _candidate(title="Auxiliar de Produção", city="Americana", contact_phone="+5519991112233")

    evidence = await find_duplicate_candidate(session, candidate=candidate, lookback_days=30, now=now)

    assert evidence is not None
    assert evidence["duplicate_type"] == "possible"
    assert 0.0 <= evidence["score"] < 1.0
    assert "contact_phone" in evidence["matched_fields"]
    assert "city" in evidence["matched_fields"]
    assert evidence["reason"]


@pytest.mark.asyncio
async def test_possible_duplicate_similar_title_same_city_same_company():
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    existing = _job(title="Auxiliar de Produção", company="Acme", city="Americana", contact_phone=None, contact_email=None)
    session = _FakeSession([existing])
    candidate = _candidate(title="Auxiliar de Producao ", company="Acme", city="Americana", contact_phone=None, contact_email=None)

    evidence = await find_duplicate_candidate(session, candidate=candidate, lookback_days=30, now=now)

    assert evidence is not None
    assert evidence["duplicate_type"] == "possible"
    assert "title" in evidence["matched_fields"]


@pytest.mark.asyncio
async def test_no_match_title_city_only_without_strong_anchor():
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    existing = _job(title="Auxiliar de Produção", company="Outra", city="Americana", contact_phone=None, contact_email="outro@x.com")
    session = _FakeSession([existing])
    candidate = _candidate(title="Auxiliar de Produção", company="Acme", city="Americana", contact_phone=None, contact_email="novo@y.com")

    evidence = await find_duplicate_candidate(session, candidate=candidate, lookback_days=30, now=now)

    assert evidence is None


@pytest.mark.asyncio
async def test_scope_ignores_invalid_and_expired_and_outside_window():
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    invalid = _job(status=JobStatus.invalid, contact_phone="+5519991112233")
    expired = _job(status=JobStatus.published, expires_at=now - timedelta(hours=1), contact_phone="+5519991112233")
    old = _job(status=JobStatus.pending, created_at=now - timedelta(days=45), contact_phone="+5519991112233")
    session = _FakeSession([invalid, expired, old])
    candidate = _candidate(contact_phone="+5519991112233", city="Americana", title="Operador de Produção")

    evidence = await find_duplicate_candidate(session, candidate=candidate, lookback_days=30, now=now)

    # Service receives prefiltered rows in real DB; with fake session rows still present,
    # it must defensively ignore out-of-scope rows.
    assert evidence is None


@pytest.mark.asyncio
async def test_non_published_candidate_has_no_public_url_and_no_mutation():
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    existing = _job(status=JobStatus.pending, title="Operador de Produção", city="Americana", contact_phone="+5519991112233")
    snapshot = dict(existing.__dict__)
    session = _FakeSession([existing])
    candidate = _candidate(title="Operador de Produção", city="Americana", contact_phone="+5519991112233")

    evidence = await find_duplicate_candidate(session, candidate=candidate, lookback_days=30, now=now)

    assert evidence is not None
    assert evidence["candidates"][0]["public_url"] is None
    assert dict(existing.__dict__) == snapshot


@pytest.mark.asyncio
async def test_exact_duplicate_evidence_persists_real_jsonb(db_session):
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    existing = Job(
        title="Operador de Produção",
        company="Empresa X",
        city="Americana",
        contact_email=None,
        contact_phone="+5519991112233",
        status=JobStatus.published,
        created_at=now - timedelta(days=2),
        expires_at=now + timedelta(days=10),
        activities="A",
        requirements="R",
    )
    db_session.add(existing)
    await db_session.commit()
    await db_session.refresh(existing)

    candidate = _candidate(
        title="Operador de Producao",
        city="Americana",
        contact_phone="+55 (19) 99111-2233",
        contact_email=None,
    )
    evidence = await find_duplicate_candidate(db_session, candidate=candidate, lookback_days=30, now=now)

    assert evidence is not None
    assert evidence["duplicate_type"] == "exact"

    flagged = Job(
        title="Operador de Produção",
        company="Empresa X",
        city="Americana",
        contact_email=None,
        contact_phone="+5519991112233",
        status=JobStatus.needs_review,
        created_at=now,
        expires_at=now + timedelta(days=14),
        activities="A",
        requirements="R",
        review_evidence={"reasons": [evidence["reason"]], "missing_fields": [], "duplicate": evidence},
    )
    db_session.add(flagged)
    await db_session.commit()
    await db_session.refresh(flagged)

    assert flagged.review_evidence["duplicate"]["duplicate_type"] == "exact"
    candidate_payload = flagged.review_evidence["duplicate"]["candidates"][0]
    assert candidate_payload["job_id"] == str(existing.id)
    assert isinstance(candidate_payload["created_at"], str)
    assert candidate_payload["public_url"] == f"/job/{existing.id}"


@pytest.mark.asyncio
async def test_possible_duplicate_evidence_persists_real_jsonb(db_session):
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    existing = Job(
        title="Operador de Máquinas",
        company="Empresa X",
        city="Americana",
        contact_email=None,
        contact_phone="+5519991112233",
        status=JobStatus.published,
        created_at=now - timedelta(days=2),
        expires_at=now + timedelta(days=10),
        activities="A",
        requirements="R",
    )
    db_session.add(existing)
    await db_session.commit()
    await db_session.refresh(existing)

    candidate = _candidate(
        title="Auxiliar de Produção",
        city="Americana",
        contact_phone="+5519991112233",
        contact_email=None,
        company="Empresa X",
    )
    evidence = await find_duplicate_candidate(db_session, candidate=candidate, lookback_days=30, now=now)

    assert evidence is not None
    assert evidence["duplicate_type"] == "possible"

    flagged = Job(
        title="Auxiliar de Produção",
        company="Empresa X",
        city="Americana",
        contact_email=None,
        contact_phone="+5519991112233",
        status=JobStatus.needs_review,
        created_at=now,
        expires_at=now + timedelta(days=14),
        activities="A",
        requirements="R",
        review_evidence={"reasons": [evidence["reason"]], "missing_fields": [], "duplicate": evidence},
    )
    db_session.add(flagged)
    await db_session.commit()
    await db_session.refresh(flagged)

    assert flagged.review_evidence["duplicate"]["duplicate_type"] == "possible"
    candidate_payload = flagged.review_evidence["duplicate"]["candidates"][0]
    assert candidate_payload["job_id"] == str(existing.id)
    assert isinstance(candidate_payload["created_at"], str)
