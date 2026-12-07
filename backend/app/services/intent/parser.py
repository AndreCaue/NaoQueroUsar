"""Intent parsing/orchestration: LLM candidate -> deterministic safe contract.

Pure service layer (no FastAPI/DB). User text is untrusted data handled by the
intent client; final contract is server-authoritative via mapper.
"""

from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable

from pydantic import ValidationError

from app.services.intent.client import IntentExtractionError, call_intent_llm
from app.services.intent.mapper import build_empty_intent, map_intent
from app.services.intent.memory import (
    contract_with_merged_criteria,
    merge_turn_criteria,
    sanitize_criteria,
    summarize_active_filters,
)
from app.services.intent.schema import IntentContract, IntentLLMOutput, SearchCriteria, TurnOperation


def _is_empty_input(text: str | None) -> bool:
    return text is None or not str(text).strip()


async def parse_intent(
    text: str | None,
    settings: Any,
    *,
    client: Any | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    timeout_seconds: float | int | None = None,
    active_filters: list[str] | None = None,
) -> IntentLLMOutput:
    """Return LLM-validated intent candidate; empty input yields null candidate without LLM."""
    if _is_empty_input(text):
        return IntentLLMOutput()
    return await call_intent_llm(
        str(text).strip(),
        settings,
        client=client,
        sleep=sleep,
        timeout_seconds=timeout_seconds,
        active_filters=active_filters,
    )


def _is_effectively_empty(contract: IntentContract) -> bool:
    applied = contract.applied_params
    if applied.q is not None or applied.city is not None or applied.cities or applied.sort is not None:
        return False
    if applied.criteria is not None:
        c = applied.criteria
        if (
            c.salary is not None
            or c.experience is not None
            or c.soft_signals
            or c.contract_types.required
            or c.contract_types.preferred
            or c.contract_types.excluded
            or c.work_modes.required
            or c.work_modes.preferred
            or c.work_modes.excluded
            or c.benefits.required
            or c.benefits.preferred
            or c.benefits.excluded
        ):
            return False
    for fs in contract.field_statuses:
        status = getattr(fs.status, "value", fs.status)
        if status in {"aplicado", "aproximado"}:
            return False
    return True


async def extract_and_map_intent(
    text: str | None,
    settings: Any,
    *,
    client: Any | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    timeout_seconds: float | int | None = None,
    active_filters: list[str] | None = None,
) -> IntentContract:
    """Produce final deterministic IntentContract.

    Empty input degrades to a safe empty contract. Extraction/provider failures
    propagate so the caller (API layer) can classify timeout vs LLM unavailability
    and return the appropriate user-facing degradation.
    """
    raw_text = "" if text is None else str(text)
    if _is_empty_input(text):
        return build_empty_intent(text, reason_code="empty_input")

    candidate = await parse_intent(
        text,
        settings,
        client=client,
        sleep=sleep,
        timeout_seconds=timeout_seconds,
        active_filters=active_filters,
    )

    contract = map_intent(candidate, raw_text=raw_text)
    if _is_effectively_empty(contract):
        return build_empty_intent(text, reason_code="no_extractable_params")
    return contract


async def extract_and_merge_intent(
    text: str | None,
    settings: Any,
    *,
    previous_criteria: SearchCriteria | None = None,
    client: Any | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    timeout_seconds: float | int | None = None,
) -> tuple[IntentContract, SearchCriteria, TurnOperation, bool]:
    """Extract turn delta and deterministically merge onto previous_criteria.

    Returns ``(merged_contract, merged_criteria, turn_operation, was_reset)``.
    """
    raw_text = "" if text is None else str(text)
    if _is_empty_input(text):
        prev = sanitize_criteria(previous_criteria)
        empty_contract = build_empty_intent(text, reason_code="empty_input")
        return (
            contract_with_merged_criteria(empty_contract, prev, TurnOperation.NEW_SEARCH),
            prev,
            TurnOperation.NEW_SEARCH,
            False,
        )

    active_filters = summarize_active_filters(previous_criteria)
    candidate = await parse_intent(
        text,
        settings,
        client=client,
        sleep=sleep,
        timeout_seconds=timeout_seconds,
        active_filters=active_filters or None,
    )
    delta_contract = map_intent(candidate, raw_text=raw_text)
    merged, op, was_reset = merge_turn_criteria(
        previous_criteria, candidate, delta_contract, raw_text
    )
    merged_contract = contract_with_merged_criteria(delta_contract, merged, op)
    return merged_contract, merged, op, was_reset
