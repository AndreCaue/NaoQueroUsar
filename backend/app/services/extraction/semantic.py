"""Centralized semantic normalization/validation for extraction (Phase 40).

Pure, deterministic helpers (no DB/FastAPI/Groq). Used by extractor/runner to
apply D-01..D-04/D-07(post-grounding)/D-08/D-10 salary rules and D-09 contact
format checks without spreading business semantics across pipeline files.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

_AMBIGUOUS_REASON = "salário ambíguo/sem confirmação exata; revisar valor"
_INVALID_REASON = "salário inválido/incoerente; revisar valor"

# Ambiguity markers (checked on folded/lowercased text)
_AMBIGUOUS_MARKERS = (
    "a partir de",
    "a partir",
    "ate ",
    "até ",
    "comissao",
    "comissão",
    "ganhos",
    "media",
    "média",
    "aprox",
    "variavel",
    "variável",
    "por dia",
    "por hora",
    "por semana",
)

_RANGE_RE = re.compile(
    r"^\s*r?\$?\s*(?P<a>\d{1,3}(?:[.\s]\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)\s*"
    r"(?:a|até|ate|-|–|—)\s*"
    r"r?\$?\s*(?P<b>\d{1,3}(?:[.\s]\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)\s*$",
    re.IGNORECASE,
)
_KMIL_RE = re.compile(r"(?P<num>\d+(?:[.,]\d+)?)\s*(?P<unit>k|mil)\b", re.IGNORECASE)
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


@dataclass
class SalaryAssessment:
    canonical: str
    original: str | None
    needs_review: bool
    reason: str | None
    ambiguous: bool
    changed: bool


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text or "")
    without = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
    return " ".join(without.lower().replace("–", "-").replace("—", "-").split())


def _format_brl(amount: Decimal) -> str:
    quantized = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    sign = "-" if quantized < 0 else ""
    q = abs(quantized)
    integer = int(q)
    cents = int((q - Decimal(integer)) * 100)
    int_str = f"{integer:,}".replace(",", ".")
    return f"{sign}R$ {int_str},{cents:02d}"


def _parse_brl_number(token: str) -> Decimal | None:
    """Parse a BR/US-ish numeric token into Decimal. Conservative."""
    t = token.strip()
    if not t:
        return None
    t = t.replace("R$", "").replace("r$", "").strip()
    t = t.replace(" ", "")
    if not t:
        return None
    if re.search(r"[A-Za-z]", t):
        return None
    if "," in t and "." in t:
        # assume BR: '.' thousands, ',' decimal when comma is last
        if t.rfind(",") < t.rfind("."):
            t_norm = t.replace(",", "")  # US style 2,500.00
        else:
            t_norm = t.replace(".", "").replace(",", ".")
    elif "," in t:
        parts = t.rsplit(",", 1)
        if len(parts) == 2 and len(parts[1]) in (1, 2):
            t_norm = t.replace(".", "").replace(",", ".")
        else:
            t_norm = t.replace(",", "")
    elif "." in t:
        parts = t.rsplit(".", 1)
        if len(parts) == 2 and len(parts[1]) == 3 and t.count(".") == 1:
            # likely thousands separator 2.500
            t_norm = t.replace(".", "")
        elif len(parts) == 2 and len(parts[1]) in (1, 2):
            t_norm = t
        elif t.count(".") > 1:
            t_norm = t.replace(".", "")
        else:
            # single dot, 3 digits after -> thousands
            t_norm = t.replace(".", "")
    else:
        t_norm = t
    try:
        return Decimal(t_norm)
    except (InvalidOperation, ValueError):
        return None


def _has_ambiguity_marker(folded: str) -> bool:
    for marker in _AMBIGUOUS_MARKERS:
        m = marker.strip()
        if m in ("ate", "até"):
            if re.search(r"\bate\b", folded):
                return True
            continue
        if m in folded:
            return True
    if _KMIL_RE.search(folded):
        return True
    if "+" in folded and re.search(r"\d", folded):
        return True
    return False


def _extract_amounts_from_ambiguous(text: str) -> list[Decimal]:
    """Extract numeric amounts including '2 mil'/'2k' shorthand."""
    amounts: list[Decimal] = []
    for m in _KMIL_RE.finditer(text):
        num_raw = m.group("num").replace(".", "").replace(",", ".")
        try:
            base = Decimal(num_raw)
        except (InvalidOperation, ValueError):
            continue
        amounts.append(base * Decimal("1000"))

    scrubbed = _KMIL_RE.sub(" ", text)
    for m in re.finditer(r"R\$\s*\d[\d.\s]*(?:,\d{1,2})?|\d[\d.\s]*(?:,\d{1,2})?", scrubbed, re.IGNORECASE):
        token = m.group(0)
        # skip bare small ints that are likely fragments (e.g. "2" from "2 mil") unless 4+ digits or currency/separators
        if not re.search(r"R\$|[.,]\d|\d{4,}", token, re.IGNORECASE):
            continue
        val = _parse_brl_number(token)
        if val is not None:
            amounts.append(val)

    seen: set[Decimal] = set()
    uniq: list[Decimal] = []
    for a in amounts:
        if a not in seen:
            seen.add(a)
            uniq.append(a)
    return uniq


def _is_plausible_amount(amount: Decimal) -> bool:
    return Decimal("0") < amount <= Decimal("1000000")


def _canonicalize_clean_range(raw: str) -> tuple[Decimal, Decimal] | None:
    m = _RANGE_RE.match(raw.strip())
    if not m:
        return None
    a = _parse_brl_number(m.group("a"))
    b = _parse_brl_number(m.group("b"))
    if a is None or b is None:
        return None
    return (a, b)


def _canonicalize_clean_fixed(raw: str) -> Decimal | None:
    t = raw.strip()
    if _fold(t) == "a combinar":
        return None
    folded = _fold(t)
    # allow only digits/spaces/r/$/./,/-  (no letters other than r$)
    if re.search(r"[a-z]", folded.replace("r$", "")):
        return None
    if not re.search(r"\d", t):
        return None
    # disallow range separators in fixed
    if re.search(r"\s[-–—]\s|\s+a\s+", t, re.IGNORECASE):
        return None
    return _parse_brl_number(t)


def _best_effort_ambiguous_text(raw: str, amounts: list[Decimal]) -> str:
    folded = _fold(raw)
    amt = amounts[0] if amounts else None
    amt_text = _format_brl(amt) if amt is not None and _is_plausible_amount(amt) else None

    if "a partir" in folded and amt_text:
        return f"A partir de {amt_text}"
    if amt_text and ("ganhos" in folded):
        return f"Ganhos de até {amt_text}" if re.search(r"\bate\b", folded) else f"Ganhos de {amt_text}"
    if re.search(r"\bate\b", folded) and amt_text:
        return f"Até {amt_text}"
    if amt_text and ("comissao" in folded or "comissão" in folded or "+" in raw):
        return f"{amt_text} + comissão"
    if amt_text and ("media" in folded or "média" in folded):
        return f"Média de {amt_text}"
    if amt_text and ("variavel" in folded or "variável" in folded):
        return f"{amt_text} (variável)"
    if amt_text and ("aprox" in folded):
        return f"Aproximadamente {amt_text}"
    if amt_text:
        return amt_text
    return "A combinar"


def normalize_salary_text(value: str | None) -> SalaryAssessment:
    """Normalize salary evidence to canonical pt-BR text (D-01..D-04/D-08/D-10).

    Grounding is the caller's responsibility (D-07). This function only handles
    normalization/validation of an already-evidenced (or absent) value.
    """
    if value is None:
        return SalaryAssessment(
            canonical="A combinar",
            original=None,
            needs_review=False,
            reason=None,
            ambiguous=False,
            changed=False,
        )

    raw = str(value).strip()
    if not raw:
        return SalaryAssessment(
            canonical="A combinar",
            original=None,
            needs_review=False,
            reason=None,
            ambiguous=False,
            changed=False,
        )

    folded = _fold(raw)

    # Explicit A combinar (case-insensitive)
    if folded == "a combinar":
        return SalaryAssessment(
            canonical="A combinar",
            original=raw,
            needs_review=False,
            reason=None,
            ambiguous=False,
            changed=(raw != "A combinar"),
        )

    ambiguous_marked = _has_ambiguity_marker(folded)

    # Try clean range first (only when not ambiguous)
    if not ambiguous_marked:
        rng = _canonicalize_clean_range(raw)
        if rng is not None:
            a, b = rng
            if not _is_plausible_amount(a) or not _is_plausible_amount(b) or a <= 0 or b <= 0 or a > b:
                return SalaryAssessment(
                    canonical="A combinar",
                    original=raw,
                    needs_review=True,
                    reason=_INVALID_REASON,
                    ambiguous=False,
                    changed=True,
                )
            canonical = f"{_format_brl(a)} a {_format_brl(b)}"
            return SalaryAssessment(
                canonical=canonical,
                original=raw,
                needs_review=False,
                reason=None,
                ambiguous=False,
                changed=(canonical != raw),
            )

        # Try clean fixed amount
        if not re.search(r"\d\s*(?:-|–|—)\s*\d", raw):
            fixed = _canonicalize_clean_fixed(raw)
            if fixed is not None:
                if fixed <= 0 or not _is_plausible_amount(fixed):
                    return SalaryAssessment(
                        canonical="A combinar",
                        original=raw,
                        needs_review=True,
                        reason=_INVALID_REASON,
                        ambiguous=False,
                        changed=True,
                    )
                canonical = _format_brl(fixed)
                return SalaryAssessment(
                    canonical=canonical,
                    original=raw,
                    needs_review=False,
                    reason=None,
                    ambiguous=False,
                    changed=(canonical != raw),
                )

    # Ambiguous-but-evidenced (or mixed/partially parseable)
    if ambiguous_marked:
        amounts = _extract_amounts_from_ambiguous(raw)
        if amounts and any((not _is_plausible_amount(a) or a <= 0) for a in amounts):
            return SalaryAssessment(
                canonical="A combinar",
                original=raw,
                needs_review=True,
                reason=_INVALID_REASON,
                ambiguous=True,
                changed=True,
            )
        canonical = _best_effort_ambiguous_text(raw, amounts)
        return SalaryAssessment(
            canonical=canonical,
            original=raw,
            needs_review=True,
            reason=_AMBIGUOUS_REASON,
            ambiguous=True,
            changed=(canonical != raw),
        )

    # Not clean-canonical, not marked ambiguous, but couldn't parse cleanly.
    amounts = _extract_amounts_from_ambiguous(raw)
    if not amounts:
        return SalaryAssessment(
            canonical="A combinar",
            original=raw,
            needs_review=True,
            reason=_INVALID_REASON,
            ambiguous=False,
            changed=True,
        )

    # Has number(s) but not a clean canonical form; conservative => needs_review.
    if any((not _is_plausible_amount(a) or a <= 0) for a in amounts):
        return SalaryAssessment(
            canonical="A combinar",
            original=raw,
            needs_review=True,
            reason=_INVALID_REASON,
            ambiguous=True,
            changed=True,
        )

    canonical = _best_effort_ambiguous_text(raw, amounts)
    return SalaryAssessment(
        canonical=canonical if canonical != "A combinar" else "A combinar",
        original=raw,
        needs_review=True,
        reason=_AMBIGUOUS_REASON,
        ambiguous=True,
        changed=(canonical != raw),
    )


def validate_contact_email(value: str | None) -> str | None:
    """Return trimmed email when valid enough, else None. Never raises (D-09)."""
    if value is None:
        return None
    v = str(value).strip()
    if not v:
        return None
    return v if _EMAIL_RE.fullmatch(v) else None


__all__ = ["SalaryAssessment", "normalize_salary_text", "validate_contact_email"]
