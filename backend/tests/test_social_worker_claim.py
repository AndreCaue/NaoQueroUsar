import pytest

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.crud.social_posts import claim_for_publishing, list_due_for_claim
from app.models.job import Job, JobStatus
from app.models.social_post import SocialPost, SocialPostStatus
from app.services.social.publish_pipeline import ClaimInterrupted, PublishClaim, process_claimed_post


@pytest.mark.asyncio
async def test_worker_limit_counts_only_authorized_posts(
    db_session, seed_published_job, seed_connected_facebook_account, monkeypatch,
):
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from app.services.social import publish_pipeline as pipeline
    from app.services.social.types import PublishResult

    now = datetime.now(timezone.utc)
    account = seed_connected_facebook_account
    another_job = Job(
        title="Outra vaga", company="Empresa", activities="Atuar",
        city="São Paulo", contact_phone="+55 11 99999-1111", status=JobStatus.published,
    )
    db_session.add(another_job)
    await db_session.flush()
    stale = SocialPost(
        job_id=seed_published_job.id, provider="facebook", text="Frozen",
        status=SocialPostStatus.scheduled, scheduled_at=now - timedelta(minutes=5),
        publish_enabled=True, consented_readiness_revision=uuid4(),
    )
    current = SocialPost(
        job_id=another_job.id, provider="facebook", text="Authorized",
        status=SocialPostStatus.scheduled, scheduled_at=now - timedelta(minutes=1),
        publish_enabled=True, consented_readiness_revision=account.fb_readiness_revision,
    )
    db_session.add_all([stale, current])
    await db_session.commit()
    monkeypatch.setattr(pipeline, "async_session_factory", async_sessionmaker(
        bind=db_session.bind, expire_on_commit=False, join_transaction_mode="create_savepoint",
    ))
    monkeypatch.setattr(pipeline, "decrypt_token", lambda *_: "mock-token")
    messages = []

    class StubPublisher:
        async def publish(self, payload):
            messages.append(payload.message)
            return PublishResult(ok=True, external_post_id="facebook-post")

    monkeypatch.setattr(pipeline, "FacebookPublisher", StubPublisher)
    assert (await pipeline.run_social_publish_cycle(post_id=stale.id))["claimed"] == 0
    result = await pipeline.run_social_publish_cycle(limit=1)
    assert result["claimed"] == result["published"] == 1
    assert (await pipeline.run_social_publish_cycle(post_id=current.id))["claimed"] == 0
    assert messages == ["Authorized"]
    await db_session.refresh(stale)
    await db_session.refresh(current)
    assert stale.status == SocialPostStatus.scheduled and stale.attempts == 0
    assert current.status == SocialPostStatus.published and current.attempts == 1


@pytest.mark.asyncio
async def test_stale_consent_does_not_consume_slot_and_revocation_returns_claim(
    db_session, seed_published_job, seed_connected_facebook_account,
):
    now = datetime.now(timezone.utc)
    account = seed_connected_facebook_account
    account.ig_readiness_state = "ready"
    account.ig_user_id = "test-ig"
    revision = account.ig_readiness_revision
    stale = SocialPost(
        job_id=seed_published_job.id, provider="facebook", text="Facebook",
        status=SocialPostStatus.scheduled, scheduled_at=now - timedelta(minutes=1),
        publish_enabled=True, consented_readiness_revision=uuid4(),
    )
    post = SocialPost(
        job_id=seed_published_job.id, provider="instagram", text="Instagram",
        status=SocialPostStatus.scheduled, scheduled_at=now - timedelta(minutes=1),
        publish_enabled=True, consented_readiness_revision=revision,
    )
    db_session.add_all([stale, post])
    await db_session.flush()

    assert await list_due_for_claim(db_session, provider="facebook", limit=1) == []
    assert await list_due_for_claim(db_session, provider="facebook", post_id=stale.id) == []
    assert await list_due_for_claim(db_session, provider="instagram", limit=1) == [post]
    assert await claim_for_publishing(db_session, post, now=now) == "claimed"
    claim = PublishClaim(post.id, revision, now, SocialPostStatus.scheduled, post.ig_attempt_id)
    await db_session.commit()
    await claim.check(db_session, post)
    account.ig_readiness_revision = uuid4()
    await db_session.commit()

    with pytest.raises(ClaimInterrupted):
        await claim.check(db_session, post, write=True)
    assert post.status == SocialPostStatus.scheduled
    assert post.scheduled_at == now - timedelta(minutes=1)
    assert post.attempts == 0
    assert not post.ig_attempt_in_flight


