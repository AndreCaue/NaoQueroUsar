"""Create extraction job/batch/discarded-item tables for async admin extraction.

Revision ID: 0011_extraction_jobs
Revises: 0010_social_draft_readiness
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0011_extraction_jobs"
down_revision = "0010_social_draft_readiness"
branch_labels = None
depends_on = None


def upgrade() -> None:
    extraction_job_status = sa.Enum(
        "queued",
        "running",
        "completed",
        "partial",
        "failed",
        "cancelled",
        name="extraction_job_status",
        native_enum=True,
    )
    extraction_batch_status = sa.Enum(
        "queued",
        "running",
        "ok",
        "failed",
        "cancelled",
        name="extraction_batch_status",
        native_enum=True,
    )
    bind = op.get_bind()
    extraction_job_status.create(bind, checkfirst=True)
    extraction_batch_status.create(bind, checkfirst=True)

    op.create_table(
        "extraction_jobs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("original_text", sa.Text(), nullable=False),
        sa.Column("normalized_text", sa.Text(), nullable=False),
        sa.Column(
            "status",
            postgresql.ENUM(
                "queued",
                "running",
                "completed",
                "partial",
                "failed",
                "cancelled",
                name="extraction_job_status",
                create_type=False,
            ),
            nullable=False,
            server_default=sa.text("'queued'"),
        ),
        sa.Column("cancel_requested", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("total_batches", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("completed_batches", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("failed_batches", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("saved_pending", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("saved_needs_review", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("discarded_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("cap_reached", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("max_jobs", sa.Integer(), nullable=False, server_default=sa.text("500")),
        sa.Column("chunks", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("model_used", sa.String(length=255), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("warning_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("started_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("finished_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_extraction_jobs_status", "extraction_jobs", ["status"])
    op.create_index("ix_extraction_jobs_created_at", "extraction_jobs", ["created_at"])

    op.create_table(
        "extraction_job_batches",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("batch_index", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            postgresql.ENUM(
                "queued",
                "running",
                "ok",
                "failed",
                "cancelled",
                name="extraction_batch_status",
                create_type=False,
            ),
            nullable=False,
            server_default=sa.text("'queued'"),
        ),
        sa.Column("start_offset", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("end_offset", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("input_text", sa.Text(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("saved_pending", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("saved_needs_review", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("discarded_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("cap_reached", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("detected_count", sa.Integer(), nullable=True),
        sa.Column("extracted_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("truncated", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("divergent", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("model_used", sa.String(length=255), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("warning_message", sa.Text(), nullable=True),
        sa.Column("last_candidate_context", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("started_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("finished_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["job_id"], ["extraction_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", "batch_index", name="uq_extraction_job_batches_job_index"),
    )
    op.create_index("ix_extraction_job_batches_job_id", "extraction_job_batches", ["job_id"])
    op.create_index("ix_extraction_job_batches_status", "extraction_job_batches", ["status"])

    op.create_table(
        "extraction_discarded_items",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("batch_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("batch_index", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("snippet", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["batch_id"], ["extraction_job_batches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["extraction_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_extraction_discarded_items_job_id", "extraction_discarded_items", ["job_id"]
    )
    op.create_index(
        "ix_extraction_discarded_items_batch_id", "extraction_discarded_items", ["batch_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_extraction_discarded_items_batch_id", table_name="extraction_discarded_items")
    op.drop_index("ix_extraction_discarded_items_job_id", table_name="extraction_discarded_items")
    op.drop_table("extraction_discarded_items")

    op.drop_index("ix_extraction_job_batches_status", table_name="extraction_job_batches")
    op.drop_index("ix_extraction_job_batches_job_id", table_name="extraction_job_batches")
    op.drop_table("extraction_job_batches")

    op.drop_index("ix_extraction_jobs_created_at", table_name="extraction_jobs")
    op.drop_index("ix_extraction_jobs_status", table_name="extraction_jobs")
    op.drop_table("extraction_jobs")

    bind = op.get_bind()
    sa.Enum(name="extraction_batch_status").drop(bind, checkfirst=True)
    sa.Enum(name="extraction_job_status").drop(bind, checkfirst=True)
