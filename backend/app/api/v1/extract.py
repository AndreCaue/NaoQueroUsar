"""Admin extraction endpoints (async job contract).

POST /admin/extract is a path-compatibility alias to POST /admin/extractions.
The response is ExtractionJobResponse (async job payload) — this is an intentional
replacement for the legacy synchronous ExtractSummaryResponse contract.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.crud.extraction_jobs import (
    create_extraction_job_with_batches,
    get_extraction_job,
    list_extraction_batches,
    list_extraction_discarded_items,
    reclaim_stale_running,
    request_cancel,
    reset_failed_batch_for_retry,
)
from app.db.session import get_session
from app.deps import require_admin
from app.models.extraction_job import ExtractionBatchStatus
from app.schemas.extract import (
    ALERT_CAP_REACHED,
    ExtractRequest,
    ExtractionBatchResponse,
    ExtractionDiscardedItemResponse,
    ExtractionJobResponse,
)
from app.services.extraction.blocklist import strip_blocked_terms
from app.services.extraction.chunking import chunk_text
from app.services.extraction.job_runner import run_extraction_job
from app.services.extraction.preprocessing import preprocess_whatsapp_text

router = APIRouter(prefix="/admin", tags=["admin-extract"])


def _serialize_job(job, batches, discarded_items) -> ExtractionJobResponse:
    by_batch: dict[UUID, list[ExtractionDiscardedItemResponse]] = {}
    for item in discarded_items:
        by_batch.setdefault(item.batch_id, []).append(
            ExtractionDiscardedItemResponse(
                batch_index=item.batch_index,
                reason=item.reason,
                snippet=item.snippet,
            )
        )

    batch_responses = []
    for batch in batches:
        batch_responses.append(
            ExtractionBatchResponse(
                id=batch.id,
                batch_index=batch.batch_index,
                status=batch.status.value if hasattr(batch.status, "value") else str(batch.status),
                attempt_count=batch.attempt_count,
                saved_pending=batch.saved_pending,
                saved_needs_review=batch.saved_needs_review,
                discarded_count=batch.discarded_count,
                discarded_items=by_batch.get(batch.id, []),
                cap_reached=bool(batch.cap_reached),
                detected_count=batch.detected_count,
                extracted_count=batch.extracted_count,
                truncated=bool(batch.truncated),
                divergent=bool(batch.divergent),
                model_used=batch.model_used,
                error_message=batch.error_message,
                warning_message=batch.warning_message,
                started_at=batch.started_at,
                finished_at=batch.finished_at,
            )
        )

    warning_message = job.warning_message
    if job.cap_reached and not warning_message:
        warning_message = ALERT_CAP_REACHED.format(max_jobs=job.max_jobs)

    return ExtractionJobResponse(
        id=job.id,
        status=job.status.value if hasattr(job.status, "value") else str(job.status),
        cancel_requested=bool(job.cancel_requested),
        total_batches=job.total_batches,
        completed_batches=job.completed_batches,
        failed_batches=job.failed_batches,
        saved_pending=job.saved_pending,
        saved_needs_review=job.saved_needs_review,
        discarded_count=job.discarded_count,
        discarded_items=[
            ExtractionDiscardedItemResponse(batch_index=i.batch_index, reason=i.reason, snippet=i.snippet)
            for i in discarded_items
        ],
        cap_reached=bool(job.cap_reached),
        chunks=job.chunks,
        max_jobs=job.max_jobs,
        model_used=job.model_used,
        error_message=job.error_message,
        warning_message=warning_message,
        created_at=job.created_at,
        updated_at=job.updated_at,
        started_at=job.started_at,
        finished_at=job.finished_at,
        batches=batch_responses,
    )


async def _load_job_response(session: AsyncSession, job_id: UUID) -> ExtractionJobResponse:
    job = await get_extraction_job(session, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job de extracao nao encontrado.")
    batches = await list_extraction_batches(session, job_id)
    discarded_items = await list_extraction_discarded_items(session, job_id)
    return _serialize_job(job, batches, discarded_items)


@router.post("/extractions", response_model=ExtractionJobResponse)
@router.post("/extract", response_model=ExtractionJobResponse)
async def create_extraction_job(
    payload: ExtractRequest,
    session: AsyncSession = Depends(get_session),
    claims: dict = Depends(require_admin),
) -> ExtractionJobResponse:
    # path alias only; async contract (ExtractionJobResponse) is intentional replacement for legacy sync summary
    settings = get_settings()

    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Serviço de extração indisponível — GROQ_API_KEY não configurado.",
        )

    text_bytes = len(payload.text.encode("utf-8"))
    if text_bytes > settings.EXTRACT_MAX_TEXT_BYTES:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Texto muito grande — limite técnico de {settings.EXTRACT_MAX_TEXT_BYTES} bytes. "
                "Divida o texto em partes menores e tente novamente."
            ),
        )

    cleaned_text = strip_blocked_terms(payload.text)
    if not cleaned_text.strip():
        if payload.text.strip():
            raise HTTPException(
                status_code=422,
                detail="O texto continha apenas o termo removido — cole o conteúdo da vaga.",
            )
        raise HTTPException(
            status_code=422,
            detail="Texto vazio — cole o conteúdo de uma ou mais vagas.",
        )

    pre = preprocess_whatsapp_text(cleaned_text)
    if not pre.normalized_text.strip():
        raise HTTPException(
            status_code=422,
            detail="Texto vazio — cole o conteúdo de uma ou mais vagas.",
        )

    chunks = chunk_text(pre.normalized_text, settings.EXTRACT_CHUNK_MAX_TOKENS)
    if not chunks:
        raise HTTPException(
            status_code=422,
            detail="Texto vazio — cole o conteúdo de uma ou mais vagas.",
        )

    if len(chunks) > settings.EXTRACT_MAX_BATCHES:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Texto gerou muitos lotes ({len(chunks)}). "
                f"Limite técnico: {settings.EXTRACT_MAX_BATCHES}. "
                "Divida o texto em partes menores."
            ),
        )

    job = await create_extraction_job_with_batches(
        session,
        original_text=payload.text,
        normalized_text=pre.normalized_text,
        batch_texts=chunks,
        max_jobs=settings.EXTRACT_MAX_JOBS,
    )
    await session.commit()
    await session.refresh(job)

    asyncio.create_task(run_extraction_job(job.id))

    return await _load_job_response(session, job.id)


@router.get("/extractions/{job_id}", response_model=ExtractionJobResponse)
async def get_extraction_job_status(
    job_id: UUID,
    session: AsyncSession = Depends(get_session),
    claims: dict = Depends(require_admin),
) -> ExtractionJobResponse:
    settings = get_settings()
    job = await get_extraction_job(session, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job de extracao nao encontrado.")
    reclaimed = await reclaim_stale_running(
        session, job_id, stale_seconds=settings.EXTRACT_STALE_RUNNING_SECONDS
    )
    if reclaimed:
        await session.commit()
        job = await get_extraction_job(session, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job de extracao nao encontrado.")

    batches = await list_extraction_batches(session, job_id)
    now = datetime.now(timezone.utc)
    has_queued = any(b.status == ExtractionBatchStatus.queued for b in batches)
    has_running = any(b.status == ExtractionBatchStatus.running for b in batches)
    lease_active = bool(
        job.runner_lease_token
        and job.runner_lease_expires_at
        and job.runner_lease_expires_at > now
    )
    if has_queued and not has_running and not job.cancel_requested and not lease_active:
        asyncio.create_task(run_extraction_job(job_id))

    return await _load_job_response(session, job_id)


@router.post("/extractions/{job_id}/cancel", response_model=ExtractionJobResponse)
async def cancel_extraction_job(
    job_id: UUID,
    session: AsyncSession = Depends(get_session),
    claims: dict = Depends(require_admin),
) -> ExtractionJobResponse:
    settings = get_settings()
    job = await get_extraction_job(session, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job de extracao nao encontrado.")
    await reclaim_stale_running(session, job_id, stale_seconds=settings.EXTRACT_STALE_RUNNING_SECONDS)
    await request_cancel(session, job_id)
    await session.commit()
    return await _load_job_response(session, job_id)


@router.post("/extractions/{job_id}/batches/{batch_id}/retry", response_model=ExtractionJobResponse)
async def retry_extraction_batch(
    job_id: UUID,
    batch_id: UUID,
    session: AsyncSession = Depends(get_session),
    claims: dict = Depends(require_admin),
) -> ExtractionJobResponse:
    settings = get_settings()
    job = await get_extraction_job(session, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job de extracao nao encontrado.")

    await reclaim_stale_running(session, job_id, stale_seconds=settings.EXTRACT_STALE_RUNNING_SECONDS)

    batches = await list_extraction_batches(session, job_id)
    target = next((b for b in batches if b.id == batch_id), None)
    if target is None:
        raise HTTPException(status_code=404, detail="Lote de extração não encontrado.")

    try:
        await reset_failed_batch_for_retry(session, job_id, batch_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    await session.commit()
    asyncio.create_task(run_extraction_job(job_id))
    return await _load_job_response(session, job_id)
