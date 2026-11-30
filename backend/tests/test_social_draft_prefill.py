import asyncio

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import get_settings
from app.crud.social_posts import upsert_draft
from app.models.job import Job
from app.models.social_post import SocialPost, SocialPostStatus
from app.services.social import draft_prefill


@pytest.fixture
async def committed_job(engine):
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory.begin() as session:
        job = Job(title="Analista", city="Remoto", contact_email="safe@example.com")
        session.add(job)
        await session.flush()
        job_id = job.id
    try:
        yield job_id, factory
    finally:
        async with factory.begin() as session:
            await session.execute(delete(Job).where(Job.id == job_id))


async def _posts(job_id, factory):
    async with factory() as session:
        posts = await session.scalars(select(SocialPost).where(SocialPost.job_id == job_id))
        return {post.provider: post for post in posts}


async def test_manual_save_wins_when_prefill_inserts_first(committed_job, monkeypatch):
    job_id, factory = committed_job
    from app.crud import social_posts

    real_lookup = social_posts.get_by_job_provider
    observed_absence = asyncio.Event()
    prefill_committed = asyncio.Event()

    async def pause_first_lookup(session, job_id, provider, *, for_update=False):
        post = await real_lookup(session, job_id, provider, for_update=for_update)
        if not observed_absence.is_set():
            assert post is None
            observed_absence.set()
            await prefill_committed.wait()
        return post

    monkeypatch.setattr(social_posts, "get_by_job_provider", pause_first_lookup)

    async def manually_save():
        async with factory.begin() as session:
            await upsert_draft(session, job_id, text="Texto revisado", scheduled_at=None)

    async with asyncio.timeout(5):
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(manually_save())
            await observed_absence.wait()
            await draft_prefill.ensure_social_drafts(job_id, get_settings(), session_factory=factory)
            prefill_committed.set()
    assert (await _posts(job_id, factory))["facebook"].text == "Texto revisado"


@pytest.mark.parametrize("status", [
    SocialPostStatus.draft, SocialPostStatus.scheduled, SocialPostStatus.published,
])
async def test_concurrent_prefill_preserves_existing_post(committed_job, status):
    job_id, factory = committed_job
    async with factory.begin() as session:
        post = await upsert_draft(session, job_id, text="", scheduled_at=None)
        post.status = status
    await asyncio.gather(*(
        draft_prefill.ensure_social_drafts(job_id, get_settings(), session_factory=factory)
        for _ in range(2)
    ))
    posts = await _posts(job_id, factory)
    assert posts.keys() == {"facebook", "instagram"}
    assert posts["facebook"].text == ""
    assert posts["facebook"].status == status
    assert posts["instagram"].status == SocialPostStatus.draft
    assert not posts["instagram"].publish_enabled
    assert posts["instagram"].scheduled_at is None
    assert "safe@example.com" not in posts["instagram"].text


@pytest.mark.parametrize("failure_kind", ["template", "transaction"])
async def test_provider_failure_is_recorded_independently(committed_job, monkeypatch, failure_kind):
    job_id, factory = committed_job
    real_insert = draft_prefill.insert_missing_draft

    def fail_template(*args, **kwargs):
        raise RuntimeError("redacted")

    async def fail_insert(session, job_id, provider, text):
        await real_insert(session, job_id, provider, text)
        if provider == "facebook":
            raise RuntimeError("rollback insert")

    with monkeypatch.context() as patched:
        if failure_kind == "template":
            patched.setattr(draft_prefill, "generate_template_fallback", fail_template)
        else:
            patched.setattr(draft_prefill, "insert_missing_draft", fail_insert)
        await draft_prefill.ensure_social_drafts(job_id, get_settings(), session_factory=factory)
    assert (await _posts(job_id, factory)).keys() == {"instagram"}
    async with factory() as session:
        assert (await session.get(Job, job_id)).social_prefill_failures == {"facebook": True}

    await draft_prefill.ensure_social_drafts(job_id, get_settings(), session_factory=factory)
    posts = await _posts(job_id, factory)
    assert posts.keys() == {"facebook", "instagram"}
    assert not posts["facebook"].publish_enabled
    async with factory() as session:
        assert (await session.get(Job, job_id)).social_prefill_failures == {}
