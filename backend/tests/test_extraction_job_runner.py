import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import Settings
from app.crud.extraction_jobs import (
    create_extraction_job_with_batches,
    get_extraction_job,
    list_extraction_batches,
    list_extraction_discarded_items,
    mark_batch_failed,
    mark_batch_ok,
    reclaim_stale_running,
    recompute_job_aggregates,
    reset_failed_batch_for_retry,
)
from app.models.extraction_job import ExtractionBatchStatus, ExtractionJobStatus
from app.models.job import Job, JobStatus
from app.services.extraction.extractor import CandidateOutcome, ExtractionResult
from app.services.extraction.schema import JobCandidate


def make_settings(**overrides):
    base = {
        "GROQ_API_KEY": "test-key",
        "GROQ_MODEL": "openai/gpt-oss-20b",
        "GROQ_MODEL_FALLBACK": "openai/gpt-oss-120b",
        "EXTRACT_MAX_JOBS": 500,
        "EXTRACT_MAX_TEXT_BYTES": 5_242_880,
        "EXTRACT_MAX_BATCHES": 200,
        "EXTRACT_CHUNK_MAX_TOKENS": 3500,
        "EXTRACT_CHUNK_DELAY_SECONDS": 0,
        "EXTRACT_TIMEOUT_SECONDS": 30,
        "EXTRACT_STALE_RUNNING_SECONDS": 300,
    }
    base.update(overrides)
    return Settings(**base)


def make_candidate(**overrides):
    data = {
        "title": "Vaga Teste",
        "company": "Empresa",
        "activities": "Atividades",
        "requirements": "Req",
        "salary": "R$ 2.000",
        "benefits": "VT",
        "city": "Americana",
        "contact_email": "rh@empresa.com",
        "contact_phone": "+5511999999999",
        "source_snippet": "Vaga Teste Americana rh@empresa.com",
        "raw_city": "Americana",
    }
    data.update(overrides)
    return JobCandidate(**data)


def make_result(kept=None, discarded=None, **overrides):
    if kept is None:
        kept = [(make_candidate(), CandidateOutcome.save)]
    if discarded is None:
        discarded = []
    data = {
        "kept": kept,
        "discarded": discarded,
        "detected_count": len(kept) + len(discarded),
        "extracted_count": len(kept) + len(discarded),
        "truncated": False,
        "divergent": False,
        "model_used": "openai/gpt-oss-20b",
        "chunks": 1,
        "cap_reached": False,
        "warning_message": None,
    }
    data.update(overrides)
    return ExtractionResult(**data)


async def _factory(engine):
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.mark.asyncio
async def test_retry_failed_batch_only(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="orig",
            normalized_text="lote1\n\nlote2",
            batch_texts=["lote1", "lote2"],
            max_jobs=50,
        )
        await s.commit()
        job_id = job.id

    calls = []

    async def fake_extract(batch_text, settings, **kwargs):
        calls.append(batch_text)
        if batch_text == "lote1":
            return make_result(kept=[(make_candidate(title="A1r", contact_email="a1r@e.com"), CandidateOutcome.save)])
        raise RuntimeError("boom")

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        batches = await list_extraction_batches(s, job_id)
        jobs = list((await s.scalars(select(Job).where(Job.title.in_(["A1r","B2r"])).order_by(Job.title))).all())
        job_row = await get_extraction_job(s, job_id)
    assert [b.status for b in batches] == [ExtractionBatchStatus.ok, ExtractionBatchStatus.failed]
    assert [j.title for j in jobs] == ["A1r"]
    assert job_row.status == ExtractionJobStatus.partial

    async def fake_extract_retry(batch_text, settings, **kwargs):
        calls.append(f"retry:{batch_text}")
        return make_result(kept=[(make_candidate(title="B2r", contact_email="b2r@e.com"), CandidateOutcome.save)])

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract_retry)
    async with factory() as s:
        failed_batch = (await list_extraction_batches(s, job_id))[1]
        await reset_failed_batch_for_retry(s, job_id, failed_batch.id)
        await s.commit()

    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        batches = await list_extraction_batches(s, job_id)
        jobs = list((await s.scalars(select(Job).where(Job.title.in_(["A1r","B2r"])).order_by(Job.title))).all())
        job_row = await get_extraction_job(s, job_id)
    assert [b.status for b in batches] == [ExtractionBatchStatus.ok, ExtractionBatchStatus.ok]
    assert [j.title for j in jobs] == ["A1r", "B2r"]
    assert job_row.status == ExtractionJobStatus.completed
    assert calls.count("lote1") == 1
    assert "retry:lote2" in calls


