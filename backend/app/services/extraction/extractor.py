"""Extraction orchestrator: chunking → throttled strict Groq calls → grounding
→ D-05/D-06 classification → ``ExtractionResult``.

**This module never touches the DB or FastAPI.** D-03 (all-or-nothing) is the
caller's single transaction over ``result.kept`` — persistence and the HTTP
summary belong to plan 03.

Decision → code map:

- **D-03:** pure orchestration; nothing is saved here (atomic commit upstream).
- **D-05:** only a missing/ungrounded title or the absence of BOTH contacts
  discard a row; every other defect lands in ``save_needs_review``.
- **D-06:** obvious city variants (``CITY_MAP``) normalize to the canonical
  set; anything else keeps its raw text and is flagged ``needs_review``.
- **D-07:** a detected-count pre-pass vs the extracted total sets
  ``divergent``; the extracted rows are still returned (the summary alert is
  built upstream, plan 03). The count request is best-effort — any failure
  sets ``detected_count = None`` and never blocks the pipeline.
- **D-08:** every discarded row carries ``reason`` + ``snippet`` (and the raw
  LLM row) so the master can fix and re-insert manually.
- **T-02-05 (hallucination):** grounding via ``is_grounded`` on every field;
  critical ungrounded → discard, minor ungrounded → cleared + ``needs_review``.
- **T-02-06 (DoS/cost):** byte cap, ``EXTRACT_MAX_JOBS`` cap, token-budgeted
  chunks, inter-chunk pacing, and the client's bounded retries/dead models.

Count pre-pass (EXTR-09): a single-chunk paste is one Groq call — the
extracted count IS the result, so a separate count request is pointless
(``detected_count`` equals the extraction). Multi-chunk pastes get a cheap
``estimate_job_count`` request over the FULL text first.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import re
import unicodedata
from dataclasses import dataclass
from enum import Enum
from typing import Any, Awaitable, Callable

from app.services.extraction.chunking import chunk_text
from app.services.extraction.client import (
    _build_real_client,
    call_extraction,
    model_chain,
    strip_markdown_fences,
    wrap_untrusted,
)
from app.services.extraction.grounding import is_grounded, normalize_for_grounding
from app.services.extraction.phones import normalize_phone
from app.services.extraction.schema import ExtractedJobRaw, JobCandidate
from app.services.extraction.semantic import normalize_salary_text, validate_contact_email

# --- City contract (D-09/D-10/D-11/D-15) ------------------------------------

ALLOWED_CITIES: tuple[str, ...] = (
    "Americana",
    "Nova Odessa",
    "Santa Bárbara d'Oeste",
    "Sumaré",
)

# Obvious, safe variants only — explicit table (D-09/D-10). No SBO, no Remoto,
# no home office, no legacy capitals. Canonical spellings (any case, with
# accents) are matched by ALLOWED_CITIES below.
CITY_MAP: dict[str, str] = {
    "americana": "Americana",
    "nova odessa": "Nova Odessa",
    "nova-odessa": "Nova Odessa",
    "sumare": "Sumaré",
    "sumaré": "Sumaré",
    "santa barbara d oeste": "Santa Bárbara d'Oeste",
    "santa barbara d'oeste": "Santa Bárbara d'Oeste",
    "santa barbara d\u2019oeste": "Santa Bárbara d'Oeste",
    "santa bárbara d oeste": "Santa Bárbara d'Oeste",
    "santa bárbara d'oeste": "Santa Bárbara d'Oeste",
    "santa bárbara d\u2019oeste": "Santa Bárbara d'Oeste",
    "santa barbara doeste": "Santa Bárbara d'Oeste",
    "santa bárbara doeste": "Santa Bárbara d'Oeste",
    "santa-barbara-doeste": "Santa Bárbara d'Oeste",
}

_REMOTE_CITY_VARIANTS: frozenset[str] = frozenset(
    {
        "remoto",
        "home office",
        "home-office",
        "trabalho remoto",
    }
)

_STATE_SUFFIX = re.compile(r"\s*/\s*[a-zA-Z]{2}\s*$")

SNIPPET_CAP = 300
SNIPPET_RADIUS = 150

# --- DB column widths (app/models/job.py) -----------------------------------
# WR-01: clip the fields the LLM returns at the column width before they ever
# reach persistence, so one over-long string can never abort the entire
# single-transaction batch with ``StringDataRightTruncation``. The limits are
# deliberately NOT enforced on ``ExtractedJobRaw``: a Pydantic ValidationError
# there triggers the client's schema-repair turn and, on a second failure,
# fails the WHOLE batch — the exact failure mode this avoids.
TITLE_MAX = 200
COMPANY_MAX = 150
SALARY_MAX = 80
BENEFITS_MAX = 255
CITY_MAX = 80
EMAIL_MAX = 254

COUNT_JSON_SCHEMA = {
    "type": "object",
    "properties": {"count": {"type": "integer", "minimum": 0}},
    "required": ["count"],
    "additionalProperties": False,
}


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
    cap_reached: bool = False
    warning_message: str | None = None
    merge_previous_applied: bool = False


def _fold_city_text(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value or "")
    without = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
    return " ".join(without.lower().replace("-", " ").split())


def _is_remote_city_variant(value: str | None) -> bool:
    return _fold_city_text(value or "") in _REMOTE_CITY_VARIANTS


_COMPLEMENT_MARKER_RE = re.compile(
    r"\b(mesma vaga|vaga acima|complemento da vaga|complementando a vaga|continuac[aã]o da vaga)\b",
    re.IGNORECASE,
)


def _detect_supported_cities(raw_city: str | None) -> list[str]:
    """Detect obvious supported cities from raw text (D-13). Conservative, no SBO/remoto."""
    folded = _fold_city_text(raw_city or "")
    if not folded:
        return []
    patterns: list[tuple[str, re.Pattern[str]]] = [
        ("Americana", re.compile(r"\bamericana\b")),
        ("Nova Odessa", re.compile(r"\bnova odessa\b")),
        ("Sumaré", re.compile(r"\bsumare\b")),
        ("Santa Bárbara d'Oeste", re.compile(r"\bsanta barbara d\s*o+este\b|\bsanta barbara do oeste\b")),
    ]
    found: list[tuple[int, str]] = []
    for canonical, pattern in patterns:
        m = pattern.search(folded)
        if m:
            found.append((m.start(), canonical))
    found.sort(key=lambda item: item[0])
    seen: set[str] = set()
    ordered: list[str] = []
    for _, canonical in found:
        if canonical not in seen:
            seen.add(canonical)
            ordered.append(canonical)
    return ordered


def _expand_candidates_by_city(candidate: JobCandidate) -> list[JobCandidate]:
    """D-13: one record per supported city when same vacancy lists multiple cities."""
    source = candidate.raw_city or candidate.city
    cities = _detect_supported_cities(source)
    if len(cities) <= 1:
        return [candidate]
    expanded: list[JobCandidate] = []
    for city in cities:
        expanded.append(candidate.model_copy(update={"city": city, "raw_city": candidate.raw_city or source}))
    return expanded


def _is_complement_marker(source_text: str) -> bool:
    folded = _fold_city_text(source_text or "")
    return bool(_COMPLEMENT_MARKER_RE.search(folded))


def _merge_complement_candidate(
    previous: JobCandidate, complement: JobCandidate, source_text: str
) -> JobCandidate | None:
    """D-14: merge only on explicit marker; fill only missing fields, never overwrite."""
    if not _is_complement_marker(source_text):
        return None
    updates: dict[str, Any] = {}
    for field in (
        "salary",
        "benefits",
        "activities",
        "requirements",
        "company",
        "contact_email",
        "contact_phone",
    ):
        prev_value = getattr(previous, field)
        comp_value = getattr(complement, field)
        prev_missing = prev_value is None or (isinstance(prev_value, str) and not prev_value.strip())
        comp_present = comp_value is not None and (not isinstance(comp_value, str) or comp_value.strip())
        if prev_missing and comp_present:
            updates[field] = comp_value
    if not updates:
        return previous
    return previous.model_copy(update=updates)


def _dedupe_same_input_candidates(
    kept: list[tuple],
) -> tuple[list[tuple], list[dict]]:
    """D-15: conservative same-input dedupe; never DB-wide."""
    deduped: list[tuple] = []
    discarded: list[dict] = []
    seen: set[str] = set()
    for entry in kept:
        if len(entry) == 4:
            candidate, outcome, reasons, missing_fields = entry
        else:
            candidate, outcome = entry
            reasons, missing_fields = [], []
        contact_key = _digits(candidate.contact_phone) or (candidate.contact_email or "").strip().lower()
        key = "|".join(
            [
                normalize_for_grounding(candidate.title),
                normalize_for_grounding(candidate.city),
                contact_key,
                normalize_for_grounding(candidate.company or ""),
            ]
        )
        if key.strip("|") and key in seen:
            discarded.append(
                {
                    "reason": "vaga duplicada no mesmo texto (sinalizada para revisão manual)",
                    "snippet": candidate.source_snippet,
                    "raw": candidate.model_dump(),
                }
            )
            continue
        if key.strip("|"):
            seen.add(key)
        deduped.append((candidate, outcome, list(reasons), list(missing_fields)))
    return deduped, discarded


def _classify_complement_without_target(
    candidate: JobCandidate, source_text: str
) -> tuple[JobCandidate | None, CandidateOutcome, str | None]:
    """D-14: explicit complement marker but no safe target => needs_review for manual linkage."""
    if _is_complement_marker(source_text):
        return (
            candidate,
            CandidateOutcome.save_needs_review,
            "possível complemento de vaga anterior sem referência inequívoca; revisar manualmente (D-14)",
        )
    return candidate, CandidateOutcome.save, None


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


def _snippet_for(title: str, chunk: str) -> str:
    """±150 chars around the title match in the chunk (fallback: first 300)."""
    text = chunk.strip()
    haystack = text.lower()
    needle = (title or "").lower().strip()
    idx = haystack.find(needle) if needle else -1
    if idx < 0:
        return text[:SNIPPET_CAP]
    start = max(0, idx - SNIPPET_RADIUS)
    end = min(len(text), idx + len(needle) + SNIPPET_RADIUS)
    if end - start > SNIPPET_CAP:
        end = start + SNIPPET_CAP
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(text) else ""
    return f"{prefix}{text[start:end]}{suffix}"


def _digits(value: str | None) -> str:
    return re.sub(r"\D", "", value or "")


def _clip(
    value: str | None,
    limit: int,
    field: str,
    reasons: list[str],
) -> str | None:
    """Strip + cap an optional field at its DB column width (WR-01).

    Blank values become ``None`` (so ``""`` is never persisted as data) and a
    value that had to be cut is flagged in ``reasons`` so the row lands in
    ``needs_review`` instead of being saved silently altered.
    """
    text = (value or "").strip()
    if not text:
        return None
    if len(text) > limit:
        reasons.append(
            f"campo '{field}' truncado em {limit} caracteres (limite do banco)"
        )
        return text[:limit]
    return text


def _process_row(
    row: ExtractedJobRaw, chunk: str
) -> tuple[JobCandidate | None, CandidateOutcome, str | None, list[str], list[str]]:
    """Ground + classify one LLM row against its source chunk.

    Returns ``(candidate, outcome, discard_reason, needs_review_reasons, missing_fields)``;
    ``candidate`` is ``None`` when the row is discarded (D-05: only title/contact failures discard).
    """
    needs_review_reasons: list[str] = []
    missing_fields: list[str] = []
    snippet = _snippet_for(row.title, chunk)
    raw_city = (row.city or "").strip()
    # WR-01: cap the city at its column width and treat a blank city as missing.
    city = _clip(normalize_city(raw_city), CITY_MAX, "city", needs_review_reasons) or ""

    haystack = normalize_for_grounding(chunk)
    chunk_digits = _digits(chunk)

    # --- grounding: critical fields (title, contacts) -----------------------
    title = (row.title or "").strip()
    if not title:
        return None, CandidateOutcome.discard, "sem título", [], []
    if not is_grounded(title, haystack):
        return (
            None,
            CandidateOutcome.discard,
            "título não encontrado no texto-fonte (possível alucinação)",
            [],
            [],
        )
    if len(title) > TITLE_MAX:
        # WR-01: ground the full title first, then cap it at the column width.
        needs_review_reasons.append(
            f"campo 'title' truncado em {TITLE_MAX} caracteres (limite do banco)"
        )
        title = title[:TITLE_MAX]

    # "" is absence of contact, not a contact (CR-01): normalize it to None so
    # the D-05 check below discards the row instead of handing it to the DB,
    # where the ``at_least_one_contact`` CHECK would abort the WHOLE batch.
    contact_email = (row.contact_email or "").strip() or None
    if contact_email and not is_grounded(contact_email, haystack):
        contact_email = None  # ungrounded contact is cleared (T-02-05)
    if contact_email is not None and len(contact_email) > EMAIL_MAX:
        # WR-01: never persist a truncated address �?" it would be unusable.
        contact_email = None
    if contact_email is not None and validate_contact_email(contact_email) is None:
        contact_email = None
        needs_review_reasons.append("contato de e-mail inválido; valor ignorado")
        missing_fields.append("contact_email")

    contact_phone = normalize_phone(row.contact_phone)
    if contact_phone is not None:
        raw_digits = _digits(row.contact_phone)
        # WR-03: the LLM often canonicalizes to +55�?�, while the source only
        # carries the national number �?" ground the national portion too.
        national = (
            contact_phone[3:] if contact_phone.startswith("+55") else contact_phone
        )
        grounded = (
            is_grounded(contact_phone, haystack)
            or (bool(raw_digits) and raw_digits in chunk_digits)
            or (len(national) >= 10 and national in chunk_digits)
        )
        if not grounded:
            contact_phone = None

    if contact_email is None and contact_phone is None:
        return None, CandidateOutcome.discard, "sem contato válido", [], []

    # --- grounding: minor fields (cleared + needs_review, D-05) -------------
    minor: dict[str, str | None] = {
        "company": row.company,
        "activities": row.activities,
        "requirements": row.requirements,
        "benefits": row.benefits,
    }
    for name, value in minor.items():
        if value and not str(value).strip():
            minor[name] = None
            continue
        if value and not is_grounded(value, haystack):
            minor[name] = None
            needs_review_reasons.append(f"campo '{name}' não confere com o texto-fonte")

    # WR-01: cap the width-limited minor columns (activities/requirements are
    # Text columns and need no clipping).
    minor["company"] = _clip(minor["company"], COMPANY_MAX, "company", needs_review_reasons)
    minor["benefits"] = _clip(
        minor["benefits"], BENEFITS_MAX, "benefits", needs_review_reasons
    )

    # Salary (D-07 grounding first, then normalization D-01..D-04/D-10)
    salary_original: str | None = None
    raw_salary = row.salary
    if raw_salary is None or not str(raw_salary).strip():
        minor["salary"] = "A combinar"
        salary_original = None
    elif not is_grounded(raw_salary, haystack):
        minor["salary"] = "A combinar"
        salary_original = None
        needs_review_reasons.append("campo 'salary' não confere com o texto-fonte")
        missing_fields.append("salary")
    else:
        clipped_salary = _clip(str(raw_salary), SALARY_MAX, "salary", needs_review_reasons)
        assessment = normalize_salary_text(clipped_salary)
        minor["salary"] = assessment.canonical
        if assessment.changed or assessment.ambiguous:
            salary_original = assessment.original
        elif assessment.original and assessment.original != assessment.canonical:
            salary_original = assessment.original
        else:
            salary_original = None
        if assessment.needs_review and assessment.reason:
            needs_review_reasons.append(assessment.reason)
            if "salary" not in missing_fields:
                missing_fields.append("salary")

    # City grounding (D-06): try the RAW form first, then the MAPPED canonical
    # ("SP" in the source ~ "São Paulo"; "São Paulo" in the source ~ mapped
    # value). Ungrounded as either → needs_review (the value stays raw anyway,
    # since an unmappable city is never in ALLOWED_CITIES).
    if raw_city and not (
        is_grounded(raw_city, haystack) or is_grounded(city, haystack)
    ):
        needs_review_reasons.append("campo 'city' não confere com o texto-fonte")
        if "city" not in missing_fields:
            missing_fields.append("city")

    candidate = JobCandidate(
        title=title,
        company=minor["company"],
        activities=minor["activities"],
        requirements=minor["requirements"],
        salary=minor["salary"],
        benefits=minor["benefits"],
        city=city,
        contact_email=contact_email,
        contact_phone=contact_phone,
        source_snippet=snippet,
        raw_city=raw_city,
        salary_original=salary_original,
    )

    # WR-01/D-05/D-12: blank city is missing; remote-like or out-of-whitelist
    # keeps raw text, never coerced, and is flagged as needs_review with clear pt-BR reason.
    supported_cities_ptbr = "Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré"
    if not raw_city:
        needs_review_reasons.append("cidade ausente ou vazia no texto-fonte")
        if "city" not in missing_fields:
            missing_fields.append("city")
    elif _is_remote_city_variant(raw_city) or _is_remote_city_variant(city):
        needs_review_reasons.append(
            "cidade 'Remoto' fora da cobertura regional atual "
            f"(cidades suportadas: {supported_cities_ptbr})"
        )
        if "city" not in missing_fields:
            missing_fields.append("city")
    elif city not in ALLOWED_CITIES:
        needs_review_reasons.append(
            "cidade fora da whitelist regional "
            f"(cidades suportadas: {supported_cities_ptbr})"
        )
        if "city" not in missing_fields:
            missing_fields.append("city")

    # Dedupe missing fields preserving order
    seen_missing: set[str] = set()
    missing_fields = [f for f in missing_fields if not (f in seen_missing or seen_missing.add(f))]

    if needs_review_reasons:
        return candidate, CandidateOutcome.save_needs_review, None, needs_review_reasons, missing_fields
    return candidate, CandidateOutcome.save, None, [], []


async def estimate_job_count(
    text: str,
    settings: Any,
    *,
    client: Any | None = None,
) -> int | None:
    """Cheap ``{"count": n}`` pre-pass over the FULL text (EXTR-09, D-07).

    Best-effort: ANY failure (network, schema, model churn) returns ``None``
    so the divergence check is skipped without ever blocking the pipeline.

    No pacing/retry ``sleep`` seam lives here (IN-01): this is a single
    best-effort call per extraction, never part of the paced chunk loop.
    """
    try:
        if client is None:
            client = _build_real_client(settings)
    except Exception:
        return None

    messages = [
        {
            "role": "system",
            "content": (
                "Você conta vagas de emprego em pt-BR de textos informais de "
                "grupos de WhatsApp/Telegram. Retorne APENAS JSON no formato "
                '{"count": <número de vagas no texto>}.'
            ),
        },
        {
            "role": "user",
            "content": wrap_untrusted(text),
        },
    ]

    for model in model_chain(settings):
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "contagem_vagas",
                        "strict": True,
                        "schema": COUNT_JSON_SCHEMA,
                    },
                },
                temperature=0,
                timeout=settings.GROQ_TIMEOUT_SECONDS,
            )
            content = strip_markdown_fences(
                response.choices[0].message.content or "{}"
            )
            count = int(json.loads(content)["count"])
            return count if count >= 0 else None
        except Exception:
            continue  # best-effort: try the next model, then give up
    return None


async def _close_quietly(client: Any) -> None:
    """Close a self-built provider client, ignoring a non-async ``close``."""
    close = getattr(client, "close", None)
    if close is None:
        return
    result = close()
    if inspect.isawaitable(result):
        await result


async def extract_jobs(
    text: str,
    settings: Any,
    *,
    client: Any | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> ExtractionResult:
    """Turn raw pasted text into classified, grounded candidates.

    Legacy full-text entrypoint (D-03): chunks the full text and processes each
    batch sequentially. Shared dead_models across chunks; pacing delay between
    chunks. Per-batch logic lives in extract_single_batch.
    """
    if not text or not text.strip():
        raise ValueError("Texto vazio — cole o conteúdo de uma ou mais vagas.")

    byte_len = len(text.encode("utf-8"))
    if byte_len > settings.EXTRACT_MAX_TEXT_BYTES:
        raise ValueError(
            f"Texto muito grande: {byte_len} bytes (limite "
            f"{settings.EXTRACT_MAX_TEXT_BYTES}). Divida o conteúdo e cole em "
            "partes."
        )

    owns_client = client is None
    if owns_client:
        client = _build_real_client(settings)
    try:
        chunks = chunk_text(text, settings.EXTRACT_CHUNK_MAX_TOKENS)
        detected_count: int | None = None
        if len(chunks) > 1:
            detected_count = await estimate_job_count(text, settings, client=client)

        all_kept: list[tuple[JobCandidate, CandidateOutcome]] = []
        all_discarded: list[dict] = []
        finish_reasons: list[str] = []
        models_used: list[str] = []
        dead_models: set[str] = set()
        cap_reached = False
        warning_message: str | None = None
        previous_candidate: JobCandidate | None = None
        saved_count = 0

        for index, chunk in enumerate(chunks):
            if index > 0:
                await sleep(settings.EXTRACT_CHUNK_DELAY_SECONDS)
            remaining = max(0, settings.EXTRACT_MAX_JOBS - saved_count)
            batch_result = await extract_single_batch(
                chunk,
                settings,
                client=client,
                sleep=sleep,
                dead_models=dead_models,
                previous_candidate=previous_candidate,
                max_jobs_remaining=remaining,
                _skip_input_validation=True,
            )
            all_kept.extend(batch_result.kept)
            all_discarded.extend(batch_result.discarded)
            if batch_result.model_used:
                for m in [p.strip() for p in batch_result.model_used.split(",") if p.strip()]:
                    if m not in models_used:
                        models_used.append(m)
            finish_reasons.append("length" if batch_result.truncated else "stop")
            cap_reached = cap_reached or batch_result.cap_reached
            warning_message = warning_message or batch_result.warning_message
            saved_count = len(all_kept)
            if batch_result.kept and len(batch_result.kept) == 1:
                previous_candidate = batch_result.kept[0][0]
            else:
                previous_candidate = None
            if cap_reached and saved_count >= settings.EXTRACT_MAX_JOBS:
                break

        extracted_count = len(all_kept) + sum(1 for d in all_discarded if not (d.get("reason") or "").startswith("excedeu o limite"))
        divergent = detected_count is not None and detected_count != extracted_count
        return ExtractionResult(
            kept=all_kept,
            discarded=all_discarded,
            detected_count=detected_count,
            extracted_count=extracted_count,
            truncated=any(reason == "length" for reason in finish_reasons),
            divergent=divergent,
            model_used=", ".join(models_used),
            chunks=len(chunks),
            cap_reached=cap_reached,
            warning_message=warning_message,
        )
    finally:
        if owns_client:
            await _close_quietly(client)


async def extract_single_batch(
    batch_text: str,
    settings: Any,
    *,
    client: Any | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    dead_models: set[str] | None = None,
    previous_candidate: JobCandidate | None = None,
    max_jobs_remaining: int | None = None,
    _skip_input_validation: bool = False,
) -> ExtractionResult:
    """Extract one normalized batch (ADM-AI-01 runner seam).

    Single Groq call, no internal chunk loop, no inter-chunk sleep.
    Applies grounding + D-13/D-14/D-15/D-16 and D-06 job-scoped cap.
    """
    if not _skip_input_validation:
        if not batch_text or not batch_text.strip():
            raise ValueError("Texto vazio — cole o conteúdo de uma ou mais vagas.")

    owns_client = client is None
    if owns_client:
        client = _build_real_client(settings)
    try:
        local_dead = dead_models if dead_models is not None else set()
        raw = await call_extraction(
            batch_text, settings, client=client, sleep=sleep, dead_models=local_dead
        )
        rows = list(raw.rows)
        finish_reasons = list(raw.finish_reasons)
        model_used = raw.model_used

        kept: list[tuple[JobCandidate, CandidateOutcome]] = []
        discarded: list[dict] = []
        for row in rows:
            candidate, outcome, discard_reason, needs_review_reasons, missing_fields = _process_row(row, batch_text)
            if outcome is CandidateOutcome.discard:
                discarded.append(
                    {
                        "reason": discard_reason,
                        "snippet": _snippet_for(row.title, batch_text),
                        "raw": row.model_dump(),
                    }
                )
            else:
                assert candidate is not None
                expanded = _expand_candidates_by_city(candidate)
                for item in expanded:
                    kept.append((item, outcome, list(needs_review_reasons), list(missing_fields)))

        # D-14 complement handling (conservative).
        merge_previous_applied = False
        marker_present = _is_complement_marker(batch_text)
        if marker_present and len(kept) == 1:
            only_candidate, only_outcome, only_reasons, only_missing = kept[0]
            merged = None
            if previous_candidate is not None:
                merged = _merge_complement_candidate(previous_candidate, only_candidate, batch_text)
            if merged is not None:
                kept = [(merged, only_outcome, list(only_reasons), list(only_missing))]
                merge_previous_applied = True
            elif previous_candidate is None:
                cand, out, reason = _classify_complement_without_target(only_candidate, batch_text)
                if cand is None:
                    discarded.append({"reason": reason, "snippet": only_candidate.source_snippet, "raw": only_candidate.model_dump()})
                    kept = []
                else:
                    final_outcome = out if out == CandidateOutcome.save_needs_review else only_outcome
                    reasons2 = list(only_reasons)
                    missing2 = list(only_missing)
                    if final_outcome == CandidateOutcome.save_needs_review and reason:
                        if reason not in reasons2:
                            reasons2.append(reason)
                    kept = [(cand, final_outcome, reasons2, missing2)]

        # D-15 same-input dedupe
        kept, dedupe_discarded = _dedupe_same_input_candidates(kept)
        discarded.extend(dedupe_discarded)

        extracted_count = len(kept) + len(discarded)

        # D-06 job-scoped cumulative cap
        effective_max_jobs = settings.EXTRACT_MAX_JOBS if max_jobs_remaining is None else max(0, min(settings.EXTRACT_MAX_JOBS, max_jobs_remaining))
        cap_reached = False
        warning_message: str | None = None
        total_rows = len(kept) + len(discarded)
        if total_rows > effective_max_jobs:
            overflow = total_rows - effective_max_jobs
            if len(kept) > effective_max_jobs:
                first_dropped = kept[effective_max_jobs][0].model_dump()
                kept = kept[:effective_max_jobs]
                discarded = []
            else:
                allowance = effective_max_jobs - len(kept)
                dropped_from_discarded = discarded[allowance:]
                first_dropped = dropped_from_discarded[0]["raw"] if dropped_from_discarded else {}
                discarded = discarded[:allowance]
            discarded.append(
                {
                    "reason": (
                        f"excedeu o limite de {settings.EXTRACT_MAX_JOBS} vagas por extração — "
                        f"{overflow} linha(s) descartada(s) por segurança"
                    ),
                    "snippet": "",
                    "raw": first_dropped,
                }
            )
            cap_reached = True
            warning_message = (
                f"Limite de {settings.EXTRACT_MAX_JOBS} vagas por extracao atingido. "
                "As vagas ate o limite foram mantidas e o texto original foi preservado. "
                "Divida o texto restante em uma nova extracao ou ajuste EXTRACT_MAX_JOBS."
            )
        elif max_jobs_remaining is not None and max_jobs_remaining <= 0 and (kept or discarded):
            cap_reached = True
            warning_message = (
                f"Limite de {settings.EXTRACT_MAX_JOBS} vagas por extracao atingido. "
                "As vagas ate o limite foram mantidas e o texto original foi preservado. "
                "Divida o texto restante em uma nova extracao ou ajuste EXTRACT_MAX_JOBS."
            )

        NO_VALID_JOBS_WARNING = "Nenhuma vaga válida identificada neste lote. Confira os motivos dos descartes e o texto original."
        if len(kept) == 0 and (batch_text and batch_text.strip()) and not warning_message:
            warning_message = NO_VALID_JOBS_WARNING

        truncated = any(reason == "length" for reason in finish_reasons)
        return ExtractionResult(
            kept=kept,
            discarded=discarded,
            detected_count=None,
            extracted_count=extracted_count,
            truncated=truncated,
            divergent=False,
            model_used=model_used,
            chunks=1,
            cap_reached=cap_reached,
            warning_message=warning_message,
            merge_previous_applied=merge_previous_applied,
        )
    finally:
        if owns_client:
            await _close_quietly(client)
