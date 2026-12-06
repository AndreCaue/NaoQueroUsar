"""Contracts for POST /api/v1/admin/extract (D-01, D-02, D-07).

The endpoint (app/api/v1/extract.py) is the only surface that imports these;
the extraction core (app/services/extraction) never depends on HTTP schemas.

``alerts`` carries human-readable pt-BR warnings assembled from the
``ALERT_*`` format templates below (D-07): divergence alert, truncation
alert and the discarded-count notice. Templates are module constants so
tests can match them verbatim instead of hardcoding duplicated strings.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

# --- pt-BR alert format templates (D-07) -----------------------------------
ALERT_DIVERGENCE = (
    "⚠️ Divergência: o texto indica {detected_count} vaga(s), "
    "mas {extracted_count} foram extraídas — confira se falta conteúdo "
    "e cole o restante."
)
ALERT_TRUNCATED = (
    "⚠️ Resposta truncada pelo modelo (finish_reason=length) — "
    "cole o restante em um novo envio."
)
ALERT_DISCARDED = "{n} vaga(s) descartada(s) — veja os motivos abaixo."
ALERT_MAX_JOBS = (
    "⚠️ O envio excedeu o limite de vagas por extração — parte do conteúdo "
    "foi descartado; cole o restante em um novo envio."
)
ALERT_CAP_REACHED = (
    "Limite de {max_jobs} vagas por extração atingido. As vagas até o limite foram "
    "mantidas e o texto original foi preservado. Divida o texto restante em uma nova "
    "extração ou ajuste EXTRACT_MAX_JOBS."
)


class ExtractRequest(BaseModel):
    """Raw pasted text from the admin (source of truth for extraction)."""

    text: str = Field(min_length=1)


class DiscardedJob(BaseModel):
    """One discarded candidate in the summary — reason + source anchor."""

    reason: str
    snippet: str


class ExtractSummaryResponse(BaseModel):
    """pt-BR summary returned after a synchronous extraction (D-01, D-02).

    Persisted counts by status (save path), the discarded list (never in
    the DB), the divergence/truncation flags plus pre-formatted alerts,
    and the model that actually answered.
    """

    saved_pending: int
    saved_needs_review: int
    discarded: list[DiscardedJob]
    divergent: bool
    detected_count: int | None
    extracted_count: int
    truncated: bool
    model_used: str
    chunks: int
    alerts: list[str]


class ExtractionDiscardedItemResponse(BaseModel):
    batch_index: int
    reason: str
    snippet: str


class ExtractionBatchResponse(BaseModel):
    id: UUID
    batch_index: int
    status: str
    attempt_count: int
    saved_pending: int
    saved_needs_review: int
    discarded_count: int
    duplicate_flagged_count: int = 0
    discarded_items: list[ExtractionDiscardedItemResponse] = Field(default_factory=list)
    cap_reached: bool = False
    detected_count: int | None = None
    extracted_count: int
    truncated: bool
    divergent: bool
    model_used: str | None = None
    error_message: str | None = None
    warning_message: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None


class ExtractionJobResponse(BaseModel):
    id: UUID
    status: str
    cancel_requested: bool
    total_batches: int
    completed_batches: int
    failed_batches: int
    saved_pending: int
    saved_needs_review: int
    discarded_count: int
    duplicate_flagged_count: int = 0
    discarded_items: list[ExtractionDiscardedItemResponse] = Field(default_factory=list)
    cap_reached: bool = False
    chunks: int
    max_jobs: int
    model_used: str | None = None
    error_message: str | None = None
    warning_message: str | None = None
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    batches: list[ExtractionBatchResponse] = Field(default_factory=list)
