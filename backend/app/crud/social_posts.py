"""CRUD de social_posts (draft/schedule/publish pipeline/status) - Phases 16/17.

Operações com flush apenas quando aplicável; o chamador controla commit/rollback.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import and_, case, not_, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.social_accounts import get_facebook_account, lock_meta_readiness
from app.models.job import Job
from app.models.social_account import SocialAccount, SocialAccountStatus
from app.models.social_post import SocialPost, SocialPostStatus
from app.models.social_post_log import SocialPostLog
from app.schemas.social_posts import SocialPostLogItem, SocialPostStatusItem
from app.services.social.readiness import (
    ProviderReadiness, has_publish_consent, stored_provider_readiness,
)


async def get_by_job_provider(
    session: AsyncSession,
    job_id: uuid.UUID,
    provider: str = "facebook",
    *,
    for_update: bool = False,
) -> SocialPost | None:
    stmt = select(SocialPost).where(
        SocialPost.job_id == job_id,
        SocialPost.provider == provider,
    )
    if for_update:
        stmt = stmt.with_for_update()
    stmt = stmt.execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def insert_missing_draft(
    session: AsyncSession, job_id: uuid.UUID, provider: str, text: str
) -> None:
    stmt = insert(SocialPost).values(
        job_id=job_id,
        provider=provider,
        text=text,
        status=SocialPostStatus.draft,
        publish_enabled=False,
    )
    await session.execute(
        stmt.on_conflict_do_nothing(constraint="uq_social_posts_job_provider")
    )


async def upsert_draft(
    session: AsyncSession,
    job_id: uuid.UUID,
    *,
    text: str,
    scheduled_at,
    provider: str = "facebook",
) -> SocialPost:
    """Cria ou atualiza rascunho por (job_id, provider)."""
    post = await get_by_job_provider(session, job_id, provider=provider, for_update=True)
    if post is None:
        stmt = insert(SocialPost).values(
            job_id=job_id,
            provider=provider,
            text=text,
            status=SocialPostStatus.draft,
            scheduled_at=scheduled_at,
            publish_enabled=False,
        )
        post = await session.scalar(
            stmt.on_conflict_do_nothing(
                constraint="uq_social_posts_job_provider"
            ).returning(SocialPost)
        )
        if post is not None:
            return post
        post = await get_by_job_provider(session, job_id, provider=provider, for_update=True)
        if post is None:
            raise RuntimeError("Social draft disappeared after insert conflict")

    if post.status != SocialPostStatus.draft:
        raise ValueError("frozen")

    post.text = text
    post.scheduled_at = scheduled_at
    await session.flush()
    return post


async def mark_scheduled(
    session: AsyncSession,
    social_post: SocialPost,
    *,
    text: str,
    scheduled_at,
) -> SocialPost:
    """Marca registro como agendado para envio (sem publicar)."""
    social_post.status = SocialPostStatus.scheduled
    social_post.text = text
    social_post.scheduled_at = scheduled_at
    social_post.next_retry_at = None
    social_post.last_error = None
    await session.flush()
    return social_post


def _as_uuid(value: uuid.UUID | str | None) -> uuid.UUID | None:
    if value is None:
        return None
    if isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(str(value))


def _as_job_uuid(value: uuid.UUID | str | None) -> uuid.UUID | None:
    try:
        return _as_uuid(value)
    except Exception:
        return None


async def get_social_post_by_id(
    session: AsyncSession, post_id: uuid.UUID | str, *, for_update: bool = False
) -> SocialPost | None:
    post_uuid = _as_uuid(post_id)
    if post_uuid is None:
        return None
    return await session.get(
        SocialPost, post_uuid, with_for_update=for_update, populate_existing=True,
    )


IG_DESTINATION_BLOCK = (
    "Verifique o resultado na conta original do Instagram antes de prosseguir. "
    "O destino da tentativa anterior é diferente ou desconhecido."
)
CONSENT_BLOCK = "Revise e habilite novamente a publicação desta vaga."
RETRY_NOT_READY = "Verifique a prontidão da plataforma em Integrações antes de publicar."


def ig_needs_reconciliation(post: SocialPost) -> bool:
    return post.provider == "instagram" and (
        getattr(post, "ig_attempt_in_flight", False)
        or getattr(post, "ig_reconciliation_required", False)
        or getattr(post, "ig_reconciliation_state", None) == "needs_reconciliation"
        or (hasattr(post, "ig_attempt_id") and post.ig_attempt_id is None
            and post.status == SocialPostStatus.publishing)
    )


def ig_destination_blocked(post: SocialPost, account: SocialAccount | None) -> bool:
    return ig_needs_reconciliation(post) and (
        account is None or not post.ig_attempt_page_id or not post.ig_attempt_user_id
        or (post.ig_attempt_page_id, post.ig_attempt_user_id)
        != (account.page_id, account.ig_user_id)
    )


async def list_due_for_claim(
    session: AsyncSession,
    *,
    provider: str = "facebook",
    limit: int = 20,
    now: datetime | None = None,
    post_id: uuid.UUID | str | None = None,
    recover_before: datetime | None = None,
) -> list[SocialPost]:
    """Seleciona posts elegíveis para claim com lock (D-04/D-12)."""
    now = now or datetime.now(timezone.utc)
    await lock_meta_readiness(session)
    account = await get_facebook_account(session, refresh=True)
    readiness = stored_provider_readiness(account, provider)
    recovery = False
    if provider == "instagram":
        reconciliation = or_(
            SocialPost.ig_attempt_in_flight.is_(True),
            SocialPost.ig_reconciliation_required.is_(True),
            SocialPost.ig_reconciliation_state.is_not_distinct_from("needs_reconciliation"),
        )
        destination_allowed = not_(reconciliation)
        if account is not None:
            destination_allowed = or_(
                destination_allowed,
                and_(SocialPost.ig_attempt_page_id.is_not(None),
                     SocialPost.ig_attempt_user_id.is_not(None),
                     SocialPost.ig_attempt_page_id == account.page_id,
                     SocialPost.ig_attempt_user_id == account.ig_user_id),
            )
        if recover_before is not None:
            recovery = and_(
                SocialPost.status == SocialPostStatus.publishing,
                SocialPost.ig_attempt_id.is_not(None),
                SocialPost.updated_at <= recover_before,
            )
            invalid_consent = or_(
                not_(SocialPost.publish_enabled),
                SocialPost.consented_readiness_revision.is_distinct_from(readiness.readiness_revision),
                not_(destination_allowed),
                not readiness.ready,
            )
            stalled = update(SocialPost).where(
                SocialPost.provider == provider, recovery, invalid_consent,
            )
            if post_id is not None:
                stalled = stalled.where(SocialPost.id == _as_uuid(post_id))
            await session.execute(stalled.values(
                status=case(
                    (or_(reconciliation, SocialPost.next_retry_at.is_not(None)), SocialPostStatus.failed),
                    else_=SocialPostStatus.scheduled,
                ).cast(SocialPost.status.type),
                next_retry_at=case((reconciliation, None), else_=SocialPost.next_retry_at),
                ig_reconciliation_required=reconciliation,
                ig_reconciliation_state=case(
                    (reconciliation, "needs_reconciliation"), else_=SocialPost.ig_reconciliation_state,
                ),
            ))
    if not readiness.ready or readiness.readiness_revision is None:
        return []
    stmt = select(SocialPost).where(
        SocialPost.provider == provider,
        SocialPost.publish_enabled.is_(True),
        SocialPost.consented_readiness_revision == readiness.readiness_revision,
    )
    if provider == "instagram":
        stmt = stmt.where(destination_allowed)
    if post_id is not None:
        stmt = stmt.where(SocialPost.id == _as_uuid(post_id))
        # Alvo específico: permitir claim do post em estado elegível/idempotente;
        # elegibilidade funcional (retry/manual) é validada no endpoint/pipeline.
        stmt = stmt.where(
            or_(
                (SocialPost.status == SocialPostStatus.scheduled)
                & (SocialPost.scheduled_at.is_not(None))
                & (SocialPost.scheduled_at <= now),
                SocialPost.status == SocialPostStatus.failed,
                recovery,
            )
        )
    else:
        stmt = stmt.where(
            or_(
                (SocialPost.status == SocialPostStatus.scheduled)
                & (SocialPost.scheduled_at.is_not(None))
                & (SocialPost.scheduled_at <= now),
                (SocialPost.status == SocialPostStatus.failed)
                & (SocialPost.next_retry_at.is_not(None))
                & (SocialPost.next_retry_at <= now),
                recovery,
            )
        )
    stmt = stmt.order_by(
        SocialPost.next_retry_at.asc().nulls_last(),
        SocialPost.scheduled_at.asc().nulls_last(),
        SocialPost.created_at.asc(),
    )
    if limit:
        stmt = stmt.limit(limit)
    stmt = stmt.with_for_update(skip_locked=True).execution_options(populate_existing=True)
    result = await session.scalars(stmt)
    return list(result.all())


async def claim_for_publishing(
    session: AsyncSession, post: SocialPost, *, now: datetime | None = None,
    recover_before: datetime | None = None,
) -> str:
    """Marca elegível como publishing ou retorna no-op idempotente."""
    await lock_meta_readiness(session)
    account = await get_facebook_account(session, refresh=True)
    post = await get_social_post_by_id(session, post.id, for_update=True)
    if post is None:
        return "skipped"
    if post.status == SocialPostStatus.published or post.external_post_id:
        return "noop"
    if not has_publish_consent(post, stored_provider_readiness(account, post.provider)):
        return "skipped"
    if ig_destination_blocked(post, account):
        return "skipped"
    if post.status == SocialPostStatus.failed and not compute_social_retry_state(
        post, account.status if account is not None else None, now=now,
    )[0]:
        return "skipped"
    recovering = (
        post.status == SocialPostStatus.publishing
        and post.provider == "instagram"
        and post.ig_attempt_id is not None
        and recover_before is not None
        and post.updated_at <= recover_before
    )
    if not recovering and post.status not in {SocialPostStatus.scheduled, SocialPostStatus.failed}:
        return "skipped"
    if post.provider == "instagram" and not ig_needs_reconciliation(post):
        post.ig_attempt_id = uuid.uuid4()
    post.status = SocialPostStatus.publishing
    post.updated_at = now or datetime.now(timezone.utc)
    await session.flush()
    return "claimed"


async def mark_published(
    session: AsyncSession,
    post: SocialPost,
    *,
    external_post_id: str,
    published_at: datetime | None = None,
) -> SocialPost:
    post.status = SocialPostStatus.published
    post.external_post_id = external_post_id
    post.published_at = published_at or datetime.now(timezone.utc)
    post.last_error = None
    post.next_retry_at = None
    await session.flush()
    return post


async def mark_failed(
    session: AsyncSession,
    post: SocialPost,
    *,
    attempts: int,
    last_error: str,
    next_retry_at: datetime | None,
    final: bool,
) -> SocialPost:
    post.status = SocialPostStatus.failed
    post.attempts = attempts
    post.last_error = last_error
    post.next_retry_at = None if final else next_retry_at
    await session.flush()
    return post


_STATUS_LABELS_PT = {
    "none": "Sem rascunho",
    "draft": "Rascunho",
    "scheduled": "Agendado",
    "publishing": "Publicando",
    "published": "Publicado",
    "failed": "Falhou",
    "cancelled": "Cancelado",
}


def _safe_published_url(external_post_id: str | None) -> str | None:
    # Evita derivar permalink possivelmente incorreto; expõe external_post_id com segurança.
    _ = external_post_id
    return None


def compute_social_retry_state(
    post: SocialPost | None,
    account_status: SocialAccountStatus | None,
    *,
    now: datetime | None = None,
) -> tuple[bool, str | None]:
    """Retorna (can_retry, retry_block_reason) conforme D-15/UI-SPEC e Phase 31."""
    now = now or datetime.now(timezone.utc)
    if post is None:
        return False, None

    provider = (post.provider or "facebook").strip().lower()

    if post.status == SocialPostStatus.published or post.external_post_id:
        return False, "Post já publicado"
    if post.status == SocialPostStatus.publishing:
        return False, "Publicação em andamento"
    if post.status == SocialPostStatus.draft:
        return False, None
    if post.status == SocialPostStatus.cancelled:
        return False, "Post cancelado"
    if post.status == SocialPostStatus.scheduled:
        if post.scheduled_at and post.scheduled_at > now:
            return False, "Aguardando horário agendado"
        return False, "Publicação em andamento"

    if post.status != SocialPostStatus.failed:
        return False, "Tentativa automática indisponível. Verifique o erro antes de prosseguir."

    # Phase 31: IG rate-limit/content-publishing-limit is blocked actionable, no auto-retry.
    ig_error_code = str(getattr(post, "ig_last_publish_error_code", "") or "").strip().lower()
    ig_recon_required = bool(getattr(post, "ig_reconciliation_required", False))
    ig_recon_state = str(getattr(post, "ig_reconciliation_state", "") or "").strip().lower()
    if provider == "instagram" and ig_error_code in {"ig_rate_limit_blocked", "ig_content_publishing_limit"}:
        return (
            False,
            "Publicação bloqueada por limite/rate limit do Instagram. Aguarde a janela da plataforma e tente novamente mais tarde.",
        )

    # Existing FB ambiguous block behavior (no blind retry).
    if (
        provider == "facebook"
        and post.next_retry_at is None
        and post.last_error
        == "Não foi possível confirmar a publicação. Verifique antes de tentar novamente para evitar duplicidade."
    ):
        return (
            False,
            "Verifique a publicação no Facebook antes de tentar novamente para evitar duplicidade.",
        )

    # Phase 31 D-17/D-19: IG ambiguous/reconciliation-required allows manual retry with reconciliation.
    if provider == "instagram" and (ig_recon_required or ig_recon_state == "needs_reconciliation"):
        return (
            True,
            "Será feita reconciliação segura no Instagram antes de qualquer nova publicação.",
        )

    if account_status != SocialAccountStatus.connected:
        # For Instagram, account_status passed by some callers may be None; pipeline preflight handles readiness.
        if provider == "instagram":
            return True, None
        return False, "Reconexão necessária"

    return True, None


def build_social_status_item(
    *,
    job_id: uuid.UUID,
    job_title: str | None,
    post: SocialPost | None,
    account_status: SocialAccountStatus | None,
    now: datetime | None = None,
    provider: str = "facebook",
    job_status: str | None = None,
    readiness: ProviderReadiness | None = None,
    account: SocialAccount | None = None,
) -> SocialPostStatusItem:
    now = now or datetime.now(timezone.utc)
    readiness = readiness or ProviderReadiness(False, "not_connected")
    metadata = dict(
        job_status=job_status,
        ready=readiness.ready,
        reason=readiness.reason,
        readiness_revision=readiness.readiness_revision,
        publish_enabled=post is not None and has_publish_consent(post, readiness),
    )
    if post is None:
        return SocialPostStatusItem(
            job_id=job_id,
            job_title=job_title,
            provider=provider,
            status="none",
            status_label=_STATUS_LABELS_PT["none"],
            last_error=None,
            published_url=None,
            external_post_id=None,
            attempts=0,
            next_retry_at=None,
            scheduled_at=None,
            published_at=None,
            can_retry=False,
            retry_block_reason=None,
            published_permalink=None,
            ig_container_id=None,
            ig_media_id=None,
            reconciliation_required=False,
            reconciliation_state=None,
            ig_last_reconciled_at=None,
            **metadata,
        )

    status_value = post.status.value if isinstance(post.status, SocialPostStatus) else str(post.status)
    status_label = _STATUS_LABELS_PT.get(status_value, status_value)
    can_retry, retry_block_reason = compute_social_retry_state(post, account_status, now=now)
    destination_block = IG_DESTINATION_BLOCK if ig_destination_blocked(post, account) else None
    can_reauthorize = (
        job_status == "published"
        and readiness.ready
        and not metadata["publish_enabled"]
        and not destination_block
        and (
            post.status == SocialPostStatus.scheduled
            or (post.status == SocialPostStatus.failed and can_retry)
        )
        and not post.external_post_id
    )
    if post.status in {SocialPostStatus.scheduled, SocialPostStatus.failed}:
        if destination_block:
            can_retry, retry_block_reason = False, IG_DESTINATION_BLOCK
        elif not metadata["publish_enabled"] and (
            post.status == SocialPostStatus.scheduled or can_retry
        ):
            can_retry, retry_block_reason = False, CONSENT_BLOCK if readiness.ready else RETRY_NOT_READY
    post_provider = (post.provider or "facebook").strip().lower()
    ig_permalink = getattr(post, "ig_permalink", None)
    published_url = _safe_published_url(post.external_post_id)
    if post_provider == "instagram" and ig_permalink:
        published_url = str(ig_permalink)
    return SocialPostStatusItem(
        job_id=post.job_id,
        job_title=job_title,
        provider=post_provider,  # type: ignore[arg-type]
        status=status_value,  # type: ignore[arg-type]
        status_label=status_label,
        last_error=post.last_error,
        published_url=published_url,
        external_post_id=post.external_post_id,
        attempts=int(post.attempts or 0),
        next_retry_at=post.next_retry_at,
        scheduled_at=post.scheduled_at,
        published_at=post.published_at,
        can_retry=can_retry,
        retry_block_reason=retry_block_reason,
        can_reauthorize=can_reauthorize,
        registration_block_reason=destination_block,
        published_permalink=ig_permalink,
        ig_container_id=getattr(post, "ig_container_id", None),
        ig_media_id=getattr(post, "ig_media_id", None),
        reconciliation_required=ig_needs_reconciliation(post),
        reconciliation_state=getattr(post, "ig_reconciliation_state", None),
        ig_last_reconciled_at=getattr(post, "ig_last_reconciled_at", None),
        **metadata,
    )


async def get_job_social_status_item(
    session: AsyncSession,
    job_id: uuid.UUID | str,
    *,
    account_status: SocialAccountStatus | None = None,
    provider: str = "facebook",
    now: datetime | None = None,
) -> tuple[SocialPostStatusItem | None, bool]:
    """Retorna (item, job_exists)."""
    job_uuid = _as_job_uuid(job_id)
    if job_uuid is None:
        return None, False
    job = await session.get(Job, job_uuid)
    if job is None:
        return None, False
    post = await get_by_job_provider(session, job_uuid, provider=provider)
    account = await get_facebook_account(session, refresh=True)
    return (
        build_social_status_item(
            job_id=job.id,
            job_title=getattr(job, "title", None),
            post=post,
            account_status=account_status,
            now=now,
            provider=provider,
            job_status=job.status.value,
            readiness=stored_provider_readiness(account, provider),
            account=account,
        ),
        True,
    )


async def list_social_status_items(
    session: AsyncSession,
    *,
    account_status: SocialAccountStatus | None = None,
    provider: str | None = "facebook",
    limit: int = 200,
    now: datetime | None = None,
) -> list[SocialPostStatusItem]:
    """Lista visão operacional simples de posts/vagas sociais (D-13)."""
    now = now or datetime.now(timezone.utc)
    stmt = (
        select(SocialPost, Job)
        .join(Job, Job.id == SocialPost.job_id)
        .order_by(SocialPost.updated_at.desc(), SocialPost.created_at.desc())
        .limit(limit)
    )
    if provider is None:
        stmt = stmt.where(SocialPost.provider.in_(["facebook", "instagram"]))
    else:
        stmt = stmt.where(SocialPost.provider == provider)
    result = await session.execute(stmt)
    account = await get_facebook_account(session, refresh=True)
    items: list[SocialPostStatusItem] = []
    for post, job in result.all():
        post_provider = (getattr(post, "provider", None) or "facebook").strip().lower()
        item_account_status = account_status if post_provider == "facebook" else None
        items.append(
            build_social_status_item(
                job_id=job.id,
                job_title=getattr(job, "title", None),
                post=post,
                account_status=item_account_status,
                now=now,
                provider=post_provider,
                job_status=job.status.value,
                readiness=stored_provider_readiness(account, post_provider),
                account=account,
            )
        )
    return items


async def list_social_post_logs(
    session: AsyncSession,
    *,
    job_id: uuid.UUID | str,
    provider: str = "facebook",
    limit: int = 50,
) -> tuple[list[SocialPostLogItem], bool, bool]:
    """Retorna (items, job_exists, post_exists) para auditoria segura."""
    job_uuid = _as_job_uuid(job_id)
    if job_uuid is None:
        return [], False, False
    job = await session.get(Job, job_uuid)
    if job is None:
        return [], False, False
    post = await get_by_job_provider(session, job_uuid, provider=provider)
    if post is None:
        return [], True, False
    stmt = (
        select(SocialPostLog)
        .where(SocialPostLog.social_post_id == post.id)
        .order_by(SocialPostLog.created_at.desc(), SocialPostLog.id.desc())
        .limit(limit)
    )
    result = await session.scalars(stmt)
    items = [
        SocialPostLogItem(
            attempt_number=int(getattr(row, "attempt_number", 0) or 0),
            result=str(getattr(row, "result", "") or ""),
            http_status=getattr(row, "http_status", None),
            error_message=getattr(row, "error_message", None),
            response_summary=getattr(row, "response_summary", None),
            external_post_id=getattr(row, "external_post_id", None),
            created_at=row.created_at,
        )
        for row in result.all()
    ]
    return items, True, True
