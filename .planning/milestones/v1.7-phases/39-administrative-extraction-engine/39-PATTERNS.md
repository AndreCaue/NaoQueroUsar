# Phase 39: Administrative Extraction Engine - Pattern Map

**Mapped:** 2026-12-04
**Files analyzed:** 16 (10 new/major touch points + 6 supporting touch points)
**Analogs found:** 12 / 16 (4 are true new files with partial analogs)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `backend/app/models/extraction_job.py` (NEW) | model | persistence (job/batch state machine) | `backend/app/models/job.py`, `backend/app/models/social_post.py` | exact (SQLAlchemy 2.0 style + enum/status/index) |
| `backend/app/crud/extraction_jobs.py` (NEW) | crud/repository | CRUD + state transitions | `backend/app/crud/jobs.py` | exact |
| `backend/app/services/extraction/preprocessing.py` (NEW) | utility/service | transform (deterministic text normalization) | `backend/app/services/extraction/blocklist.py`, `backend/app/services/extraction/chunking.py` | role-match |
| `backend/app/services/extraction/job_runner.py` (NEW) | service/worker | async batch loop (sequential, per-batch tx) | `backend/app/core/scheduler.py` + `backend/app/services/extraction/extractor.py` | partial (background-session pattern exact; domain logic new) |
| `backend/app/api/v1/extract.py` (MODIFY) | controller/route | request-response (admin API) | `backend/app/api/v1/extract.py` (self) | exact |
| `backend/app/schemas/extract.py` (MODIFY) | schema (Pydantic) | request-response serialization | `backend/app/schemas/extract.py` (self) | exact |
| `backend/app/services/extraction/extractor.py` (MODIFY) | service/orchestrator | LLM extraction pipeline | `backend/app/services/extraction/extractor.py` (self) | exact |
| `backend/app/services/extraction/chunking.py` (MODIFY) | utility | deterministic chunking/transform | `backend/app/services/extraction/chunking.py` (self) | exact |
| `backend/app/core/config.py` (MODIFY) | config | config/load | `backend/app/core/config.py` (self) | exact |
| `backend/alembic/versions/0011_*_extraction_jobs.py` (NEW) | migration | schema migration | `backend/alembic/versions/0010_social_draft_readiness.py` | exact |
| `backend/app/models/__init__.py` (MODIFY) | model registry | import/export wiring | `backend/app/models/__init__.py` (self) | exact |
| `backend/alembic/env.py` (MODIFY) | migration config | import wiring | `backend/alembic/env.py` (self) | exact |
| `frontend/app/admin/paste/ExtractForm.tsx` (MODIFY) | component (client) | UI state + polling/request-response | `frontend/app/admin/paste/ExtractForm.tsx` (self) | exact |
| `frontend/lib/api.ts` (MODIFY) | client utility | HTTP request-response | `frontend/lib/api.ts` (`extractJobs`, `ApiError`) | exact |
| `backend/tests/test_extract_api.py` (MODIFY/EXTEND) | test (integration/API) | async HTTP + DB assertions | `backend/tests/test_extract_api.py` (self) | exact |
| `backend/tests/test_extractor.py` / `test_extraction_core.py` (EXTEND) + `test_extraction_preprocessing.py`, `test_extraction_job_runner.py` (NEW) | tests (unit/service) | pure functions + fakes | `backend/tests/test_extractor.py`, `backend/tests/test_extraction_core.py` | exact |

## Pattern Assignments

### `backend/app/models/extraction_job.py` (model, persistence state machine)

**Analogs:** `backend/app/models/job.py` (simple enum+model), `backend/app/models/social_post.py` (richer status machine/timestamps/indexes/FK).

**Imports / base pattern** (`backend/app/models/job.py` lines 1-18):
```python
import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    Enum as SAEnum,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
```

**Enum + status column pattern** (`backend/app/models/job.py` lines 19-53):
```python
class JobStatus(str, Enum):
    pending = "pending"
    published = "published"
    needs_review = "needs_review"
    invalid = "invalid"

class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    # ...
    status: Mapped[JobStatus] = mapped_column(
        SAEnum(
         JobStatus,
         name="job_status",
         native_enum=True,
         create_type=False,
        ),
        nullable=False,
        server_default=text("'pending'"),
    )
```

