"""Delimiter-aware chunker keeping each chunk under a token budget.

Threat T-02-03 (DoS): pure function, bounded input upstream by
``EXTRACT_MAX_TEXT_BYTES``, no unbounded loops (every split strictly
decreases the slice being packed).

Token estimate: ``len(text) // 4`` — a documented heuristic
(``EXTRACT_CHUNK_MAX_TOKENS=3500`` ≈ 14K chars ≈ safely under Groq's free
8K TPM with headroom for prompt overhead).

Strategy (all chunks are contiguous exact slices of the input — no text is
ever dropped or reordered):
1. Split on blank-line / separator boundaries first (paragraph-like, and
   lines that are only separators like ``---``/``===``); small blocks are
   packed whole.
2. A block larger than the budget is split on ``\\n`` line boundaries;
   an oversized single line is split on whitespace boundaries.
3. Protected spans (URLs, emails, phone-like tokens) are never split across
   chunks (D-07). If a single protected token exceeds the budget, it is
   emitted as its own atomic chunk (lossless/audit-safe over budget).
4. Hard floor: a single un-splittable token larger than the budget is
   still emitted as its own chunk — text is NEVER dropped and no
   whitespace-only/empty chunk is ever produced.

Contract (losslessness): chunks tile the input, so whitespace-normalized
concatenation equals the whitespace-normalized original:
    ``' '.join(''.join(chunks).split()) == ' '.join(text.split())``
"""

import re

# Natural boundaries: blank-line runs and/or separator-only lines (---, ===, ***).
_PARAGRAPH = re.compile(r"\n(?:[ \t]*\n|[ \t]*[-=_*]{3,}[ \t]*\n)+")
_LINE = re.compile(r"[^\n]+\n*")
_WORD_OR_SPACE = re.compile(r"\s+|\S+")

# Protected spans (D-07): never cut inside these tokens.
_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")


def estimate_tokens(text: str) -> int:
    """Heuristic token estimate: ~4 characters per token (len // 4)."""
    return len(text) // 4


def _protected_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    for rx in (_URL_RE, _EMAIL_RE, _PHONE_RE):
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


