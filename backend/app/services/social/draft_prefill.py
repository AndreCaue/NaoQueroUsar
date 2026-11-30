"""Best-effort preparation of missing social drafts after the job commits."""

import logging
from uuid import UUID

from sqlalchemy import exists, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.crud.social_posts import get_by_job_provider, insert_missing_draft
from app.db.session import async_session_factory
from app.models.job import Job
from app.models.social_post import SocialPost
from app.services.social.post_generation import (
    build_public_job_link,
    generate_instagram_template,
    generate_template_fallback,
)

logger = logging.getLogger(__name__)


async def _update_failure(
    session: AsyncSession, job_id: UUID, provider: str, *, failed: bool
) -> None:
    has_post = exists().where(SocialPost.job_id == Job.id, SocialPost.provider == provider)
    markers = Job.social_prefill_failures
    if failed:
        stmt = update(Job).where(Job.id == job_id, ~has_post).values(
            social_prefill_failures=markers.op("||", return_type=JSONB)({provider: True})
        )
        await session.execute(stmt)
    await session.execute(
        update(Job).where(Job.id == job_id, has_post, markers.has_key(provider)).values(
            social_prefill_failures=markers.delete_path([provider])
        )
    )


async def ensure_social_drafts(
    job_id: UUID,
    settings: Settings,
    *,
    session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> None:
    factory = session_factory or async_session_factory
    for provider in ("facebook", "instagram"):
        category = "transaction"
        try:
            async with factory.begin() as session:
                job = await session.get(Job, job_id)
                if job is None:
                    return
                if await get_by_job_provider(session, job_id, provider) is None:
                    category = "template"
                    if provider == "facebook":
                        link = build_public_job_link(job_id, settings)
                        text = generate_template_fallback(job, link=link, settings=settings)
                    else:
                        text = generate_instagram_template(job)
                    category = "transaction"
                    await insert_missing_draft(session, job_id, provider, text)
                await _update_failure(session, job_id, provider, failed=False)
        except Exception:
            logger.warning("Social draft prefill failed (%s, %s, %s)", job_id, provider, category)
            try:
                async with factory.begin() as session:
                    await _update_failure(session, job_id, provider, failed=True)
            except Exception:
                logger.warning("Social draft prefill failed (%s, %s, diagnostic)", job_id, provider)


async def read_social_prefill_failures(job_id: UUID) -> dict[str, bool] | None:
    """Return a committed snapshot, or None when no fresh read is available."""
    try:
        async with async_session_factory() as session:
            return await session.scalar(select(Job.social_prefill_failures).where(Job.id == job_id))
    except Exception:
        logger.warning("Social draft prefill failed (%s, metadata_read)", job_id)
        return None