**Timestamps / FK / indexes / richer state fields pattern** (`backend/app/models/social_post.py` lines 22-104):
```python
class SocialPost(Base):
    __tablename__ = "social_posts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=sql_text("gen_random_uuid()"))
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[SocialPostStatus] = mapped_column(
        SAEnum(SocialPostStatus, name="social_post_status", native_enum=True),
        nullable=False,
        server_default=sql_text("'draft'"),
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=sql_text("0"))
    next_retry_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False, server_default=sql_text("now()"))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False, server_default=sql_text("now()"))

    __table_args__ = (
        UniqueConstraint("job_id", "provider", name="uq_social_posts_job_provider"),
        Index("ix_social_posts_status", "status"),
        Index("ix_social_posts_job_id", "job_id"),
    )
```

**Apply for Phase 39:** use same `Mapped`/`mapped_column`/`SAEnum(native_enum=True, create_type=False)` style. Extraction job needs original/normalized text (`Text`), counters, status enum, timestamps, cancel flag/state; batch needs `job_id` FK, order/index, offsets/slice metadata, status, error pt-BR, attempt/counters, `extracted_*` counts. Add indexes on `job_id`, `status`, `(job_id, batch_index)` unique/ordering constraint as needed.

---

### `backend/app/crud/extraction_jobs.py` (crud, state transitions + persistence)

**Analog:** `backend/app/crud/jobs.py` (DB access style, flush-only contract, explicit filters, no commit inside CRUD).

**Imports / query style** (`backend/app/crud/jobs.py` lines 1-28):
```python
"""CRUD for jobs: public read queries (D-17) and extraction writes (D-03)."""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job, JobStatus
from app.services.cities import ACTIVE_CITY_SLUG_ORDER, canonical_to_slug
```

**Write contract (flush only, caller owns commit)** (`backend/app/crud/jobs.py` lines 226-253):
```python
async def bulk_create_pending(session: AsyncSession, rows: list[dict]) -> list[Job]:
    """Insert extracted job rows in a single transaction (D-03).
    ...
    Only ``flush()`` is called — the CALLER owns the transaction/commit, so a failure later in
    the request rolls back every insert ("nada foi gravado", D-03).
    """
    jobs: list[Job] = []
    for row in rows:
        job = Job(
            title=row["title"],
            # ...
            status=row["status"],
            source_snippet=row["source_snippet"],
        )
        session.add(job)
        jobs.append(job)
    await session.flush()
    return jobs
```

**Update pattern (mutate + flush)** (`backend/app/crud/jobs.py` lines 176-191):
```python
async def update_job(session: AsyncSession, job: Job, payload) -> Job:
    """Apply payload fields to existing job via ``JobUpdate`` model.
    Only fields present in the payload (``exclude_unset``) are updated.
    DB ``CHECK at_least_one_contact`` will raise ``IntegrityError`` if both
    contacts are cleared; the caller (router) should catch it.
    """
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(job, k, v)
    await session.flush()
    return job
```

**Apply for Phase 39:** keep CRUD flush-only; endpoint/runner commits per transaction boundary (D-03 new semantics). Add functions like `create_extraction_job_with_batches(...)`, `get_extraction_job(...)`, `claim_next_batch(...)` (conditional status update to prevent races), `mark_batch_running/ok/failed`, `mark_job_cancelled`, `reset_batch_for_retry`. Preserve idempotency/race guards.

---

### `backend/app/api/v1/extract.py` (controller/route, admin-only)

**Analog:** self (`backend/app/api/v1/extract.py`) + `backend/app/api/v1/router.py` wiring.

**Router wiring pattern** (`backend/app/api/v1/router.py` lines 1-11):
```python
from fastapi import APIRouter

from app.api.v1 import admin, auth, extract, health, integrations, public

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(extract.router)
api_router.include_router(public.router)
api_router.include_router(integrations.router)
```

