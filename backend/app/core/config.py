import ipaddress
import logging
import re
from functools import lru_cache
from typing import List
from urllib.parse import urlparse

from cryptography.fernet import Fernet
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

# Cloudflare's public always-pass test secret (dev/CI only — never a real secret).
DEV_TURNSTILE_SECRET = "1x0000000000000000000000000000000AA"

# Cloudflare test secrets are 35 chars: "1x"/"2x"/"3x" + 31 chars + "AA".
# The length matters: a shorter pattern would let the always-pass key slip
# through the prod validator (D-12).
_TURNSTILE_TEST_KEY_RE = re.compile(r"^[123]x[0-9A-Za-z]{31}AA$")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ENV: str = "dev"
    DATABASE_URL: str
    ADMIN_PASSWORD_HASH: str
    JWT_SECRET: str
    JWT_EXPIRES_IN: int = 43200
    CORS_ORIGINS: str = "http://localhost:3000"
    TEST_DATABASE_URL: str | None = None

    # Groq (Phase 2) — never hardcode a model (PITFALL 1)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-20b"
    GROQ_MODEL_FALLBACK: str = "openai/gpt-oss-120b"
    GROQ_TIMEOUT_SECONDS: int = 60
    # Extraction caps/throttling (EXTR-04, PITFALL 10, D-05/D-06)
    EXTRACT_MAX_TEXT_BYTES: int = 5_242_880   # 5 MB technical safeguard (not low product cap)
    EXTRACT_MAX_JOBS: int = 500               # high configurable per-extraction ceiling (D-06)
    EXTRACT_MAX_BATCHES: int = 200            # technical safeguard for async jobs
    EXTRACT_CHUNK_MAX_TOKENS: int = 3500      # ~chars/4 heuristic; free TPM is 8K
    EXTRACT_CHUNK_DELAY_SECONDS: float = 2.5  # RPM 30 => >=2s between calls
    EXTRACT_TIMEOUT_SECONDS: int = 180        # per-batch/legacy technical timeout constant
    EXTRACT_STALE_RUNNING_SECONDS: int = 300  # stale-run recovery threshold (D-01/D-03)
    DUPLICATE_LOOKBACK_DAYS: int = 30          # D-02 duplicate candidate window (created_at)

    # Cloudflare Turnstile + rate limiting (Phase 3 — SECR-01/02/03)
    TURNSTILE_SECRET_KEY: str = ""
    TURNSTILE_SITE_KEY: str = ""
    TURNSTILE_TIMEOUT_SECONDS: float = 10.0
    REVEAL_RATE_LIMIT: str = "10/minute"     # D-06 — env-tunable, no deploy needed
    LOGIN_RATE_LIMIT: str = "5/minute"       # D-06 — env-tunable, no deploy needed

    # Chat-search público (Phase 20 — API-01..03, D-05/D-06/D-07)
    CHAT_SEARCH_RATE_LIMIT: str = "20/minute"
    CHAT_SEARCH_MAX_MESSAGE_CHARS: int = 400
    CHAT_SEARCH_INTENT_TIMEOUT_SECONDS: int = 12
    # Kill-switch operacional do chat público (QA-03/D-06). Quando false, chat-search responde desativado com guidance para busca manual.
    CHAT_SEARCH_ENABLED: bool = True

    # ESCAPE HATCH TEMPORÁRIO (desvio consciente, 2026-11-12).
    # Permite subir ENV=prod com uma chave de TESTE do Cloudflare Turnstile
    # enquanto o operador não tem domínio próprio/cadastro de widget live para
    # cadastrar o hostname da Vercel. Fail-closed por padrão: sem
    # ALLOW_TEST_TURNSTILE=true o boot continua sendo recusado (D-12). Com o
    # flag ligado o app aceita qualquer token (as chaves 1x/2x/3x são públicas),
    # então isto NÃO substitui as chaves live — desligue assim que elas entrarem.
    ALLOW_TEST_TURNSTILE: bool = False

    # Expiry sweep trigger (Phase 6 — LIFE-04, D-02).
    # Optional on purpose: when it is empty the manual endpoint answers 503
    # instead of accepting any request, so an unconfigured deploy fails CLOSED
    # instead of exposing a public hard-delete (T-06-01).
    CRON_SECRET: str = ""
    # Turns the in-process APScheduler clock off (LIFE-02/D-01). Useful for
    # multi-worker boxes and for hosts that spin down when idle, where the
    # external CRON_SECRET trigger is the reliable path instead.
    SCHEDULER_ENABLED: bool = True

    # --- Integração Social / Meta (Phase 14 - Fundação) ---
    META_APP_ID: str = ""
    META_APP_SECRET: str = ""
    META_GRAPH_VERSION: str = "v21.0"
    META_OAUTH_REDIRECT_URI: str = ""
    SOCIAL_TOKEN_ENCRYPTION_KEY: str = ""
    SOCIAL_WORKER_SECRET: str = ""
    SOCIAL_MAX_ATTEMPTS: int = 5
    SOCIAL_RETRY_DELAYS: str = "300,900,3600,10800,21600"
    SITE_PUBLIC_URL: str = ""
    # Política de conteúdo do post social (Phase 16): por padrão sem empresa/contatos.
    SOCIAL_POST_INCLUDE_CONTACT: bool = False

    # --- Instagram / Mídia IG (Phase 29) ---
    # Base pública HTTPS explícita para mídia IG (D-12). Nunca inferir de host/request.
    MEDIA_PUBLIC_BASE_URL: str = ""
    # Phase 31 (PUBL-02/PUBL-04): bounded IG publish/status polling budgets.
    IG_PUBLISH_HTTP_TIMEOUT_SECONDS: float = 20.0
    IG_STATUS_POLL_MAX_ATTEMPTS: int = 5
    IG_STATUS_POLL_DELAY_SECONDS: float = 2.0
    IG_PUBLISH_MAX_ATTEMPT_SECONDS: float = 45.0

    @model_validator(mode="after")
    def _validate_social_foundation(self) -> "Settings":
        site_url = self.SITE_PUBLIC_URL.strip()
        if site_url:
            parsed = urlparse(site_url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError("SITE_PUBLIC_URL deve ser uma URL http/https válida")

        redirect_uri = self.META_OAUTH_REDIRECT_URI.strip()
        if redirect_uri:
            parsed = urlparse(redirect_uri)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError(
                    "META_OAUTH_REDIRECT_URI deve ser uma URL http/https válida"
                )

        if self.SOCIAL_MAX_ATTEMPTS <= 0:
            raise ValueError("SOCIAL_MAX_ATTEMPTS deve ser um inteiro > 0")

        delays = self._parse_social_retry_delays(self.SOCIAL_RETRY_DELAYS)
        if not delays:
            raise ValueError(
                "SOCIAL_RETRY_DELAYS deve conter inteiros > 0 separados por vírgula (segundos)"
            )

        token_key = self.SOCIAL_TOKEN_ENCRYPTION_KEY.strip()
        if token_key:
            try:
                Fernet(token_key.encode())
            except Exception as exc:
                raise ValueError(
                    "SOCIAL_TOKEN_ENCRYPTION_KEY inválida: informe uma chave Fernet válida (32 bytes url-safe base64)"
                ) from exc

        media_base = self.MEDIA_PUBLIC_BASE_URL.strip()
        if media_base:
            parsed_media = urlparse(media_base)
            host = (parsed_media.hostname or "").strip().lower()
            is_private_or_local_ip = False
            if host:
                try:
                    ip = ipaddress.ip_address(host)
                    is_private_or_local_ip = (
                        ip.is_private
                        or ip.is_loopback
                        or ip.is_reserved
                        or ip.is_link_local
                    )
                except ValueError:
                    is_private_or_local_ip = False
            if (
                parsed_media.scheme != "https"
                or not host
                or host == "localhost"
                or host.endswith(".local")
                or is_private_or_local_ip
            ):
                raise ValueError(
                    "MEDIA_PUBLIC_BASE_URL deve ser uma URL HTTPS pública válida (não-localhost/privada)"
                )
            self.MEDIA_PUBLIC_BASE_URL = media_base.rstrip("/")

        return self

    @model_validator(mode="after")
    def _validate_ig_publish_budgets(self) -> "Settings":
        if float(self.IG_PUBLISH_HTTP_TIMEOUT_SECONDS) <= 0:
            raise ValueError("IG_PUBLISH_HTTP_TIMEOUT_SECONDS deve ser > 0")
        if int(self.IG_STATUS_POLL_MAX_ATTEMPTS) <= 0:
            raise ValueError("IG_STATUS_POLL_MAX_ATTEMPTS deve ser > 0")
        if float(self.IG_STATUS_POLL_DELAY_SECONDS) <= 0:
            raise ValueError("IG_STATUS_POLL_DELAY_SECONDS deve ser > 0")
        if float(self.IG_PUBLISH_MAX_ATTEMPT_SECONDS) <= 0:
            raise ValueError("IG_PUBLISH_MAX_ATTEMPT_SECONDS deve ser > 0")
        return self

    @staticmethod
    def _parse_social_retry_delays(raw: str) -> list[int]:
        if raw is None:
            raise ValueError(
                "SOCIAL_RETRY_DELAYS deve conter inteiros > 0 separados por vírgula (segundos)"
            )
        parts = [part.strip() for part in str(raw).split(",")]
        if not parts or any(part == "" for part in parts):
            raise ValueError(
                "SOCIAL_RETRY_DELAYS deve conter inteiros > 0 separados por vírgula (segundos)"
            )
        try:
            delays = [int(part) for part in parts]
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "SOCIAL_RETRY_DELAYS deve conter inteiros > 0 separados por vírgula (segundos)"
            ) from exc
        if any(delay <= 0 for delay in delays):
            raise ValueError(
                "SOCIAL_RETRY_DELAYS deve conter inteiros > 0 separados por vírgula (segundos)"
            )
        return delays

    @property
    def social_retry_delays_list(self) -> list[int]:
        return self._parse_social_retry_delays(self.SOCIAL_RETRY_DELAYS)

    @model_validator(mode="after")
    def _validate_turnstile(self) -> "Settings":
        """Fail closed: no secret (or a known test key) outside dev (D-11/D-12).

        ``ALLOW_TEST_TURNSTILE`` é a única saída prevista para o desvio, e é
        explícita: sem ela uma chave de teste continua derrubando o boot.
        """
        if self.ENV != "dev":
            secret = self.TURNSTILE_SECRET_KEY.strip()
            if not secret:
                raise ValueError(
                    "TURNSTILE_SECRET_KEY é obrigatória fora de dev (D-11)"
                )
            if _TURNSTILE_TEST_KEY_RE.match(secret):
                if not self.ALLOW_TEST_TURNSTILE:
                    raise ValueError(
                        "chave de teste do Cloudflare (1x/2x/3x) não é permitida fora de dev (D-12)"
                    )
                logger.warning(
                    "ALLOW_TEST_TURNSTILE=true: ENV=%s está usando uma chave de "
                    "TESTE do Cloudflare Turnstile. Qualquer token é aceito — isto "
                    "é um desvio temporário e NÃO deve ser usado em produção real. "
                    "Desative o flag quando as chaves live estiverem configuradas (D-12).",
                    self.ENV,
                )
        return self

    @model_validator(mode="after")
    def _validate_cors_origins(self) -> "Settings":
        """Fail closed on an unsafe production CORS origin (T-09-13).

        A trailing slash, a wildcard or an empty entry produces a valid
        string but never matches the browser Origin header, so the failure
        would only surface as a 400 preflight in production. Outside dev the
        process refuses to boot instead.
        """
        if self.ENV == "dev":
            return self

        origins = self.cors_origins_list
        if not origins or any(not origin for origin in origins):
            raise ValueError("CORS_ORIGINS é obrigatória fora de dev (T-09-13)")
        for origin in origins:
            if origin == "*":
                raise ValueError(
                    "CORS_ORIGINS não aceita '*' fora de dev (T-09-13)"
                )
            if origin.endswith("/"):
                raise ValueError(
                    f"CORS_ORIGINS não pode ter barra final: {origin!r} (T-09-13)"
                )
            if not origin.startswith(("http://", "https://")):
                raise ValueError(
                    f"CORS_ORIGINS inválida (sem http/https): {origin!r} (T-09-13)"
                )
        return self

    @property
    def effective_turnstile_secret(self) -> str:
        """The secret to use at runtime.

        In dev an empty secret falls back to Cloudflare's public always-pass
        key so local dev and CI run without a Cloudflare account (D-12).
        """
        secret = self.TURNSTILE_SECRET_KEY.strip()
        if secret:
            return secret
        if self.ENV == "dev":
            return DEV_TURNSTILE_SECRET
        return ""

    @property
    def cors_origins_list(self) -> List[str]:
        origins = self.CORS_ORIGINS.split(",")
        return [origin.strip() for origin in origins]

    @property
    def turnstile_mode(self) -> str:
        """``live`` | ``test`` | ``disabled`` — never reveals the secret.

        ``test`` means the effective secret is one of Cloudflare's public test
        keys (the always-pass one used in dev and CI); ``live`` means a real
        secret is in use; ``disabled`` means there is no secret at all.

        The classification lives next to the fail-closed validator so the
        test-key pattern has exactly one home in the codebase.
        """
        secret = self.effective_turnstile_secret
        if not secret:
            return "disabled"
        if _TURNSTILE_TEST_KEY_RE.match(secret):
            return "test"
        return "live"


@lru_cache
def get_settings() -> Settings:
    return Settings()
