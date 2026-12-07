# Phase 41: Admin Experience and Duplicate Detection - Pattern Map

**Mapped:** 2026-12-05
**Files analyzed:** 14
**Analogs found:** 13 / 14

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `backend/app/services/duplicate_detection.py` (new) | service | request-response (deterministic lookup/score) | `backend/app/services/extraction/phones.py` + `backend/app/services/extraction/extractor.py` (`_dedupe_same_input_candidates`) | role-match |
| `backend/app/services/extraction/job_runner.py` (mod) | service | batch/transform (async extraction persist) | self (existing seam at rows/bulk_create_pending) | exact |
| `backend/app/models/job.py` (mod) | model | CRUD/schema | self + `Job.social_prefill_failures` JSONB field | exact |
| `backend/app/crud/jobs.py` (mod) | crud/repository | CRUD | self (`bulk_create_pending`, `list_by_status`) | exact |
| `backend/app/schemas/job.py` (mod) | schema | request-response | self (`JobAdmin`, `JobAdminListResponse`) | exact |
| `backend/app/schemas/extract.py` (mod, optional) | schema | request-response | self (`ExtractionJobResponse` counters) | exact |
| `backend/app/api/v1/admin.py` (mod) | controller/route | request-response | self (`list_jobs`, `get_job_detail`) | exact |
| `backend/app/core/config.py` (mod) | config | config | self (`EXTRACT_*` settings) | exact |
| `backend/alembic/versions/0013_*_job_review_evidence.py` (new) | migration | schema migration | `backend/alembic/versions/0012_extraction_job_runner_lease.py` | exact |
| `frontend/lib/api.ts` (mod) | api-client/types | request-response | self (`JobAdmin`, `JobAdminListResponse`, `listAdminJobs`) | exact |
| `frontend/components/admin/ReviewRow.tsx` (mod) | component | request-response/UI render | self (existing card/badges/actions) | exact |
| `frontend/app/admin/review/ReviewQueue.tsx` (mod) | component/page-client | request-response + local state | self (tabs/counts/optimistic actions) | exact |
| `frontend/app/admin/paste/ExtractForm.tsx` (mod) | component/page-client | polling/request-response | self (job summary counters/cards) | exact |
| `backend/tests/test_duplicate_detection.py` (new, Wave 0) | test | deterministic unit/integration | `backend/tests/test_extractor.py` (existing extraction tests pattern) | role-match |

## Pattern Assignments

### `backend/app/services/duplicate_detection.py` (service, deterministic lookup/score) — NEW

**Analogs:** `backend/app/services/extraction/phones.py` (pure deterministic normalizer), `backend/app/services/extraction/extractor.py` (same-input dedupe/evidence shape).

**Imports / module style pattern** (`backend/app/services/extraction/phones.py` lines 1-27, 61):
```python
"""pt-BR phone normalization → E.164 (``+55...``), or ``None``.
...
This function NEVER raises.
"""

import re

# ... compiled regex constants ...

def normalize_phone(value: str | None) -> str | None:
    """Normalize a pt-BR phone string to ``+55{ddd}{local}`` or ``None``."""
    if not isinstance(value, str):
        return None
    # deterministic cleanup/validation
    # ...
    return f"+55{ddd}{local}"
```

**Same-input dedupe evidence analog (DO NOT reuse for DB-wide discard)** (`backend/app/services/extraction/extractor.py` lines 232-261):
```python
def _dedupe_same_input_candidates(
    kept: list[tuple[JobCandidate, CandidateOutcome]],
) -> tuple[list[tuple[JobCandidate, CandidateOutcome]], list[dict]]:
    """D-15: conservative same-input dedupe; never DB-wide."""
    deduped: list[tuple[JobCandidate, CandidateOutcome]] = []
    discarded: list[dict] = []
    seen: set[str] = set()
    for candidate, outcome in kept:
        contact_key = _digits(candidate.contact_phone) or (candidate.contact_email or "").strip().lower()
        key = "|".join([
            normalize_for_grounding(candidate.title),
            normalize_for_grounding(candidate.city),
            contact_key,
            normalize_for_grounding(candidate.company or ""),
        ])
        if key.strip("|") and key in seen:
            discarded.append({
                "reason": "vaga duplicada no mesmo texto (sinalizada para revisão manual)",
                "snippet": candidate.source_snippet,
                "raw": candidate.model_dump(),
            })
            continue
        if key.strip("|"):
            seen.add(key)
        deduped.append((candidate, outcome))
    return deduped, discarded
```