@pytest.mark.asyncio
async def test_recovered_ig_write_without_container_id_stays_ambiguous(
    db_session, seed_published_job, seed_connected_facebook_account, monkeypatch,
):
    from app.services.social import publish_pipeline as pipeline

    now = datetime.now(timezone.utc)
    account = seed_connected_facebook_account
    account.ig_readiness_state = "ready"
    account.ig_user_id = "test-ig"
    revision = account.ig_readiness_revision
    post = SocialPost(
        job_id=seed_published_job.id, provider="instagram", text="Instagram",
        status=SocialPostStatus.publishing, updated_at=now - timedelta(minutes=10),
        publish_enabled=True, consented_readiness_revision=revision,
        ig_attempt_id=uuid4(), ig_attempt_in_flight=True,
        ig_attempt_page_id=account.page_id, ig_attempt_user_id=account.ig_user_id,
    )
    db_session.add(post)
    await db_session.flush()
    before = now - timedelta(minutes=5)
    assert await list_due_for_claim(
        db_session, provider="instagram", recover_before=before,
    ) == [post]
    attempt_id = post.ig_attempt_id
    assert await claim_for_publishing(db_session, post, now=now, recover_before=before) == "claimed"
    claim = PublishClaim(post.id, revision, now, SocialPostStatus.failed, attempt_id)
    await db_session.commit()
    monkeypatch.setattr(pipeline, "decrypt_token", lambda *_: "mock-token")

    class NeverCallGraph:
        async def publish(self, payload):
            pytest.fail("ambiguous recovery must not create a new container")

    assert await process_claimed_post(
        db_session, post, claim=claim, publisher=NeverCallGraph(),
    ) == "failed_final"
    assert post.status == SocialPostStatus.failed
    assert post.ig_attempt_id == attempt_id
    assert post.ig_attempt_in_flight and post.ig_reconciliation_required
    assert post.next_retry_at is None


@pytest.mark.asyncio
async def test_ig_intent_and_container_survive_revocation_between_effects(
    db_session, seed_published_job, seed_connected_facebook_account,
):
    now = datetime.now(timezone.utc)
    account = seed_connected_facebook_account
    account.ig_readiness_state = "ready"
    account.ig_user_id = "test-ig"
    revision = account.ig_readiness_revision
    post = SocialPost(
        job_id=seed_published_job.id, provider="instagram", text="Instagram",
        status=SocialPostStatus.scheduled, scheduled_at=now,
        publish_enabled=True, consented_readiness_revision=revision,
    )
    db_session.add(post)
    await db_session.flush()
    assert await claim_for_publishing(db_session, post, now=now) == "claimed"
    claim = PublishClaim(post.id, revision, now, SocialPostStatus.scheduled, post.ig_attempt_id)
    await db_session.commit()
    await claim.check(db_session, post, write=True)
    await db_session.refresh(post)
    assert post.ig_attempt_in_flight
    assert (post.ig_attempt_page_id, post.ig_attempt_user_id) == (account.page_id, account.ig_user_id)
    assert post.ig_container_id is None
    await claim.check(db_session, post, container_id="created-at-meta")
    account.ig_readiness_revision = uuid4()
    await db_session.commit()

    with pytest.raises(ClaimInterrupted):
        await claim.check(db_session, post, write=True)
    assert post.status == SocialPostStatus.failed
    assert post.ig_container_id == "created-at-meta"
    assert post.ig_reconciliation_required
    assert post.ig_attempt_in_flight
    assert post.attempts == 0

from app.core.config import get_settings


@pytest.mark.asyncio
async def test_scaffold_phase17():
    assert True


@pytest.mark.asyncio
async def test_social_worker_requires_cron_secret_configured(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "CRON_SECRET", "")
    resp = await client.post(
        "/api/v1/admin/social/worker",
        headers={"X-Cron-Secret": "qualquer"},
    )
    assert resp.status_code == 503


@pytest.mark.asyncio
async def test_social_worker_rejects_missing_or_wrong_secret(client, cron_secret_header):
    resp = await client.post("/api/v1/admin/social/worker")
    assert resp.status_code == 401

    resp = await client.post(
        "/api/v1/admin/social/worker",
        headers={"X-Cron-Secret": "errado"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_social_worker_processes_cycle_idempotent_with_secret(client, cron_secret_header, monkeypatch):
    calls = {"n": 0}

    async def fake_cycle(*, post_id=None, limit=20):
        calls["n"] += 1
        # Simula 1ª execução publicando elegíveis e 2ª sem duplicar (idempotente no pipeline)
        if calls["n"] == 1:
            return {
                "claimed": 1,
                "processed": 1,
                "published": 1,
                "retried": 0,
                "failed_final": 0,
                "skipped": 0,
                "idempotent": 0,
            }
        return {
            "claimed": 0,
            "processed": 0,
            "published": 0,
            "retried": 0,
            "failed_final": 0,
            "skipped": 0,
            "idempotent": 1,
        }

    monkeypatch.setattr("app.api.v1.admin.run_social_publish_cycle", fake_cycle)

    resp = await client.post("/api/v1/admin/social/worker", headers=cron_secret_header)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "ok"
    assert body["claimed"] == 1
    assert body["processed"] == 1
    assert body["published"] == 1
    assert calls["n"] == 1

    # segunda chamada/duplo acionamento: worker protegido dispara ciclo idempotente sem duplicação
    resp = await client.post("/api/v1/admin/social/worker", headers=cron_secret_header)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["claimed"] == 0
    assert body["published"] == 0
    assert body["idempotent"] == 1
    assert calls["n"] == 2