@pytest.mark.asyncio
async def test_retry_recomputes_aggregates_without_double_count(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(s, original_text="orig", normalized_text="l1\n\nl2", batch_texts=["l1", "l2"], max_jobs=50)
        await s.commit()
        job_id = job.id
        batches = await list_extraction_batches(s, job_id)
        await mark_batch_ok(s, job_id, batches[0].id, saved_pending=2, saved_needs_review=0, discarded_count=0,
                            extracted_count=2, detected_count=2, truncated=False, divergent=False,
                            model_used="m", cap_reached=False, warning_message=None,
                            last_candidate_context={"title": "prev"})
        await mark_batch_failed(s, job_id, batches[1].id, error_message_ptbr="Falha ao processar este lote. Tente reprocessar.")
        await recompute_job_aggregates(s, job_id)
        await s.commit()

    async def fake_extract(batch_text, settings, **kwargs):
        return make_result(kept=[(make_candidate(title="R1", contact_email="r1@e.com"), CandidateOutcome.save)])

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    async with factory() as s:
        failed_batch = (await list_extraction_batches(s, job_id))[1]
        await reset_failed_batch_for_retry(s, job_id, failed_batch.id)
        await s.commit()
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        job_row = await get_extraction_job(s, job_id)
        batches2 = await list_extraction_batches(s, job_id)
    assert job_row.saved_pending == 3
    assert job_row.failed_batches == 0
    assert job_row.completed_batches == 2
    assert [b.status for b in batches2] == [ExtractionBatchStatus.ok, ExtractionBatchStatus.ok]


@pytest.mark.asyncio
async def test_cancel_stops_before_next_batch(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(s, original_text="orig", normalized_text="l1\n\nl2", batch_texts=["l1", "l2"], max_jobs=50)
        await s.commit()
        job_id = job.id

    calls = []

    async def fake_extract(batch_text, settings, **kwargs):
        calls.append(batch_text)
        async with factory() as s:
            j = await get_extraction_job(s, job_id)
            j.cancel_requested = True
            j.updated_at = datetime.now(timezone.utc)
            await s.commit()
        return make_result(kept=[(make_candidate(title="A1", contact_email="a1@e.com"), CandidateOutcome.save)])

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        batches = await list_extraction_batches(s, job_id)
        job_row = await get_extraction_job(s, job_id)
    assert calls == ["l1"]
    assert batches[0].status == ExtractionBatchStatus.ok
    assert batches[1].status == ExtractionBatchStatus.cancelled
    assert job_row.status in {ExtractionJobStatus.partial, ExtractionJobStatus.cancelled}


@pytest.mark.asyncio
async def test_stale_running_batch_is_reclaimed_for_retry(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings(EXTRACT_STALE_RUNNING_SECONDS=60)

    async with factory() as s:
        job = await create_extraction_job_with_batches(s, original_text="orig", normalized_text="l1", batch_texts=["l1"], max_jobs=50)
        job.status = ExtractionJobStatus.running
        job.started_at = datetime.now(timezone.utc) - timedelta(seconds=120)
        await s.flush()
        batch = (await list_extraction_batches(s, job.id))[0]
        batch.status = ExtractionBatchStatus.running
        batch.started_at = datetime.now(timezone.utc) - timedelta(seconds=120)
        batch.attempt_count = 1
        await s.commit()
        job_id = job.id
        batch_id = batch.id

    async with factory() as s:
        reclaimed = await reclaim_stale_running(s, job_id, stale_seconds=60)
        await s.commit()
    assert reclaimed is True

    async with factory() as s:
        batches = await list_extraction_batches(s, job_id)
        job_row = await get_extraction_job(s, job_id)
    assert batches[0].status == ExtractionBatchStatus.failed
    assert batches[0].error_message == "Processamento interrompido; reprocesse o lote."
    assert job_row.status in {ExtractionJobStatus.failed, ExtractionJobStatus.partial}

    async def fake_extract(batch_text, settings, **kwargs):
        return make_result(kept=[(make_candidate(title="Recovered", contact_email="r@e.com"), CandidateOutcome.save)])

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    async with factory() as s:
        await reset_failed_batch_for_retry(s, job_id, batch_id)
        await s.commit()
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        job_row = await get_extraction_job(s, job_id)
        batches = await list_extraction_batches(s, job_id)
    assert batches[0].status == ExtractionBatchStatus.ok
    assert job_row.status == ExtractionJobStatus.completed


@pytest.mark.asyncio
async def test_duplicate_runner_start_is_noop_when_active(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings(EXTRACT_STALE_RUNNING_SECONDS=300)

    async with factory() as s:
        job = await create_extraction_job_with_batches(s, original_text="o", normalized_text="l1", batch_texts=["l1"], max_jobs=50)
        job.status = ExtractionJobStatus.running
        job.started_at = datetime.now(timezone.utc)
        await s.flush()
        batch = (await list_extraction_batches(s, job.id))[0]
        batch.status = ExtractionBatchStatus.running
        batch.started_at = datetime.now(timezone.utc)
        batch.attempt_count = 1
        await s.commit()
        job_id = job.id

    called = {"n": 0}

    async def fake_extract(*args, **kwargs):
        called["n"] += 1
        return make_result()

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))
    assert called["n"] == 0


@pytest.mark.asyncio
async def test_saved_jobs_trigger_social_draft_prefill(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(s, original_text="o", normalized_text="l1", batch_texts=["l1"], max_jobs=50)
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        return make_result(kept=[
            (make_candidate(title="PrefA", contact_email="prefa@e.com"), CandidateOutcome.save),
            (make_candidate(title="PrefB", contact_email="prefb@e.com"), CandidateOutcome.save_needs_review),
        ])

    prefilled = []

    async def fake_prefill(saved_job_id, s):
        prefilled.append(saved_job_id)

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    monkeypatch.setattr(runner_mod, "ensure_social_drafts", fake_prefill)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        jobs = list((await s.scalars(select(Job).where(Job.title.in_(["PrefA", "PrefB"])).order_by(Job.title))).all())
    assert len(jobs) == 2
    assert len(prefilled) == 2
    assert set(prefilled) == {j.id for j in jobs}

    async def bad_prefill(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(runner_mod, "ensure_social_drafts", bad_prefill)
    async with factory() as s:
        job2 = await create_extraction_job_with_batches(s, original_text="o2", normalized_text="l2", batch_texts=["l2"], max_jobs=50)
        await s.commit()
        job2_id = job2.id
    await run_extraction_job(job2_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))
    async with factory() as s:
        j2 = await get_extraction_job(s, job2_id)
    assert j2.status == ExtractionJobStatus.completed


@pytest.mark.asyncio
async def test_cap_is_cumulative_across_batches(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings(EXTRACT_MAX_JOBS=2)

    async with factory() as s:
        job = await create_extraction_job_with_batches(s, original_text="o", normalized_text="b1\n\nb2\n\nb3", batch_texts=["b1", "b2", "b3"], max_jobs=2)
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        n = batch_text[-1]
        return make_result(kept=[(make_candidate(title=f"CapJob {n}", contact_email=f"cap{n}@e.com"), CandidateOutcome.save)])

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        jobs = list((await s.scalars(select(Job).where(Job.title.like("CapJob %")))).all())
        job_row = await get_extraction_job(s, job_id)
        batches = await list_extraction_batches(s, job_id)
    assert len(jobs) == 2
    assert job_row.cap_reached is True
    assert job_row.warning_message and "limite" in job_row.warning_message.lower()
    cancelled = [b for b in batches if b.status == ExtractionBatchStatus.cancelled]
    assert cancelled
    assert any("não processado" in (b.warning_message or "").lower() or "nao processado" in (b.warning_message or "").lower() for b in cancelled)
    assert sum(1 for b in batches if b.status == ExtractionBatchStatus.ok) == 2


@pytest.mark.asyncio
async def test_discarded_items_reason_snippet_persisted(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(s, original_text="o", normalized_text="l1", batch_texts=["l1"], max_jobs=50)
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        return make_result(
            kept=[(make_candidate(title="Ok", contact_email="ok@e.com"), CandidateOutcome.save)],
            discarded=[{"reason": "sem contato válido", "snippet": "trecho sem contato"}],
        )

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        items = await list_extraction_discarded_items(s, job_id)
        job_row = await get_extraction_job(s, job_id)
    assert len(items) == 1
    assert items[0].reason == "sem contato válido"
    assert items[0].snippet == "trecho sem contato"
    assert job_row.discarded_count == 1


@pytest.mark.asyncio
async def test_retry_loads_persisted_merge_context(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(s, original_text="o", normalized_text="b1\n\nb2", batch_texts=["b1", "b2"], max_jobs=50)
        await s.commit()
        job_id = job.id

    seen_prev = []

    async def fake_extract(batch_text, settings, previous_candidate=None, **kwargs):
        seen_prev.append((batch_text, previous_candidate))
        if batch_text == "b1":
            return make_result(kept=[(make_candidate(title="Base", company="ACME", salary=None, benefits=None), CandidateOutcome.save)])
        raise RuntimeError("fail once")

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async def fake_extract_retry(batch_text, settings, previous_candidate=None, **kwargs):
        seen_prev.append((batch_text, previous_candidate))
        return make_result(kept=[(make_candidate(title="Complemento", company=None, salary="R$ 3.000"), CandidateOutcome.save)])

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract_retry)
    async with factory() as s:
        batches = await list_extraction_batches(s, job_id)
        await reset_failed_batch_for_retry(s, job_id, batches[1].id)
        await s.commit()
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    b2_calls = [p for p in seen_prev if p[0] == "b2"]
    assert len(b2_calls) >= 2
    assert b2_calls[-1][1] is not None
    assert b2_calls[-1][1].title == "Base"

@pytest.mark.asyncio
async def test_d14_complement_updates_previous_saved_job_without_duplicate(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="orig",
            normalized_text="b1\n\nb2",
            batch_texts=["b1", "b2"],
            max_jobs=50,
        )
        await s.commit()
        job_id = job.id

    unique_email = f"d14-merge-{job_id.hex[:8]}@e.com"

    async def fake_extract(batch_text, settings, **kwargs):
        if batch_text == "b1":
            return make_result(
                kept=[
                    (
                        make_candidate(
                            title="Operador D14 Merge",
                            company="ACME",
                            salary=None,
                            benefits=None,
                            contact_email=unique_email,
                            city="Americana",
                            source_snippet="Operador ACME Americana",
                        ),
                        CandidateOutcome.save,
                    )
                ]
            )
        return make_result(
            kept=[
                (
                    make_candidate(
                        title="Operador D14 Merge",
                        company=None,
                        salary="R$ 2.500",
                        benefits="VT e VR",
                        contact_email=unique_email,
                        city="Americana",
                        source_snippet="Mesma vaga acima ...",
                    ),
                    CandidateOutcome.save,
                )
            ],
            merge_previous_applied=True,
        )

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        jobs = list(
            (
                await s.scalars(
                    select(Job)
                    .where(Job.title == "Operador D14 Merge", Job.contact_email == unique_email)
                    .order_by(Job.created_at.asc())
                )
            ).all()
        )
        job_row = await get_extraction_job(s, job_id)
        batches = await list_extraction_batches(s, job_id)

    assert len(jobs) == 1
    saved_job = jobs[0]
    assert saved_job.company == "ACME"
    assert saved_job.salary == "R$ 2.500"
    assert "VT" in (saved_job.benefits or "")
    assert saved_job.title == "Operador D14 Merge"

    assert job_row.saved_pending == 1
    assert job_row.saved_needs_review == 0

    assert batches[0].status == ExtractionBatchStatus.ok
    assert batches[1].status == ExtractionBatchStatus.ok
    assert batches[1].saved_pending == 0
    assert batches[1].saved_needs_review == 0
    assert batches[1].last_candidate_context["job_id"] == str(saved_job.id)

@pytest.mark.asyncio
async def test_second_runner_cannot_take_over_active_lease(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="o",
            normalized_text="l1",
            batch_texts=["l1"],
            max_jobs=50,
        )
        job.runner_lease_token = "other"
        job.runner_lease_expires_at = datetime.now(timezone.utc) + timedelta(seconds=300)
        await s.commit()
        job_id = job.id

    called = {"n": 0}

    async def fake_extract(*args, **kwargs):
        called["n"] += 1
        return make_result()

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        batches = await list_extraction_batches(s, job_id)
        job_row = await get_extraction_job(s, job_id)

    assert called["n"] == 0
    assert batches[0].status == ExtractionBatchStatus.queued
    assert job_row.runner_lease_token == "other"


@pytest.mark.asyncio
async def test_unrecoverable_persist_failure_marks_batch_failed_and_stops(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="orig",
            normalized_text="l1\n\nl2",
            batch_texts=["l1", "l2"],
            max_jobs=50,
        )
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        return make_result(
            kept=[(make_candidate(title="VaiFalharPersist", contact_email="p@e.com"), CandidateOutcome.save)]
        )

    async def boom_bulk_create_pending(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    monkeypatch.setattr(runner_mod, "bulk_create_pending", boom_bulk_create_pending)

    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        batches = await list_extraction_batches(s, job_id)
        job_row = await get_extraction_job(s, job_id)
        jobs = list((await s.scalars(select(Job).where(Job.title == "VaiFalharPersist"))).all())

    assert batches[0].status == ExtractionBatchStatus.failed
    assert "Falha ao salvar resultado do lote" in (batches[0].error_message or "")
    assert batches[1].status == ExtractionBatchStatus.queued
    assert job_row.status in {ExtractionJobStatus.partial, ExtractionJobStatus.failed}
    assert jobs == []

@pytest.mark.asyncio
async def test_d14_missing_merge_target_falls_back_to_manual_review_without_crash(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="orig",
            normalized_text="b1\n\nb2",
            batch_texts=["b1", "b2"],
            max_jobs=50,
        )
        await s.commit()
        job_id = job.id

    async def fake_get_last_merge_context(session, *, job_id, before_batch_index):
        return {
            "title": "Base D14",
            "company": "ACME",
            "city": "Americana",
            "source_snippet": "Base snippet",
            "raw_city": "Americana",
        }

    async def fake_extract(batch_text, settings, **kwargs):
        if batch_text == "b1":
            return make_result(
                kept=[(
                    make_candidate(
                        title="Base D14",
                        company="ACME",
                        contact_email="d14-missing-target@e.com",
                        salary=None,
                        benefits=None,
                        source_snippet="Base D14 Americana",
                    ),
                    CandidateOutcome.save,
                )]
            )
        return make_result(
            kept=[(
                make_candidate(
                    title="Base D14",
                    company=None,
                    contact_email="d14-missing-target@e.com",
                    salary="R$ 2.500",
                    benefits="VT",
                    source_snippet="Mesma vaga acima",
                ),
                CandidateOutcome.save,
            )],
            merge_previous_applied=True,
        )

    monkeypatch.setattr(runner_mod, "get_last_merge_context", fake_get_last_merge_context)
    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        jobs = list(
            (
                await s.scalars(
                    select(Job)
                    .where(Job.title == "Base D14", Job.contact_email == "d14-missing-target@e.com")
                    .order_by(Job.created_at.asc(), Job.id.asc())
                )
            ).all()
        )
        job_row = await get_extraction_job(s, job_id)
        batches = await list_extraction_batches(s, job_id)

    assert len(jobs) == 2
    fallback_row = next(j for j in jobs if j.salary == "R$ 2.500")
    assert fallback_row.status == JobStatus.needs_review
    assert job_row.status != ExtractionJobStatus.running
    assert batches[1].status == ExtractionBatchStatus.ok
    assert "alvo anterior nao foi localizado" in (batches[1].warning_message or "").lower()


@pytest.mark.asyncio
async def test_d14_merge_target_not_found_falls_back_to_manual_review_without_crash(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="orig",
            normalized_text="b1\n\nb2",
            batch_texts=["b1", "b2"],
            max_jobs=50,
        )
        await s.commit()
        job_id = job.id

    missing_target_id = str(uuid.uuid4())

    async def fake_get_last_merge_context(session, *, job_id, before_batch_index):
        return {
            "job_id": missing_target_id,
            "title": "Base D14",
            "company": "ACME",
            "city": "Americana",
            "source_snippet": "Base snippet",
            "raw_city": "Americana",
        }

    async def fake_apply_complement_merge(session, target_job_id, candidate):
        return None

    async def fake_extract(batch_text, settings, **kwargs):
        if batch_text == "b1":
            return make_result(
                kept=[(
                    make_candidate(
                        title="Base D14",
                        company="ACME",
                        contact_email="d14-target-missing-row@e.com",
                        salary=None,
                        benefits=None,
                        source_snippet="Base D14 Americana",
                    ),
                    CandidateOutcome.save,
                )]
            )
        return make_result(
            kept=[(
                make_candidate(
                    title="Base D14",
                    company=None,
                    contact_email="d14-target-missing-row@e.com",
                    salary="R$ 2.500",
                    benefits="VT",
                    source_snippet="Mesma vaga acima",
                ),
                CandidateOutcome.save,
            )],
            merge_previous_applied=True,
        )

    monkeypatch.setattr(runner_mod, "get_last_merge_context", fake_get_last_merge_context)
    monkeypatch.setattr(runner_mod, "apply_complement_merge", fake_apply_complement_merge)
    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        jobs = list(
            (
                await s.scalars(
                    select(Job)
                    .where(Job.title == "Base D14", Job.contact_email == "d14-target-missing-row@e.com")
                    .order_by(Job.created_at.asc(), Job.id.asc())
                )
            ).all()
        )
        job_row = await get_extraction_job(s, job_id)
        batches = await list_extraction_batches(s, job_id)

    assert len(jobs) == 2
    fallback_row = next(j for j in jobs if j.salary == "R$ 2.500")
    assert fallback_row.status == JobStatus.needs_review
    assert batches[1].status == ExtractionBatchStatus.ok
    assert batches[1].saved_needs_review == 1
    assert batches[1].saved_pending == 0
    assert job_row.status != ExtractionJobStatus.running

@pytest.mark.asyncio
async def test_d14_merge_does_not_overwrite_existing_nonempty_fields(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="orig",
            normalized_text="b1\n\nb2",
            batch_texts=["b1", "b2"],
            max_jobs=50,
        )
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        if batch_text == "b1":
            return make_result(
                kept=[(
                    make_candidate(
                        title="Operador D14 Guard",
                        company="ACME",
                        salary="R$ 2.000",
                        benefits=None,
                        contact_email="d14-guard@e.com",
                        city="Americana",
                        source_snippet="Operador ACME Americana",
                    ),
                    CandidateOutcome.save,
                )]
            )
        return make_result(
            kept=[(
                make_candidate(
                    title="Operador D14 Guard",
                    company="OUTRA EMPRESA",
                    salary="R$ 9.999",
                    benefits="VR",
                    contact_email="d14-guard@e.com",
                    city="Americana",
                    source_snippet="Mesma vaga acima ...",
                ),
                CandidateOutcome.save,
            )],
            merge_previous_applied=True,
        )

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        jobs = list(
            (
                await s.scalars(
                    select(Job)
                    .where(Job.title == "Operador D14 Guard", Job.contact_email == "d14-guard@e.com")
                    .order_by(Job.created_at.asc(), Job.id.asc())
                )
            ).all()
        )

    assert len(jobs) == 1
    saved_job = jobs[0]
    assert saved_job.company == "ACME"
    assert saved_job.salary == "R$ 2.000"
    assert saved_job.benefits == "VR"
    assert saved_job.title == "Operador D14 Guard"


@pytest.mark.asyncio
async def test_zero_valid_jobs_batch_ok_with_alert_and_no_invented_rows(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="texto com vaga sem contato",
            normalized_text="lote-sem-contato",
            batch_texts=["lote-sem-contato"],
            max_jobs=50,
        )
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        return make_result(
            kept=[],
            discarded=[{"reason": "sem contato válido", "snippet": "trecho sem contato"}],
            warning_message="Nenhuma vaga válida identificada neste lote. Confira os motivos dos descartes e o texto original.",
            detected_count=1,
            extracted_count=1,
        )

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        batches = await list_extraction_batches(s, job_id)
        job_row = await get_extraction_job(s, job_id)
        jobs = list((await s.scalars(select(Job))).all())
        discarded_items = await list_extraction_discarded_items(s, job_id)

    assert len(batches) == 1
    batch = batches[0]
    assert batch.status == ExtractionBatchStatus.ok
    assert batch.saved_pending == 0
    assert batch.saved_needs_review == 0
    assert batch.discarded_count == 1
    assert batch.warning_message and "Nenhuma vaga válida identificada" in batch.warning_message
    assert job_row.warning_message and "Nenhuma vaga válida identificada" in job_row.warning_message
    assert jobs == []
    assert len(discarded_items) == 1
    assert discarded_items[0].reason == "sem contato válido"


@pytest.mark.asyncio
async def test_invalid_schema_batch_failure_preserves_previous_batch(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod
    from app.services.extraction.client import ExtractionAPIError

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="orig",
            normalized_text="l1\n\nl2",
            batch_texts=["l1", "l2"],
            max_jobs=50,
        )
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        if batch_text == "l1":
            return make_result(
                kept=[(make_candidate(title="Vaga OK L1", contact_email="okl1@e.com"), CandidateOutcome.save)]
            )
        raise ExtractionAPIError("Resposta do LLM inválida mesmo após correção.", model="openai/gpt-oss-20b")

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        batches = await list_extraction_batches(s, job_id)
        job_row = await get_extraction_job(s, job_id)
        jobs = list((await s.scalars(select(Job).where(Job.title == "Vaga OK L1"))).all())

    assert [b.status for b in batches] == [ExtractionBatchStatus.ok, ExtractionBatchStatus.failed]
    assert len(jobs) == 1
    assert job_row.saved_pending == 1
    assert batches[1].error_message and "inválida mesmo após correção" in batches[1].error_message
    assert job_row.status == ExtractionJobStatus.partial


@pytest.mark.asyncio
async def test_db_duplicate_marks_needs_review_with_evidence_not_discarded(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s, original_text="orig", normalized_text="l1", batch_texts=["l1"], max_jobs=50
        )
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        return make_result(
            kept=[(make_candidate(title="Vaga Dup", contact_email="dup@e.com"), CandidateOutcome.save, [], [])]
        )

    async def fake_find_duplicate_candidate(session, *, candidate, lookback_days=30, now=None):
        return {
            "kind": "duplicate",
            "duplicate_type": "exact",
            "score": 1.0,
            "matched_fields": ["title", "city", "contact_email"],
            "reason": "Duplicata exata: mesmo t?tulo, mesma cidade e mesmo contato j? existente.",
            "candidates": [{"job_id": str(uuid.uuid4()), "status": "published", "title": "Vaga Dup", "company": None, "city": "Americana", "created_at": None, "public_url": "/job/x"}],
        }

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    monkeypatch.setattr(runner_mod, "find_duplicate_candidate", fake_find_duplicate_candidate)

    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        jobs = list((await s.scalars(select(Job).where(Job.title == "Vaga Dup"))).all())
        batches = await list_extraction_batches(s, job_id)
        discarded = await list_extraction_discarded_items(s, job_id)
        job_row = await get_extraction_job(s, job_id)

    assert len(jobs) == 1
    saved = jobs[0]
    assert saved.status == JobStatus.needs_review
    assert saved.review_evidence is not None
    assert saved.review_evidence["duplicate"]["duplicate_type"] == "exact"
    assert any("Duplicata exata" in r for r in saved.review_evidence.get("reasons", []))
    assert discarded == []
    assert batches[0].duplicate_flagged_count == 1
    assert job_row.duplicate_flagged_count == 1
    assert job_row.saved_needs_review == 1
    assert job_row.saved_pending == 0


@pytest.mark.asyncio
async def test_non_duplicate_needs_review_persists_reasons_and_missing_fields(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s, original_text="orig", normalized_text="l1", batch_texts=["l1"], max_jobs=50
        )
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        return make_result(
            kept=[(
                make_candidate(title="Vaga Remota", city="Remoto", raw_city="Remoto", contact_email="r@e.com"),
                CandidateOutcome.save_needs_review,
                ["cidade 'Remoto' fora da cobertura regional atual (cidades suportadas: Americana, Nova Odessa, Santa B?rbara d'Oeste, Sumar?)"],
                ["city"],
            )]
        )

    async def fake_find_duplicate_candidate(session, *, candidate, lookback_days=30, now=None):
        return None

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    monkeypatch.setattr(runner_mod, "find_duplicate_candidate", fake_find_duplicate_candidate)

    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        jobs = list((await s.scalars(select(Job).where(Job.title == "Vaga Remota"))).all())
        batches = await list_extraction_batches(s, job_id)
        discarded = await list_extraction_discarded_items(s, job_id)

    assert len(jobs) == 1
    saved = jobs[0]
    assert saved.status == JobStatus.needs_review
    assert saved.review_evidence is not None
    assert saved.review_evidence.get("duplicate") is None
    assert any("Remoto" in r for r in saved.review_evidence.get("reasons", []))
    assert "city" in (saved.review_evidence.get("missing_fields") or [])
    assert discarded == []
    assert batches[0].duplicate_flagged_count == 0


@pytest.mark.asyncio
async def test_duplicate_and_extractor_needs_review_merge_reasons(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s, original_text="orig", normalized_text="l1", batch_texts=["l1"], max_jobs=50
        )
        await s.commit()
        job_id = job.id

    async def fake_extract(batch_text, settings, **kwargs):
        return make_result(
            kept=[(
                make_candidate(title="Vaga Ambigua", contact_email="a@e.com"),
                CandidateOutcome.save_needs_review,
                ["sal?rio amb?guo; revis?o manual necess?ria"],
                ["salary"],
            )]
        )

    async def fake_find_duplicate_candidate(session, *, candidate, lookback_days=30, now=None):
        return {
            "kind": "duplicate",
            "duplicate_type": "possible",
            "score": 0.82,
            "matched_fields": ["contact_email", "city", "title_similar"],
            "reason": "Poss?vel duplicata: mesmo e-mail, mesma cidade, t?tulo muito parecido.",
            "candidates": [{"job_id": str(uuid.uuid4()), "status": "pending", "title": "Vaga Ambigua 2", "company": None, "city": "Americana", "created_at": None, "public_url": None}],
        }

    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    monkeypatch.setattr(runner_mod, "find_duplicate_candidate", fake_find_duplicate_candidate)

    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        saved = (await s.scalars(select(Job).where(Job.title == "Vaga Ambigua"))).one()

    reasons = saved.review_evidence.get("reasons", [])
    assert any("sal?rio amb?guo" in r for r in reasons)
    assert any("Poss?vel duplicata" in r for r in reasons)
    # deduped/stable: no exact duplicates
    assert len(reasons) == len(list(dict.fromkeys(reasons)))
    assert "salary" in (saved.review_evidence.get("missing_fields") or [])
    assert saved.review_evidence["duplicate"]["duplicate_type"] == "possible"


@pytest.mark.asyncio
async def test_merge_missing_target_preserves_manual_link_reason_when_duplicate_detected(db_session, engine, monkeypatch):
    from app.services.extraction.job_runner import run_extraction_job
    import app.services.extraction.job_runner as runner_mod

    factory = await _factory(engine)
    monkeypatch.setattr(runner_mod, "async_session_factory", factory)
    settings = make_settings()

    async with factory() as s:
        job = await create_extraction_job_with_batches(
            s,
            original_text="orig",
            normalized_text="b1\n\nb2",
            batch_texts=["b1", "b2"],
            max_jobs=50,
        )
        await s.commit()
        job_id = job.id

    async def fake_get_last_merge_context(session, *, job_id, before_batch_index):
        return {
            "title": "Base D14",
            "company": "ACME",
            "city": "Americana",
            "source_snippet": "Base snippet",
            "raw_city": "Americana",
        }

    async def fake_find_duplicate_candidate(session, *, candidate, lookback_days=30, now=None):
        return {
            "kind": "duplicate",
            "duplicate_type": "possible",
            "score": 0.82,
            "matched_fields": ["contact_email", "city", "title_similar"],
            "reason": "Possível duplicata: mesmo e-mail, mesma cidade, título muito parecido.",
            "candidates": [{
                "job_id": str(uuid.uuid4()),
                "status": "pending",
                "title": "Base D14 existente",
                "company": "ACME",
                "city": "Americana",
                "created_at": None,
                "public_url": None,
            }],
        }

    async def fake_extract(batch_text, settings, **kwargs):
        if batch_text == "b1":
            return make_result(
                kept=[(
                    make_candidate(
                        title="Base D14",
                        company="ACME",
                        contact_email="d14-merge-dup@e.com",
                        salary=None,
                        benefits=None,
                        source_snippet="Base D14 Americana",
                    ),
                    CandidateOutcome.save,
                )]
            )
        return make_result(
            kept=[(
                make_candidate(
                    title="Base D14",
                    company=None,
                    contact_email="d14-merge-dup@e.com",
                    salary="R$ 2.500",
                    benefits="VT",
                    source_snippet="Mesma vaga acima",
                ),
                CandidateOutcome.save,
            )],
            merge_previous_applied=True,
        )

    monkeypatch.setattr(runner_mod, "get_last_merge_context", fake_get_last_merge_context)
    monkeypatch.setattr(runner_mod, "find_duplicate_candidate", fake_find_duplicate_candidate)
    monkeypatch.setattr(runner_mod, "extract_single_batch", fake_extract)
    await run_extraction_job(job_id, settings=settings, sleep=lambda *_: asyncio.sleep(0))

    async with factory() as s:
        jobs = list(
            (
                await s.scalars(
                    select(Job)
                    .where(Job.title == "Base D14", Job.contact_email == "d14-merge-dup@e.com")
                    .order_by(Job.created_at.asc(), Job.id.asc())
                )
            ).all()
        )
        batches = await list_extraction_batches(s, job_id)

    assert len(jobs) == 2
    fallback_row = next(j for j in jobs if j.salary == "R$ 2.500")
    assert fallback_row.status == JobStatus.needs_review
    assert fallback_row.review_evidence is not None
    assert fallback_row.review_evidence.get("duplicate") is not None
    reasons = fallback_row.review_evidence.get("reasons", [])
    assert any("alvo anterior" in r.lower() or "não foi localizado" in r.lower() for r in reasons)
    assert any("duplicata" in r.lower() for r in reasons)
    assert batches[1].status == ExtractionBatchStatus.ok
