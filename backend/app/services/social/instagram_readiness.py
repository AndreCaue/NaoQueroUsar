from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Literal

import httpx

logger = logging.getLogger(__name__)

_GRAPH_TIMEOUT_SECONDS = 10.0

InstagramReadinessState = Literal[
    "ready",
    "not_connected",
    "missing_linkage",
    "missing_permissions",
    "needs_reconnect",
    "unknown",
]


@dataclass
class InstagramReadinessResult:
    ready: bool
    ig_user_id: str | None
    ig_username: str | None
    state: InstagramReadinessState
    message: str
    error_code: str | None = None


def _graph_base(settings: Any) -> str:
    graph_version = str(getattr(settings, "META_GRAPH_VERSION", "") or "").strip()
    if not graph_version:
        raise ValueError("META_GRAPH_VERSION ausente")
    return f"https://graph.facebook.com/{graph_version}"


async def _graph_get_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=_GRAPH_TIMEOUT_SECONDS) as client:
            resp = await client.get(url, params=params)
    except (httpx.TimeoutException, httpx.RequestError) as exc:
        raise exc

    try:
        data = resp.json()
    except ValueError:
        data = {}

    if resp.status_code >= 400:
        err = httpx.HTTPStatusError("graph_error", request=resp.request, response=resp)
        setattr(err, "_safe_body", data if isinstance(data, dict) else {})
        raise err

    if not isinstance(data, dict):
        raise ValueError("invalid_graph_payload")
    return data


def _message_for_ready(ig_user_id: str | None, ig_username: str | None) -> str:
    if ig_username:
        return f"Conta Instagram vinculada: @{ig_username}"
    if ig_user_id:
        return f"Conta Instagram vinculada (ID: {ig_user_id})."
    return "Conta Instagram vinculada."


_IG_REQUIRED_SCOPES = {"instagram_basic", "instagram_content_publish"}


def _safe_error_code(body: Any) -> int | None:
    if not isinstance(body, dict):
        return None
    err = body.get("error")
    if isinstance(err, dict):
        code = err.get("code")
        if isinstance(code, int):
            return code
        if isinstance(code, str) and code.isdigit():
            return int(code)
    return None


def _is_permission_or_scope_error(exc: httpx.HTTPStatusError) -> bool:
    status = exc.response.status_code if exc.response is not None else 0
    if status not in (400, 401, 403):
        return False
    body = getattr(exc, "_safe_body", None)
    code = _safe_error_code(body)
    # Conservative: auth/permission Graph errors on IG probe are actionable reconnect.
    if status in (401, 403):
        return True
    # Common Meta permission/code shapes: 10/200/190 etc. Treat 400 with code as actionable.
    return code is not None


def _extract_granted_scopes(debug_payload: Any) -> set[str] | None:
    """Extract scopes from /debug_token payload. Returns None when scope info is unavailable."""
    if not isinstance(debug_payload, dict):
        return None
    data = debug_payload.get("data")
    if not isinstance(data, dict):
        return None
    scopes: set[str] = set()
    found_scope_container = False
    for key in ("scopes", "granular_scopes"):
        value = data.get(key)
        if isinstance(value, list):
            found_scope_container = True
            for item in value:
                if isinstance(item, str):
                    scopes.add(item)
                elif isinstance(item, dict):
                    scope = item.get("scope")
                    if isinstance(scope, str):
                        scopes.add(scope)
    return scopes if found_scope_container else None


async def _missing_ig_scopes(page_access_token_plain: str, settings: Any) -> set[str] | None:
    """Best-effort IG scope check via /debug_token.

    Returns missing IG scopes when scope data is available; returns empty set when scopes are
    present and sufficient; returns None when scope information cannot be determined safely.
    Never raises; callers must treat None as inconclusive.
    """
    app_id = str(getattr(settings, "META_APP_ID", "") or "").strip()
    app_secret = str(getattr(settings, "META_APP_SECRET", "") or "").strip()
    if not app_id or not app_secret:
        return None
    try:
        url = f"{_graph_base(settings)}/debug_token"
        payload = await _graph_get_json(
            url,
            {
                "input_token": page_access_token_plain,
                "access_token": f"{app_id}|{app_secret}",
            },
        )
    except Exception:
        logger.warning(
            "instagram_readiness_scope_check_failed",
            extra={"error_type": "scope_check_unavailable"},
        )
        return None

    granted = _extract_granted_scopes(payload)
    if granted is None:
        return None
    return _IG_REQUIRED_SCOPES - granted