**Normalization reuse points** (`backend/app/services/extraction/extractor.py` lines 277-288, 307-308):
```python
def normalize_city(raw_city: str | None) -> str:
    """Map an obvious safe variant onto the canonical 4-city contract; else return raw text."""
    raw = (raw_city or "").strip()
    key = _STATE_SUFFIX.sub("", raw.lower()).strip()
    key = " ".join(key.split())
    if key in CITY_MAP:
        return CITY_MAP[key]
    for canonical in ALLOWED_CITIES:
        if key == canonical.lower():
            return canonical
    return raw

def _digits(value: str | None) -> str:
    return re.sub(r"\D", "", value or "")
```

**Apply to new service:** keep it deterministic/no-AI/no network. Reuse `normalize_phone` (`app.services.extraction.phones.normalize_phone`) and existing city/title normalization conventions; return explainable evidence (`duplicate_type`, `score`, `matched_fields`, `reason`, `candidates[{job_id,status,title,company,city,created_at,public_url?}]`). DB-wide match => evidence for `needs_review` (never discard).

### `backend/app/services/extraction/job_runner.py` (service, batch/transform) — MODIFY

**Analog:** self, save-time persistence seam.

**Imports/context pattern** (`backend/app/services/extraction/job_runner.py` lines 33-44):
```python
from app.crud.jobs import apply_complement_merge, bulk_create_pending
from app.db.session import async_session_factory
from app.models.extraction_job import ExtractionBatchStatus, ExtractionJobStatus
from app.services.extraction.extractor import extract_single_batch, _merge_complement_candidate, CandidateOutcome
from app.services.extraction.schema import JobCandidate
```

**Row build + status mapping + bulk persist seam** (lines 294-327, 423-427):
```python
# Build rows for persistence (same contract as /admin/extract)
rows: list[dict[str, Any]] = []
for candidate, _outcome in result.kept:
    salary_value = candidate.salary
    normalized_salary = (
        salary_value.strip() if salary_value and str(salary_value).strip() else "A combinar"
    )
    rows.append({
        "title": candidate.title,
        "company": candidate.company,
        "activities": candidate.activities,
        "requirements": candidate.requirements,
        "salary": normalized_salary,
        "benefits": candidate.benefits,
        "city": candidate.city,
        "contact_email": candidate.contact_email,
        "contact_phone": candidate.contact_phone,
        "status": _outcome.value if hasattr(_outcome, "value") else str(_outcome),
        "source_snippet": candidate.source_snippet,
    })

# map outcome to JobStatus enum values expected by bulk_create_pending
from app.models.job import JobStatus
mapped_rows: list[dict[str, Any]] = []
for (candidate, outcome), row in zip(result.kept, rows):
    status = JobStatus.pending if str(getattr(outcome, "value", outcome)) == "save" else JobStatus.needs_review
    row = dict(row)
    row["status"] = status
    mapped_rows.append(row)
rows = mapped_rows
# ...
if rows:
    created_jobs = await bulk_create_pending(session, rows)
created_ids = [j.id for j in created_jobs]
```

**Apply:** run DB-wide duplicate check inside the same per-batch DB transaction before `bulk_create_pending()` (D-01). When match found, force `JobStatus.needs_review` and attach evidence (D-03/D-04); do NOT discard. Preserve merge/cap/D-15 behavior. Keep DB session usage local to `async_session_factory()` blocks (never across LLM call).

### `backend/app/models/job.py` (model, CRUD/schema) — MODIFY

**Analog:** self, existing JSONB + status/timestamp/index patterns.

**Model field/style pattern** (`backend/app/models/job.py` lines 26-89):
```python
class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    # ... scalar fields ...
    status: Mapped[JobStatus] = mapped_column(
        SAEnum(JobStatus, name="job_status", native_enum=True, create_type=False),
        nullable=False,
        server_default=text("'pending'"),
    )
    source_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    social_prefill_failures: Mapped[dict[str, bool]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False, server_default=text("now()"))
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False, server_default=text("now() + interval '14 days'"))

    __table_args__ = (
        CheckConstraint("char_length(btrim(title)) > 0", name="title_not_blank"),
        CheckConstraint("(...contact_email...) OR (...contact_phone...)", name="at_least_one_contact"),
        Index("ix_jobs_status", "status"),
        Index("ix_jobs_expires_at", "expires_at"),
        Index("ix_jobs_created_at", "created_at"),
        Index("ix_jobs_city", "city"),
    )
```