def _span_crosses_protected(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    """True when [start, end) would cut through the interior of a protected span."""
    for ss, se in spans:
        if se <= start:
            continue
        if ss >= end:
            break
        # overlap exists; it's a cut only if boundary lands inside the span
        if start > ss and start < se:
            return True
        if end > ss and end < se:
            return True
    return False


def _adjust_cut_to_safe_boundary(
    text: str, cut: int, block_start: int, block_end: int, spans: list[tuple[int, int]]
) -> int:
    """Move cut left to nearest safe whitespace boundary outside protected spans.

    If no safe left boundary exists inside the block, move right. As a last
    resort return block_end (emit whole block).
    """
    # Prefer moving left.
    i = cut
    while i > block_start:
        if text[i - 1].isspace() and not _point_inside_protected(i, spans):
            # also ensure we are not cutting inside a protected span
            # cut at i means left piece [block_start,i), right [i,block_end)
            # safe if i is not inside protected span interior
            return i
        i -= 1
    # Move right.
    i = cut
    while i < block_end:
        if i > block_start and text[i - 1].isspace() and not _point_inside_protected(i, spans):
            return i
        i += 1
    return block_end


def _point_inside_protected(pos: int, spans: list[tuple[int, int]]) -> bool:
    for ss, se in spans:
        if pos <= ss:
            return False
        if ss < pos < se:
            return True
    return False


def _split_block_with_protection(
    text: str, start: int, end: int, budget: int, spans: list[tuple[int, int]]
) -> list[tuple[int, int, str]]:
    """Split an oversized block into items, never cutting inside protected spans."""
    if end - start <= budget:
        return [(start, end, "content")]

    # Level 2: line boundaries.
    lines = [
        (start + m.start(), start + m.end(), "content")
        for m in _LINE.finditer(text[start:end])
    ]
    # If all lines fit, return them (line cuts are natural and safe as long as
    # no protected span crosses a line boundary; if it does, merge those lines).
    if lines:
        merged_lines = _merge_items_crossing_protected(lines, spans)
        if all(e2 - s2 <= budget for s2, e2, _ in merged_lines):
            return merged_lines
        # Some lines are still oversized; expand only oversized ones at word level.
        out: list[tuple[int, int, str]] = []
        for ls, le, _k in merged_lines:
            if le - ls <= budget:
                out.append((ls, le, "content"))
            else:
                out.extend(_split_by_words_safe(text, ls, le, budget, spans))
        return out

    return _split_by_words_safe(text, start, end, budget, spans)


def _merge_items_crossing_protected(
    items: list[tuple[int, int, str]], spans: list[tuple[int, int]]
) -> list[tuple[int, int, str]]:
    if not items:
        return items
    merged: list[tuple[int, int, str]] = []
    cur_s, cur_e, cur_k = items[0]
    for s, e, k in items[1:]:
        # If the boundary between cur_e and s falls inside a protected span, merge.
        if _point_inside_protected(cur_e, spans):
            cur_e = e
            cur_k = "content"
        else:
            merged.append((cur_s, cur_e, cur_k))
            cur_s, cur_e, cur_k = s, e, k
    merged.append((cur_s, cur_e, cur_k))
    return merged


def _split_by_words_safe(
    text: str, start: int, end: int, budget: int, spans: list[tuple[int, int]]
) -> list[tuple[int, int, str]]:
    """Word-level fallback that never cuts inside protected spans."""
    raw: list[tuple[int, int, str]] = []
    for m in _WORD_OR_SPACE.finditer(text[start:end]):
        kind = "ws" if m.group().isspace() else "content"
        raw.append((start + m.start(), start + m.end(), kind))

    # Merge any adjacent tokens that would place a cut inside a protected span.
    items = _merge_items_crossing_protected(raw, spans)

    # If an item is still over budget but is/contains a protected span, keep it
    # atomic (do not break token). Otherwise try to split oversized non-protected
    # content by chars as a last resort while respecting protected spans.
    final: list[tuple[int, int, str]] = []
    for s, e, k in items:
        if e - s <= budget:
            final.append((s, e, k))
            continue
        # Oversized: if it contains a protected span covering it (or is atomic),
        # emit as-is.
        if _contains_protected_covering(s, e, spans) or k == "ws":
            final.append((s, e, k))
            continue
        # No protected span inside: safe to hard-split by budget at whitespace-ish
        # boundaries is already done; fall back to hard char slicing.
        pos = s
        while pos < e:
            cut = min(pos + budget, e)
            if cut < e:
                safe = _adjust_cut_to_safe_boundary(text, cut, pos, e, spans)
                if safe <= pos:
                    safe = cut
                cut = safe
            final.append((pos, cut, "content"))
            pos = cut
    return final


def _contains_protected_covering(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    for ss, se in spans:
        if ss <= start and end <= se:
            return True
        if ss >= end:
            break
        # If any protected span overlaps this oversized item, treat as protected-atomic
        # to avoid splitting a token; caller may emit over-budget.
        if ss < end and se > start:
            # overlap but not fully covering - still unsafe to split inside; keep atomic
            # only when the item itself is basically the protected span plus maybe nothing.
            # Simpler: if the overlap means a cut would be inside span, mark protected.
            return True
    return False


def _expand_block(
    text: str, start: int, end: int, budget: int, spans: list[tuple[int, int]]
) -> list[tuple[int, int, str]]:
    """Tile one content block into packable items (each <= budget when possible).

    Protected spans (phone/url/email) are never split (D-07).
    """
    if end - start <= budget:
        return [(start, end, "content")]
    return _split_block_with_protection(text, start, end, budget, spans)


def chunk_text(text: str, max_tokens: int) -> list[str]:
    """Split ``text`` into contiguous chunks of at most ``max_tokens`` each.

    Returns ``[]`` for empty/whitespace-only input. Chunks tile the input
    exactly (joined they reconstruct it), natural boundaries are preferred
    cut points, and no empty chunk is ever emitted.
    """
    if not text or not text.strip():
        return []
    budget = max(max_tokens * 4, 1)
    spans = _protected_spans(text)

    # Level 1: paragraph/separator segments (content + separator) tiling the text.
    segments: list[tuple[int, int, str]] = []
    last = 0
    for m in _PARAGRAPH.finditer(text):
        if m.start() > last:
            segments.append((last, m.start(), "content"))
        segments.append((m.start(), m.end(), "ws"))
        last = m.end()
    if last < len(text):
        segments.append((last, len(text), "content"))

    # Expand oversized content blocks; collect all items (still a tiling).
    items: list[tuple[int, int, str]] = []
    for start, end, kind in segments:
        if kind == "ws":
            items.append((start, end, "ws"))
        else:
            items.extend(_expand_block(text, start, end, budget, spans))

    # Ensure no adjacent items create a cut inside a protected span.
    items = _merge_items_crossing_protected(items, spans)

    # Greedy pack. A whitespace separator is tentatively part of the
    # current chunk; if the next content item overflows, the cut lands at
    # the paragraph/word boundary (content_end) so the separator travels
    # with the following chunk and every chunk stays <= budget.
    chunks: list[str] = []
    slice_start = 0
    content_end = -1  # end of the last content item in the current slice
    for start, end, kind in items:
        if kind == "ws":
            continue
        if content_end >= 0 and end - slice_start > budget:
            chunks.append(text[slice_start:content_end])
            slice_start = content_end
        content_end = end

    tail = text[slice_start:]
    if tail.strip():
        chunks.append(tail.rstrip())
    return chunks
