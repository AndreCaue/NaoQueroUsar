import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSON, TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ExtractionJobStatus(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    partial = "partial"
    failed = "failed"
    cancelled = "cancelled"


class ExtractionBatchStatus(str, Enum):
    queued = "queued"
    running = "running"
    ok = "ok"
    failed = "failed"
    cancelled = "cancelled"


class ExtractionJob(Base):
    __tablename__ = "extraction_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ExtractionJobStatus] = mapped_column(
        SAEnum(
            ExtractionJobStatus,
            name="extraction_job_status",
            native_enum=True,
            create_type=False,
        ),
        nullable=False,
        server_default=text("'queued'"),
    )
    cancel_requested: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    total_batches: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    completed_batches: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    failed_batches: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    saved_pending: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    saved_needs_review: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    discarded_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    duplicate_flagged_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    cap_reached: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    max_jobs: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("500"))
    chunks: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    model_used: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    warning_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    runner_lease_token: Mapped[str | None] = mapped_column(String(36), nullable=True)
    runner_lease_expires_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("now()")
    )
    started_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )

    __table_args__ = (
        Index("ix_extraction_jobs_status", "status"),
        Index("ix_extraction_jobs_created_at", "created_at"),
    )


class ExtractionJobBatch(Base):
    __tablename__ = "extraction_job_batches"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("extraction_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    batch_index: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[ExtractionBatchStatus] = mapped_column(
        SAEnum(
            ExtractionBatchStatus,
            name="extraction_batch_status",
            native_enum=True,
            create_type=False,
        ),
        nullable=False,
        server_default=text("'queued'"),
    )
    start_offset: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    end_offset: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    input_text: Mapped[str] = mapped_column(Text, nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    saved_pending: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    saved_needs_review: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    discarded_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    duplicate_flagged_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    cap_reached: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    detected_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    extracted_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    truncated: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    divergent: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    model_used: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    warning_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_candidate_context: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("now()")
    )
    started_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint("job_id", "batch_index", name="uq_extraction_job_batches_job_index"),
        Index("ix_extraction_job_batches_job_id", "job_id"),
        Index("ix_extraction_job_batches_status", "status"),
    )


class ExtractionDiscardedItem(Base):
    __tablename__ = "extraction_discarded_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("extraction_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    batch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("extraction_job_batches.id", ondelete="CASCADE"),
        nullable=False,
    )
    batch_index: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    snippet: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("now()")
    )

    __table_args__ = (
        Index("ix_extraction_discarded_items_job_id", "job_id"),
        Index("ix_extraction_discarded_items_batch_id", "batch_id"),
    )