**Apply:** add additive nullable JSONB field for review evidence/reasons (name per plan, e.g. `review_evidence` / `review_metadata`) with safe default/null; no status enum change. Keep existing checks/indexes intact.

### `backend/app/crud/jobs.py` (crud, CRUD) — MODIFY

**Analog:** self.

**List/count pattern** (`backend/app/crud/jobs.py` lines 115-149):
```python
async def list_by_status(
    session: AsyncSession,
    status: str,
    page: int = 1,
    limit: int = 24,
    *,
    city: str | None = None,
    sort: str = "recentes",
) -> tuple[list[Job], int]:
    """List jobs by status (no expires_at filter — admin sees all pending regardless of age)."""
    filters = [Job.status == status]
    if city:
        filters.append(Job.city == city)
    oldest_first = sort == "antigas"
    direction = Job.created_at.asc() if oldest_first else Job.created_at.desc()
    tie_break = Job.id.asc() if oldest_first else Job.id.desc()

    items_stmt = (
        select(Job).where(*filters).order_by(direction, tie_break)
        .offset((page - 1) * limit).limit(limit)
    )
    count_stmt = select(func.count()).select_from(Job).where(*filters)

    items = list((await session.scalars(items_stmt)).all())
    total = int((await session.scalar(count_stmt)) or 0)
    return items, total
```

**Bulk create pattern** (`backend/app/crud/jobs.py` lines 268-295):
```python
async def bulk_create_pending(session: AsyncSession, rows: list[dict]) -> list[Job]:
    """Insert extracted job rows in a single transaction (D-03). ... caller owns transaction/commit."""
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

**Apply:** persist new evidence field in `bulk_create_pending` (additive kwarg from row, default None). Add small helper(s) for admin counts (pending/needs_review/duplicates/incomplete) using simple SQLAlchemy `select(func.count())` filters; do not add N+1. Preserve "caller owns transaction/commit" and `flush()` only.

### `backend/app/schemas/job.py` (schema, request-response) — MODIFY

**Analog:** self.

**Admin schema pattern** (`backend/app/schemas/job.py` lines 106-132):
```python
class JobAdmin(BaseModel):
    """Admin-facing job schema with contact + source_snippet exposure.
    Contact fields are allowed here because the route is guarded by
    ``require_admin`` (Pitfall 1: contact never leaks into public payload).
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    # ... existing fields ...
    status: JobStatus
    contact_email: str | None = None
    contact_phone: str | None = None
    source_snippet: str | None = None
    social_prefill_failures: dict[str, bool] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
```

**Admin list envelope pattern** (`backend/app/schemas/job.py` lines 222-229):
```python
class JobAdminListResponse(BaseModel):
    """Offset-paginated envelope for admin job list (D-14)."""

    items: list[JobAdmin]
    page: int
    limit: int
    total: int
```

**Apply:** add additive optional fields for evidence/reasons on `JobAdmin` (and/or nested typed model) and additive `counts` on `JobAdminListResponse`. Keep `JobPublic` contact-free (no evidence/contact leak to public). Keep existing fields unchanged.

### `backend/app/api/v1/admin.py` (controller, request-response) — MODIFY

**Analog:** self.

**Admin list endpoint pattern** (`backend/app/api/v1/admin.py` lines 70-132):
```python
router = APIRouter(prefix="/admin", tags=["admin"])

# REVW-01: GET /admin/jobs — list by status, city filter, pagination
@router.get("/jobs", response_model=JobAdminListResponse)
async def list_jobs(
    status: str = Query("pending"),
    city: str | None = Query(None, max_length=40),
    page: int = Query(1, ge=1, le=10_000),
    limit: int = Query(24, ge=1, le=100),
    sort: Literal["recentes", "antigas"] = Query("recentes"),
    session: AsyncSession = Depends(get_session),
    claims: dict = Depends(require_admin),
) -> JobAdminListResponse:
    """List admin jobs filtered by status, city, pagination and sort..."""
    if status not in ("pending", "needs_review"):
        raise HTTPException(status_code=422, detail="Status inválido")
    resolved_city = None
    if city:
        resolved_city = resolve_city(city)
        if resolved_city is None:
            raise HTTPException(status_code=422, detail="Cidade inválida...")
    items, total = await list_by_status(session, JobStatus(status), page=page, limit=limit, city=resolved_city, sort=sort)
    return JobAdminListResponse(
        items=[JobAdmin.model_validate(j) for j in items],
        page=page,
        limit=limit,
        total=total,
    )
```

**Apply:** preserve auth (`Depends(require_admin)`), validation, and response shape; only add additive `counts`/evidence fields. Do not add new admin actions/endpoints for merge/ignore/bulk.

### `backend/app/core/config.py` (config, config) — MODIFY

**Analog:** self.

**Settings field pattern** (`backend/app/core/config.py` lines 23-51):
```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Extraction caps/throttling (EXTR-04, PITFALL 10, D-05/D-06)
    EXTRACT_MAX_TEXT_BYTES: int = 5_242_880
    EXTRACT_MAX_JOBS: int = 500
    EXTRACT_MAX_BATCHES: int = 200
    EXTRACT_CHUNK_MAX_TOKENS: int = 3500
    EXTRACT_CHUNK_DELAY_SECONDS: float = 2.5
    EXTRACT_TIMEOUT_SECONDS: int = 180
    EXTRACT_STALE_RUNNING_SECONDS: int = 300
```

**Apply:** add `DUPLICATE_LOOKBACK_DAYS: int = 30` (D-02, env-configurable) near extraction/review-related settings; keep defaults safe.

### `backend/alembic/versions/0013_*_job_review_evidence.py` (migration, schema) — NEW

**Analog:** `backend/alembic/versions/0012_extraction_job_runner_lease.py` (additive nullable columns).

**Migration pattern** (`backend/alembic/versions/0012_extraction_job_runner_lease.py` lines 1-30):
```python
"""Add runner lease columns to extraction_jobs.

