"""CITY-02 (Phase 34): deterministic cleanup of jobs outside v1.6 whitelist.

Validates the cleanup contract on the test database:
- out-of-whitelist jobs are removed across all statuses
- in-whitelist jobs are preserved
- FK cascades remove dependent social rows for deleted jobs

Note: This test executes the same deterministic DELETE statement used by the
Alembic migration (0009_city_whitelist_cleanup_34.py). It does not run full
`alembic upgrade` inside the pytest transaction; migration structure/markers are
covered by static assertions and the migration file itself.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import func, select, text

from app.models.job import Job, JobStatus
from app.models.social_media_asset import SocialMediaAsset
from app.models.social_post import SocialPost, SocialPostStatus

WHITELIST = ("Americana", "Nova Odessa", "Santa Bárbara d'Oeste", "Sumaré")
OUTSIDE_WHITELIST_SQL = (
    "city NOT IN ('Americana', 'Nova Odessa', 'Santa Bárbara d''Oeste', 'Sumaré')"
)
DELETE_OUTSIDE_WHITELIST_SQL = (
    "DELETE FROM jobs WHERE city NOT IN "
    "('Americana', 'Nova Odessa', 'Santa Bárbara d''Oeste', 'Sumaré')"
)
MIGRATION_PATH = (
    Path(__file__).resolve().parents[1]
    / "alembic"
    / "versions"
    / "0009_city_whitelist_cleanup_34.py"
)


def _make_job(*, title: str, city: str, status: JobStatus) -> Job:
    return Job(
        title=title,
        city=city,
        status=status,
        contact_phone="+55 19 99999-0000",
        salary="A combinar",
    )


@pytest.mark.asyncio
async def test_city_cleanup_removes_out_of_whitelist_all_statuses_and_preserves_whitelist(
    db_session,
):
    # Out-of-whitelist across statuses (includes Remoto, D-04/D-08).
    sao_paulo = _make_job(
        title="Vaga SP publicada",
        city="São Paulo",
        status=JobStatus.published,
    )
    rio = _make_job(
        title="Vaga RJ pendente",
        city="Rio de Janeiro",
        status=JobStatus.pending,
    )
    bh = _make_job(
        title="Vaga BH revisão",
        city="Belo Horizonte",
        status=JobStatus.needs_review,
    )
    remoto = _make_job(
        title="Vaga Remoto inválida",
        city="Remoto",
        status=JobStatus.invalid,
    )
    americana = _make_job(
        title="Vaga Americana whitelist",
        city="Americana",
        status=JobStatus.published,
    )
    db_session.add_all([sao_paulo, rio, bh, remoto, americana])
    await db_session.flush()

    # FK impact seed (D-03): social rows tied to an out-of-whitelist job should
    # be removed by cascade when the job is deleted.
    social_post = SocialPost(
        job_id=sao_paulo.id,
        provider="facebook",
        text="Post vinculado a job fora da whitelist",
        status=SocialPostStatus.draft,
    )
    db_session.add(social_post)
    await db_session.flush()

    media_asset = SocialMediaAsset(
        job_id=sao_paulo.id,
        provider="instagram",
        version_hash="a" * 64,
        template_version="v1",
        mime_type="image/jpeg",
        width=1080,
        height=1350,
        byte_size=3,
        image_bytes=b"jpg",
        provenance_json='{"source":"test"}',
    )
    db_session.add(media_asset)
    await db_session.flush()

    outside_before = int(
        (
            await db_session.scalar(
                text(f"SELECT COUNT(*)::int FROM jobs WHERE {OUTSIDE_WHITELIST_SQL}")
            )
        )
        or 0
    )
    assert outside_before == 4

    await db_session.execute(text(DELETE_OUTSIDE_WHITELIST_SQL))
    await db_session.flush()

    outside_after = int(
        (
            await db_session.scalar(
                text(f"SELECT COUNT(*)::int FROM jobs WHERE {OUTSIDE_WHITELIST_SQL}")
            )
        )
        or 0
    )
    assert outside_after == 0

    remaining_titles = set(
        (await db_session.scalars(select(Job.title))).all()
    )
    assert "Vaga Americana whitelist" in remaining_titles
    assert remaining_titles == {"Vaga Americana whitelist"}

    # Cascade expectations for D-03 inventory context.
    social_posts_remaining = int(
        (
            await db_session.scalar(
                select(func.count()).select_from(SocialPost).where(SocialPost.job_id == sao_paulo.id)
            )
        )
        or 0
    )
    social_assets_remaining = int(
        (
            await db_session.scalar(
                select(func.count())
                .select_from(SocialMediaAsset)
                .where(SocialMediaAsset.job_id == sao_paulo.id)
            )
        )
        or 0
    )
    assert social_posts_remaining == 0
    assert social_assets_remaining == 0


def test_city_cleanup_migration_file_contains_required_markers():
    assert MIGRATION_PATH.exists(), f"Missing migration: {MIGRATION_PATH}"
    content = MIGRATION_PATH.read_text(encoding="utf-8")

    assert "DELETE FROM jobs WHERE city NOT IN" in content
    assert "'Americana'" in content
    assert "'Nova Odessa'" in content
    assert "Santa Bárbara d''Oeste" in content
    assert "'Sumaré'" in content
    assert "[CITY-34 CLEANUP PRE]" in content
    assert "[CITY-34 CLEANUP POST]" in content
    assert "downgrade" in content
    assert "pass" in content or "NotImplementedError" in content
    assert "irreversib" in content.lower() or "backup" in content.lower()
