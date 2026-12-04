"""Conservative WhatsApp/Telegram paste preprocessing for extraction (ADM-AI-03).

Produces a traceable (original, normalized) pair:
- ``original_text`` is always the exact input (never mutated).
- ``normalized_text`` is a conservative cleanup copy used for LLM extraction.

The module is pure/deterministic, does no I/O/DB/logging, and never executes or
interprets the untrusted content (D-08/D-09/D-10/D-11/D-12, T-39-05/06/07).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit

from app.services.extraction.phones import normalize_phone

# Forwarded markers: whole-line only (case-insensitive), conservative.
_FORWARDED_LINE = re.compile(
    r"^\s*(?:mensagem\s+encaminhada|forwarded(?:\s+message)?)\s*[.!:]*\s*$",
    re.IGNORECASE,
)

# WhatsApp export sender/timestamp prefixes. When they wrap real content on the
# same line, only the prefix is removed and the content is kept.
_PREFIX_BRACKET = re.compile(
    r"^\s*\[\d{1,2}:\d{2}(?::\d{2})?,\s*\d{1,2}/\d{1,2}/\d{2,4}\]\s*[^:\n]{0,60}:\s*"
)
_PREFIX_DASH = re.compile(
    r"^\s*\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:AM|PM|am|pm))?\s*[-\u2013]\s*[^:\n]{0,60}:\s*",
    re.IGNORECASE,
)

# Canonicalization tokens.
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
# Phone-like candidate: optional +, digits/separators, 8-20 chars total.
_PHONE_CANDIDATE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")

_TRAILING_URL_PUNCT = ".,;:!?)\"'>]"

# Markdown wrappers (conservative). Applied only outside protected spans.
_MD_CODE_FENCE = re.compile(r"```([^\n`]*?)```")
_MD_CODE = re.compile(r"`([^\n`]+?)`")
_MD_BOLD = re.compile(r"(?<![\w*])\*([^\s*\n][^*\n]*?)\*(?![\w*])")
_MD_ITALIC = re.compile(r"(?<![\w_])_([^\s_\n][^_\n]*?)_(?![\w_])")
_MD_STRIKE = re.compile(r"(?<![\w~])~([^\s~\n][^~\n]*?)~(?![\w~])")


@dataclass
class PreprocessResult:
    original_text: str
    normalized_text: str
    removed_noise_lines: int = 0
    deduped_blocks: int = 0


def _normalize_line_endings(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _strip_noise_lines(text: str) -> tuple[str, int]:
    removed = 0
    out: list[str] = []
    for line in text.split("\n"):
        work = line
        prefix_removed = False
        for prefix_re in (_PREFIX_BRACKET, _PREFIX_DASH):
            m = prefix_re.match(work)
            if m:
                work = work[m.end():]
                prefix_removed = True
                break

        stripped = work.strip()
        if not stripped:
            # Pure prefix-only line (timestamp/sender with no content) => drop.
            if prefix_removed and line.strip():
                removed += 1
                continue
            # Preserve genuine blank line (collapsed later).
            out.append("")
            continue

        if _FORWARDED_LINE.match(stripped):
            removed += 1
            continue

        out.append(work.rstrip())

    # Collapse 3+ blank lines to a single blank line.
    collapsed: list[str] = []
    blank_run = 0
    for line in out:
        if line.strip() == "":
            blank_run += 1
            if blank_run <= 1:
                collapsed.append("")
        else:
            blank_run = 0
            collapsed.append(line)

    result = "\n".join(collapsed).strip("\n")
    # Preserve a trailing newline if original had one and result is non-empty.
    if text.endswith("\n") and result:
        result += "\n"
    return result, removed


def _dedupe_blocks(text: str) -> tuple[str, int]:
    # Split by blank-line blocks (paragraph-like). Keep separators minimal.
    blocks = re.split(r"\n\s*\n", text)
    seen: set[str] = set()
    kept: list[str] = []
    deduped = 0
    for block in blocks:
        if not block.strip():
            continue
        key = " ".join(block.lower().split())
        if key in seen:
            deduped += 1
            continue
        seen.add(key)
        kept.append(block.strip("\n"))
    if not kept:
        return ("" if not text.strip() else text), 0
    joined = "\n\n".join(kept)
    if text.endswith("\n"):
        joined += "\n"
    return joined, deduped


def _canonicalize_url(raw: str) -> str:
    url = raw
    # trim surrounding punctuation that commonly trails URLs in pt-BR text
    while url and url[-1] in _TRAILING_URL_PUNCT:
        url = url[:-1]
    while url and url[0] in "([{\"'":
        url = url[1:]
    try:
        parts = urlsplit(url)
        scheme = (parts.scheme or "").lower()
        netloc = (parts.netloc or "").lower()
        cleaned = urlunsplit((scheme, netloc, parts.path, parts.query, parts.fragment))
        return cleaned or raw.strip()
    except Exception:
        return raw.strip().lower()


def _canonicalize_emails(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        return m.group(0).lower()

    return _EMAIL_RE.sub(repl, text)


def _canonicalize_urls(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        return _canonicalize_url(m.group(0))

    return _URL_RE.sub(repl, text)


def _canonicalize_phones(text: str) -> str:
    # Replace phone-like spans with canonical +55... only when normalize_phone accepts.
    def repl(m: re.Match[str]) -> str:
        raw = m.group(0)
        normalized = normalize_phone(raw)
        if normalized is None:
            return raw
        return normalized

    return _PHONE_CANDIDATE_RE.sub(repl, text)


def _protected_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    for rx in (_URL_RE, _EMAIL_RE, _PHONE_CANDIDATE_RE):
        for m in rx.finditer(text):
            spans.append((m.start(), m.end()))
    if not spans:
        return []
    spans.sort()
    merged: list[tuple[int, int]] = []
    cs, ce = spans[0]
    for s, e in spans[1:]:
        if s <= ce:
            ce = max(ce, e)
        else:
            merged.append((cs, ce))
            cs, ce = s, e
    merged.append((cs, ce))
    return merged


def _strip_markdown_outside_protected(text: str) -> str:
    spans = _protected_spans(text)
    if not spans:
        return _strip_markdown_segment(text)
    out: list[str] = []
    last = 0
    for s, e in spans:
        if s > last:
            out.append(_strip_markdown_segment(text[last:s]))
        out.append(text[s:e])  # protected, unchanged
        last = e
    if last < len(text):
        out.append(_strip_markdown_segment(text[last:]))
    return "".join(out)


def _strip_markdown_segment(seg: str) -> str:
    # Order: code fences/inline code first (protect inner), then bold/italic/strike.
    prev = None
    cur = seg
    # limited iterations to avoid pathological loops; deterministic.
    for _ in range(4):
        if cur == prev:
            break
        prev = cur
        cur = _MD_CODE_FENCE.sub(lambda m: m.group(1), cur)
        cur = _MD_CODE.sub(lambda m: m.group(1), cur)
        cur = _MD_BOLD.sub(lambda m: m.group(1), cur)
        cur = _MD_ITALIC.sub(lambda m: m.group(1), cur)
        cur = _MD_STRIKE.sub(lambda m: m.group(1), cur)
    return cur


def preprocess_whatsapp_text(text: str) -> PreprocessResult:
    """Return original + conservatively normalized copy (D-08..D-12).

    The original is never mutated. Normalization is deterministic and safe for
    untrusted text.
    """
    original_text = text
    if not text:
        return PreprocessResult(original_text=original_text, normalized_text="")

    normalized = _normalize_line_endings(text)
    normalized, removed_noise_lines = _strip_noise_lines(normalized)
    normalized, deduped_blocks = _dedupe_blocks(normalized)
    # Canonicalize copy only (D-12). Emails/URLs first, then phones.
    normalized = _canonicalize_emails(normalized)
    normalized = _canonicalize_urls(normalized)
    normalized = _canonicalize_phones(normalized)
    # Markdown stripping last, but never inside URL/email/phone tokens.
    normalized = _strip_markdown_outside_protected(normalized)

    return PreprocessResult(
        original_text=original_text,
        normalized_text=normalized,
        removed_noise_lines=removed_noise_lines,
        deduped_blocks=deduped_blocks,
    )
