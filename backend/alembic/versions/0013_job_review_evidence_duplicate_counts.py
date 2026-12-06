"""Add review evidence and duplicate counters.

Revision ID: 0013_job_review_evidence_duplicate_counts
Revises: 0012_extraction_job_runner_lease
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0013_job_review_evidence_duplicate_counts"
down_revision = "0012_extraction_job_runner_lease"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "jobs",
        sa.Column("review_evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "extraction_jobs",
        sa.Column(
            "duplicate_flagged_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.add_column(
        "extraction_job_batches",
        sa.Column(
            "duplicate_flagged_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )


def downgrade() -> None:
    op.drop_column("extraction_job_batches", "duplicate_flagged_count")
    op.drop_column("extraction_jobs", "duplicate_flagged_count")
    op.drop_column("jobs", "review_evidence")
