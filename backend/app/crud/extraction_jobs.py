"""CRUD/state transitions for extraction jobs and batches.

All mutating functions are flush-only (caller owns transaction/commit) unless
explicitly noted.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import Select, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.extraction_job import (
    ExtractionBatchStatus,
    ExtractionDiscardedItem,
    ExtractionJob,
    ExtractionJobBatch,
    ExtractionJobStatus,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _batch_offsets(normalized_text: str, batch_texts: list[str]) -> list[tuple[int, int]]:
    """Compute contiguous offsets by walking normalized_text slices in order."""
    offsets: list[tuple[int, int]] = []
    cursor = 0
    for chunk in batch_texts:
        if not chunk:
            offsets.append((cursor, cursor))
            continue
        idx = normalized_text.find(chunk, cursor)
        if idx < 0:
            # fallback: try from start (should not happen for real slices)
            idx = normalized_text.find(chunk)
        if idx < 0:
            # last resort: point offset at cursor without failing creation
            idx = min(cursor, len(normalized_text))
            end = idx
        else:
            end = idx + len(chunk)
            cursor = end
        offsets.append((idx, end))
    return offsets


async def create_extraction_job_with_batches(
    session: AsyncSession,
    *,
    original_text: str,
    normalized_text: str,
    batch_texts: list[str],
    max_jobs: int,
) -> ExtractionJob:
    now = _now()
    job = ExtractionJob(
        original_text=original_text,
        normalized_text=normalized_text,
        status=ExtractionJobStatus.queued,
        cancel_requested=False,
        total_batches=len(batch_texts),
        completed_batches=0,
        failed_batches=0,
        saved_pending=0,
        saved_needs_review=0,
        discarded_count=0,
        cap_reached=False,
        max_jobs=max_jobs,
        chunks=len(batch_texts),
        model_used=None,
        error_message=None,
        warning_message=None,
        created_at=now,
        updated_at=now,
    )
    session.add(job)
    await session.flush()

    for batch_index, ((start, end), batch_text) in enumerate(
        zip(_batch_offsets(normalized_text, batch_texts), batch_texts)
    ):
        session.add(
            ExtractionJobBatch(
                job_id=job.id,
                batch_index=batch_index,
                status=ExtractionBatchStatus.queued,
                start_offset=start,
                end_offset=end,
                input_text=batch_text,
                attempt_count=0,
                saved_pending=0,
                saved_needs_review=0,
                discarded_count=0,
                cap_reached=False,
                detected_count=None,
                extracted_count=0,
                truncated=False,
                divergent=False,
                model_used=None,
                error_message=None,
                warning_message=None,
                last_candidate_context=None,
                created_at=now,
                updated_at=now,
            )
        )
    await session.flush()
    return job


async def get_extraction_job(session: AsyncSession, job_id: uuid.UUID) -> ExtractionJob | None:
    return await session.scalar(select(ExtractionJob).where(ExtractionJob.id == job_id))


async def list_extraction_batches(
    session: AsyncSession, job_id: uuid.UUID
) -> list[ExtractionJobBatch]:
    result = await session.scalars(
        select(ExtractionJobBatch)
        .where(ExtractionJobBatch.job_id == job_id)
        .order_by(ExtractionJobBatch.batch_index.asc())
    )
    return list(result.all())


async def list_extraction_discarded_items(
    session: AsyncSession, job_id: uuid.UUID
) -> list[ExtractionDiscardedItem]:
    result = await session.scalars(
        select(ExtractionDiscardedItem)
        .where(ExtractionDiscardedItem.job_id == job_id)
        .order_by(ExtractionDiscardedItem.batch_index.asc(), ExtractionDiscardedItem.created_at.asc())
    )
    return list(result.all())


async def replace_batch_discarded_items(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    batch_id: uuid.UUID,
    batch_index: int,
    items: list[dict[str, Any]],
) -> None:
    await session.execute(
        delete(ExtractionDiscardedItem).where(ExtractionDiscardedItem.batch_id == batch_id)
    )
    now = _now()
    for item in items:
        reason = str(item.get("reason") or "").strip()
        snippet = str(item.get("snippet") or "").strip()
        if not reason and not snippet:
            continue
        session.add(
            ExtractionDiscardedItem(
                job_id=job_id,
                batch_id=batch_id,
                batch_index=batch_index,
                reason=reason or "Item descartado",
                snippet=snippet,
                created_at=now,
            )
        )
    await session.flush()


async def recompute_job_aggregates(session: AsyncSession, job_id: uuid.UUID) -> ExtractionJob | None:
    job = await get_extraction_job(session, job_id)
    if job is None:
        return None
    batches = await list_extraction_batches(session, job_id)
    job.total_batches = len(batches)
    job.completed_batches = sum(1 for b in batches if b.status == ExtractionBatchStatus.ok)
    job.failed_batches = sum(1 for b in batches if b.status == ExtractionBatchStatus.failed)
    job.saved_pending = sum(int(b.saved_pending or 0) for b in batches)
    job.saved_needs_review = sum(int(b.saved_needs_review or 0) for b in batches)
    job.discarded_count = sum(int(b.discarded_count or 0) for b in batches)
    job.duplicate_flagged_count = sum(int(b.duplicate_flagged_count or 0) for b in batches)
    job.chunks = len(batches)
    job.cap_reached = any(bool(b.cap_reached) for b in batches)
    job.warning_message = next((b.warning_message for b in batches if b.warning_message), None)
    # model_used: last known model from ok/running batches
    model = next((b.model_used for b in reversed(batches) if b.model_used), None)
    if model:
        job.model_used = model
    job.updated_at = _now()
    await session.flush()
    return job


def _has_running_or_queued(batches: list[ExtractionJobBatch]) -> bool:
    return any(b.status in {ExtractionBatchStatus.running, ExtractionBatchStatus.queued} for b in batches)


async def finalize_extraction_job(session: AsyncSession, job_id: uuid.UUID) -> ExtractionJob | None:
    job = await recompute_job_aggregates(session, job_id)
    if job is None:
        return None
    batches = await list_extraction_batches(session, job_id)
    now = _now()
    has_running = any(b.status == ExtractionBatchStatus.running for b in batches)
    has_queued = any(b.status == ExtractionBatchStatus.queued for b in batches)
    has_ok = any(b.status == ExtractionBatchStatus.ok for b in batches)
    has_failed = any(b.status == ExtractionBatchStatus.failed for b in batches)
    has_cancelled = any(b.status == ExtractionBatchStatus.cancelled for b in batches)

    if has_running:
        job.status = ExtractionJobStatus.running
        if job.started_at is None:
            job.started_at = now
        job.finished_at = None
    elif job.cancel_requested and not has_queued:
        job.status = ExtractionJobStatus.cancelled if not has_ok else ExtractionJobStatus.partial
        if job.started_at is None and (has_ok or has_failed or has_cancelled):
            job.started_at = now
        job.finished_at = now
    elif has_queued:
        job.status = ExtractionJobStatus.queued if not (has_ok or has_failed or has_cancelled) else ExtractionJobStatus.running
        if job.status == ExtractionJobStatus.running and job.started_at is None:
            job.started_at = now
        job.finished_at = None
    elif has_ok and (has_failed or has_cancelled):
        job.status = ExtractionJobStatus.partial
        job.finished_at = now
    elif has_ok:
        job.status = ExtractionJobStatus.completed
        job.finished_at = now
    elif has_failed:
        job.status = ExtractionJobStatus.failed
        job.finished_at = now
    elif has_cancelled:
        job.status = ExtractionJobStatus.cancelled
        job.finished_at = now
    else:
        job.status = ExtractionJobStatus.queued
        job.finished_at = None

    if job.error_message and job.status in {ExtractionJobStatus.completed, ExtractionJobStatus.partial, ExtractionJobStatus.cancelled}:
        # keep batch errors; job-level error only for fully failed/no-ok cases
        if job.status != ExtractionJobStatus.failed:
            pass
    if job.status == ExtractionJobStatus.failed:
        # pick a representative batch error
        job.error_message = next((b.error_message for b in batches if b.error_message), job.error_message)
    elif job.status in {ExtractionJobStatus.completed, ExtractionJobStatus.queued, ExtractionJobStatus.running}:
        if not has_failed:
            job.error_message = None

    job.updated_at = now
    await session.flush()
    return job

async def mark_remaining_queued_batches_cancelled_for_cap(
    session: AsyncSession,
    job_id: uuid.UUID,
    *,
    max_jobs: int,
) -> int:
    now = _now()
    msg = (
        f"Lote não processado: limite de {max_jobs} vagas por extração atingido. "
        "As vagas até o limite foram mantidas e o texto original foi preservado. "
        "Divida o texto restante em uma nova extração ou ajuste EXTRACT_MAX_JOBS."
    )
    result = await session.execute(
        update(ExtractionJobBatch)
        .where(
            ExtractionJobBatch.job_id == job_id,
            ExtractionJobBatch.status == ExtractionBatchStatus.queued,
        )
        .values(
            status=ExtractionBatchStatus.cancelled,
            cap_reached=True,
            warning_message=msg,
            error_message=msg,
            finished_at=now,
            updated_at=now,
        )
    )
    await session.flush()
    return int(result.rowcount or 0)


async def request_cancel(session: AsyncSession, job_id: uuid.UUID) -> ExtractionJob | None:
    job = await get_extraction_job(session, job_id)
    if job is None:
        return None
    now = _now()
    job.cancel_requested = True
    job.updated_at = now
    # If no running batch, cancel queued ones now; if running, runner/claim will honor.
    has_running = await session.scalar(
        select(func.count())
        .select_from(ExtractionJobBatch)
        .where(
            ExtractionJobBatch.job_id == job_id,
            ExtractionJobBatch.status == ExtractionBatchStatus.running,
        )
    )
    if int(has_running or 0) == 0:
        await session.execute(
            update(ExtractionJobBatch)
            .where(
                ExtractionJobBatch.job_id == job_id,
                ExtractionJobBatch.status == ExtractionBatchStatus.queued,
            )
            .values(
                status=ExtractionBatchStatus.cancelled,
                error_message="Extração cancelada pelo administrador.",
                finished_at=now,
                updated_at=now,
            )
        )
        await finalize_extraction_job(session, job_id)
    else:
        await session.flush()
    return job


async def claim_next_batch(session: AsyncSession, job_id: uuid.UUID) -> ExtractionJobBatch | None:
    job = await get_extraction_job(session, job_id)
    if job is None:
        return None
    now = _now()

    if job.cancel_requested:
        await session.execute(
            update(ExtractionJobBatch)
            .where(
                ExtractionJobBatch.job_id == job_id,
                ExtractionJobBatch.status == ExtractionBatchStatus.queued,
            )
            .values(
                status=ExtractionBatchStatus.cancelled,
                error_message="Extração cancelada pelo administrador.",
                finished_at=now,
                updated_at=now,
            )
        )
        await recompute_job_aggregates(session, job_id)
        await finalize_extraction_job(session, job_id)
        return None

    # pick next queued batch
    candidate = await session.scalar(
        select(ExtractionJobBatch)
        .where(
            ExtractionJobBatch.job_id == job_id,
            ExtractionJobBatch.status == ExtractionBatchStatus.queued,
        )
        .order_by(ExtractionJobBatch.batch_index.asc())
        .limit(1)
    )
    if candidate is None:
        await finalize_extraction_job(session, job_id)
        return None

    # atomic conditional claim (duplicate-runner safe)
    result = await session.execute(
        update(ExtractionJobBatch)
        .where(
            ExtractionJobBatch.id == candidate.id,
            ExtractionJobBatch.status == ExtractionBatchStatus.queued,
        )
        .values(
            status=ExtractionBatchStatus.running,
            attempt_count=ExtractionJobBatch.attempt_count + 1,
            started_at=now,
            updated_at=now,
            error_message=None,
        )
    )
    if int(result.rowcount or 0) != 1:
        await session.flush()
        return None

    job.status = ExtractionJobStatus.running
    if job.started_at is None:
        job.started_at = now
    job.updated_at = now
    job.finished_at = None
    await session.flush()

    claimed = await session.scalar(select(ExtractionJobBatch).where(ExtractionJobBatch.id == candidate.id))
    return claimed


async def mark_batch_ok(
    session: AsyncSession,
    job_id: uuid.UUID,
    batch_id: uuid.UUID,
    *,
    counters: dict[str, Any] | None = None,
    model_used: str | None = None,
    truncated: bool = False,
    divergent: bool = False,
    detected_count: int | None = None,
    extracted_count: int = 0,
    discarded_count: int = 0,
    duplicate_flagged_count: int = 0,
    saved_pending: int = 0,
    saved_needs_review: int = 0,
    cap_reached: bool = False,
    warning_message: str | None = None,
    last_candidate_context: dict | None = None,
) -> ExtractionJobBatch | None:
    if counters:
        saved_pending = int(counters.get("saved_pending", saved_pending))
        saved_needs_review = int(counters.get("saved_needs_review", saved_needs_review))
        discarded_count = int(counters.get("discarded_count", discarded_count))
        duplicate_flagged_count = int(counters.get("duplicate_flagged_count", duplicate_flagged_count))
        extracted_count = int(counters.get("extracted_count", extracted_count))
        detected_count = counters.get("detected_count", detected_count)
        truncated = bool(counters.get("truncated", truncated))
        divergent = bool(counters.get("divergent", divergent))
        model_used = counters.get("model_used", model_used)
        cap_reached = bool(counters.get("cap_reached", cap_reached))
        warning_message = counters.get("warning_message", warning_message)
        last_candidate_context = counters.get("last_candidate_context", last_candidate_context)

    batch = await session.scalar(select(ExtractionJobBatch).where(ExtractionJobBatch.id == batch_id))
    if batch is None:
        return None
    now = _now()
    batch.status = ExtractionBatchStatus.ok
    batch.saved_pending = saved_pending
    batch.saved_needs_review = saved_needs_review
    batch.discarded_count = discarded_count
    batch.duplicate_flagged_count = duplicate_flagged_count
    batch.extracted_count = extracted_count
    batch.detected_count = detected_count
    batch.truncated = truncated
    batch.divergent = divergent
    batch.model_used = model_used
    batch.cap_reached = cap_reached
    batch.warning_message = warning_message
    batch.error_message = None
    batch.last_candidate_context = last_candidate_context
    batch.finished_at = now
    batch.updated_at = now
    await session.flush()
    await recompute_job_aggregates(session, job_id)
    return batch


async def mark_batch_failed(
    session: AsyncSession,
    job_id: uuid.UUID,
    batch_id: uuid.UUID,
    *,
    error_message_ptbr: str,
    cap_reached: bool = False,
    warning_message: str | None = None,
) -> ExtractionJobBatch | None:
    batch = await session.scalar(select(ExtractionJobBatch).where(ExtractionJobBatch.id == batch_id))
    if batch is None:
        return None
    now = _now()
    batch.status = ExtractionBatchStatus.failed
    batch.error_message = error_message_ptbr
    batch.warning_message = warning_message
    batch.cap_reached = cap_reached
    batch.finished_at = now
    batch.updated_at = now
    await session.flush()
    await recompute_job_aggregates(session, job_id)
    return batch


async def get_last_merge_context(
    session: AsyncSession,
    job_id: uuid.UUID,
    *,
    before_batch_index: int,
) -> dict | None:
    stmt = (
        select(ExtractionJobBatch.last_candidate_context)
        .where(
            ExtractionJobBatch.job_id == job_id,
            ExtractionJobBatch.status == ExtractionBatchStatus.ok,
            ExtractionJobBatch.batch_index < before_batch_index,
            ExtractionJobBatch.last_candidate_context.is_not(None),
        )
        .order_by(ExtractionJobBatch.batch_index.desc())
        .limit(1)
    )
    return await session.scalar(stmt)


def _lease_active(job: ExtractionJob | None, now: datetime) -> bool:
    if job is None:
        return False
    return bool(
        job.runner_lease_token
        and job.runner_lease_expires_at
        and job.runner_lease_expires_at > now
    )


async def try_acquire_runner_lease(
    session: AsyncSession,
    job_id: uuid.UUID,
    *,
    token: str,
    lease_seconds: int,
    now: datetime | None = None,
) -> bool:
    now = now or _now()
    expires_at = now + timedelta(seconds=max(30, int(lease_seconds)))
    result = await session.execute(
        update(ExtractionJob)
        .where(
            ExtractionJob.id == job_id,
            (
                (ExtractionJob.runner_lease_expires_at.is_(None))
                | (ExtractionJob.runner_lease_expires_at <= now)
                | (ExtractionJob.runner_lease_token.is_(None))
                | (ExtractionJob.runner_lease_token == token)
            ),
        )
        .values(
            runner_lease_token=token,
            runner_lease_expires_at=expires_at,
            updated_at=now,
        )
    )
    await session.flush()
    return int(result.rowcount or 0) == 1


async def renew_runner_lease(
    session: AsyncSession,
    job_id: uuid.UUID,
    *,
    token: str,
    lease_seconds: int,
    now: datetime | None = None,
) -> bool:
    now = now or _now()
    expires_at = now + timedelta(seconds=max(30, int(lease_seconds)))
    result = await session.execute(
        update(ExtractionJob)
        .where(
            ExtractionJob.id == job_id,
            ExtractionJob.runner_lease_token == token,
        )
        .values(
            runner_lease_expires_at=expires_at,
            updated_at=now,
        )
    )
    await session.flush()
    return int(result.rowcount or 0) == 1


async def release_runner_lease(
    session: AsyncSession,
    job_id: uuid.UUID,
    *,
    token: str,
) -> None:
    now = _now()
    await session.execute(
        update(ExtractionJob)
        .where(
            ExtractionJob.id == job_id,
            ExtractionJob.runner_lease_token == token,
        )
        .values(
            runner_lease_token=None,
            runner_lease_expires_at=None,
            updated_at=now,
        )
    )
    await session.flush()


async def reclaim_stale_running(
    session: AsyncSession,
    job_id: uuid.UUID,
    *,
    stale_seconds: int,
    now: datetime | None = None,
) -> bool:
    now = now or _now()
    threshold = now - timedelta(seconds=max(1, int(stale_seconds)))
    job = await get_extraction_job(session, job_id)
    if job is None:
        return False

    batches = await list_extraction_batches(session, job_id)
    stale_batches = [
        b
        for b in batches
        if b.status == ExtractionBatchStatus.running
        and (b.started_at is None or b.started_at <= threshold)
    ]
    if not stale_batches:
        # also finalize if job is oddly stuck with no running batches but status running
        if job.status == ExtractionJobStatus.running and not any(b.status == ExtractionBatchStatus.running for b in batches):
            await finalize_extraction_job(session, job_id)
            return True
        return False

    for batch in stale_batches:
        batch.status = ExtractionBatchStatus.failed
        batch.error_message = "Processamento interrompido; reprocesse o lote."
        batch.finished_at = now
        batch.updated_at = now
    job.updated_at = now
    await session.flush()
    await recompute_job_aggregates(session, job_id)
    await finalize_extraction_job(session, job_id)
    return True


async def reset_failed_batch_for_retry(
    session: AsyncSession,
    job_id: uuid.UUID,
    batch_id: uuid.UUID,
) -> ExtractionJobBatch | None:
    job = await get_extraction_job(session, job_id)
    batch = await session.scalar(
        select(ExtractionJobBatch).where(
            ExtractionJobBatch.id == batch_id,
            ExtractionJobBatch.job_id == job_id,
        )
    )
    if job is None or batch is None:
        return None
    if job.cancel_requested:
        raise ValueError("Extração cancelada; não é possível reprocessar lotes.")
    if batch.status != ExtractionBatchStatus.failed:
        raise ValueError("Apenas lotes com falha podem ser reprocessados.")

    now = _now()
    batch.status = ExtractionBatchStatus.queued
    batch.error_message = None
    batch.warning_message = None
    batch.cap_reached = False
    batch.started_at = None
    batch.finished_at = None
    # attempt_count keeps history (do NOT decrement)
    batch.saved_pending = 0
    batch.saved_needs_review = 0
    batch.discarded_count = 0
    batch.duplicate_flagged_count = 0
    batch.extracted_count = 0
    batch.detected_count = None
    batch.truncated = False
    batch.divergent = False
    batch.model_used = None
    batch.last_candidate_context = None
    batch.updated_at = now
    await session.flush()

    await replace_batch_discarded_items(session, job_id=job_id, batch_id=batch_id, batch_index=batch.batch_index, items=[])
    await recompute_job_aggregates(session, job_id)
    job.status = ExtractionJobStatus.queued
    job.finished_at = None
    job.updated_at = now
    if job.started_at is None:
        job.started_at = now
    await session.flush()
    return batch
