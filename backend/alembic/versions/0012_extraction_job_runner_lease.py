"""Add runner lease columns to extraction_jobs.

Revision ID: 0012_extraction_job_runner_lease
Revises: 0011_extraction_jobs
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0012_extraction_job_runner_lease"
down_revision = "0011_extraction_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "extraction_jobs",
        sa.Column("runner_lease_token", sa.String(length=36), nullable=True),
    )
    op.add_column(
        "extraction_jobs",
        sa.Column("runner_lease_expires_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("extraction_jobs", "runner_lease_expires_at")
    op.drop_column("extraction_jobs", "runner_lease_token")
