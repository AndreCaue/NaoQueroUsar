"""Schemas do chat-search público (Phase 20, Phase 42 additive buckets)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.core.config import get_settings
from app.schemas.job import JobPublic
from app.services.intent.schema import IntentContract


def _max_message_chars() -> int:
    """Return configured chat message max length with a safe fallback."""
    try:
        return int(get_settings().CHAT_SEARCH_MAX_MESSAGE_CHARS)
    except Exception:
        return 400


class ChatSearchRequest(BaseModel):
    """Entrada pública não confiável para busca por linguagem natural."""

    message: str = Field(min_length=1)
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=50)

    @field_validator("message")
    @classmethod
    def _validate_message(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Mensagem é obrigatória")
        max_chars = _max_message_chars()
        if len(stripped) > max_chars:
            raise ValueError("Mensagem excede o tamanho máximo permitido")
        return stripped


class MatchMetadata(BaseModel):
    """Auditable deterministic match explanation for a chat search result."""

    bucket: Literal["exact", "approximate"]
    confirmed: list[str] = Field(default_factory=list)
    unknown: list[str] = Field(default_factory=list)
    conflicting_preferences: list[str] = Field(default_factory=list)
    reasons_ptbr: list[str] = Field(default_factory=list)


class ChatSearchMatchItem(BaseModel):
    """JobPublic wrapped with deterministic match metadata."""

    job: JobPublic
    bucket: Literal["exact", "approximate"]
    match: MatchMetadata


class ChatSearchResults(BaseModel):
    """Resultados pagináveis determinísticos, sem contato (compat + buckets)."""

    items: list[JobPublic]
    page: int
    limit: int
    total: int
    exact_items: list[ChatSearchMatchItem] = Field(default_factory=list)
    approximate_items: list[ChatSearchMatchItem] = Field(default_factory=list)
    exact_total: int = 0
    approximate_total: int = 0


class ChatSearchResponse(BaseModel):
    """Envelope server-authoritative: interpretação + resultados."""

    interpretation: IntentContract
    results: ChatSearchResults
