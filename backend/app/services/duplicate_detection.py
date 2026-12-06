"""Deterministic duplicate detection for admin review (ADM-AI-08 / D-01-D-04, D-08-D-11).

No network, no LLM. Returns explainable evidence only; callers decide persistence.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from typing import Any

from sqlalchemy import and_, func, or_, select

from app.models.job import Job, JobStatus
from app.services.extraction.extractor import normalize_city, normalize_for_grounding
from app.services.extraction.phones import normalize_phone

_IN_SCOPE_STATUSES = (JobStatus.published, JobStatus.pending, JobStatus.needs_review)


def _norm_text(value: Any) -> str:
    text = str(value or "").strip().lower()
    if not text:
        return ""
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", text).strip()


def _norm_email(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    return text or None


def _norm_company(value: Any) -> str:
    return _norm_text(value)


def _norm_title(value: Any) -> str:
    try:
        return _norm_text(normalize_for_grounding(str(value or "")))
    except Exception:
        return _norm_text(value)


def _norm_city(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    try:
        return str(normalize_city(raw) or "").strip()
    except Exception:
        return raw


def _title_similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _is_in_scope(row: Job, *, now: datetime, window_start: datetime) -> bool:
    status = row.status
    if status not in _IN_SCOPE_STATUSES:
        return False
    created_at = getattr(row, "created_at", None)
    if created_at is None or created_at < window_start:
        return False
    if status == JobStatus.published:
        expires_at = getattr(row, "expires_at", None)
        if expires_at is None or expires_at <= now:
            return False
    return True


def _candidate_payload(row: Job) -> dict[str, Any]:
    status = row.status.value if hasattr(row.status, "value") else str(row.status)
    created_at = getattr(row, "created_at", None)
    job_id = getattr(row, "id", None)
    return {
        "job_id": str(job_id) if job_id is not None else None,
        "status": status,
        "title": row.title,
        "company": getattr(row, "company", None),
        "city": getattr(row, "city", None),
        "created_at": created_at.isoformat() if hasattr(created_at, "isoformat") else (str(created_at) if created_at is not None else None),
        "public_url": f"/job/{job_id}" if status == JobStatus.published.value and job_id is not None else None,
    }


def build_duplicate_evidence(
    *,
    duplicate_type: str,
    score: float,
    matched_fields: list[str],
    reason: str,
    candidates: list[dict],
) -> dict:
    return {
        "kind": "duplicate",
        "duplicate_type": duplicate_type,
        "score": float(score),
        "matched_fields": list(matched_fields),
        "reason": reason,
        "candidates": list(candidates),
    }


def _get_value(candidate: Any, name: str) -> Any:
    if isinstance(candidate, dict):
        return candidate.get(name)
    return getattr(candidate, name, None)


async def find_duplicate_candidate(
    session,
    *,
    candidate: Any,
    lookback_days: int = 30,
    now: datetime | None = None,
) -> dict | None:
    now = now or datetime.now(timezone.utc)
    window_start = now - timedelta(days=max(0, int(lookback_days)))

    cand_title = _norm_title(_get_value(candidate, "title"))
    cand_company = _norm_company(_get_value(candidate, "company"))
    cand_city = _norm_city(_get_value(candidate, "city"))
    cand_email = _norm_email(_get_value(candidate, "contact_email"))
    try:
        cand_phone = normalize_phone(_get_value(candidate, "contact_phone"))
    except Exception:
        cand_phone = None

    # Cheap prefilters are best-effort; scope filters are mandatory.
    filters = [
        Job.status.in_(_IN_SCOPE_STATUSES),
        Job.created_at >= window_start,
        or_(Job.status != JobStatus.published, Job.expires_at > now),
    ]
    prefilter = []
    if cand_city:
        prefilter.append(Job.city == cand_city)
    if cand_email:
        prefilter.append(func.lower(Job.contact_email) == cand_email)
    if cand_phone:
        prefilter.append(Job.contact_phone == cand_phone)
    if prefilter:
        filters.append(or_(*prefilter))

    stmt = select(Job).where(and_(*filters))
    try:
        rows = list((await session.scalars(stmt)).all())
    except Exception:
        # Safe no-match fallback (never raise on normal no-match/lookup issues).
        return None

    # Defensive scope check (fake sessions / drift safety).
    rows = [row for row in rows if _is_in_scope(row, now=now, window_start=window_start)]

    best_possible: dict | None = None
    best_possible_score = -1.0

    for row in rows:
        row_title = _norm_title(getattr(row, "title", None))
        row_company = _norm_company(getattr(row, "company", None))
        row_city = _norm_city(getattr(row, "city", None))
        row_email = _norm_email(getattr(row, "contact_email", None))
        try:
            row_phone = normalize_phone(getattr(row, "contact_phone", None))
        except Exception:
            row_phone = None

        same_city = bool(cand_city and row_city and cand_city == row_city)
        same_title = bool(cand_title and row_title and cand_title == row_title)
        same_company = bool(cand_company and row_company and cand_company == row_company)
        same_phone = bool(cand_phone and row_phone and cand_phone == row_phone)
        same_email = bool(cand_email and row_email and cand_email == row_email)
        same_contact = bool(same_phone or same_email)
        title_ratio = _title_similarity(cand_title, row_title)
        very_similar_title = title_ratio >= 0.92

        # Exact (D-08): same title + same city + (same phone OR same email) when contact exists.
        if same_title and same_city and same_contact:
            matched_fields = ["title", "city"]
            if same_phone:
                matched_fields.append("contact_phone")
            if same_email:
                matched_fields.append("contact_email")
            return build_duplicate_evidence(
                duplicate_type="exact",
                score=1.0,
                matched_fields=matched_fields,
                reason="Duplicata exata: mesmo título, mesma cidade e mesmo contato já existente.",
                candidates=[_candidate_payload(row)],
            )

        # Possible (D-09/D-11): strong anchor required; never title+city alone.
        anchor_contact_city = same_contact and same_city
        anchor_title_city_company = same_title and same_city and same_company
        anchor_similar_title_city_company_or_contact = (
            very_similar_title and same_city and (same_company or same_contact)
        )
        if not (anchor_contact_city or anchor_title_city_company or anchor_similar_title_city_company_or_contact):
            continue

        matched_fields: list[str] = []
        score = 0.0
        reason_parts: list[str] = []
        if same_phone:
            matched_fields.append("contact_phone")
            score += 0.45
            reason_parts.append("mesmo telefone")
        if same_email:
            matched_fields.append("contact_email")
            score += 0.45
            reason_parts.append("mesmo e-mail")
        if same_city:
            matched_fields.append("city")
            score += 0.2
            reason_parts.append("mesma cidade")
        if same_title:
            matched_fields.append("title")
            score += 0.25
            reason_parts.append("mesmo título")
        elif very_similar_title:
            matched_fields.append("title_similar")
            score += 0.2
            reason_parts.append("título muito parecido")
        if same_company:
            matched_fields.append("company")
            score += 0.15
            reason_parts.append("mesma empresa")

        # Keep conservative and below exact.
        score = min(0.99, round(score, 2))
        if score < 0.60:
            continue

        # Stable de-dup of matched fields preserving order.
        seen: set[str] = set()
        matched_fields = [f for f in matched_fields if not (f in seen or seen.add(f))]
        reason = "Possível duplicata: " + ", ".join(reason_parts) + "."
        evidence = build_duplicate_evidence(
            duplicate_type="possible",
            score=score,
            matched_fields=matched_fields,
            reason=reason,
            candidates=[_candidate_payload(row)],
        )
        if score > best_possible_score:
            best_possible = evidence
            best_possible_score = score

    return best_possible
