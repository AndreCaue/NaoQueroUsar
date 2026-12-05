"""Pytest harness for the Phase 1 criteria suite (D-22).

Design:
- The suite runs against a dedicated test database. The URL is resolved from
  ``TEST_DATABASE_URL`` (env, then ``backend/.env``), falling back to
  ``DATABASE_URL``. If neither is configured the whole suite is skipped with a
  clear message so config-only runs do not hard-fail.
- Auth settings are forced to deterministic test values *before* any
  ``app`` module is imported (``app.core.security`` and ``app.db.session`` call
  ``get_settings()`` at import time).
- Each test runs inside an outer transaction that is rolled back at teardown,
  and the ``jobs`` table is cleared at the start of the transaction — tests are
  isolated from each other and from any pre-existing rows without ever
  committing.
- Phase 3: the Turnstile verifier is replaced by ``FakeTurnstileVerifier``
  through ``dependency_overrides`` and the in-memory limiter store is reset
  around every test, so the suite stays 100% offline and no bucket leaks from
  one test into the next (T-03-03, T-03-08).

The Turnstile **keys** are pinned to empty strings: the local ``.env`` carries
the developer's own Cloudflare keys (plan 03-05 puts the public testing keys
there) and a suite that depends on the machine it runs on breaks on someone
else's laptop. An empty secret falls back to Cloudflare's public always-pass
key (dev) and an empty site key means "no site key configured" — exactly the
state the ``/health`` test of plan 03-02 asserts. The fail-closed tests of
plan 03-01 build their own ``Settings`` with explicit init kwargs, so they
are unaffected by these two variables.
"""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bcrypt
import pytest
from dotenv import dotenv_values

# ---------------------------------------------------------------------------
# Resolve the test DB URL BEFORE importing any app module.
# ---------------------------------------------------------------------------
_BACKEND_DIR = Path(__file__).resolve().parents[1]
_FILE_ENV = dotenv_values(_BACKEND_DIR / ".env")

TEST_DATABASE_URL = (
    os.environ.get("TEST_DATABASE_URL")
    or _FILE_ENV.get("TEST_DATABASE_URL")
    or os.environ.get("DATABASE_URL")
    or _FILE_ENV.get("DATABASE_URL")
)
HAS_DB = bool(TEST_DATABASE_URL)

# Force deterministic, isolated settings for the test run. Environment
# variables take precedence over any ``.env`` values in pydantic-settings.
# A placeholder URL is only used so module-level ``get_settings()`` calls
# succeed during collection when no DB is configured — every test is skipped
# in that case, so the engine is never connected.
TEST_ADMIN_PASSWORD = "test-password"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL or (
    "postgresql+asyncpg://postgres@127.0.0.1:5432/nqu_placeholder"
)
os.environ["ADMIN_PASSWORD_HASH"] = bcrypt.hashpw(
    TEST_ADMIN_PASSWORD.encode("utf-8"), bcrypt.gensalt()
).decode("utf-8")
os.environ["JWT_SECRET"] = "test-secret-key-for-pytest-only-0123456789abcdef"
# The Turnstile keys are pinned to empty so the suite never inherits the
# developer's local ``.env`` (which carries the Cloudflare testing keys).
os.environ["TURNSTILE_SECRET_KEY"] = ""
os.environ["TURNSTILE_SITE_KEY"] = ""
if TEST_DATABASE_URL:
    os.environ["TEST_DATABASE_URL"] = TEST_DATABASE_URL

# ---------------------------------------------------------------------------
# App imports (safe now that the settings env is fixed).
# ---------------------------------------------------------------------------
from app.core.config import get_settings  # noqa: E402
from app.core.ratelimit import limiter  # noqa: E402
from app.db.session import get_session  # noqa: E402
from app.deps import get_turnstile_verifier  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models.job import Job, JobStatus  # noqa: E402
from app.services.turnstile import TurnstileResult  # noqa: E402

from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine  # noqa: E402

# Ensure the settings cache reflects the forced env values, not anything that
# may have been imported earlier.
get_settings.cache_clear()


def pytest_collection_modifyitems(config, items):
    """Skip DB-dependent tests when no test DB is configured.

    Pure unit tests introduced in Phase 16 social post generation/policy
    modules must remain runnable without a database.
    """
    if not HAS_DB:
        db_independent = {
            "test_social_post_generation.py",
            "test_social_post_policy.py",
            "test_facebook_publisher.py",
            "test_social_retry_policy.py",
            "test_social_idempotency.py",
            "test_social_publish_pipeline.py",
            "test_social_publisher.py",
            "test_instagram_publisher.py",
            "test_intent_schema.py",
            "test_intent_mapper.py",
            "test_intent_parser.py",
            "test_intent_client.py",
            "test_ig_media_card.py",
        }
        for item in items:
            path = str(getattr(item, "fspath", "")).replace("\\", "/")
            if path.rsplit("/", 1)[-1] in db_independent:
                continue
            item.add_marker(
                pytest.mark.skip(reason="TEST_DATABASE_URL/DATABASE_URL not set")
            )