**Endpoint/auth/config/validation pattern** (`backend/app/api/v1/extract.py` lines 41-107):
```python
router = APIRouter(prefix="/admin", tags=["admin-extract"])

def _outcome_to_status(outcome: CandidateOutcome) -> JobStatus:
    if outcome == CandidateOutcome.save:
        return JobStatus.pending
    if outcome == CandidateOutcome.save_needs_review:
        return JobStatus.needs_review
    # Should not happen because discarded rows are never passed to persistence.
    return JobStatus.invalid

@router.post("/extract", response_model=ExtractSummaryResponse)
async def extract_admin(
    payload: ExtractRequest,
    session: AsyncSession = Depends(get_session),
    claims: dict = Depends(require_admin),
) -> ExtractSummaryResponse:
    settings = get_settings()

    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Serviço de extração indisponível — GROQ_API_KEY não configurado.",
        )

    text_bytes = payload.text.encode("utf-8")
    if len(text_bytes) > settings.EXTRACT_MAX_TEXT_BYTES:
        raise HTTPException(
            status_code=413,
            detail=(
                "Texto muito grande — limite de "
                f"{settings.EXTRACT_MAX_TEXT_BYTES} bytes. "
                "Cole um trecho menor ou divida o envio."
            ),
        )
    # ... timeout / ValueError / ExtractionAPIError mapping
```

**Error mapping / commit-rollback pattern** (`backend/app/api/v1/extract.py` lines 92-146):
```python
    try:
        async with asyncio.timeout(settings.EXTRACT_TIMEOUT_SECONDS):
            result = await extract_jobs(cleaned_text, settings)
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Extração excedeu o tempo limite — tente com um texto menor") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ExtractionAPIError as exc:
        # WR-02: the client already carries a curated pt-BR message (rate limit, dead model, bad key…). 503 = upstream (Groq) unavailable.
        raise HTTPException(status_code=503, detail=exc.detail) from exc

    # ... build rows ...
    if rows:
        try:
            jobs = await bulk_create_pending(session, rows)
            job_ids = [job.id for job in jobs]
            await session.commit()
        except Exception as exc:
            await session.rollback()
            raise HTTPException(
                status_code=500,
                detail="Falha ao salvar — nada foi gravado, tente novamente",
            ) from exc
```

**Apply for Phase 39:** keep `APIRouter(prefix="/admin", tags=["admin-extract"])` and `Depends(require_admin)`. Evolve to job endpoints (create/status/cancel/retry batch) while preserving pt-BR errors. Create endpoint should validate technical caps, persist job+batches, commit, then launch runner via `asyncio.create_task(...)` (do **not** pass request session to runner). Status/cancel/retry endpoints read/update via DB session dependency.

---

### `backend/app/schemas/extract.py` (schema, request/response contracts)

**Analog:** self.

**Schema/alert constant pattern** (`backend/app/schemas/extract.py` lines 1-61):
```python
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

class ExtractRequest(BaseModel):
    """Raw pasted text from the admin (source of truth for extraction)."""
    text: str = Field(min_length=1)

class ExtractSummaryResponse(BaseModel):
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
```

**Apply for Phase 39:** add job/batch response schemas (job id/status/counters/timestamps + per-batch status/error_ptbr/counts/offset metadata) and request models for cancel/retry as needed. Keep pt-BR alert templates pattern and reusable summary fields where compatible.

---

### `backend/app/services/extraction/job_runner.py` (service/worker, async sequential batches)

**Analog:** `backend/app/core/scheduler.py` for background session ownership/lifecycle; `backend/app/services/extraction/extractor.py` + `client.py` for per-batch extraction seam.

**Background work owns its own session** (`backend/app/core/scheduler.py` lines 74-106):
```python
async def _run_expiry_sweep() -> int:
    """Open a session, hard delete expired jobs, commit, and return the count."""
    async with async_session_factory() as session:
        try:
            deleted = await delete_expired_jobs(session)
            await session.commit()
        except Exception:
            await session.rollback()
            raise
    return deleted

async def expire_jobs_job() -> int:
    """Scheduler entry point: run one expiry sweep on the app's event loop.
    Never raises: a transient database failure is logged and the next daily
    run (or the ``CRON_SECRET`` catch-up) retries, so one bad night cannot
    kill the scheduler.
    """
    task = asyncio.current_task()
    if task is not None:
        _inflight.add(task)
    try:
        deleted = await _run_expiry_sweep()
    except Exception:
        logger.exception("expiry sweep falhou; nova tentativa no proximo ciclo")
        return 0
    finally:
        if task is not None:
            _inflight.discard(task)
    logger.info("expiry sweep removeu %s vaga(s) expirada(s)", deleted)
    return deleted
```