Revision ID: 0012_extraction_job_runner_lease
Revises: 0011_extraction_jobs
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0012_extraction_job_runner_lease"
down_revision = "0011_extraction_jobs"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("extraction_jobs", sa.Column("runner_lease_token", sa.String(length=36), nullable=True))
    op.add_column("extraction_jobs", sa.Column("runner_lease_expires_at", postgresql.TIMESTAMP(timezone=True), nullable=True))

def downgrade() -> None:
    op.drop_column("extraction_jobs", "runner_lease_expires_at")
    op.drop_column("extraction_jobs", "runner_lease_token")
```

**Apply:** additive nullable JSONB column on `jobs` (e.g. `review_evidence`), `down_revision = "0012_extraction_job_runner_lease"`. Optional index only if justified; avoid risky/destructive migration.

### `frontend/lib/api.ts` (api-client/types, request-response) — MODIFY

**Analog:** self.

**Types pattern** (`frontend/lib/api.ts` lines 32-76):
```ts
export interface JobAdmin {
  social_prefill_failures?: Partial<Record<SocialProvider, boolean>> | null;
  id: string;
  title: string;
  company: string | null;
  // ...
  status: JobStatus;
  contact_email: string | null;
  contact_phone: string | null;
  source_snippet: string | null;
  created_at: string; // ISO 8601
  updated_at: string; // ISO 8601
  expires_at: string; // ISO 8601
}

/** Response from listAdminJobs — paginated admin list. */
export interface JobAdminListResponse {
  items: JobAdmin[];
  page: number;
  limit: number;
  total: number;
}
```

**Fetch helper pattern** (`frontend/lib/api.ts` lines 495-521):
```ts
export async function listAdminJobs(
  token: string,
  params?: { status?: "pending" | "needs_review"; city?: CitySlug; page?: number; limit?: number; },
): Promise<JobAdminListResponse> {
  const url = new URL(`${API}/api/v1/admin/jobs`);
  if (params) {
    if (params.status) url.searchParams.set("status", params.status);
    if (params.city) url.searchParams.set("city", params.city);
    if (params.page !== undefined) url.searchParams.set("page", String(params.page));
    if (params.limit !== undefined) url.searchParams.set("limit", String(params.limit));
  }
  const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
  if (!res.ok) {
    throw new ApiError(await readError(res), res.status);
  }
  return (await res.json()) as JobAdminListResponse;
}
```

**Apply:** add additive optional TS types for duplicate evidence/reasons and optional list `counts`; keep existing names/fields so ReviewQueue/EditJobDialog keep working.

### `frontend/components/admin/ReviewRow.tsx` (component, UI render) — MODIFY

**Analog:** self.

**Card/badge/action pattern** (`frontend/components/admin/ReviewRow.tsx` lines 20-77, 86-175):
```tsx
export interface ReviewRowProps {
  job: JobAdmin;
  socialStatus?: SocialPostStatusItem | null;
  onApprove: () => Promise<void> | void;
  onEdit: () => void;
  onDelete: () => void;
  loading?: boolean;
}