class FakeTurnstileVerifier:
    """Stand-in for the real Cloudflare verifier — the suite never hits the API.

    ``outcome`` drives the answer:

    - ``"success"`` — the token is accepted;
    - ``"failure"`` — the token is refused (invalid/expired);
    - ``"timeout-or-duplicate"`` — the token was already consumed;
    - ``"error"`` — the verification itself failed (our side or Cloudflare's).

    ``action`` is the action the token was minted for. ``None`` means the stub
    does not check the binding at all; any other value makes a token minted
    for a different flow fail with ``action-mismatch`` (T-03-03).
    """

    _DEFAULT_ERROR_CODES = {
        "failure": ["invalid-input-response"],
        "timeout-or-duplicate": ["timeout-or-duplicate"],
        "error": ["internal-error"],
    }

    def __init__(
        self,
        outcome: str = "success",
        error_codes: list[str] | None = None,
        action: str | None = None,
    ) -> None:
        self.outcome = outcome
        self.error_codes = list(error_codes or [])
        self.action = action
        self.calls: list[tuple[str, str | None]] = []

    async def verify(
        self,
        token: str,
        remoteip: str | None = None,
        *,
        expected_action: str | None = None,
        idempotency_key: str | None = None,
    ) -> TurnstileResult:
        self.calls.append((token, remoteip))

        if self.outcome == "success":
            if (
                self.action is not None
                and expected_action is not None
                and self.action != expected_action
            ):
                return TurnstileResult(
                    success=False,
                    error_codes=["action-mismatch"],
                    action=self.action,
                )
            return TurnstileResult(success=True, action=self.action)

        codes = list(self.error_codes) or list(
            self._DEFAULT_ERROR_CODES.get(self.outcome, ["internal-error"])
        )
        return TurnstileResult(success=False, error_codes=codes)


@pytest.fixture
def admin_password() -> str:
    return TEST_ADMIN_PASSWORD


@pytest.fixture
async def engine():
    """A per-test async engine against the test database."""
    eng = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"statement_cache_size": 0},
        pool_pre_ping=True,
    )
    try:
        yield eng
    finally:
        await eng.dispose()