**Extraction seam to reuse per batch** (`backend/app/services/extraction/extractor.py` lines 419-438, 470-484):
```python
owns_client = client is None
if owns_client:
    client = _build_real_client(settings)
try:
    return await _extract_with_client(text, settings, client=client, sleep=sleep)
finally:
    if owns_client:
        await _close_quietly(client)

# ...
for index, chunk in enumerate(chunks):
    if index > 0:
        # Free-tier pacing (RPM 30): never sleep before the first call.
        await sleep(settings.EXTRACT_CHUNK_DELAY_SECONDS)
    raw = await call_extraction(
        chunk, settings, client=client, sleep=sleep, dead_models=dead_models
    )
    all_rows.extend((row, chunk) for row in raw.rows)
    finish_reasons.extend(raw.finish_reasons)
    if raw.model_used not in models_used:
        models_used.append(raw.model_used)
```

**Apply for Phase 39:** runner must open `async_session_factory()` per state transition/batch (never request session). Process batches sequentially (D-02), one batch transaction at a time (D-03), sleep between batches (`EXTRACT_CHUNK_DELAY_SECONDS`), honor cancel flag before claiming next batch, mark failed batch with pt-BR actionable error, allow retry of only failed batch. Keep Groq call seam (`call_extraction`) and grounding/classification logic.

---

### `backend/app/services/extraction/chunking.py` (utility, lossless chunking)

**Analog:** self.

**Contract + token heuristic** (`backend/app/services/extraction/chunking.py` lines 1-45):
```python
"""Delimiter-aware chunker keeping each chunk under a token budget.
...
Token estimate: ``len(text) // 4`` ...
Contract (losslessness): chunks tile the input, so whitespace-normalized
concatenation equals the whitespace-normalized original:
    ``' '.join(''.join(chunks).split()) == ' '.join(text.split())``
"""

def estimate_tokens(text: str) -> int:
    """Heuristic token estimate: ~4 characters per token (len // 4)."""
    return len(text) // 4

def _expand_block(text: str, start: int, end: int, budget: int) -> list[tuple[int, int, str]]:
    """Tile one content block into packable items (each ≤ budget when possible).
    ...
    A token larger than the budget becomes its own item (hard floor — emitted, never dropped).
    """
```

**Packing/tiling pattern** (`backend/app/services/extraction/chunking.py` lines 64-111):
```python
def chunk_text(text: str, max_tokens: int) -> list[str]:
    """Split ``text`` into contiguous chunks of at most ``max_tokens`` each.
    Returns ``[]`` for empty/whitespace-only input. Chunks tile the input
    exactly (joined they reconstruct it), paragraph boundaries are
    preferred cut points, and no empty chunk is ever emitted.
    """
    if not text or not text.strip():
        return []
    budget = max(max_tokens * 4, 1)
    # ... split on blank lines, expand oversized blocks, greedy pack
    tail = text[slice_start:]
    if tail.strip():
        chunks.append(tail.rstrip())
    return chunks
```

**Apply for Phase 39 (D-07):** preserve losslessness and hard-floor/no-drop invariant. Extend boundary preference to WhatsApp/message/job separators while still respecting token budget and not breaking contacts/salaries/blocks when detectable. Keep pure-function, no I/O.

---

### `backend/app/services/extraction/extractor.py` (service/orchestrator, classification/grounding)

**Analog:** self.

**Outcome/result model** (`backend/app/services/extraction/extractor.py` lines 120-140):
```python
class CandidateOutcome(str, Enum):
    """What the caller should do with a candidate (plan 03 maps to JobStatus)."""
    save = "save"
    save_needs_review = "save_needs_review"
    discard = "discard"

@dataclass
class ExtractionResult:
    """Classified, grounded candidates awaiting persistence (never published)."""
    kept: list[tuple[JobCandidate, CandidateOutcome]]
    discarded: list[dict]
    detected_count: int | None
    extracted_count: int
    truncated: bool
    divergent: bool
    model_used: str
    chunks: int
```

