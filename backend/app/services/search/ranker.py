"""Layered deterministic ranker and recency tie-breaker (Phase 42 D-10, D-11, USR-AI-05)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Sequence

from app.services.intent.schema import SearchCriteria
from app.services.search.config import RANKING_WEIGHTS
from app.services.search.matcher import MatchAssessment, evaluate_job_match


@dataclass(frozen=True)
class RankedJob:
    """Job paired with its deterministic MatchAssessment and internal ranking score."""

    job: Any
    assessment: MatchAssessment
    score: float


@dataclass(frozen=True)
class RankedSearchOutput:
    """Two-bucket ranked output (exact always precedes approximate)."""

    exact: list[RankedJob]
    approximate: list[RankedJob]


def compute_job_score(assessment: MatchAssessment, criteria: SearchCriteria) -> float:
    """Compute layered deterministic score without percentages (D-10, D-11)."""
    score = 0.0

    if assessment.q_match_type == "exact":
        score += RANKING_WEIGHTS["q_exact"]
    elif assessment.q_match_type == "tokens":
        score += RANKING_WEIGHTS["q_tokens"]
    elif assessment.q_match_type == "equivalent":
        score += RANKING_WEIGHTS["q_equivalent"]
    elif assessment.q_match_type == "related":
        score += RANKING_WEIGHTS["q_related"]
    elif assessment.q_match_type == "fuzzy":
        score += RANKING_WEIGHTS["q_fuzzy"]
    elif assessment.q_match_type == "synonym":
        score += RANKING_WEIGHTS["q_synonym"]

    if assessment.city_confirmed:
        score += RANKING_WEIGHTS["city"]
    if assessment.salary_confirmed:
        score += RANKING_WEIGHTS["salary"]
    if assessment.contract_confirmed:
        score += RANKING_WEIGHTS["contract_type"]
    if assessment.work_mode_confirmed:
        score += RANKING_WEIGHTS["work_mode"]
    if assessment.experience_confirmed:
        score += RANKING_WEIGHTS["experience"]

    score += assessment.benefits_confirmed * RANKING_WEIGHTS["benefit"]
    score += assessment.matched_preferences * RANKING_WEIGHTS["preferred_bonus"]
    score += assessment.matched_soft_signals * RANKING_WEIGHTS["soft_signal"]
    score += len(assessment.conflicting_preferences) * RANKING_WEIGHTS["preference_conflict_penalty"]

    return score


def _created_timestamp(job: Any) -> float:
    val = getattr(job, "created_at", None)
    if isinstance(val, datetime):
        return val.timestamp()
    if isinstance(val, (int, float)):
        return float(val)
    return 0.0


def _id_key(job: Any) -> str:
    val = getattr(job, "id", None)
    return str(val) if val is not None else ""


def _sort_bucket(items: list[RankedJob], *, sort: str) -> list[RankedJob]:
    if sort == "antigas":
        return sorted(
            items,
            key=lambda item: (-item.score, _created_timestamp(item.job), _id_key(item.job)),
        )
    # Default: "recentes" (descending created_at, then descending id string for determinism)
    return sorted(
        items,
        key=lambda item: (item.score, _created_timestamp(item.job), _id_key(item.job)),
        reverse=True,
    )


def rank_search_results(
    jobs: Sequence[Any],
    criteria: SearchCriteria,
    *,
    sort: str = "recentes",
    trigram_scores: dict[str, float] | None = None,
) -> RankedSearchOutput:
    """Evaluate, filter excluded jobs, and rank exact and approximate buckets."""
    exact: list[RankedJob] = []
    approximate: list[RankedJob] = []

    for job in jobs:
        t_score = trigram_scores.get(str(getattr(job, "id", ""))) if trigram_scores else None
        assessment = evaluate_job_match(job, criteria, trigram_score=t_score)
        if assessment.bucket == "excluded":
            continue
        score = compute_job_score(assessment, criteria)
        ranked = RankedJob(job=job, assessment=assessment, score=score)
        if assessment.bucket == "exact":
            exact.append(ranked)
        else:
            approximate.append(ranked)

    return RankedSearchOutput(
        exact=_sort_bucket(exact, sort=sort),
        approximate=_sort_bucket(approximate, sort=sort),
    )