const STATUS_LABELS: Record<JobAdmin["status"], string> = {
  pending: "Pendente",
  published: "Publicada",
  needs_review: "Necessita revisão",
  invalid: "Inválida",
};

export function ReviewRow({ job, socialStatus = null, onApprove, onEdit, onDelete, loading = false }: ReviewRowProps) {
  // ... busy state ...
  return (
    <article className={`... rounded-[12px] border border-line bg-surface p-4 ...`} aria-busy={busy}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h2 ...>{job.title}</h2>
        <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">
          {socialLabel ? <span className={`rounded-full border px-3 py-1 text-[14px] ${socialClass}`}>{socialLabel}</span> : null}
          <span className="rounded-full bg-[rgba(139,92,246,0.12)] px-3 py-1 text-[14px] text-accent-soft">{statusLabel}</span>
        </div>
      </div>
      {/* meta / salary / source_snippet */}
      <div className="mt-auto flex flex-wrap gap-2 pt-1">
        <button ...>Aprovar</button>
        <button ...>Editar</button>
        <button ...>Excluir</button>
      </div>
    </article>
  );
}
```

**Apply:** add "Possível duplicata" badge + expandable `<details>`/button block showing reason, score/fields, and candidate summaries (title/company/city/status/date) with public link only when candidate is published (`/job/{id}`). Keep existing 3 actions only (D-06). Keep mobile-first classes (`flex-wrap`, `min-h-11`).

### `frontend/app/admin/review/ReviewQueue.tsx` (component, request-response/local state) — MODIFY

**Analog:** self.

**State/fetch/tab/count pattern** (`frontend/app/admin/review/ReviewQueue.tsx` lines 43-121, 170-205, 365-403):
```tsx
type Tab = "pending" | "needs_review";
const TAB_LABELS: Record<Tab, string> = { pending: "Pendentes", needs_review: "Precisam correção" };

const [items, setItems] = useState<JobAdmin[]>([]);
const [total, setTotal] = useState(0);
const [counts, setCounts] = useState<Record<Tab, number | null>>({ pending: null, needs_review: null });

