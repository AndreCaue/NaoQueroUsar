"""Admin job review integration tests (REVW-01..05 + auth gate).

Phase 5 — Admin Review Area.
Tests the admin CRUD endpoints: list by status, approve, update, delete,
and schema exposure (source_snippet + contact).

Auth: login via POST /api/v1/auth/login with password + cf_token.
Bearer token in Authorization header for all subsequent routes.
Routes are under /api/v1/admin/ prefix.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.session import get_session
from app.models.job import Job, JobStatus
from app.models.social_post import SocialPost, SocialPostStatus
from app.services.social import draft_prefill

VALID_CF_TOKEN = "token-de-teste"


@pytest.mark.parametrize("approve_directly", [False, True])
async def test_review_prefills_committed_job(
    approve_directly, app, client, engine, admin_password, monkeypatch,
):
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def isolated_session():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_session] = isolated_session
    monkeypatch.setattr(draft_prefill, "async_session_factory", factory)
    if not approve_directly:
        def fail_facebook(*args, **kwargs):
            raise RuntimeError("template failure")

        monkeypatch.setattr(draft_prefill, "generate_template_fallback", fail_facebook)

    async with factory.begin() as session:
        job = Job(title="Assistente", city="Americana", contact_email="rh@example.com")
        session.add(job)
        await session.flush()
        job_id = job.id
    path = f"/api/v1/admin/jobs/{job_id}"
    try:
        token = await _login(client, admin_password)
        headers = {"Authorization": f"Bearer {token}"}
        if approve_directly:
            response = await client.patch(f"{path}/approve", headers=headers)
            assert response.status_code == 200, response.text
            assert response.json()["job"]["status"] == "published"
            assert response.json()["social"]["status"] == "skipped"
        else:
            response = await client.put(path, json={"title": "Analista"}, headers=headers)
            assert response.status_code == 200, response.text
            assert response.json()["title"] == "Analista"
            assert response.json()["social_prefill_failures"] == {"facebook": True}
            reopened = await client.get(path, headers=headers)
            assert reopened.json()["social_prefill_failures"] == {"facebook": True}
        async with factory() as session:
            posts = list(await session.scalars(select(SocialPost).where(SocialPost.job_id == job_id)))
        expected = {"facebook", "instagram"} if approve_directly else {"instagram"}
        assert {post.provider for post in posts} == expected
        assert all(post.status == SocialPostStatus.draft and not post.publish_enabled for post in posts)
    finally:
        async with factory.begin() as session:
            await session.execute(delete(Job).where(Job.id == job_id))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _login(client, admin_password="test-password"):
    """Login and return access_token.  Headers: Authorization: Bearer {token}."""
    resp = await client.post(
        "/api/v1/auth/login",
        json={"password": admin_password, "cf_token": VALID_CF_TOKEN},
    )
    assert resp.status_code == 200, f"Login failed: {resp.status_code} {resp.text}"
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert body["access_token"]
    return body["access_token"]


# ---------------------------------------------------------------------------
# REVW-01: List by status + city filter + pagination
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_pending(client, db_session, admin_password):
    """GET /api/v1/admin/jobsstatus=pending lists pending jobs."""
    token = await _login(client, admin_password)
    # Seed 2 pending jobs
    for i in range(2):
        job = Job(
            title=f"Vaga Pendente {i}",
            city="Americana",
            contact_phone=f"+55 11 90000-{1000 + i}",
            status=JobStatus.pending,
        )
        db_session.add(job)
    await db_session.flush()

    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"status": "pending"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


@pytest.mark.asyncio
async def test_list_needs_review(client, db_session, admin_password):
    """GET /api/v1/admin/jobsstatus=needs_review lists needs_review jobs."""
    token = await _login(client, admin_password)
    # Seed 2 needs_review jobs
    for i in range(2):
        job = Job(
            title=f"Vaga Needs Review {i}",
            city="São Paulo",
            contact_phone=f"+55 11 90000-{2000 + i}",
            status=JobStatus.needs_review,
        )
        db_session.add(job)
    await db_session.flush()

    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"status": "needs_review"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


@pytest.mark.asyncio
async def test_list_city_filter(client, db_session, admin_password):
    """GET /api/v1/admin/jobscity=Americana filters by city."""
    token = await _login(client, admin_password)
    jobs = [
        Job(
            title="Vaga Nova Odessa",
            city="Nova Odessa",
            contact_phone="+55 11 90000-1111",
            status=JobStatus.pending,
        ),
        Job(
            title="Vaga Santa Barbara",
            city="Santa Bárbara d'Oeste",
            contact_phone="+55 21 90000-2222",
            status=JobStatus.pending,
        ),
        Job(
            title="Vaga Sumar",
            city="Sumaré",
            contact_phone="+55 31 90000-3333",
            status=JobStatus.pending,
        ),
        Job(
            title="Vaga Americana",
            city="Americana",
            contact_phone="+55 11 90000-4444",
            status=JobStatus.pending,
        ),
    ]
    db_session.add_all(jobs)
    await db_session.flush()

    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"city": "Americana"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["city"] == "Americana"


@pytest.mark.asyncio
async def test_list_pagination(client, db_session, admin_password):
    """GET /api/v1/admin/jobs with pagination (page/limit)."""
    token = await _login(client, admin_password)
    # Seed 5 pending jobs
    for i in range(5):
        job = Job(
            title=f"Vaga Paginacao {i}",
            city="Americana",
            contact_phone=f"+55 11 90000-{5000 + i}",
            status=JobStatus.pending,
        )
        db_session.add(job)
    await db_session.flush()

    # Page 1, limit 2
    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"status": "pending", "page": 1, "limit": 2},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["page"] == 1
    assert body["limit"] == 2
    assert body["total"] == 5
    assert len(body["items"]) == 2

    # Page 2, limit 2
    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"status": "pending", "page": 2, "limit": 2},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["page"] == 2
    assert len(body["items"]) == 2


@pytest.mark.asyncio
async def test_list_pagination_limit_cap(client, admin_password):
    """Limit above 100 is rejected with 422."""
    token = await _login(client, admin_password)
    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"limit": 101},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_list_invalid_status_422(client, admin_password):
    """Unsupported status is rejected instead of silently returning a list."""
    token = await _login(client, admin_password)
    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"status": "published"},
    )
    assert resp.status_code == 422
    assert resp.json()["detail"] == "Status inválido"


@pytest.mark.asyncio
async def test_list_unknown_city_422(client, admin_password):
    """Unknown city filter fails closed (no silently unfiltered queue)."""
    token = await _login(client, admin_password)
    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"city": "curitiba"},
    )
    assert resp.status_code == 422
    assert resp.json()["detail"] == "Cidade inválida. Use uma das cidades suportadas: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré."
@pytest.mark.asyncio
async def test_list_sort_antigas(client, db_session, admin_password):
    """sort=antigas orders by created_at ascending."""
    token = await _login(client, admin_password)
    older = Job(
        title="Vaga Antiga",
        city="Americana",
        contact_phone="+55 11 90000-1010",
        status=JobStatus.pending,
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    newer = Job(
        title="Vaga Nova",
        city="Americana",
        contact_phone="+55 11 90000-1020",
        status=JobStatus.pending,
        created_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
    )
    db_session.add_all([older, newer])
    await db_session.flush()

    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"sort": "antigas"},
    )
    assert resp.status_code == 200
    assert [item["title"] for item in resp.json()["items"]] == [
        "Vaga Antiga",
        "Vaga Nova",
    ]


# ---------------------------------------------------------------------------
# REVW-02: Approve
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_approve(client, db_session, admin_password):
    """PATCH /api/v1/admin/jobs/{id}/approve changes status to published."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Aprovar",
        city="São Paulo",
        contact_phone="+55 11 90000-5555",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert body["social"]["status"] in ("skipped", "registered", "warning")
    # Verify via GET
    get_resp = await client.get(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["status"] == "published"


@pytest.mark.asyncio
async def test_approve_404(client, db_session, admin_password):
    """PATCH /api/v1/admin/jobs/{id}/approve non-existent → 404."""
    token = await _login(client, admin_password)
    resp = await client.patch(
        f"/api/v1/admin/jobs/{uuid.uuid4()}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_approve_non_reviewable_409(client, db_session, admin_password):
    """Approving an already-published job is a conflict, not a silent re-approve."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Já Publicada",
        city="Americana",
        contact_phone="+55 11 90000-2020",
        status=JobStatus.published,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 409
    assert "fila de revisão" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_approve_refreshes_expires_at(client, db_session, admin_password):
    """Approving restarts the 14-day TTL, even for a job that waited in the queue."""
    token = await _login(client, admin_password)
    stale = datetime.now(timezone.utc) - timedelta(days=3)
    job = Job(
        title="Vaga Antiga na Fila",
        city="Americana",
        contact_phone="+55 11 90000-3030",
        status=JobStatus.pending,
        created_at=stale,
        expires_at=stale,
    )
    db_session.add(job)
    await db_session.flush()

    before = datetime.now(timezone.utc)
    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    expires_at = datetime.fromisoformat(resp.json()["job"]["expires_at"])
    assert expires_at > before


# ---------------------------------------------------------------------------
# REVW-03: Update
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_update(client, db_session, admin_password):
    """PUT /api/v1/admin/jobs/{id} updates all fields."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Update",
        city="Americana",
        contact_phone="+55 11 90000-6666",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.put(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Vaga Atualizada",
            "company": "Empresa X",
            "activities": "Atividades atualizadas",
            "requirements": "Requisitos atualizados",
            "salary": "R$ 5.000",
            "benefits": "Vale refeição + vale transporte",
            "city": "Nova Odessa",
            "contact_email": "contato@empresa.com",
            "contact_phone": "",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["title"] == "Vaga Atualizada"
    assert body["company"] == "Empresa X"
    assert body["city"] == "Nova Odessa"
    assert body["contact_email"] == "contato@empresa.com"


@pytest.mark.asyncio
async def test_update_no_contact_422(client, db_session, admin_password):
    """PUT clearing both contacts → 422 with pt-BR detail."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Update",
        city="Americana",
        contact_phone="+55 11 90000-6666",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.put(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Vaga Atualizada",
            "contact_email": "",
            "contact_phone": "",
        },
    )
    assert resp.status_code == 422
    assert "contato" in resp.text


@pytest.mark.asyncio
async def test_update_bad_city_422(client, db_session, admin_password):
    """PUT with invalid city → 422 with pt-BR detail."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Update",
        city="Americana",
        contact_phone="+55 11 90000-6666",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.put(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Vaga Atualizada",
            "city": "Cidade Inexistente",
        },
    )
    assert resp.status_code == 422
    assert "Cidade inválida" in resp.text


@pytest.mark.asyncio
async def test_update_blank_title_422(client, db_session, admin_password):
    """Blank/null titles are rejected at the schema, not blamed on the contact."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Update",
        city="Americana",
        contact_phone="+55 11 90000-4444",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    for payload in ({"title": "   "}, {"title": None}):
        resp = await client.put(
            f"/api/v1/admin/jobs/{job.id}",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )
        assert resp.status_code == 422
        assert "Título" in resp.text
        assert "contato" not in resp.text


# ---------------------------------------------------------------------------
# REVW-04: Delete
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete(client, db_session, admin_password):
    """DELETE /api/v1/admin/jobs/{id} hard delete."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Excluir",
        city="São Paulo",
        contact_phone="+55 11 90000-7777",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.delete(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 204

    # Verify deletion via GET → 404
    get_resp = await client.get(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_404(client, db_session, admin_password):
    """DELETE non-existent → 404."""
    token = await _login(client, admin_password)
    resp = await client.delete(
        f"/api/v1/admin/jobs/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# REVW-05: Schema includes source_snippet + contact
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_schema_includes_snippet_contact(client, db_session, admin_password):
    """JobAdmin schema includes source_snippet and contact fields."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Schema",
        city="Americana",
        contact_email="teste@email.com",
        contact_phone="+55 11 90000-8888",
        status=JobStatus.pending,
        source_snippet="Texto-fonte de exemplo para teste.",
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.get(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "source_snippet" in body, "JobAdmin must include source_snippet"
    assert "contact_email" in body, "JobAdmin must include contact_email"
    assert "contact_phone" in body, "JobAdmin must include contact_phone"
    assert body["source_snippet"] == "Texto-fonte de exemplo para teste."


# ---------------------------------------------------------------------------
# Auth gate: all admin routes reject unauthenticated
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_requires_auth(client, db_session, admin_password):
    """All admin job routes return 401 without Bearer token."""
    # List
    resp = await client.get("/api/v1/admin/jobs")
    assert resp.status_code == 401

    # Approve
    job = Job(
        title="Vaga",
        city="Americana",
        contact_phone="+55 11 90000-9999",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
    )
    assert resp.status_code == 401

    # Update
    resp = await client.put(
        f"/api/v1/admin/jobs/{job.id}",
    )
    assert resp.status_code == 401

    # Delete
    resp = await client.delete(
        f"/api/v1/admin/jobs/{job.id}",
    )
    assert resp.status_code == 401

    # Detail
    resp = await client.get(f"/api/v1/admin/jobs/{job.id}")
    assert resp.status_code == 401

    # Me
    resp = await client.get("/api/v1/admin/me")
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# SALR-02: Salary normalization on admin write boundaries
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_update_salary_omitted_does_not_mutate(client, db_session, admin_password):
    """PUT omitting salary preserves existing DB salary (D-01)."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Salário Preservado",
        city="Americana",
        contact_phone="+55 11 90000-7001",
        salary="R$ 2.500",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.put(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Vaga Salário Preservado"},
    )
    assert resp.status_code == 200
    assert resp.json()["salary"] == "R$ 2.500"


@pytest.mark.asyncio
@pytest.mark.parametrize("salary_value", [None, "", "   "])
async def test_update_salary_null_blank_whitespace_normalizes_to_a_combinar(
    client, db_session, admin_password, salary_value
):
    """PUT with explicit null/blank/whitespace salary normalizes to A combinar (D-02/D-03)."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Salário Normalizar",
        city="Americana",
        contact_phone="+55 11 90000-7002",
        salary="R$ 9.999",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.put(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"salary": salary_value},
    )
    assert resp.status_code == 200
    assert resp.json()["salary"] == "A combinar"


@pytest.mark.asyncio
async def test_update_salary_trims_non_empty(client, db_session, admin_password):
    """PUT with explicit non-empty salary trims surrounding whitespace (D-04)."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Salário Trim",
        city="Americana",
        contact_phone="+55 11 90000-7003",
        salary="R$ 1.000",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.put(
        f"/api/v1/admin/jobs/{job.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"salary": "  R$ 3.000  "},
    )
    assert resp.status_code == 200
    assert resp.json()["salary"] == "R$ 3.000"


@pytest.mark.asyncio
@pytest.mark.parametrize("stored_salary", [None, "", "   "])
async def test_approve_normalizes_missing_blank_salary(
    client, db_session, admin_password, stored_salary
):
    """Approve normalizes missing/blank/whitespace salary to A combinar (D-05)."""
    token = await _login(client, admin_password)
    suffix = {None: "0", "": "1", "   ": "2"}[stored_salary]
    job = Job(
        title=f"Vaga Aprovar Salário {stored_salary!r}",
        city="Americana",
        contact_phone=f"+55 11 90000-71{suffix}",
        salary=stored_salary,
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert body["job"]["salary"] == "A combinar"


@pytest.mark.asyncio
async def test_approve_preserves_explicit_non_empty_salary(client, db_session, admin_password):
    """Approve preserves explicit non-empty salary as-is, no unnecessary mutation (D-06)."""
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Aprovar Salário Explícito",
        city="Americana",
        contact_phone="+55 11 90000-7200",
        salary="  R$ 4.000  ",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.patch(
        f"/api/v1/admin/jobs/{job.id}/approve",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["job"]["status"] == "published"
    assert body["job"]["salary"] == "  R$ 4.000  "


@pytest.mark.asyncio
async def test_admin_list_counts_and_duplicate_review_evidence(client, db_session, admin_password):
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Duplicada",
        city="Americana",
        contact_phone="+55 19 99999-0001",
        status=JobStatus.needs_review,
        review_evidence={
            "reasons": ["Duplicata exata: mesmo t?tulo, mesma cidade e mesmo contato j? existente."],
            "missing_fields": [],
            "duplicate": {
                "kind": "duplicate",
                "duplicate_type": "exact",
                "score": 1.0,
                "matched_fields": ["title", "city", "contact_phone"],
                "reason": "Duplicata exata: mesmo t?tulo, mesma cidade e mesmo contato j? existente.",
                "candidates": [],
            },
        },
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"status": "needs_review"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["counts"]["pending"] >= 0
    assert body["counts"]["needs_review"] >= 1
    assert body["counts"]["duplicates"] >= 1
    assert "incomplete" in body["counts"]
    item = next(i for i in body["items"] if i["title"] == "Vaga Duplicada")
    assert item["review_evidence"]["duplicate"]["duplicate_type"] == "exact"
    assert item["review_evidence"]["duplicate"]["reason"]


@pytest.mark.asyncio
async def test_admin_list_non_duplicate_needs_review_reason_exposed(client, db_session, admin_password):
    token = await _login(client, admin_password)
    job = Job(
        title="Vaga Cidade Invalida",
        city="Americana",
        contact_phone="+55 19 99999-0002",
        status=JobStatus.needs_review,
        review_evidence={
            "reasons": ["cidade fora da whitelist regional (cidades suportadas: Americana, Nova Odessa, Santa B?rbara d'Oeste, Sumar?)"],
            "missing_fields": ["city"],
            "duplicate": None,
        },
    )
    db_session.add(job)
    await db_session.flush()

    resp = await client.get(
        "/api/v1/admin/jobs",
        headers={"Authorization": f"Bearer {token}"},
        params={"status": "needs_review"},
    )
    assert resp.status_code == 200
    body = resp.json()
    item = next(i for i in body["items"] if i["title"] == "Vaga Cidade Invalida")
    assert "city" in item["review_evidence"]["missing_fields"]
    assert any("whitelist regional" in r for r in item["review_evidence"]["reasons"])
    assert item["review_evidence"].get("duplicate") is None
    assert body["counts"]["incomplete"] >= 1


def test_jobpublic_has_no_review_evidence_field():
    from app.schemas.job import JobPublic

    assert "review_evidence" not in JobPublic.model_fields
