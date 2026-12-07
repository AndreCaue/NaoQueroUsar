"""Schemas do chat-search público (Phase 20, Phase 42 additive buckets, Phase 43 memory/no-results)."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.config import get_settings
from app.schemas.job import JobPublic
from app.services.intent.schema import IntentContract, SearchCriteria


def _max_message_chars() -> int:
    """Return configured chat message max length with a safe fallback."""
    try:
        return int(get_settings().CHAT_SEARCH_MAX_MESSAGE_CHARS)
    except Exception:
        return 400


class ChatSearchRequest(BaseModel):
    """Entrada pública não confiável para busca por linguagem natural."""

    message: str = ""
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=50)
    previous_criteria: SearchCriteria | None = None
    shown_job_ids: list[uuid.UUID] = Field(default_factory=list, max_length=50)
    action: Literal["search", "apply_criteria", "reset"] = "search"
    criteria_override: SearchCriteria | None = None

    @field_validator("message")
    @classmethod
    def _validate_message_length(cls, value: str) -> str:
        stripped = value.strip()
        max_chars = _max_message_chars()
        if len(stripped) > max_chars:
            raise ValueError("Mensagem excede o tamanho máximo permitido")
        return stripped

    @model_validator(mode="after")
    def _validate_message_for_action(self) -> ChatSearchRequest:
        if self.action == "search" and not self.message:
            raise ValueError("Mensagem é obrigatória")
        return self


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


class RelaxationSuggestion(BaseModel):
    """Leave-one-out relaxation chip backed by real published job counts."""

    id: str
    label_ptbr: str
    result_count: int
    exact_count: int
    approximate_count: int
    relaxed_criteria: SearchCriteria


class ChatComparisonItem(BaseModel):
    """Structured job row for deterministic 2-3 job comparison without contacts."""

    job_id: uuid.UUID
    title: str
    company: str | None = None
    city: str
    salary: str
    work_mode: str
    contract_type: str
    benefits: list[str] = Field(default_factory=list)
    requirements: str
    schedule: str


class ChatComparisonBlock(BaseModel):
    """Structured comparison block returned on compare follow-up turns."""

    summary: str | None = None
    items: list[ChatComparisonItem] = Field(default_factory=list)


class ChatSearchResults(BaseModel):
    """Resultados pagináveis determinísticos, sem contato (compat + buckets + Phase 43)."""

    items: list[JobPublic]
    page: int
    limit: int
    total: int
    exact_items: list[ChatSearchMatchItem] = Field(default_factory=list)
    approximate_items: list[ChatSearchMatchItem] = Field(default_factory=list)
    exact_total: int = 0
    approximate_total: int = 0
    alternatives: list[ChatSearchMatchItem] = Field(default_factory=list)
    relaxations: list[RelaxationSuggestion] = Field(default_factory=list)
    comparison: ChatComparisonBlock | None = None
    assistant_message: str | None = None
    active_criteria: SearchCriteria | None = None
    turn_operation: str | None = None


class ChatSearchResponse(BaseModel):
    """Envelope server-authoritative: interpretação + resultados."""

    interpretation: IntentContract
    results: ChatSearchResults
