"""META-01/META-02 backend tests for Instagram readiness (Phase 29).

Offline only: Graph calls are mocked; no real Meta network calls.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest

from app.models.social_account import SocialAccount, SocialAccountStatus
from app.models.social_post import SocialPost
from app.schemas.social_integrations import MetaInstagramReadiness
from app.services.social import meta_oauth
from app.services.social.crypto import encrypt_token
from app.services.social.instagram_readiness import resolve_instagram_readiness
from app.services.social.readiness import has_publish_consent, stored_provider_readiness


class _ScalarResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value

    def scalars(self):
        return self

    def all(self):
        return [] if self._value is None else [self._value]


class _FakeSession:
    def __init__(self, account: SocialAccount | None = None, pending: bool = False):
        self.account = account
        self.pending = pending
        self.added = []

    async def execute(self, stmt, *args, **kwargs):
        sql = str(stmt)
        if "social_oauth_pending" in sql:
            return _ScalarResult(object() if self.pending else None)
        return _ScalarResult(self.account)

    def add(self, obj):
        self.added.append(obj)
        if isinstance(obj, SocialAccount):
            self.account = obj

    async def flush(self):
        return None

    async def commit(self):
        return None

    async def rollback(self):
        return None

    async def delete(self, obj):
        if self.account is obj:
            self.account = None

    async def scalar(self, *args, **kwargs):
        return self.account


def _settings() -> SimpleNamespace:
    return SimpleNamespace(
        META_APP_ID="app123",
        META_APP_SECRET="secret123",
        META_GRAPH_VERSION="v21.0",
        META_OAUTH_REDIRECT_URI="https://api.example.com/api/v1/admin/integrations/meta/oauth/callback",
        SOCIAL_TOKEN_ENCRYPTION_KEY="MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=",
        JWT_SECRET="test-meta-oauth-secret-for-unit-tests",
    )


def _connected_account(**overrides) -> SocialAccount:
    data = dict(
        id=uuid4(),
        provider="facebook",
        page_id="12345",
        page_name="Page",
        page_access_token="encrypted-token",
        status=SocialAccountStatus.connected,
        connected_at=datetime(2026, 11, 20, tzinfo=timezone.utc),
        token_checked_at=datetime(2026, 11, 21, tzinfo=timezone.utc),
        ig_user_id=None,
        ig_username=None,
        ig_readiness_state=None,
        ig_readiness_checked_at=None,
        ig_readiness_last_error_code=None,
        ig_readiness_last_error_message=None,
        fb_readiness_revision=uuid4(),
        ig_readiness_revision=uuid4(),
    )
    data.update(overrides)
    return SocialAccount(**data)


@pytest.mark.asyncio
async def test_status_includes_additive_instagram_ready_payload(monkeypatch):
    account = _connected_account(
        ig_user_id="1789001",
        ig_username="empreganoix",
        ig_readiness_state="ready",
        ig_readiness_checked_at=datetime(2026, 11, 22, tzinfo=timezone.utc),
    )
    session = _FakeSession(account)

    status = await meta_oauth.get_current_meta_status(session)

    assert status.status == "connected"
    assert status.instagram is not None
    assert status.instagram.ready is True
    assert status.instagram.state == "ready"
    assert status.instagram.ig_user_id == "1789001"
    assert status.instagram.ig_username == "empreganoix"
    assert "Conta Instagram vinculada" in (status.instagram.message or "")


@pytest.mark.asyncio
async def test_resolve_instagram_readiness_maps_graph_outcomes(monkeypatch):
    settings = _settings()

    async def _ok(_url, _params):
        return {"instagram_business_account": {"id": "1789", "username": "nqu"}}

    monkeypatch.setattr("app.services.social.instagram_readiness._graph_get_json", _ok)
    ready = await resolve_instagram_readiness(
        page_id="123", page_access_token_plain="plain", settings=settings
    )
    assert ready.state == "ready"
    assert ready.ready is True
    assert ready.ig_user_id == "1789"

    async def _missing_field_scopes_unknown(url, _params):
        if url.endswith("/debug_token"):
            return {"data": {"is_valid": True}}  # no scopes container -> inconclusive
        return {"id": "123"}

    monkeypatch.setattr(
        "app.services.social.instagram_readiness._graph_get_json",
        _missing_field_scopes_unknown,
    )
    inconclusive = await resolve_instagram_readiness(
        page_id="123", page_access_token_plain="plain", settings=settings
    )
    assert inconclusive.state == "unknown"
    assert inconclusive.ready is False
    assert inconclusive.error_code == "inconclusive_missing_ig_field"
    assert "Não foi possível confirmar o vínculo" in inconclusive.message
    assert "Reconectar" in inconclusive.message

    async def _missing_field_missing_scopes(url, _params):
        if url.endswith("/debug_token"):
            return {
                "data": {
                    "is_valid": True,
                    "scopes": ["pages_show_list", "pages_read_engagement"],
                }
            }
        return {"id": "123"}

    monkeypatch.setattr(
        "app.services.social.instagram_readiness._graph_get_json",
        _missing_field_missing_scopes,
    )
    missing_scopes = await resolve_instagram_readiness(
        page_id="123", page_access_token_plain="plain", settings=settings
    )
    assert missing_scopes.state == "missing_permissions"
    assert missing_scopes.ready is False
    assert "Reconecte" in missing_scopes.message

    async def _missing_field_scopes_present(url, _params):
        if url.endswith("/debug_token"):
            return {
                "data": {
                    "is_valid": True,
                    "scopes": [
                        "pages_show_list",
                        "pages_read_engagement",
                        "instagram_basic",
                        "instagram_content_publish",
                    ],
                }
            }
        return {"id": "123"}

    monkeypatch.setattr(
        "app.services.social.instagram_readiness._graph_get_json",
        _missing_field_scopes_present,
    )
    ambiguous = await resolve_instagram_readiness(
        page_id="123", page_access_token_plain="plain", settings=settings
    )
    # Do not assert missing_linkage from absent field alone.
    assert ambiguous.state == "unknown"
    assert ambiguous.ready is False
    assert ambiguous.error_code == "inconclusive_missing_ig_field"

    request = httpx.Request("GET", "https://graph.facebook.com/v21.0/123")
    response = httpx.Response(403, request=request, json={"error": {"code": 10, "message": "perm"}})
    err = httpx.HTTPStatusError("bad", request=request, response=response)
    setattr(err, "_safe_body", response.json())

    async def _perm(_url, _params):
        raise err

    monkeypatch.setattr("app.services.social.instagram_readiness._graph_get_json", _perm)
    denied = await resolve_instagram_readiness(
        page_id="123", page_access_token_plain="plain", settings=settings
    )
    assert denied.state in {"missing_permissions", "needs_reconnect"}
    assert denied.ready is False
    assert "Reconecte" in denied.message or "permiss" in denied.message.lower()


@pytest.mark.asyncio
async def test_verify_refreshes_instagram_readiness_without_exposing_tokens(monkeypatch):
    account = _connected_account()
    session = _FakeSession(account)
    settings = _settings()

    monkeypatch.setattr("app.services.social.crypto.decrypt_token", lambda *_args, **_kwargs: "plain-token")

    async def _classify(_token, _settings):
        return "definitive", True

    monkeypatch.setattr(meta_oauth, "_classify_current_token", _classify)

    async def _resolve(**_kwargs):
        return SimpleNamespace(
            ready=True,
            ig_user_id="1789001",
            ig_username="empreganoix",
            state="ready",
            message="Conta Instagram vinculada: @empreganoix",
            error_code=None,
        )

    monkeypatch.setattr(meta_oauth, "resolve_instagram_readiness", _resolve)

    resp = await meta_oauth.verify_current_connection(session, settings)

    assert resp.status == "connected"
    assert resp.instagram is not None
    assert resp.instagram.ig_user_id == "1789001"
    assert account.ig_user_id == "1789001"
    assert account.status == SocialAccountStatus.connected
    payload = resp.model_dump_json()
    for forbidden in ("access_token", "page_access_token", "client_secret", "EAAB", "SOCIAL_TOKEN_ENCRYPTION_KEY"):
        assert forbidden not in payload


@pytest.mark.asyncio
async def test_missing_ig_permissions_do_not_break_facebook_connection_d15(monkeypatch):
    account = _connected_account()
    session = _FakeSession(account)
    settings = _settings()

    monkeypatch.setattr("app.services.social.crypto.decrypt_token", lambda *_args, **_kwargs: "plain-token")

    async def _classify(_token, _settings):
        return "definitive", True

    monkeypatch.setattr(meta_oauth, "_classify_current_token", _classify)

    async def _resolve(**_kwargs):
        return SimpleNamespace(
            ready=False,
            ig_user_id=None,
            ig_username=None,
            state="missing_permissions",
            message="Permissões do Instagram ausentes. Reconecte para autorizar o Instagram.",
            error_code="missing_permissions",
        )

    monkeypatch.setattr(meta_oauth, "resolve_instagram_readiness", _resolve)

    resp = await meta_oauth.verify_current_connection(session, settings)

    # D-15: Facebook remains authoritative and connected when FB token is valid.
    assert resp.status == "connected"
    assert account.status == SocialAccountStatus.connected
    assert resp.instagram is not None
    assert resp.instagram.state == "missing_permissions"
    assert resp.instagram.ready is False


@pytest.mark.asyncio
async def test_verify_rotates_only_affected_revisions(monkeypatch):
    account = _connected_account(ig_user_id="ig-old", ig_readiness_state="ready")
    session = _FakeSession(account)
    token_result = ("definitive", True)
    instagram = SimpleNamespace(state="ready", ig_user_id="ig-old")

    async def classify(*args):
        return token_result

    async def probe(**kwargs):
        return instagram

    monkeypatch.setattr("app.services.social.crypto.decrypt_token", lambda *_: "token")
    monkeypatch.setattr(meta_oauth, "_classify_current_token", classify)
    monkeypatch.setattr(meta_oauth, "resolve_instagram_readiness", probe)

    facebook = stored_provider_readiness(account, "facebook")
    initial_instagram = stored_provider_readiness(account, "instagram")
    post = SocialPost(publish_enabled=True, consented_readiness_revision=initial_instagram.readiness_revision)
    assert has_publish_consent(post, initial_instagram)

    await meta_oauth.verify_current_connection(session, _settings())
    assert stored_provider_readiness(account, "facebook") == facebook
    assert stored_provider_readiness(account, "instagram") == initial_instagram

    instagram = SimpleNamespace(state="unknown", error_code="transient")
    await meta_oauth.verify_current_connection(session, _settings())
    assert stored_provider_readiness(account, "instagram") == initial_instagram

    instagram = SimpleNamespace(state="ready", ig_user_id="ig-new")
    await meta_oauth.verify_current_connection(session, _settings())
    changed_instagram = stored_provider_readiness(account, "instagram")
    assert changed_instagram.ready
    assert changed_instagram.readiness_revision != initial_instagram.readiness_revision
    assert stored_provider_readiness(account, "facebook") == facebook
    assert not has_publish_consent(post, changed_instagram)

    token_result = ("transient", False)
    await meta_oauth.verify_current_connection(session, _settings())
    assert stored_provider_readiness(account, "instagram") == changed_instagram

    token_result = ("definitive", False)
    await meta_oauth.verify_current_connection(session, _settings())
    lost_facebook = stored_provider_readiness(account, "facebook")
    lost_instagram = stored_provider_readiness(account, "instagram")
    for before, after in ((facebook, lost_facebook), (changed_instagram, lost_instagram)):
        assert not after.ready
        assert after.readiness_revision != before.readiness_revision

    token_result = ("definitive", True)
    await meta_oauth.verify_current_connection(session, _settings())
    for provider, lost in (("facebook", lost_facebook), ("instagram", lost_instagram)):
        restored = stored_provider_readiness(account, provider)
        assert restored.ready
        assert restored.readiness_revision != lost.readiness_revision


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("candidate_page", "candidate_token", "expected_reason"),
    [
        ("page-b", "token-b", "graph_error"),
        ("page-b", "token-a", "graph_error"),
        ("page-a", "token-b", "graph_error"),
        ("page-a", "token-a", "needs_reconnect"),
    ],
)
async def test_callback_definitive_failure_only_revokes_matching_connection(
    monkeypatch, candidate_page, candidate_token, expected_reason,
):
    settings = _settings()
    account = _connected_account(
        page_id="page-a",
        page_access_token=encrypt_token("token-a", settings.SOCIAL_TOKEN_ENCRYPTION_KEY),
        ig_user_id="ig-a",
        ig_readiness_state="ready",
    )
    session = _FakeSession(account)
    original = {
        provider: stored_provider_readiness(account, provider)
        for provider in ("facebook", "instagram")
    }

    async def exchange(code, _settings):
        return code

    async def pages(_token, _settings):
        return [{"page_id": candidate_page, "page_access_token": candidate_token}]

    async def invalid(token, _settings):
        assert token == candidate_token
        return "definitive", False

    monkeypatch.setattr(meta_oauth, "exchange_code_for_short_lived_user_token", exchange)
    monkeypatch.setattr(meta_oauth, "exchange_for_long_lived_user_token", exchange)
    monkeypatch.setattr(meta_oauth, "list_user_pages", pages)
    monkeypatch.setattr(meta_oauth, "_classify_current_token", invalid)

    result = await meta_oauth.process_callback(
        session,
        code="authorization-code",
        state=meta_oauth.build_meta_oauth_state(settings.JWT_SECRET),
        error=None,
        settings=settings,
    )

    assert result == {"result": "error", "reason": expected_reason}
    assert session.account is account
    for provider, before in original.items():
        after = stored_provider_readiness(account, provider)
        if expected_reason == "needs_reconnect":
            assert after.reason == "needs_reconnect"
            assert after.readiness_revision != before.readiness_revision
        else:
            assert after == before


@pytest.mark.asyncio
async def test_callback_discards_obsolete_probe_when_connection_changes(monkeypatch):
    session = _FakeSession(_connected_account())
    settings = _settings()
    probing_first = asyncio.Event()
    resume_first = asyncio.Event()

    async def token(value, _settings):
        return value

    async def pages(value, _settings):
        return [{"page_id": value, "page_access_token": value}]

    async def classify(*args):
        return "definitive", True

    async def probe(*, page_id, **kwargs):
        if page_id == "older":
            probing_first.set()
            await resume_first.wait()
        return SimpleNamespace(state="ready", ig_user_id=page_id)

    monkeypatch.setattr(meta_oauth, "exchange_code_for_short_lived_user_token", token)
    monkeypatch.setattr(meta_oauth, "exchange_for_long_lived_user_token", token)
    monkeypatch.setattr(meta_oauth, "list_user_pages", pages)
    monkeypatch.setattr(meta_oauth, "_classify_current_token", classify)
    monkeypatch.setattr(meta_oauth, "resolve_instagram_readiness", probe)

    async def callback(code):
        return await meta_oauth.process_callback(
            session, code=code, state=meta_oauth.build_meta_oauth_state(settings.JWT_SECRET),
            error=None, settings=settings,
        )

    older = asyncio.create_task(callback("older"))
    try:
        await asyncio.wait_for(probing_first.wait(), timeout=2)
        assert await callback("latest") == {"result": "connected"}
    finally:
        resume_first.set()
    assert await older == {"result": "error", "reason": "transient"}
    assert session.account.page_id == "latest"
    assert session.account.ig_user_id == "latest"
    assert len(session.added) == 1