async def resolve_instagram_readiness(
    *, page_id: str, page_access_token_plain: str, settings: Any
) -> InstagramReadinessResult:
    """Resolve IG readiness for a Facebook Page.

    Uses the existing encrypted/stored Page token (plain value provided by caller).
    Returns safe actionable states; never raises raw provider errors across API boundary.
    IG readiness is additive; Facebook connection status remains authoritative for Facebook.
    """
    try:
        url = f"{_graph_base(settings)}/{page_id}"
        data = await _graph_get_json(
            url,
            {
                "fields": "instagram_business_account{id,username}",
                "access_token": page_access_token_plain,
            },
        )
    except (httpx.TimeoutException, httpx.RequestError):
        logger.warning(
            "instagram_readiness_transient_failure",
            extra={"error_type": "transient"},
        )
        return InstagramReadinessResult(
            ready=False,
            ig_user_id=None,
            ig_username=None,
            state="unknown",
            message="Não foi possível confirmar a prontidão do Instagram agora.",
            error_code="transient",
        )
    except httpx.HTTPStatusError as exc:
        if _is_permission_or_scope_error(exc):
            logger.warning(
                "instagram_readiness_permission_failure",
                extra={"error_type": "missing_permissions"},
            )
            return InstagramReadinessResult(
                ready=False,
                ig_user_id=None,
                ig_username=None,
                state="missing_permissions",
                message="Permissões do Instagram ausentes. Reconecte para autorizar o Instagram.",
                error_code="missing_permissions",
            )
        status = exc.response.status_code if exc.response is not None else 0
        if status >= 500 or status == 429:
            logger.warning(
                "instagram_readiness_transient_failure",
                extra={"error_type": "transient"},
            )
            return InstagramReadinessResult(
                ready=False,
                ig_user_id=None,
                ig_username=None,
                state="unknown",
                message="Não foi possível confirmar a prontidão do Instagram agora.",
                error_code="transient",
            )
        logger.warning(
            "instagram_readiness_graph_failure",
            extra={"error_type": "unknown"},
        )
        return InstagramReadinessResult(
            ready=False,
            ig_user_id=None,
            ig_username=None,
            state="unknown",
            message="Não foi possível confirmar a prontidão do Instagram agora.",
            error_code="graph_error",
        )
    except Exception:
        logger.warning(
            "instagram_readiness_unexpected_failure",
            extra={"error_type": "unknown"},
        )
        return InstagramReadinessResult(
            ready=False,
            ig_user_id=None,
            ig_username=None,
            state="unknown",
            message="Não foi possível confirmar a prontidão do Instagram agora.",
            error_code="unknown",
        )

    ig_raw = data.get("instagram_business_account") if isinstance(data, dict) else None
    ig = ig_raw if isinstance(ig_raw, dict) else {}
    ig_user_id = str(ig.get("id")) if ig.get("id") else None
    ig_username = ig.get("username") if isinstance(ig.get("username"), str) and ig.get("username") else None

    if ig_user_id:
        return InstagramReadinessResult(
            ready=True,
            ig_user_id=ig_user_id,
            ig_username=ig_username,
            state="ready",
            message=_message_for_ready(ig_user_id, ig_username),
            error_code=None,
        )

    # Do not infer missing linkage from an absent field alone (Meta can omit fields due to
    # permissions/scopes/app access). Prefer explicit missing_permissions when scope data confirms it;
    # otherwise return unknown with an actionable, non-assertive message.
    missing_scopes = await _missing_ig_scopes(page_access_token_plain, settings)
    if missing_scopes:
        logger.warning(
            "instagram_readiness_missing_ig_scopes",
            extra={"error_type": "missing_permissions"},
        )
        return InstagramReadinessResult(
            ready=False,
            ig_user_id=None,
            ig_username=None,
            state="missing_permissions",
            message="Permissões do Instagram ausentes. Reconecte para autorizar o Instagram.",
            error_code="missing_permissions",
        )

    logger.warning(
        "instagram_readiness_inconclusive_missing_ig_field",
        extra={"error_type": "inconclusive_missing_field"},
    )
    return InstagramReadinessResult(
        ready=False,
        ig_user_id=None,
        ig_username=None,
        state="unknown",
        message=(
            "Não foi possível confirmar o vínculo do Instagram nesta Página. "
            "Verifique se a conta Instagram Business/Creator está vinculada à Página e "
            "use Reconectar para renovar as permissões."
        ),
        error_code="inconclusive_missing_ig_field",
    )
