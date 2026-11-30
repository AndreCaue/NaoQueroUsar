"""Persist provider readiness revisions and Instagram attempt identity.

Revision ID: 0010_social_draft_readiness
Revises: 0009_city_whitelist_cleanup_34
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0010_social_draft_readiness"
down_revision = "0009_city_whitelist_cleanup_34"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for name in ("fb_readiness_revision", "ig_readiness_revision"):
        op.add_column(
            "social_accounts",
            sa.Column(name, postgresql.UUID(), nullable=False, server_default=sa.text("gen_random_uuid()")),
        )
    op.add_column("social_posts", sa.Column("consented_readiness_revision", postgresql.UUID()))
    op.add_column("social_posts", sa.Column("ig_attempt_id", postgresql.UUID()))
    op.add_column("social_posts", sa.Column("ig_attempt_page_id", sa.String(128)))
    op.add_column("social_posts", sa.Column("ig_attempt_user_id", sa.String(64)))
    op.add_column(
        "social_posts",
        sa.Column("ig_attempt_in_flight", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.alter_column("social_posts", "publish_enabled", server_default=sa.false())
    op.add_column(
        "jobs",
        sa.Column("social_prefill_failures", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
    )


def downgrade() -> None:
    op.drop_column("jobs", "social_prefill_failures")
    op.alter_column("social_posts", "publish_enabled", server_default=sa.true())
    for name in (
        "ig_attempt_in_flight", "ig_attempt_user_id", "ig_attempt_page_id",
        "ig_attempt_id", "consented_readiness_revision",
    ):
        op.drop_column("social_posts", name)
    op.drop_column("social_accounts", "ig_readiness_revision")
    op.drop_column("social_accounts", "fb_readiness_revision")