**D-05/D-06 core classification pattern** (`backend/app/services/extraction/extractor.py` lines 209-338):
```python
def _process_row(row: ExtractedJobRaw, chunk: str) -> tuple[JobCandidate | None, CandidateOutcome, str | None]:
    """Ground + classify one LLM row against its source chunk.
    Returns ``(candidate, outcome, discard_reason)``; ``candidate`` is ``None``
    when the row is discarded (D-05: only title/contact failures discard).
    """
    # ... grounding of title/contacts, minor fields cleared + needs_review,
    # city normalization/whitelist checks, reasons in pt-BR
    if not raw_city:
        needs_review_reasons.append("cidade ausente ou vazia no texto-fonte")
    elif _is_remote_city_variant(raw_city) or _is_remote_city_variant(city):
        needs_review_reasons.append(
            "cidade 'Remoto' fora da cobertura regional atual "
            f"(cidades suportadas: {supported_cities_ptbr})"
        )
    elif city not in ALLOWED_CITIES:
        needs_review_reasons.append(
            "cidade fora da whitelist regional "
            f"(cidades suportadas: {supported_cities_ptbr})"
        )

    if needs_review_reasons:
        return candidate, CandidateOutcome.save_needs_review, None
    return candidate, CandidateOutcome.save, None
```

**Orchestration / cap / divergence** (`backend/app/services/extraction/extractor.py` lines 450-545):
```python
chunks = chunk_text(text, settings.EXTRACT_CHUNK_MAX_TOKENS)
# count pre-pass only when >1 chunk
# sequential chunk loop with pacing and shared dead_models
# grounding + D-05/D-06 classification
# EXTRACT_MAX_JOBS cap over real rows (kept first), overflow marker
truncated = any(reason == "length" for reason in finish_reasons)
divergent = detected_count is not None and detected_count != extracted_count
return ExtractionResult(...)
```

**Apply for Phase 39:** do not break D-05/D-06 grounding/classification contracts. Refactor carefully to support per-batch/job-runner usage (e.g., extract one batch text, or expose reusable helpers) while preserving existing behavior for tests. Add D-13/D-14/D-15/D-16 post-rules conservatively (same-input duplicate signaling, no DB-wide dedupe, no mixing jobs).

---

### `backend/app/services/extraction/preprocessing.py` (NEW utility, WhatsApp cleanup)

**Analogs:** `backend/app/services/extraction/blocklist.py` (conservative text cleanup) and `chunking.py` (pure deterministic function).

**Conservative cleanup analog** (`backend/app/services/extraction/blocklist.py` concept; see usage in `api/v1/extract.py` lines 36,78-91): cleanup returns transformed text; caller compares to original to emit alert and uses cleaned text downstream.
```python
from app.services.extraction.blocklist import TERM_REMOVED_ALERT, strip_blocked_terms
# ...
cleaned_text = strip_blocked_terms(payload.text)
# ...
term_removed = cleaned_text != payload.text
```

**Apply for Phase 39 (D-09..D-12):** implement pure functions returning both normalized text and trace metadata (removed noise markers/dedupe stats) without dropping unknown content. Keep original immutable; canonicalize phone/url/email only in normalized copy sent to LLM. Avoid aggressive heuristics.

---

### `frontend/app/admin/paste/ExtractForm.tsx` (component, client state/polling UI)

**Analog:** self.

**Client component + admin guard + 401 redirect pattern** (`frontend/app/admin/paste/ExtractForm.tsx` lines 1-55):
```tsx
"use client";

import { useState, type ClipboardEvent } from "react";

import { useAdminGuard } from "@/components/admin/AdminGuard";
import { ApiError, extractJobs, type ExtractSummary } from "@/lib/api";
import { buildAdminLoginHref } from "@/lib/adminReturnTo";
import { TOKEN_KEY } from "@/lib/auth";
import { TERM_REMOVED_NOTICE, stripBlockedTerms } from "@/lib/blocklist";

export default function ExtractForm() {
  const token = useAdminGuard();
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [summary, setSummary] = useState<ExtractSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const handleSubmit = async () => {
    const cleaned = stripBlockedTerms(text); // defesa final: nada de termo vai à API
    if (!token || !cleaned.trim()) return;
    // ...
    try {
      const res = await extractJobs(token, cleaned);
      setSummary(res);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        try { sessionStorage.removeItem(TOKEN_KEY); } catch { /* ignore */ }
        window.location.replace(buildAdminLoginHref(`${window.location.pathname}${window.location.search}`));
        return;
      }
      const msg = err instanceof Error ? err.message : "Erro ao extrair";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };
```

