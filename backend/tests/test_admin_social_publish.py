import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import BackgroundTasks

from app.models.social_post import SocialPost, SocialPostStatus


VALID_CF_TOKEN = "token-de-teste"


async def _login(client, admin_password="test-password"):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"password": admin_password, "cf_token": VALID_CF_TOKEN},
    )
    assert resp.status_code == 200
    return resp.json()["access_token"]


async def _seed_pending_job(db_session):
    from app.models.job import Job, JobStatus

    job = Job(
        title="Vaga Dispatch",
        company="Empresa",
        activities="Atuar",
        city="São Paulo",
        contact_phone="+55 11 99999-1111",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()
    return job


async def _grant_publish_consent(session, account, *posts):
    account.ig_user_id = "ig-123"
    account.ig_readiness_state = "ready"
    for post in posts:
        post.publish_enabled = True
        post.consented_readiness_revision = (
            account.fb_readiness_revision if post.provider == "facebook"
            else account.ig_readiness_revision
        )
    await session.flush()


@pytest.mark.asyncio
async def test_register_requires_admin_published_job_and_current_consent(
    client, db_session, admin_password, seed_connected_facebook_account, monkeypatch,
):
    token = await _login(client, admin_password)
    headers = {"Authorization": f"Bearer {token}"}
    job = await _seed_pending_job(db_session)
    account = seed_connected_facebook_account
    revision = str(account.fb_readiness_revision)
    url = f"/api/v1/admin/jobs/{job.id}/social-post/facebook/register"
    assert (await client.post(url, json={"readiness_revision": revision})).status_code == 401
    assert (await client.post(url, headers=headers, json={"readiness_revision": revision})).status_code == 409
    assert (await client.post(
        url.replace("/facebook/", "/other/"), headers=headers, json={"readiness_revision": revision},
    )).status_code == 422
    assert (await client.patch(f"/api/v1/admin/jobs/{job.id}/approve", headers=headers)).status_code == 200
    # The committed direct-approval prefill is exercised separately. The main test
    # fixture rolls the job back, so seed its draft within that fixture's transaction.
    from app.crud.social_posts import get_by_job_provider
    post = await get_by_job_provider(db_session, job.id)
    if post is None:
        post = SocialPost(job_id=job.id, provider="facebook", text="Draft revisado")
        db_session.add(post)
        await db_session.flush()
    assert (await client.post(url, headers=headers, json={"readiness_revision": revision})).status_code == 409

    consent = await client.put(
        url.replace("/register", "/consent"),
        headers=headers, json={"enabled": True, "readiness_revision": revision},
    )
    assert consent.status_code == 200, consent.text
    assert (await client.post(
        url, headers=headers, json={"readiness_revision": str(uuid.uuid4())},
    )).status_code == 409
    dispatched = []
    monkeypatch.setattr(BackgroundTasks, "add_task", lambda _, fn, post_id: dispatched.append(post_id))
    body = {
        "readiness_revision": revision, "mode": "schedule",
        "scheduled_date": "2030-03-01", "scheduled_time": "12:00",
    }

    async def lookup_during_edit(session, job_id, provider, *, for_update=False):
        row = await get_by_job_provider(session, job_id, provider, for_update=for_update)
        if for_update or row is None:
            return row
        return SimpleNamespace(id=row.id, status=row.status, text="Texto anterior")

    with monkeypatch.context() as editing:
        editing.setattr("app.api.v1.admin.get_by_job_provider", lookup_during_edit)
        changed = await client.post(url, headers=headers, json=body)
    assert changed.status_code == 409
    assert "rascunho social mudou" in changed.json()["detail"]
    assert dispatched == []

    first = await client.post(url, headers=headers, json=body)
    second = await client.post(url, headers=headers, json={"readiness_revision": revision})
    assert first.status_code == second.status_code == 200, (first.text, second.text)
    assert first.json() == second.json()
    assert first.json()["status"] == "scheduled"
    assert first.json()["scheduled_at"] == "2030-03-01T15:00:00Z"
    assert dispatched == []


@pytest.mark.parametrize("destination", ["same", "different_page", "different_user", "legacy"])
@pytest.mark.asyncio
async def test_register_frozen_instagram_requires_compatible_destination(
    destination, client, db_session, admin_password, seed_published_job,
    seed_connected_facebook_account, monkeypatch,
):
    account = seed_connected_facebook_account
    account.ig_user_id = "current-ig"
    account.ig_readiness_state = "ready"
    previous_page = "old-page" if destination == "different_page" else account.page_id
    previous_user = "old-ig" if destination == "different_user" else account.ig_user_id
    post = SocialPost(
        job_id=seed_published_job.id, provider="instagram", text="Preserve a legenda",
        status=SocialPostStatus.failed, publish_enabled=True,
        consented_readiness_revision=uuid.uuid4(), attempts=2, last_error="Resultado ambíguo",
        ig_reconciliation_required=True, ig_reconciliation_state="needs_reconciliation",
        ig_attempt_id=uuid.uuid4() if destination != "legacy" else None,
        ig_attempt_page_id=previous_page if destination != "legacy" else None,
        ig_attempt_user_id=previous_user if destination != "legacy" else None,
        ig_container_id="container-original",
    )
    db_session.add(post)
    await db_session.flush()
    token = await _login(client, admin_password)
    headers = {"Authorization": f"Bearer {token}"}
    base = f"/api/v1/admin/jobs/{seed_published_job.id}"
    dispatched = []
    monkeypatch.setattr(BackgroundTasks, "add_task", lambda _, fn, post_id: dispatched.append(post_id))
    status = await client.get(f"{base}/instagram/social-status", headers=headers)
    metadata = status.json()
    response = await client.post(
        f"{base}/social-post/instagram/register", headers=headers,
        json={"readiness_revision": str(account.ig_readiness_revision), "reauthorize": True},
    )
    if destination == "same":
        assert metadata["can_reauthorize"]
        assert response.status_code == 200, response.text
        assert dispatched == [post.id]
        assert post.consented_readiness_revision == account.ig_readiness_revision
        assert response.json()["can_retry"]
    else:
        assert not metadata["can_reauthorize"]
        assert "conta original" in metadata["registration_block_reason"]
        assert response.status_code == 409, response.text
        assert "conta original" in response.json()["detail"]
        assert dispatched == []
        assert post.consented_readiness_revision != account.ig_readiness_revision
    assert post.ig_container_id == "container-original"
    assert (post.ig_attempt_page_id, post.ig_attempt_user_id) == (
        (None, None) if destination == "legacy" else (previous_page, previous_user)
    )
    assert post.attempts == 2 and post.text == "Preserve a legenda"


@pytest.mark.asyncio
async def test_scaffold_phase17():
    assert True


@pytest.mark.asyncio
async def test_approve_enqueues_immediate_dispatch_for_due_registered_post(
    client, db_session, admin_password, monkeypatch, seed_connected_facebook_account
):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    post = SocialPost(
        job_id=job.id,
        provider="facebook",
        text="Texto para publicar agora",
        status=SocialPostStatus.draft,
        scheduled_at=None,  # publish_now => aprovado agenda para agora
    )
    db_session.add(post)
    await _grant_publish_consent(db_session, seed_connected_facebook_account, post)

    calls = []

    def spy_add_task(self, func, *args, **kwargs):
        calls.append((getattr(func, "__name__", str(func)), args, kwargs))
        return None

    monkeypatch.setattr(BackgroundTasks, "add_task", spy_add_task)

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert body["social"]["status"] == "registered"

    # dispatch não bloqueante enfileirado para o post correto
    assert any(name == "process_social_post_safe" and args and str(args[0]) == str(post.id) for name, args, _ in calls)


@pytest.mark.asyncio
async def test_approve_without_draft_does_not_enqueue_dispatch(client, db_session, admin_password, monkeypatch):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)

    calls = []

    def spy_add_task(self, func, *args, **kwargs):
        calls.append((func, args, kwargs))
        return None

    monkeypatch.setattr(BackgroundTasks, "add_task", spy_add_task)

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert body["social"]["status"] == "skipped"
    assert calls == []