useEffect(() => {
  if (!token) return;
  let cancelled = false;
  setLoading(true);
  setError(null);
  listAdminJobs(token, { status: tab, city: city ?? undefined, page, limit: PAGE_SIZE })
    .then((result) => {
      if (cancelled) return;
      setItems(result.items);
      setTotal(result.total);
      setCounts((prev) => ({ ...prev, [tab]: result.total }));
    })
    .catch((err: unknown) => { /* handleAuthError / setError */ })
    .finally(() => { if (!cancelled) setLoading(false); });
  return () => { cancelled = true; };
}, [token, tab, city, page, refreshKey]);
```

**Apply:** reuse existing counters; add minimal queue-level summary (duplicate/incomplete) from additive API counts or derived from loaded items as fallback, without new dashboard. Render per-item evidence via `ReviewRow`. Preserve optimistic approve/delete and 401 handling (`handleAuthError`).

### `frontend/app/admin/paste/ExtractForm.tsx` (component, polling/request-response) — MODIFY

**Analog:** self.

**Summary counters pattern** (`frontend/app/admin/paste/ExtractForm.tsx` lines 285-317):
```tsx
{job && (
  <div className="space-y-4">
    <h3 className="text-xl font-semibold">Resumo da extração</h3>
    <div className="flex flex-wrap gap-2">
      <span className="badge">Status: {JOB_STATUS_LABELS[job.status]}</span>
      <span className="badge">Lotes concluídos: {job.completed_batches}/{job.total_batches}</span>
      <span className="badge">Salvas (pendentes): {job.saved_pending}</span>
      <span className="badge">Precisam revisão: {job.saved_needs_review}</span>
      <span className="badge">Descartadas: {job.discarded_count}</span>
    </div>
    {job.cap_reached && (/* warning block */)}
    {job.error_message && (/* error block */)}
  </div>
)}
```

**Apply:** keep existing counters; add small pt-BR visibility for duplicates/incomplete/needs-review (D-12) using existing/additive fields. No new screen.

### `backend/app/schemas/extract.py` (schema, request-response) — OPTIONAL MODIFY

**Analog:** self (`ExtractionJobResponse` lines 99-120). Additive counter only if chosen (e.g. `duplicate_flagged_count`); preserve existing fields/defaults.

### `backend/tests/test_duplicate_detection.py` (test, deterministic) — NEW

**Analog:** existing extraction tests (`backend/tests/test_extractor.py` per research) for deterministic unit style. Focus on ADM-AI-08: exact match => needs_review+evidence, possible conservative match => needs_review+evidence, scope (published not expired + pending + needs_review; ignore expired/invalid; 30-day window), and "no auto-discard/no AI". Keep tests DB-independent where possible by isolating pure matcher.

## Shared Patterns

### Admin auth / protected route (all admin API changes)
**Source:** `backend/app/api/v1/admin.py` lines 91-100
```python
@router.get("/jobs", response_model=JobAdminListResponse)
async def list_jobs(
    ...,
    session: AsyncSession = Depends(get_session),
    claims: dict = Depends(require_admin),
) -> JobAdminListResponse:
```
**Apply to:** any new/changed admin endpoint or admin payload; never expose review evidence on public routes (`JobPublic`).

### SQLAlchemy async + transaction ownership
**Source:** `backend/app/crud/jobs.py` lines 268-295; `backend/app/services/extraction/job_runner.py` lines 359-506
```python
# CRUD: flush only, caller owns commit/rollback
session.add(job)
await session.flush()
return jobs

# Runner: per-batch session block
async with async_session_factory() as session:
    try:
        ...
        await session.commit()
    except Exception:
        await session.rollback()
        raise
```
**Apply to:** duplicate lookup/persist integration; no DB session across LLM calls.

### Pydantic admin/public schema split
**Source:** `backend/app/schemas/job.py` lines 29-46, 106-132
```python
class JobPublic(BaseModel):  # NO contact_email / contact_phone
    ...
class JobAdmin(BaseModel):   # contact + source_snippet allowed (admin-only)
    model_config = ConfigDict(from_attributes=True)
```
**Apply to:** duplicate evidence fields only on admin schemas/responses.

### Frontend admin fetch + 401 handling
**Source:** `frontend/lib/api.ts` lines 495-521; `frontend/app/admin/review/ReviewQueue.tsx` lines 28-41
```ts
const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
if (!res.ok) throw new ApiError(await readError(res), res.status);
return (await res.json()) as JobAdminListResponse;
```
```ts
function handleAuthError(err: unknown): boolean {
  if (err instanceof ApiError && err.status === 401) {
    sessionStorage.removeItem(TOKEN_KEY);
    window.location.replace(buildAdminLoginHref(`${window.location.pathname}${window.location.search}`));
    return true;
  }
  return false;
}
```
**Apply to:** any new admin fetch/state in ReviewQueue/ExtractForm.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `backend/app/services/duplicate_detection.py` (DB-wide candidate-vs-jobs comparison) | service | deterministic DB lookup + scoring | No existing DB-wide duplicate matcher. Closest are same-input in-memory dedupe (`extractor._dedupe_same_input_candidates`) and deterministic normalizers (`phones.normalize_phone`, `normalize_city`) — use them as building blocks, not as behavior to copy for DB-wide auto-discard. |

## Metadata

**Analog search scope:** `backend/app/services/extraction/`, `backend/app/models/`, `backend/app/crud/`, `backend/app/schemas/`, `backend/app/api/v1/`, `backend/app/core/`, `backend/alembic/versions/`, `frontend/app/admin/`, `frontend/components/admin/`, `frontend/lib/`
**Files scanned:** 15 source files + 3 planning docs
**Pattern extraction date:** 2026-12-05