@pytest.fixture
async def db_session(engine):
    """An isolated ``AsyncSession`` wrapped in a rolled-back transaction.

    Runner code commits via its own sessions, so cleanup must be committed in a
    separate connection (not the rolled-back test transaction) to prevent leaks.
    """
    # Cleanup rows committed by runner sessions in previous tests.
    async with engine.begin() as cleanup_conn:
        await cleanup_conn.execute(text("DELETE FROM extraction_discarded_items"))
        await cleanup_conn.execute(text("DELETE FROM extraction_job_batches"))
        await cleanup_conn.execute(text("DELETE FROM extraction_jobs"))
        await cleanup_conn.execute(text("DELETE FROM jobs"))

    conn = await engine.connect()
    trans = await conn.begin()
    session = AsyncSession(
        bind=conn,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    try:
        yield session
    finally:
        await session.close()
        await trans.rollback()
        await conn.close()


@pytest.fixture
async def app(db_session, engine, monkeypatch):
    """The FastAPI app under test, with every external dependency stubbed.

    The session is redirected to the test database and the Turnstile verifier
    is replaced by :class:`FakeTurnstileVerifier`, so the whole suite runs
    **offline** — no request ever reaches Cloudflare (T-03-03).
    """
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from app.services.social import draft_prefill

    monkeypatch.setattr(
        draft_prefill,
        "async_session_factory",
        async_sessionmaker(engine, expire_on_commit=False),
    )
    application = create_app()

    async def _override_get_session():
        yield db_session

    async def _override_get_turnstile_verifier():
        return fake

    fake = FakeTurnstileVerifier()
    application.dependency_overrides[get_session] = _override_get_session
    application.dependency_overrides[get_turnstile_verifier] = (
        _override_get_turnstile_verifier
    )
    application.state.fake_turnstile = fake

    yield application

    application.dependency_overrides.clear()


@pytest.fixture
async def client(app):
    """An ``httpx.AsyncClient`` over the ASGI app, hitting the test DB."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture
async def fake_turnstile(app) -> FakeTurnstileVerifier:
    """The stub installed in place of the real Cloudflare verifier."""
    return app.state.fake_turnstile


@pytest.fixture(autouse=True)
async def reset_rate_limiter():
    """The limiter store is global — never let a bucket leak across tests."""
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture
async def seed_published_job(db_session) -> Job:
    job = Job(
        title="Vaga Publicada — Teste",
        company="Empresa A",
        activities="Atividades de teste.",
        city="Americana",
        salary="A combinar",
        contact_phone="+55 11 90000-0001",
        status=JobStatus.published,
    )
    db_session.add(job)
    await db_session.flush()
    return job


@pytest.fixture
async def seed_pending_job(db_session) -> Job:
    job = Job(
        title="Vaga Pendente — Teste",
        city="Remoto",
        contact_phone="+55 11 90000-0002",
        status=JobStatus.pending,
    )
    db_session.add(job)
    await db_session.flush()
    return job


@pytest.fixture
async def seed_expired_job(db_session) -> Job:
    job = Job(
        title="Vaga Expirada — Teste",
        city="Remoto",
        contact_phone="+55 11 90000-0003",
        status=JobStatus.published,
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db_session.add(job)
    await db_session.flush()
    return job


# ---------------------------------------------------------------------------
# Phase 17 helpers/fixtures (social publish/status/retry)
# ---------------------------------------------------------------------------


@pytest.fixture
def cron_secret_header(monkeypatch) -> dict[str, str]:
    secret = "cron-secret-test-phase17"
    monkeypatch.setattr(get_settings(), "CRON_SECRET", secret)
    return {"X-Cron-Secret": secret}


@pytest.fixture
def social_test_encryption_key(monkeypatch) -> str:
    from cryptography.fernet import Fernet

    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setattr(get_settings(), "SOCIAL_TOKEN_ENCRYPTION_KEY", key)
    monkeypatch.setenv("SOCIAL_TOKEN_ENCRYPTION_KEY", key)
    return key


@pytest.fixture
async def seed_connected_facebook_account(db_session, social_test_encryption_key):
    from app.models.social_account import SocialAccount, SocialAccountStatus
    from app.services.social.crypto import encrypt_token

    account = SocialAccount(
        provider="facebook",
        page_id="page-123",
        page_name="Pagina Teste",
        page_access_token=encrypt_token("plain-page-token", social_test_encryption_key),
        status=SocialAccountStatus.connected,
    )
    db_session.add(account)
    await db_session.flush()
    return account


@pytest.fixture
async def seed_needs_reconnect_facebook_account(db_session, social_test_encryption_key):
    from app.models.social_account import SocialAccount, SocialAccountStatus
    from app.services.social.crypto import encrypt_token

    account = SocialAccount(
        provider="facebook",
        page_id="page-123",
        page_name="Pagina Teste",
        page_access_token=encrypt_token("plain-page-token", social_test_encryption_key),
        status=SocialAccountStatus.needs_reconnect,
    )
    db_session.add(account)
    await db_session.flush()
    return account


@pytest.fixture
async def seed_social_scheduled_due_post(db_session, seed_pending_job):
    from app.models.social_post import SocialPost, SocialPostStatus

    post = SocialPost(
        job_id=seed_pending_job.id,
        provider="facebook",
        text="Post agendado devido",
        status=SocialPostStatus.scheduled,
        scheduled_at=datetime.now(timezone.utc) - timedelta(minutes=1),
        attempts=0,
    )
    db_session.add(post)
    await db_session.flush()
    return post


@pytest.fixture
async def seed_social_failed_eligible_post(db_session, seed_published_job):
    from app.models.social_post import SocialPost, SocialPostStatus

    post = SocialPost(
        job_id=seed_published_job.id,
        provider="facebook",
        text="Post falhou elegível",
        status=SocialPostStatus.failed,
        scheduled_at=datetime.now(timezone.utc) - timedelta(minutes=10),
        attempts=1,
        next_retry_at=None,
        last_error="Falha tempor?ria anterior",
        external_post_id=None,
    )
    db_session.add(post)
    await db_session.flush()
    return post


@pytest.fixture
async def seed_social_failed_ineligible_published_post(db_session, seed_published_job):
    from app.models.social_post import SocialPost, SocialPostStatus

    post = SocialPost(
        job_id=seed_published_job.id,
        provider="facebook",
        text="Post já publicado",
        status=SocialPostStatus.published,
        scheduled_at=datetime.now(timezone.utc) - timedelta(minutes=10),
        attempts=1,
        published_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        external_post_id="123_456",
        last_error=None,
    )
    db_session.add(post)
    await db_session.flush()
    return post