**Form/alerts/summary rendering pattern** (`frontend/app/admin/paste/ExtractForm.tsx` lines 116-176):
```tsx
<button className="..." onClick={handleSubmit} disabled={isSubmitDisabled}>
  {loading ? "Extraindo... isso pode levar até ~2 minutos para textos grandes" : "Extrair vagas"}
</button>
{error && (<div className="bg-[rgba(248,113,113,0.1)] border border-danger text-danger-soft rounded-lg p-3">{error}</div>)}
{summary && (
  <div>
    <h3 className="text-xl font-semibold">Resumo</h3>
    <span className="badge">salvas em revisão pendente: {summary.saved_pending}</span>
    <span className="badge">needs_review: {summary.saved_needs_review}</span>
    {summary.alerts && summary.alerts.length > 0 && (<ul>{summary.alerts.map((a, i) => (<li key={i}>{a}</li>))}</ul>)}
    {summary.discarded && summary.discarded.length > 0 && (
      <div>{summary.discarded.map((d, i) => (<details key={i} className="discard"><summary>{d.reason}</summary><pre>{d.snippet}</pre></details>))}</div>
    )}
    <button className="..." onClick={handleReset}>Nova extração</button>
  </div>
)}
```

**Apply for Phase 39 (D-01/D-04):** replace sync-only UX with create-job + polling state. Keep `useAdminGuard`, `ApiError` 401 redirect, blocklist cleaning before submit. Add per-batch panel (status pendente/rodando/ok/falhou/cancelado, contagem, erro pt-BR), aggregate progress, Cancelar job / Reprocessar lote falho actions. Keep dark admin styling classes consistent.

---

### `frontend/lib/api.ts` (client utility, typed fetch wrappers)

**Analog:** self.

**Base/error pattern** (`frontend/lib/api.ts` lines 114-147):
```ts
function resolveApiBase(): string {
  const fromEnv = process.env.NEXT_PUBLIC_API_URL?.trim();
  if (fromEnv) { return fromEnv; }
  if (process.env.NODE_ENV === "production") {
    throw new Error("NEXT_PUBLIC_API_URL is not set. Configure it in the Vercel project " +
      "env (Production scope) — production builds cannot fall back to http://localhost:8000.");
  }
  return "http://localhost:8000";
}

const API = resolveApiBase();

export class ApiError extends Error {
  readonly status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}
```

**Typed admin POST pattern** (`frontend/lib/api.ts` lines 194-209):
```ts
export async function extractJobs(token: string, text: string): Promise<ExtractSummary> {
  const res = await fetch(`${API}/api/v1/admin/extract`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ text }),
  });

  if (!res.ok) {
    throw new ApiError(await readError(res), res.status);
  }

  return (await res.json()) as ExtractSummary;
}
```

**Existing summary type** (`frontend/lib/api.ts` lines 90-103):
```ts
export interface ExtractSummary {
  saved_pending: number;
  saved_needs_review: number;
  discarded: Array<{ reason: string; snippet: string }>;
  divergent: boolean;
  detected_count: number | null;
  extracted_count: number;
  truncated: boolean;
  model_used: string;
  chunks: number;
  alerts: string[];
}
```

**Apply for Phase 39:** add typed interfaces for ExtractionJob/Batch status responses and functions for create job, get job status, cancel job, retry batch. Reuse `ApiError`, `readError`, `Authorization: Bearer ${token}` and `API` base. Keep response parsing typed and pt-BR error propagation.

---

### `backend/tests/test_extract_api.py` (integration/API tests)

**Analog:** self (exists; extends for async job endpoints).

