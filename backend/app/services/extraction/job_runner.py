"""Sequential async runner for extraction jobs.

Processes batches one-by-one with per-batch DB transactions (D-01/D-03).
Never holds a DB session across Groq/LLM calls.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.core.config import get_settings
from app.crud.extraction_jobs import (
    claim_next_batch,
    finalize_extraction_job,
    get_extraction_job,
    get_last_merge_context,
    list_extraction_batches,
    mark_batch_failed,
    mark_batch_ok,
    mark_remaining_queued_batches_cancelled_for_cap,
    recompute_job_aggregates,
    reclaim_stale_running,
    release_runner_lease,
    renew_runner_lease,
    replace_batch_discarded_items,
    try_acquire_runner_lease,
)
from app.crud.jobs import apply_complement_merge, bulk_create_pending
from app.db.session import async_session_factory
from app.models.extraction_job import ExtractionBatchStatus, ExtractionJobStatus
from app.services.extraction.client import ExtractionAPIError
from app.services.extraction.extractor import extract_single_batch, _merge_complement_candidate, CandidateOutcome
from app.services.extraction.schema import JobCandidate
from app.services.social.draft_prefill import ensure_social_drafts

logger = logging.getLogger(__name__)

CAP_WARNING = (
    "Limite de {max_jobs} vagas por extração atingido. "
    "As vagas até o limite foram mantidas e o texto original foi preservado. "
    "Divida o texto restante em uma nova extração ou ajuste EXTRACT_MAX_JOBS."
)
CAP_BATCH_WARNING = (
    "Lote não processado: limite de {max_jobs} vagas por extração atingido. "
    "As vagas até o limite foram mantidas e o texto original foi preservado. "
    "Divida o texto restante em uma nova extração ou ajuste EXTRACT_MAX_JOBS."
)


def _pt_br_error(exc: Exception) -> str:
    if isinstance(exc, ExtractionAPIError):
        return exc.detail
    if isinstance(exc, TimeoutError):
        return "Tempo limite ao processar este lote. Tente reprocessar."
    return "Falha ao processar este lote. Tente reprocessar."


def _candidate_to_context(candidate: JobCandidate) -> dict[str, Any]:
    return {
        "title": candidate.title,
        "company": candidate.company,
        "city": candidate.city,
        "raw_city": candidate.raw_city,
        "activities": candidate.activities,
        "requirements": candidate.requirements,
        "salary": candidate.salary,
        "benefits": candidate.benefits,
        "contact_email": candidate.contact_email,
        "contact_phone": candidate.contact_phone,
        "source_snippet": candidate.source_snippet,
        "salary_original": getattr(candidate, "salary_original", None),
    }


def _context_to_candidate(context: dict[str, Any] | None) -> JobCandidate | None:
    if not context or not isinstance(context, dict):
        return None
    try:
        # JobCandidate requires title/city/source_snippet; keep conservative.
        return JobCandidate(
            title=str(context.get("title") or "").strip() or "(vaga anterior)",
            company=context.get("company"),
            activities=context.get("activities"),
            requirements=context.get("requirements"),
            salary=context.get("salary"),
            benefits=context.get("benefits"),
            city=str(context.get("city") or "").strip() or "Americana",
            contact_email=context.get("contact_email"),
            contact_phone=context.get("contact_phone"),
            source_snippet=str(context.get("source_snippet") or "").strip() or "(contexto lote anterior)",
            raw_city=context.get("raw_city"),
            salary_original=context.get("salary_original"),
        )
    except Exception:
        return None


def _has_active_non_stale_running(batches, *, stale_seconds: int) -> bool:
    now = datetime.now(timezone.utc)
    for b in batches:
        if b.status != ExtractionBatchStatus.running:
            continue
        started = b.started_at
        if started is None:
            return False
        age = (now - started).total_seconds()
        if age <= stale_seconds:
            return True
    return False


async def run_extraction_job(
    job_id: UUID,
    *,
    settings=None,
    client: Any | None = None,
    sleep=asyncio.sleep,
) -> None:
    settings = settings or get_settings()
    dead_models: set[str] = set()
    previous_candidate: JobCandidate | None = None
    processed_batches = 0
    lease_seconds = max(60, int(getattr(settings, "EXTRACT_STALE_RUNNING_SECONDS", 300) or 300))
    lease_token = str(uuid.uuid4())

    # Per-job lease guard (prevents duplicate runners across batch boundaries)
    async with async_session_factory() as session:
        try:
            acquired = await try_acquire_runner_lease(
                session,
                job_id,
                token=lease_token,
                lease_seconds=lease_seconds,
            )
            await session.commit()
        except Exception:
            await session.rollback()
            logger.exception("Extraction runner lease acquire failed for job %s", job_id)
            return
    if not acquired:
        return

    try:
        # Idempotent runner start / duplicate-runner guard (D-01/D-03)
        async with async_session_factory() as session:
            try:
                await reclaim_stale_running(session, job_id, stale_seconds=settings.EXTRACT_STALE_RUNNING_SECONDS)
                job = await get_extraction_job(session, job_id)
                if job is None:
                    await session.commit()
                    return
                batches = await list_extraction_batches(session, job_id)
                if _has_active_non_stale_running(batches, stale_seconds=settings.EXTRACT_STALE_RUNNING_SECONDS):
                    await session.commit()
                    return
                if job.status in {
                    ExtractionJobStatus.completed,
                    ExtractionJobStatus.partial,
                    ExtractionJobStatus.failed,
                    ExtractionJobStatus.cancelled,
                } and not any(b.status == ExtractionBatchStatus.queued for b in batches):
                    await session.commit()
                    return
                await session.commit()
            except Exception:
                await session.rollback()
                logger.exception("Extraction runner start guard failed for job %s", job_id)
                return

        while True:
            # Renew lease before claim iteration; stop if lease lost.
            async with async_session_factory() as session:
                try:
                    renewed = await renew_runner_lease(
                        session, job_id, token=lease_token, lease_seconds=lease_seconds
                    )
                    if not renewed:
                        await session.rollback()
                        logger.warning("Extraction runner lost lease before claim for job %s; stopping", job_id)
                        return
                    await reclaim_stale_running(session, job_id, stale_seconds=settings.EXTRACT_STALE_RUNNING_SECONDS)
                    batch = await claim_next_batch(session, job_id)
                    job = await get_extraction_job(session, job_id)
                    await session.commit()
                except Exception:
                    await session.rollback()
                    logger.exception("Extraction runner claim/lease failed for job %s", job_id)
                    return

            if batch is None or job is None:
                return

            # D-06 cumulative cap (job-scoped): compute remaining capacity before LLM call.
            saved_so_far = int(job.saved_pending or 0) + int(job.saved_needs_review or 0)
            remaining = max(0, int(job.max_jobs) - saved_so_far)
            cap_warning = CAP_WARNING.format(max_jobs=job.max_jobs)
            cap_batch_warning = CAP_BATCH_WARNING.format(max_jobs=job.max_jobs)
            if remaining <= 0:
                async with async_session_factory() as session:
                    try:
                        b = await session.get(type(batch), batch.id)
                        if b is not None:
                            b.status = ExtractionBatchStatus.cancelled
                            b.cap_reached = True
                            b.warning_message = cap_batch_warning
                            b.error_message = cap_batch_warning
                            b.finished_at = datetime.now(timezone.utc)
                            b.updated_at = b.finished_at
                        job_row = await get_extraction_job(session, job_id)
                        if job_row is not None:
                            job_row.cap_reached = True
                            job_row.warning_message = cap_warning
                        await mark_remaining_queued_batches_cancelled_for_cap(session, job_id, max_jobs=job.max_jobs)
                        await recompute_job_aggregates(session, job_id)
                        await finalize_extraction_job(session, job_id)
                        await session.commit()
                    except Exception:
                        await session.rollback()
                        logger.exception("Extraction runner cap-finalize failed for job %s", job_id)
                return

            # inter-batch pacing only between batches (not before first)
            if processed_batches > 0:
                delay = float(getattr(settings, "EXTRACT_CHUNK_DELAY_SECONDS", 0) or 0)
                if delay > 0:
                    await sleep(delay)

            # D-14 merge context from persisted previous successful batch (restart-safe) + in-memory fallback
            previous_candidate = None
            previous_job_id: UUID | None = None
            async with async_session_factory() as session:
                try:
                    ctx = await get_last_merge_context(session, job_id, before_batch_index=batch.batch_index)
                    previous_candidate = _context_to_candidate(ctx)
                    if isinstance(ctx, dict) and ctx.get("job_id"):
                        try:
                            previous_job_id = UUID(str(ctx["job_id"]))
                        except Exception:
                            previous_job_id = None
                    await session.commit()
                except Exception:
                    await session.rollback()
                    previous_candidate = None
                    previous_job_id = None

            try:
                async with asyncio.timeout(settings.EXTRACT_TIMEOUT_SECONDS):
                    result = await extract_single_batch(
                        batch.input_text,
                        settings,
                        client=client,
                        sleep=sleep,
                        dead_models=dead_models,
                        previous_candidate=previous_candidate,
                        max_jobs_remaining=remaining,
                    )
            except Exception as exc:
                async with async_session_factory() as session:
                    try:
                        await mark_batch_failed(
                            session,
                            job_id,
                            batch.id,
                            error_message_ptbr=_pt_br_error(exc),
                        )
                        await recompute_job_aggregates(session, job_id)
                        await finalize_extraction_job(session, job_id)
                        await session.commit()
                    except Exception:
                        await session.rollback()
                        logger.exception("Extraction runner failed to persist batch failure for job %s", job_id)
                processed_batches += 1
                # Renew lease after failed-batch persistence (best effort).
                async with async_session_factory() as session:
                    try:
                        renewed = await renew_runner_lease(
                            session, job_id, token=lease_token, lease_seconds=lease_seconds
                        )
                        await session.commit()
                    except Exception:
                        await session.rollback()
                        logger.warning("Extraction runner lease renew failed after batch failure persist for job %s", job_id)
                        return
                if not renewed:
                    logger.warning("Extraction runner lost lease after batch failure persist for job %s; stopping", job_id)
                    return
                continue

            # Build rows for persistence (same contract as /admin/extract)
            rows: list[dict[str, Any]] = []
            for candidate, _outcome in result.kept:
                salary_value = candidate.salary
                normalized_salary = (
                    salary_value.strip() if salary_value and str(salary_value).strip() else "A combinar"
                )
                rows.append(
                    {
                        "title": candidate.title,
                        "company": candidate.company,
                        "activities": candidate.activities,
                        "requirements": candidate.requirements,
                        "salary": normalized_salary,
                        "benefits": candidate.benefits,
                        "city": candidate.city,
                        "contact_email": candidate.contact_email,
                        "contact_phone": candidate.contact_phone,
                        "status": _outcome.value if hasattr(_outcome, "value") else str(_outcome),
                        "source_snippet": candidate.source_snippet,
                    }
                )

            # map outcome to JobStatus enum values expected by bulk_create_pending
            from app.models.job import JobStatus
            mapped_rows: list[dict[str, Any]] = []
            for (candidate, outcome), row in zip(result.kept, rows):
                status = JobStatus.pending if str(getattr(outcome, "value", outcome)) == "save" else JobStatus.needs_review
                row = dict(row)
                row["status"] = status
                mapped_rows.append(row)
            rows = mapped_rows

            merge_target_job_id = previous_job_id
            merge_apply = (
                bool(getattr(result, "merge_previous_applied", False))
                and merge_target_job_id is not None
                and len(result.kept) == 1
            )
            merge_missing_target = (
                bool(getattr(result, "merge_previous_applied", False))
                and merge_target_job_id is None
                and len(result.kept) == 1
            )

            # Safety net: never insert rows beyond remaining capacity (non-merge path only).
            batch_cap_reached = bool(result.cap_reached) or ((not merge_apply) and len(rows) > remaining)
            batch_warning = result.warning_message or (cap_warning if batch_cap_reached else None)
            if not merge_apply and len(rows) > remaining:
                rows = rows[:remaining]
                batch_cap_reached = True
                batch_warning = cap_warning

            if merge_missing_target:
                # D-14 safe fallback: no target id => do not create a duplicate merged save row.
                # Force manual linkage as needs_review.
                if rows:
                    rows = [dict(rows[0], status=JobStatus.needs_review)]
                    result.kept = [(result.kept[0][0], CandidateOutcome.save_needs_review)]
                batch_warning = batch_warning or (
                    "Complemento detectado, mas o alvo anterior nao foi localizado com seguranca; revisar manualmente."
                )

            created_ids: list[UUID] = []
            try:
                async with async_session_factory() as session:
                    try:
                        created_jobs = []
                        updated_merge_job = None
                        merged_candidate = None
                        kept_for_persistence = result.kept

                        if merge_apply:
                            merged_candidate = result.kept[0][0]
                            # Defensive: extractor normally returns already-merged candidate; if not, merge conservatively.
                            if previous_candidate is not None:
                                updates: dict[str, Any] = {}
                                for field in (
                                    "salary",
                                    "benefits",
                                    "activities",
                                    "requirements",
                                    "company",
                                    "contact_email",
                                    "contact_phone",
                                ):
                                    prev_value = getattr(previous_candidate, field)
                                    comp_value = getattr(merged_candidate, field)
                                    prev_missing = prev_value is None or (isinstance(prev_value, str) and not prev_value.strip())
                                    comp_present = comp_value is not None and (not isinstance(comp_value, str) or comp_value.strip())
                                    prev_present = not prev_missing
                                    if prev_missing and comp_present:
                                        updates[field] = comp_value
                                    elif prev_present and (comp_value is None or (isinstance(comp_value, str) and not comp_value.strip())):
                                        # Never overwrite an existing value with empty complement data.
                                        updates.setdefault(field, prev_value)
                                # Preserve identity fields from previous when complement is empty.
                                for field in ("title", "city", "raw_city", "source_snippet"):
                                    prev_value = getattr(previous_candidate, field)
                                    comp_value = getattr(merged_candidate, field)
                                    comp_missing = comp_value is None or (isinstance(comp_value, str) and not comp_value.strip())
                                    prev_present = prev_value is not None and (not isinstance(prev_value, str) or prev_value.strip())
                                    if comp_missing and prev_present:
                                        updates.setdefault(field, prev_value)
                                if updates:
                                    merged_candidate = merged_candidate.model_copy(update=updates)
                            updated_merge_job = await apply_complement_merge(session, merge_target_job_id, merged_candidate)
                            if updated_merge_job is None:
                                # Safe fallback: no in-place target row found => insert single needs_review for manual linkage.
                                fallback_row = {
                                    "title": merged_candidate.title,
                                    "company": merged_candidate.company,
                                    "activities": merged_candidate.activities,
                                    "requirements": merged_candidate.requirements,
                                    "salary": (merged_candidate.salary.strip() if merged_candidate.salary and str(merged_candidate.salary).strip() else "A combinar"),
                                    "benefits": merged_candidate.benefits,
                                    "city": merged_candidate.city,
                                    "contact_email": merged_candidate.contact_email,
                                    "contact_phone": merged_candidate.contact_phone,
                                    "status": JobStatus.needs_review,
                                    "source_snippet": merged_candidate.source_snippet,
                                }
                                created_jobs = await bulk_create_pending(session, [fallback_row])
                                created_ids = [j.id for j in created_jobs]
                                kept_for_persistence = [(merged_candidate, CandidateOutcome.save_needs_review)]
                            else:
                                created_ids = []
                                kept_for_persistence = [(merged_candidate, result.kept[0][1])]
                        else:
                            if rows:
                                created_jobs = await bulk_create_pending(session, rows)
                            created_ids = [j.id for j in created_jobs]
                            kept_for_persistence = result.kept[: len(created_ids)] if len(created_ids) < len(result.kept) else result.kept

                        # D-15/D-16 discarded traceability persisted per batch
                        await replace_batch_discarded_items(
                            session,
                            job_id=job_id,
                            batch_id=batch.id,
                            batch_index=batch.batch_index,
                            items=result.discarded,
                        )

                        if merge_apply and updated_merge_job is not None:
                            last_candidate_context = {
                                **_candidate_to_context(merged_candidate),
                                "job_id": str(merge_target_job_id),
                            }
                            saved_pending = 0
                            saved_needs_review = 0
                        elif merge_apply and updated_merge_job is None:
                            last_candidate_context = (
                                {**_candidate_to_context(kept_for_persistence[-1][0]), "job_id": str(created_ids[-1])}
                                if kept_for_persistence and created_ids
                                else None
                            )
                            saved_pending = sum(1 for _c, o in kept_for_persistence if str(getattr(o, "value", o)) == "save")
                            saved_needs_review = sum(1 for _c, o in kept_for_persistence if str(getattr(o, "value", o)) == "save_needs_review")
                        else:
                            last_candidate_context = (
                                {**_candidate_to_context(kept_for_persistence[-1][0]), "job_id": str(created_ids[-1])}
                                if kept_for_persistence and created_ids
                                else (
                                    _candidate_to_context(kept_for_persistence[-1][0]) if kept_for_persistence else None
                                )
                            )
                            saved_pending = sum(1 for _c, o in kept_for_persistence if str(getattr(o, "value", o)) == "save")
                            saved_needs_review = sum(1 for _c, o in kept_for_persistence if str(getattr(o, "value", o)) == "save_needs_review")

                        # D-15: zero-valid batch stays OK but must surface actionable pt-BR alert.
                        if len(kept_for_persistence) == 0 and result.warning_message and not batch_warning:
                            batch_warning = result.warning_message

                        await mark_batch_ok(
                            session,
                            job_id,
                            batch.id,
                            saved_pending=saved_pending,
                            saved_needs_review=saved_needs_review,
                            discarded_count=len(result.discarded),
                            extracted_count=result.extracted_count,
                            detected_count=result.detected_count,
                            truncated=result.truncated,
                            divergent=result.divergent,
                            model_used=result.model_used,
                            cap_reached=batch_cap_reached or bool(job.cap_reached),
                            warning_message=batch_warning or job.warning_message,
                            last_candidate_context=last_candidate_context,
                        )

                        # refresh job totals after mark/recompute
                        job_row = await get_extraction_job(session, job_id)
                        total_saved_now = int((job_row.saved_pending or 0) + (job_row.saved_needs_review or 0)) if job_row else len(created_ids)
                        cap_now = bool(batch_cap_reached) or (job_row.cap_reached if job_row else False) or total_saved_now >= int(job.max_jobs)
                        if cap_now:
                            await mark_remaining_queued_batches_cancelled_for_cap(
                                session, job_id, max_jobs=int(job.max_jobs)
                            )
                            job_row = await get_extraction_job(session, job_id)
                            if job_row is not None:
                                job_row.cap_reached = True
                                job_row.warning_message = cap_warning
                            await recompute_job_aggregates(session, job_id)
                            await finalize_extraction_job(session, job_id)
                        else:
                            await recompute_job_aggregates(session, job_id)
                            await finalize_extraction_job(session, job_id)

                        await session.commit()
                    except Exception:
                        await session.rollback()
                        raise
            except Exception as exc:
                async with async_session_factory() as session:
                    try:
                        await mark_batch_failed(
                            session,
                            job_id,
                            batch.id,
                            error_message_ptbr="Falha ao salvar resultado do lote. Reprocesse o lote.",
                        )
                        await recompute_job_aggregates(session, job_id)
                        await finalize_extraction_job(session, job_id)
                        # Unrecoverable persist failure: stop the unsafe loop. If finalize left
                        # the job as running because queued batches remain, force a terminal
                        # partial/failed state so status reflects the stopped runner.
                        job_row = await get_extraction_job(session, job_id)
                        if job_row is not None and job_row.status == ExtractionJobStatus.running:
                            has_ok = (job_row.saved_pending or 0) + (job_row.saved_needs_review or 0) > 0
                            job_row.status = ExtractionJobStatus.partial if has_ok else ExtractionJobStatus.failed
                            job_row.error_message = "Falha ao salvar resultado do lote. Reprocesse o lote."
                            job_row.finished_at = datetime.now(timezone.utc)
                            job_row.updated_at = job_row.finished_at
                        await session.commit()
                    except Exception:
                        await session.rollback()
                        logger.exception("Extraction runner failed to persist batch error for job %s", job_id)
                return

            # Renew lease after successful batch persistence (best effort).
            async with async_session_factory() as session:
                try:
                    renewed = await renew_runner_lease(
                        session, job_id, token=lease_token, lease_seconds=lease_seconds
                    )
                    await session.commit()
                except Exception:
                    await session.rollback()
                    logger.warning("Extraction runner lease renew failed after batch persist for job %s", job_id)
                    return
            if not renewed:
                logger.warning("Extraction runner lost lease after batch persist for job %s; stopping", job_id)
                return

            # best-effort social draft prefill outside batch DB transaction
            if created_ids:
                for saved_job_id in created_ids:
                    try:
                        await ensure_social_drafts(saved_job_id, settings)
                    except Exception:
                        logger.warning("ensure_social_drafts failed for job %s (extraction job %s)", saved_job_id, job_id)

            # in-memory fallback for next batch in same runner loop
            if result.kept:
                previous_candidate = result.kept[-1][0]
            processed_batches += 1

            # if cap reached, we finalized and cancelled remaining; loop can end.
            async with async_session_factory() as session:
                job_check = await get_extraction_job(session, job_id)
                if job_check and job_check.cap_reached:
                    # ensure no queued remain runnable due to cap; finalize done
                    remaining_queued = any(
                        b.status == ExtractionBatchStatus.queued for b in await list_extraction_batches(session, job_id)
                    )
                    if not remaining_queued:
                        await session.commit()
                        return
                await session.commit()

    finally:
        async with async_session_factory() as session:
            try:
                await release_runner_lease(session, job_id, token=lease_token)
                await session.commit()
            except Exception:
                await session.rollback()
                logger.warning("Extraction runner failed to release lease for job %s", job_id)
