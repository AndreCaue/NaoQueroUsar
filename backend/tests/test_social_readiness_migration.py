from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import text


@pytest.mark.asyncio
async def test_readiness_migration_preserves_legacy_social_history(engine):
    def exercise(connection):
        schema = "phase36_" + uuid4().hex
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent WITH SCHEMA public"))
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA public"))
        connection.execute(text(f"CREATE SCHEMA {schema}"))
        connection.execute(text(f"SET LOCAL search_path TO {schema}, public"))
        scripts = ScriptDirectory(str(Path(__file__).resolve().parents[1] / "alembic"))
        old_revision = "0009_city_whitelist_cleanup_34"
        migration = scripts.get_revision("0010_social_draft_readiness")
        assert migration.down_revision == old_revision
        with Operations.context(MigrationContext.configure(connection)):
            for script in reversed(list(scripts.iterate_revisions(old_revision, "base"))):
                script.module.upgrade()
            connection.execute(text("""
                INSERT INTO social_accounts (provider, page_id, page_access_token, ig_user_id)
                VALUES ('facebook', '123', 'encrypted', '456')
            """))
            for status in ("draft", "scheduled", "publishing", "published", "failed", "cancelled"):
                connection.execute(text("""
                    WITH job AS (
                        INSERT INTO jobs (title, city, contact_phone)
                        VALUES (:status, 'Americana', '19999999999') RETURNING id
                    )
                    INSERT INTO social_posts
                        (job_id, provider, text, status, scheduled_at, ig_container_id, ig_media_id,
                         ig_reconciliation_required, ig_reconciliation_state)
                    SELECT id, 'instagram', :status, CAST(:status AS social_post_status),
                           now(), 'container', 'media', true, 'pending' FROM job
                """), {"status": status})
            connection.execute(text("""
                INSERT INTO social_post_logs (social_post_id, result, response_summary)
                SELECT id, 'failed', 'historical' FROM social_posts
            """))
            history = text("""
                SELECT id, status, publish_enabled, text, scheduled_at, ig_container_id,
                       ig_media_id, ig_reconciliation_required, ig_reconciliation_state
                FROM social_posts ORDER BY id
            """)
            original = connection.execute(history).all()
            for _ in range(2):
                migration.module.upgrade()
                assert connection.execute(history).all() == original
                assert connection.scalar(text("SELECT count(*) FROM social_post_logs")) == len(original)
                revisions = connection.execute(text("""
                    SELECT fb_readiness_revision, ig_readiness_revision FROM social_accounts
                """)).one()
                assert all(revisions) and revisions[0] != revisions[1]
                assert connection.scalar(text("""
                    SELECT bool_and(
                        consented_readiness_revision IS NULL AND ig_attempt_id IS NULL
                        AND ig_attempt_page_id IS NULL AND ig_attempt_user_id IS NULL
                        AND NOT ig_attempt_in_flight
                    ) FROM social_posts
                """))
                assert connection.scalar(text("SELECT social_prefill_failures FROM jobs LIMIT 1")) == {}
                with connection.begin_nested() as inserted:
                    assert connection.scalar(text("""
                        INSERT INTO social_posts (job_id, provider, text)
                        SELECT id, 'facebook', 'new' FROM jobs LIMIT 1
                        RETURNING publish_enabled
                    """)) is False
                    inserted.rollback()
                migration.module.downgrade()
                assert connection.execute(history).all() == original
                with connection.begin_nested() as inserted:
                    assert connection.scalar(text("""
                        INSERT INTO social_posts (job_id, provider, text)
                        SELECT id, 'facebook', 'new' FROM jobs LIMIT 1
                        RETURNING publish_enabled
                    """)) is True
                    inserted.rollback()

    async with engine.connect() as connection:
        async with connection.begin() as transaction:
            await connection.run_sync(exercise)
            await transaction.rollback()