**Helpers / monkeypatch seam pattern** (`backend/tests/test_extract_api.py` lines 29-95):
```python
def _make_candidate(**overrides: Any) -> JobCandidate:
    data: dict[str, Any] = { ... "source_snippet": ..., "raw_city": ... }
    data.update(overrides)
    return JobCandidate(**data)

def _make_result(**overrides: Any) -> ExtractionResult:
    # builds kept/discarded/divergent/truncated/model_used/chunks
    return ExtractionResult(**data)

async def _get_admin_token(client, admin_password: str) -> str:
    login = await client.post("/api/v1/auth/login", json={"password": admin_password, "cf_token": "token-de-teste"})
    assert login.status_code == 200
    return login.json()["access_token"]
```

**Auth/validation/monkeypatch/assert DB pattern** (`backend/tests/test_extract_api.py` lines 96-167, 242-359):
```python
async def test_extract_requires_auth(client):
    resp = await client.post("/api/v1/admin/extract", json={"text": "qualquer coisa"})
    assert resp.status_code == 401

async def test_extract_happy_path_persists_and_summarizes(client, admin_password, db_session, monkeypatch):
    token = await _get_admin_token(client, admin_password)
    settings = get_settings()
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key")
    async def fake_extract_jobs(text, s):
        assert text == "texto bruto de vagas"
        return result
    monkeypatch.setattr(extract_module, "extract_jobs", fake_extract_jobs)
    resp = await client.post("/api/v1/admin/extract", json={"text": "texto bruto de vagas"}, headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    # assert summary + DB rows

async def test_extract_413_oversize(...):  # monkeypatch cap, expect 413
async def test_extract_503_no_groq_key(...): # monkeypatch GROQ_API_KEY=""
```

**Apply for Phase 39:** extend/replace with job-create/status/cancel/retry tests. Keep `_get_admin_token` + `Authorization: Bearer` + `monkeypatch` settings/extraction seams + DB assertions. New tests should assert no synchronous full extraction wait contract, pt-BR errors, auth 401, and persisted job/batch state.

---

### `backend/tests/test_extractor.py` and `test_extraction_core.py` (unit tests)

**Analogs:** selves.

**Fake Groq / settings / sleep recorder pattern** (`backend/tests/test_extractor.py` lines 1-137):
```python
def make_settings(**overrides) -> Settings:
    base = {"GROQ_API_KEY": "test-key-not-real", "GROQ_MODEL": "openai/gpt-oss-20b", "GROQ_MODEL_FALLBACK": "openai/gpt-oss-120b"}
    base.update(overrides)
    return Settings(**base)

def make_response(content: str, finish_reason: str = "stop"):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content), finish_reason=finish_reason)])

class FakeGroq:
    def __init__(self, script):
        self.script = list(script); self.calls = []; self.chat = SimpleNamespace(completions=self)
    async def create(self, **kwargs):
        self.calls.append(kwargs)
        item = self.script.pop(0)
        if isinstance(item, Exception): raise item
        return item

class SleepRecorder:
    def __init__(self): self.calls = []
    async def __call__(self, seconds: float): self.calls.append(seconds)
```

**Pure-function/property test pattern** (`backend/tests/test_extraction_core.py` lines 90-153):
```python
def test_chunk_concat_preserves_all_content_seeded_property():
    """10 randomized pastes × 3 budgets: no character lost (modulo whitespace)."""
    rng = random.Random(42)
    pastes = [_random_paste(rng) for _ in range(10)]
    for text in pastes:
        for budget in (20, 100, 500):
            chunks = chunk_text(text, budget)
            assert all(c.strip() for c in chunks), "no empty chunks"
            assert " ".join("".join(chunks).split()) == " ".join(text.split())
            assert all(estimate_tokens(c) <= budget for c in chunks)
```

**Apply for Phase 39:** extend extractor tests for D-13..D-16 cases; extend core chunking tests for natural WhatsApp boundaries/losslessness; add new `test_extraction_preprocessing.py` with pure deterministic cases (timestamps/forwarded markers/repeats/phone-url-email canonicalization in normalized copy only, original preserved by caller).

---

## Shared Patterns

### Admin auth + pt-BR HTTP errors
**Source:** `backend/app/api/v1/extract.py` (lines 52-106)
**Apply to:** All new extraction-job admin endpoints (create/status/cancel/retry).
```python
@router.post("/extract", response_model=ExtractSummaryResponse)
async def extract_admin(
    payload: ExtractRequest,
    session: AsyncSession = Depends(get_session),
    claims: dict = Depends(require_admin),
) -> ExtractSummaryResponse:
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        raise HTTPException(status_code=503, detail="Serviço de extração indisponível — GROQ_API_KEY não configurado.")
    # ... validation -> 413/422 pt-BR
```

