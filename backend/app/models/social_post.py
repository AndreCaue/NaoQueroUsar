import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import Boolean, Enum as SAEnum, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SocialPostStatus(str, Enum):
    draft = "draft"
    scheduled = "scheduled"
    publishing = "publishing"
    published = "published"
    failed = "failed"
    cancelled = "cancelled"


class SocialPost(Base):
    __tablename__ = "social_posts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=sql_text("gen_random_uuid()"),
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[SocialPostStatus] = mapped_column(
        SAEnum(SocialPostStatus, name="social_post_status", native_enum=True),
        nullable=False,
        server_default=sql_text("'draft'"),
    )
    publish_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=sql_text("false"),
    )
    consented_readiness_revision: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    scheduled_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )
    attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=sql_text("0"),
    )
    next_retry_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_post_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )
    ig_container_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ig_attempt_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    ig_attempt_page_id: Mapped[str | None] = mapped_column(String(128))
    ig_attempt_user_id: Mapped[str | None] = mapped_column(String(64))
    ig_attempt_in_flight: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=sql_text("false"),
    )
    ig_media_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ig_permalink: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ig_reconciliation_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=sql_text("false"),
    )
    ig_reconciliation_state: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ig_last_reconciled_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )
    ig_last_publish_error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=sql_text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=sql_text("now()"),
    )

    __table_args__ = (
        UniqueConstraint("job_id", "provider", name="uq_social_posts_job_provider"),
        Index("ix_social_posts_status", "status"),
        Index("ix_social_posts_scheduled_at", "scheduled_at"),
        Index("ix_social_posts_next_retry_at", "next_retry_at"),
        Index("ix_social_posts_job_id", "job_id"),
    )
