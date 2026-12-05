"""API-level tests for async admin extraction endpoints (Phase 39 contract)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.api.v1 import extract as extract_module
from app.core.config import get_settings
from app.crud.extraction_jobs import (
    create_extraction_job_with_batches,
    list_extraction_batches,
    replace_batch_discarded_items,
)
from app.models.extraction_job import ExtractionBatchStatus, ExtractionJobStatus


async def _get_admin_token(client, admin_password: str) -> str:
    login = await client.post(
        "/api/v1/auth/login",
        json={"password": admin_password, "cf_token": "token-de-teste"},
    )
    assert login.status_code == 200
    return login.json()["access_token"]


@pytest.mark.asyncio
async def test_extract_requires_auth(client):
    resp = await client.post("/api/v1/admin/extractions", json={"text": "qualquer coisa"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_extract_invalid_token_401(client):
    resp = await client.post(
        "/api/v1/admin/extractions",
        json={"text": "qualquer coisa"},
        headers={"Authorization": "Bearer not.a.valid.jwt"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_create_extraction_job_async_contract(client, admin_password, monkeypatch):
    token = await _get_admin_token(client, admin_password)
    settings = get_settings()
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key")

    async def noop(*args, **kwargs):
        return None

    monkeypatch.setattr(extract_module, "run_extraction_job", noop)
    monkeypatch.setattr(extract_module.asyncio, "create_task", lambda coro: coro.close())

    resp = await client.post(
        "/api/v1/admin/extractions",
        json={"text": "Vaga Operador Americana rh@empresa.com"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"]
    assert body["status"] in {"queued", "running"}
    assert body["total_batches"] >= 1
    assert isinstance(body["batches"], list)
    assert "cap_reached" in body
    assert "warning_message" in body


@pytest.mark.asyncio
async def test_extract_path_alias_returns_async_contract(client, admin_password, monkeypatch):
    token = await _get_admin_token(client, admin_password)
    settings = get_settings()
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key")

    async def noop(*args, **kwargs):
        return None

    monkeypatch.setattr(extract_module, "run_extraction_job", noop)
    monkeypatch.setattr(extract_module.asyncio, "create_task", lambda coro: coro.close())

    resp = await client.post(
        "/api/v1/admin/extract",
        json={"text": "Vaga Auxiliar Sumaré rh@empresa.com"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"]
    assert "batches" in body
    assert body["status"] in {"queued", "running", "completed", "partial", "failed", "cancelled"}


@pytest.mark.asyncio
async def test_extract_413_oversize(client, admin_password, monkeypatch):
    token = await _get_admin_token(client, admin_password)
    settings = get_settings()
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(settings, "EXTRACT_MAX_TEXT_BYTES", 10)

    resp = await client.post(
        "/api/v1/admin/extractions",
        json={"text": "12345678901"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 413


@pytest.mark.asyncio
async def test_extract_503_no_groq_key(client, admin_password, monkeypatch):
    token = await _get_admin_token(client, admin_password)
    settings = get_settings()
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")

    resp = await client.post(
        "/api/v1/admin/extractions",
        json={"text": "qualquer coisa"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 503
    assert "GROQ_API_KEY" in resp.text


@pytest.mark.asyncio
async def test_get_status_exposes_cap_warning(client, admin_password, db_session):
    token = await _get_admin_token(client, admin_password)
    job = await create_extraction_job_with_batches(
        db_session,
        original_text="origem",
        normalized_text="l1",
        batch_texts=["l1"],
        max_jobs=2,
    )
    job.cap_reached = True
    job.warning_message = "Limite de 2 vagas por extração atingido."
    batches = await list_extraction_batches(db_session, job.id)
    batches[0].cap_reached = True
    batches[0].warning_message = "Limite de 2 vagas por extração atingido."
    batches[0].status = ExtractionBatchStatus.ok
    job.status = ExtractionJobStatus.partial
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/admin/extractions/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["cap_reached"] is True
    assert body["warning_message"] == "Limite de 2 vagas por extração atingido."
    assert body["batches"][0]["cap_reached"] is True


@pytest.mark.asyncio
async def test_get_status_returns_discarded_items_reason_snippet(client, admin_password, db_session):
    token = await _get_admin_token(client, admin_password)
    job = await create_extraction_job_with_batches(
        db_session,
        original_text="origem",
        normalized_text="l1",
        batch_texts=["l1"],
        max_jobs=10,
    )
    batches = await list_extraction_batches(db_session, job.id)
    batch = batches[0]
    batch.status = ExtractionBatchStatus.ok
    batch.discarded_count = 1
    job.discarded_count = 1
    await replace_batch_discarded_items(
        db_session,
        job_id=job.id,
        batch_id=batch.id,
        batch_index=batch.batch_index,
        items=[{"reason": "sem contato válido", "snippet": "trecho sem contato"}],
    )
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/admin/extractions/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["discarded_count"] == 1
    assert body["discarded_items"][0]["reason"] == "sem contato válido"
    assert body["discarded_items"][0]["snippet"] == "trecho sem contato"
    assert body["batches"][0]["discarded_items"][0]["reason"] == "sem contato válido"


@pytest.mark.asyncio
async def test_retry_rejects_non_failed_batch_with_409(client, admin_password, db_session, monkeypatch):
    token = await _get_admin_token(client, admin_password)
    settings = get_settings()
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key")

    async def noop(*args, **kwargs):
        return None

    monkeypatch.setattr(extract_module, "run_extraction_job", noop)
    monkeypatch.setattr(extract_module.asyncio, "create_task", lambda coro: coro.close())

    job = await create_extraction_job_with_batches(
        db_session,
        original_text="origem",
        normalized_text="l1",
        batch_texts=["l1"],
        max_jobs=10,
    )
    batches = await list_extraction_batches(db_session, job.id)
    batch = batches[0]
    batch.status = ExtractionBatchStatus.ok
    job.status = ExtractionJobStatus.completed
    await db_session.commit()

    resp = await client.post(
        f"/api/v1/admin/extractions/{job.id}/batches/{batch.id}/retry",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio

@pytest.mark.asyncio
async def test_status_resumes_orphaned_queued_job(client, admin_password, db_session, monkeypatch):
    token = await _get_admin_token(client, admin_password)

    created = {"count": 0}

    async def fake_runner_capture(job_id):
        return None

    def capture_create_task(coro):
        created["count"] += 1
        try:
            coro.close()
        except Exception:
            pass
        return object()

    monkeypatch.setattr(extract_module, "run_extraction_job", fake_runner_capture)
    monkeypatch.setattr(extract_module.asyncio, "create_task", capture_create_task)

    job = await create_extraction_job_with_batches(
        db_session,
        original_text="origem",
        normalized_text="l1",
        batch_texts=["l1"],
        max_jobs=10,
    )
    # orphaned queued job: queued batch, no running, no lease, not cancelled
    job.status = ExtractionJobStatus.queued
    job.cancel_requested = False
    job.runner_lease_token = None
    job.runner_lease_expires_at = None
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/admin/extractions/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert created["count"] == 1


@pytest.mark.asyncio
async def test_status_does_not_resume_when_active_lease_exists(client, admin_password, db_session, monkeypatch):
    from datetime import timedelta

    token = await _get_admin_token(client, admin_password)
    captured: list = []

    async def fake_runner_capture(job_id):
        return None

    def capture_create_task(coro):
        captured.append(True)
        try:
            coro.close()
        except Exception:
            pass
        return object()

    monkeypatch.setattr(extract_module, "run_extraction_job", fake_runner_capture)
    monkeypatch.setattr(extract_module.asyncio, "create_task", capture_create_task)

    job = await create_extraction_job_with_batches(
        db_session,
        original_text="origem",
        normalized_text="l1",
        batch_texts=["l1"],
        max_jobs=10,
    )
    job.status = ExtractionJobStatus.queued
    job.cancel_requested = False
    job.runner_lease_token = "active-lease"
    job.runner_lease_expires_at = datetime.now(timezone.utc) + timedelta(seconds=300)
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/admin/extractions/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert len(captured) == 0


@pytest.mark.asyncio
async def test_get_status_exposes_zero_valid_batch_warning_and_discarded_reason(client, admin_password, db_session):
    token = await _get_admin_token(client, admin_password)
    job = await create_extraction_job_with_batches(
        db_session,
        original_text="origem sem vaga valida",
        normalized_text="l1",
        batch_texts=["l1"],
        max_jobs=10,
    )
    warning = "Nenhuma vaga válida identificada neste lote. Confira os motivos dos descartes e o texto original."
    job.status = ExtractionJobStatus.completed
    job.saved_pending = 0
    job.saved_needs_review = 0
    job.discarded_count = 1
    job.warning_message = warning
    job.finished_at = datetime.now(timezone.utc)

    batches = await list_extraction_batches(db_session, job.id)
    batch = batches[0]
    batch.status = ExtractionBatchStatus.ok
    batch.saved_pending = 0
    batch.saved_needs_review = 0
    batch.discarded_count = 1
    batch.warning_message = warning
    batch.finished_at = datetime.now(timezone.utc)

    await replace_batch_discarded_items(
        db_session,
        job_id=job.id,
        batch_id=batch.id,
        batch_index=batch.batch_index,
        items=[{"reason": "sem contato válido", "snippet": "trecho sem contato"}],
    )
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/admin/extractions/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["warning_message"] and "Nenhuma vaga válida identificada neste lote" in body["warning_message"]
    assert body["discarded_items"][0]["reason"] == "sem contato válido"
    assert body["batches"][0]["warning_message"] and "Nenhuma vaga válida identificada neste lote" in body["batches"][0]["warning_message"]