### DB session ownership (request vs background)
**Source:** `backend/app/db/session.py` (lines 21-35), `backend/app/core/scheduler.py` (lines 74-83)
**Apply to:** extraction job runner / any asyncio.create_task work.
```python
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)

async def get_session() -> AsyncIterator[AsyncSession]:
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback(); raise
        finally:
            await session.close()

# background:
async with async_session_factory() as session:
    try:
        ...; await session.commit()
    except Exception:
        await session.rollback(); raise
```

### Groq seam + pacing + dead-model reuse
**Source:** `backend/app/services/extraction/client.py` (lines 291-363), `backend/app/services/extraction/extractor.py` (lines 470-484)
**Apply to:** per-batch runner/extractor refactor.
```python
raw = await call_extraction(chunk, settings, client=client, sleep=sleep, dead_models=dead_models)
# call_extraction handles strict schema, sanitize_untrusted delimiters, 429 retry/backoff, model fallback, dead_models.
```

### Frontend admin API calls + 401 redirect
**Source:** `frontend/lib/api.ts` (lines 134-209), `frontend/app/admin/paste/ExtractForm.tsx` (lines 37-55)
**Apply to:** new create/poll/cancel/retry actions.
```ts
export class ApiError extends Error { readonly status: number; /* ... */ }
const res = await fetch(`${API}/api/v1/admin/extract`, { method: "POST", headers: {"Content-Type":"application/json", Authorization: `Bearer ${token}`}, body: JSON.stringify({text}) });
if (!res.ok) throw new ApiError(await readError(res), res.status);

// in component:
if (err instanceof ApiError && err.status === 401) { sessionStorage.removeItem(TOKEN_KEY); window.location.replace(buildAdminLoginHref(`${window.location.pathname}${window.location.search}`)); return; }
```

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `backend/app/services/extraction/job_runner.py` | service/worker | async batch orchestration + state machine | No existing extraction job runner; closest are scheduler (session ownership) and extractor (domain logic), but job/batch claim-cancel-retry semantics are new. |
| `backend/app/services/extraction/preprocessing.py` | utility/service | deterministic WhatsApp normalization pipeline | No existing WhatsApp-specific preprocessor; `blocklist.py` is only a narrow conservative cleanup analog. |
| `backend/tests/test_extraction_job_runner.py` | test | async service/integration (per-batch commit/cancel/retry) | No existing runner tests; use `test_extract_api.py` + `test_extractor.py` style as reference. |
| `backend/tests/test_extraction_preprocessing.py` | test | pure deterministic normalization cases | No existing preprocessing test module; use `test_extraction_core.py` style. |

## Metadata

**Analog search scope:** `backend/app/models`, `backend/app/api/v1`, `backend/app/services/extraction`, `backend/app/schemas`, `backend/app/crud`, `backend/app/core`, `backend/app/db`, `backend/alembic/versions`, `backend/tests`, `frontend/app/admin/paste`, `frontend/lib`
**Files scanned:** 18 (targeted) + directory globs for models/api/services/schemas/crud/migrations/frontend/tests
**Pattern extraction date:** 2026-12-04
**Notes / pitfalls visible in analogs:** `test_extract_api.py` already exists (research Wave 0 note stale). `extractor.py` currently assumes one-shot result + cap semantics; preserve D-05/D-06 and cap behavior when refactoring. Background tasks must not use request-scoped `AsyncSession` (use `async_session_factory()`). Alembic env imports model symbols explicitly (`backend/alembic/env.py` lines 15-25) so new model must be registered there and in `models/__init__.py`. Config extraction caps are in `backend/app/core/config.py` lines 44-48 (`EXTRACT_MAX_TEXT_BYTES`, `EXTRACT_MAX_JOBS`, `EXTRACT_CHUNK_MAX_TOKENS`, `EXTRACT_CHUNK_DELAY_SECONDS`, `EXTRACT_TIMEOUT_SECONDS`).
