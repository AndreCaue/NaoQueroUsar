"""Persisted provider readiness used by review, approval and publishing."""

from dataclasses import dataclass
from uuid import UUID, uuid4

from app.models.social_account import SocialAccount, SocialAccountStatus
from app.models.social_post import SocialPost


@dataclass(frozen=True)
class ProviderReadiness:
    ready: bool
    reason: str
    readiness_revision: UUID | None = None


def stored_provider_readiness(
    account: SocialAccount | None, provider: str,
) -> ProviderReadiness:
    if provider not in {"facebook", "instagram"}:
        raise ValueError(f"Unsupported social provider: {provider}")
    if account is None or account.provider != "facebook":
        return ProviderReadiness(False, "not_connected")
    revision = (
        account.fb_readiness_revision if provider == "facebook" else account.ig_readiness_revision
    )
    if account.status != SocialAccountStatus.connected:
        reason = (
            "needs_reconnect" if account.status == SocialAccountStatus.needs_reconnect
            else "not_connected"
        )
        return ProviderReadiness(False, reason, revision)
    if provider == "facebook":
        if (account.page_id or "").strip() and (account.page_access_token or "").strip():
            return ProviderReadiness(True, "ready", revision)
        return ProviderReadiness(False, "needs_reconnect", revision)
    if account.ig_readiness_state == "ready" and (account.ig_user_id or "").strip():
        return ProviderReadiness(True, "ready", revision)
    reason = account.ig_readiness_state
    return ProviderReadiness(False, reason if reason and reason != "ready" else "unknown", revision)


def has_publish_consent(post: SocialPost, readiness: ProviderReadiness) -> bool:
    return bool(
        post.publish_enabled
        and readiness.ready
        and readiness.readiness_revision is not None
        and post.consented_readiness_revision == readiness.readiness_revision
    )


_ReadinessDestinations = tuple[tuple[bool, str], tuple[bool, str, str | None]]


def readiness_destinations(account: SocialAccount) -> _ReadinessDestinations:
    """Capture readiness and destination values before a mutation."""
    return (
        (stored_provider_readiness(account, "facebook").ready, account.page_id),
        (stored_provider_readiness(account, "instagram").ready, account.page_id, account.ig_user_id),
    )


def rotate_changed_readiness_revisions(
    account: SocialAccount, previous: _ReadinessDestinations,
) -> None:
    facebook, instagram = readiness_destinations(account)
    if facebook != previous[0]:
        account.fb_readiness_revision = uuid4()
    if instagram != previous[1]:
        account.ig_readiness_revision = uuid4()