@pytest.mark.asyncio
async def test_approve_skips_invalid_ig_when_consent_revision_is_stale(
    client, db_session, admin_password, monkeypatch, seed_connected_facebook_account,
):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    fb = SocialPost(job_id=job.id, provider="facebook", text="Texto FB")
    ig = SocialPost(job_id=job.id, provider="instagram", text="A" * 2201)
    db_session.add_all([fb, ig])
    account = seed_connected_facebook_account
    await _grant_publish_consent(db_session, account, fb, ig)
    account.ig_readiness_revision = uuid.uuid4()
    await db_session.flush()

    dispatched = []
    monkeypatch.setattr(BackgroundTasks, "add_task", lambda self, _, post_id: dispatched.append(post_id))
    result = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert result.status_code == 200, result.text
    assert result.json()["job"]["status"] == "published"
    assert result.json()["social"]["status"] == "registered"
    assert dispatched == [fb.id]
    assert ig.status == SocialPostStatus.draft


@pytest.mark.asyncio
async def test_approve_remains_site_first_even_if_dispatch_enqueue_fails(client, db_session, admin_password, monkeypatch, seed_connected_facebook_account):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    post = SocialPost(
        job_id=job.id,
        provider="facebook",
        text="Texto",
        status=SocialPostStatus.draft,
        scheduled_at=None,
    )
    db_session.add(post)
    await _grant_publish_consent(db_session, seed_connected_facebook_account, post)

    def boom(self, func, *args, **kwargs):
        raise RuntimeError("dispatch fail")

    monkeypatch.setattr(BackgroundTasks, "add_task", boom)

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert body["social"]["status"] == "registered"

    get_resp = await client.get(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["status"] == "published"


@pytest.mark.asyncio
async def test_approve_dispatches_fb_and_ig_independently(
    client, db_session, admin_password, monkeypatch, seed_connected_facebook_account
):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    fb = SocialPost(
        job_id=job.id,
        provider="facebook",
        text="FB",
        status=SocialPostStatus.draft,
        scheduled_at=None,
    )
    ig = SocialPost(
        job_id=job.id,
        provider="instagram",
        text="IG",
        status=SocialPostStatus.draft,
        scheduled_at=None,
        publish_enabled=True,
    )
    db_session.add_all([fb, ig])
    await _grant_publish_consent(db_session, seed_connected_facebook_account, fb, ig)

    calls = []

    def spy_add_task(self, func, *args, **kwargs):
        calls.append((getattr(func, "__name__", str(func)), args))
        return None

    monkeypatch.setattr(BackgroundTasks, "add_task", spy_add_task)

    async def fake_prepare_ok(session, job_id, settings):
        from types import SimpleNamespace

        return SimpleNamespace(
            validation=SimpleNamespace(valid=True, code=None, message="ok")
        )

    monkeypatch.setattr("app.api.v1.admin.prepare_instagram_media", fake_prepare_ok)

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert body["social"]["status"] == "registered"
    dispatched = {str(args[0]) for name, args in calls if name == "process_social_post_safe" and args}
    assert str(fb.id) in dispatched
    assert str(ig.id) in dispatched


@pytest.mark.asyncio
async def test_approve_ig_dispatch_failure_does_not_block_fb(
    client, db_session, admin_password, monkeypatch, seed_connected_facebook_account
):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    fb = SocialPost(
        job_id=job.id, provider="facebook", text="FB", status=SocialPostStatus.draft, scheduled_at=None
    )
    ig = SocialPost(
        job_id=job.id,
        provider="instagram",
        text="IG",
        status=SocialPostStatus.draft,
        scheduled_at=None,
        publish_enabled=True,
    )
    db_session.add_all([fb, ig])
    await _grant_publish_consent(db_session, seed_connected_facebook_account, fb, ig)

    calls = []

    def spy_add_task(self, func, *args, **kwargs):
        calls.append((getattr(func, "__name__", str(func)), args))
        # fail only for IG dispatch
        if args and str(args[0]) == str(ig.id):
            raise RuntimeError("ig dispatch fail")
        return None

    monkeypatch.setattr(BackgroundTasks, "add_task", spy_add_task)

    async def fake_prepare_ok(session, job_id, settings):
        from types import SimpleNamespace

        return SimpleNamespace(validation=SimpleNamespace(valid=True, code=None, message="ok"))

    monkeypatch.setattr("app.api.v1.admin.prepare_instagram_media", fake_prepare_ok)

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert body["social"]["status"] == "registered"
    dispatched = [str(args[0]) for name, args in calls if name == "process_social_post_safe" and args]
    assert str(fb.id) in dispatched


@pytest.mark.asyncio
async def test_worker_response_includes_by_provider_breakdown(
    client, admin_password, cron_secret_header, monkeypatch
):
    token = await _login(client, admin_password)
    _ = token

    async def fake_cycle(**kwargs):
        return {
            "claimed": 2,
            "processed": 2,
            "published": 1,
            "retried": 0,
            "failed_final": 1,
            "skipped": 0,
            "idempotent": 0,
            "by_provider": {
                "facebook": {"claimed": 1, "processed": 1, "published": 1, "retried": 0, "failed_final": 0, "skipped": 0, "idempotent": 0},
                "instagram": {"claimed": 1, "processed": 1, "published": 0, "retried": 0, "failed_final": 1, "skipped": 0, "idempotent": 0},
            },
        }

    monkeypatch.setattr("app.api.v1.admin.run_social_publish_cycle", fake_cycle)

    resp = await client.post("/api/v1/admin/social/worker", headers=cron_secret_header)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "ok"
    assert body["claimed"] == 2
    assert body["by_provider"]["facebook"]["published"] == 1
    assert body["by_provider"]["instagram"]["failed_final"] == 1


@pytest.mark.asyncio
async def test_retry_provider_deterministic_and_ambiguous(client, db_session, admin_password, monkeypatch):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    fb = SocialPost(job_id=job.id, provider="facebook", text="FB", status=SocialPostStatus.failed, attempts=1, last_error="Falha temporária")
    ig = SocialPost(job_id=job.id, provider="instagram", text="IG", status=SocialPostStatus.failed, attempts=1, last_error="Falha")
    db_session.add_all([fb, ig])
    await db_session.flush()

    # omitted provider with both posts -> 409, no mutation
    resp = await client.post(
        f"/api/v1/admin/jobs/{job.id}/social-post/retry",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 409, resp.text

    # mismatched provider param -> 409 (request instagram on resolved? create case: only fb exists? test explicit mismatch)
    # create another job with only FB
    job2 = await _seed_pending_job(db_session)
    fb2 = SocialPost(job_id=job2.id, provider="facebook", text="FB2", status=SocialPostStatus.failed, attempts=1, last_error="Falha temporária")
    db_session.add(fb2)
    await db_session.flush()
    resp = await client.post(
        f"/api/v1/admin/jobs/{job2.id}/social-post/retry?provider=instagram",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 409, resp.text

    async def fake_cycle(*, post_id=None, limit=20):
        return {"claimed": 1, "processed": 1, "published": 0, "retried": 1, "failed_final": 0, "skipped": 0, "idempotent": 0, "by_provider": {}}

    monkeypatch.setattr("app.api.v1.admin.run_social_publish_cycle", fake_cycle)

    # explicit provider resolves deterministically
    resp = await client.post(
        f"/api/v1/admin/jobs/{job.id}/social-post/retry?provider=instagram",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["item"]["provider"] == "instagram"


@pytest.mark.asyncio
async def test_retry_omitted_provider_not_default_for_ig_only(client, db_session, admin_password):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    ig = SocialPost(job_id=job.id, provider="instagram", text="IG", status=SocialPostStatus.failed, attempts=1, last_error="Falha")
    db_session.add(ig)
    await db_session.flush()

    resp = await client.post(
        f"/api/v1/admin/jobs/{job.id}/social-post/retry",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 409, resp.text


@pytest.mark.asyncio
async def test_admin_social_posts_provider_filter_and_logs_safe(client, db_session, admin_password):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    fb = SocialPost(job_id=job.id, provider="facebook", text="FB", status=SocialPostStatus.published, external_post_id="fb_1", attempts=1)
    ig = SocialPost(
        job_id=job.id,
        provider="instagram",
        text="IG",
        status=SocialPostStatus.failed,
        attempts=1,
        last_error="Não foi possível confirmar a publicação no Instagram. A reconciliação será verificada antes de qualquer nova tentativa.",
        ig_container_id="c1",
        ig_media_id="m1",
        ig_permalink="https://instagram.com/p/abc",
        ig_reconciliation_required=True,
        ig_reconciliation_state="needs_reconciliation",
    )
    db_session.add_all([fb, ig])
    await db_session.flush()

    resp = await client.get(
        "/api/v1/admin/social-posts",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    items = resp.json()["items"]
    providers = {i["provider"] for i in items}
    assert "facebook" in providers and "instagram" in providers

    resp = await client.get(
        "/api/v1/admin/social-posts?provider=instagram",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(i["provider"] == "instagram" for i in items)
    ig_item = next(i for i in items if i["job_id"] == str(job.id))
    assert ig_item["published_permalink"] == "https://instagram.com/p/abc"
    assert ig_item["ig_container_id"] == "c1"
    assert ig_item["reconciliation_required"] is True
    assert "access_token" not in str(ig_item).lower()

    # logs endpoint safe
    from app.models.social_post_log import SocialPostLog

    db_session.add(
        SocialPostLog(
            social_post_id=ig.id,
            attempt_number=1,
            result="ambiguous",
            http_status=200,
            error_message="Seguro",
            response_summary="ig_ambiguous_needs_reconciliation",
            external_post_id="c1",
        )
    )
    await db_session.flush()

    resp = await client.get(
        f"/api/v1/admin/jobs/{job.id}/social-post/logs?provider=instagram",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["provider"] == "instagram"
    assert body["total"] == 1
    assert body["items"][0]["response_summary"] == "ig_ambiguous_needs_reconciliation"
    assert "access_token" not in str(body).lower()


@pytest.mark.asyncio
async def test_approve_dispatches_fb_and_ig_independently_publ01(
    client, db_session, admin_password, monkeypatch, seed_connected_facebook_account
):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    fb = SocialPost(
        job_id=job.id,
        provider="facebook",
        text="FB draft",
        status=SocialPostStatus.draft,
        scheduled_at=None,
    )
    ig = SocialPost(
        job_id=job.id,
        provider="instagram",
        text="IG draft",
        status=SocialPostStatus.draft,
        scheduled_at=None,
        publish_enabled=True,
    )
    db_session.add_all([fb, ig])
    await _grant_publish_consent(db_session, seed_connected_facebook_account, fb, ig)

    calls = []

    def spy_add_task(self, func, *args, **kwargs):
        calls.append((getattr(func, "__name__", str(func)), [str(a) for a in args]))
        return None

    monkeypatch.setattr(BackgroundTasks, "add_task", spy_add_task)

    async def fake_prepare_ok(session, job_id, settings):
        from types import SimpleNamespace

        return SimpleNamespace(
            validation=SimpleNamespace(valid=True, code=None, message="ok")
        )

    monkeypatch.setattr("app.api.v1.admin.prepare_instagram_media", fake_prepare_ok)

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert body["social"]["status"] in {"registered", "warning", "skipped"}
    dispatched_ids = {args[0] for name, args in calls if name == "process_social_post_safe" and args}
    assert str(fb.id) in dispatched_ids
    assert str(ig.id) in dispatched_ids


@pytest.mark.asyncio
async def test_approve_ig_dispatch_failure_does_not_block_fb_or_site(
    client, db_session, admin_password, monkeypatch, seed_connected_facebook_account
):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    fb = SocialPost(
        job_id=job.id, provider="facebook", text="FB", status=SocialPostStatus.draft, scheduled_at=None
    )
    ig = SocialPost(
        job_id=job.id, provider="instagram", text="IG", status=SocialPostStatus.draft, scheduled_at=None, publish_enabled=True
    )
    db_session.add_all([fb, ig])
    await _grant_publish_consent(db_session, seed_connected_facebook_account, fb, ig)

    calls = []

    def flaky_add_task(self, func, *args, **kwargs):
        name = getattr(func, "__name__", str(func))
        calls.append(str(args[0]) if args else None)
        if args and str(args[0]) == str(ig.id):
            raise RuntimeError("ig dispatch fail")
        return None

    monkeypatch.setattr(BackgroundTasks, "add_task", flaky_add_task)

    async def fake_prepare_ok(session, job_id, settings):
        from types import SimpleNamespace

        return SimpleNamespace(
            validation=SimpleNamespace(valid=True, code=None, message="ok")
        )

    monkeypatch.setattr("app.api.v1.admin.prepare_instagram_media", fake_prepare_ok)

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert str(fb.id) in calls
    assert str(ig.id) in calls


@pytest.mark.asyncio
async def test_worker_reports_mixed_provider_outcomes(client, cron_secret_header, monkeypatch):
    async def fake_cycle(**kwargs):
        return {
            "claimed": 2, "processed": 2, "published": 1, "retried": 0,
            "failed_final": 1, "skipped": 0, "idempotent": 0,
            "by_provider": {
                "facebook": {"claimed": 1, "processed": 1, "published": 1, "retried": 0, "failed_final": 0, "skipped": 0, "idempotent": 0},
                "instagram": {"claimed": 1, "processed": 1, "published": 0, "retried": 0, "failed_final": 1, "skipped": 0, "idempotent": 0},
            },
        }

    monkeypatch.setattr("app.api.v1.admin.run_social_publish_cycle", fake_cycle)
    resp = await client.post(
        "/api/v1/admin/social/worker",
        headers=cron_secret_header,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["published"] == 1
    assert body["by_provider"]["facebook"]["published"] == 1
    assert body["by_provider"]["instagram"]["failed_final"] == 1


@pytest.mark.asyncio
async def test_admin_social_posts_provider_filter_and_all(client, db_session, admin_password):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    db_session.add_all([
        SocialPost(job_id=job.id, provider="facebook", text="fb", status=SocialPostStatus.failed),
        SocialPost(job_id=job.id, provider="instagram", text="ig", status=SocialPostStatus.scheduled),
    ])
    await db_session.flush()

    resp_all = await client.get("/api/v1/admin/social-posts", headers={"Authorization": f"Bearer {token}"})
    assert resp_all.status_code == 200, resp_all.text
    items_all = resp_all.json()["items"]
    providers = {i["provider"] for i in items_all}
    assert "facebook" in providers and "instagram" in providers

    resp_fb = await client.get("/api/v1/admin/social-posts?provider=facebook", headers={"Authorization": f"Bearer {token}"})
    assert resp_fb.status_code == 200
    assert all(i["provider"] == "facebook" for i in resp_fb.json()["items"])

    resp_ig = await client.get("/api/v1/admin/social-posts?provider=instagram", headers={"Authorization": f"Bearer {token}"})
    assert resp_ig.status_code == 200
    assert all(i["provider"] == "instagram" for i in resp_ig.json()["items"])


@pytest.mark.asyncio
async def test_retry_provider_resolution_mismatch_and_omitted_ambiguity(client, db_session, admin_password, monkeypatch):
    token = await _login(client, admin_password)
    job = await _seed_pending_job(db_session)
    fb = SocialPost(job_id=job.id, provider="facebook", text="fb", status=SocialPostStatus.failed, attempts=1, next_retry_at=None)
    ig = SocialPost(job_id=job.id, provider="instagram", text="ig", status=SocialPostStatus.failed, attempts=1, next_retry_at=None,
                    ig_reconciliation_required=True, ig_reconciliation_state="needs_reconciliation")
    db_session.add_all([fb, ig])
    await db_session.flush()

    resp = await client.post(f"/api/v1/admin/jobs/{job.id}/social-post/retry", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 409, resp.text

    resp = await client.post(f"/api/v1/admin/jobs/{job.id}/social-post/retry?provider=facebook", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code in (200, 409, 400)

    job2 = await _seed_pending_job(db_session)
    ig2 = SocialPost(job_id=job2.id, provider="instagram", text="ig2", status=SocialPostStatus.failed, attempts=1,
                     ig_reconciliation_required=True, ig_reconciliation_state="needs_reconciliation")
    db_session.add(ig2)
    await db_session.flush()
    resp2 = await client.post(f"/api/v1/admin/jobs/{job2.id}/social-post/retry", headers={"Authorization": f"Bearer {token}"})
    assert resp2.status_code == 409, resp2.text

    async def fake_cycle(**kwargs):
        return {"claimed": 1, "processed": 1, "published": 0, "retried": 0, "failed_final": 1, "skipped": 0, "idempotent": 0}

    monkeypatch.setattr("app.api.v1.admin.run_social_publish_cycle", fake_cycle)
    resp3 = await client.post(
        f"/api/v1/admin/jobs/{job2.id}/social-post/retry?provider=instagram",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp3.status_code == 200, resp3.text
    assert resp3.json()["item"]["provider"] == "instagram"
