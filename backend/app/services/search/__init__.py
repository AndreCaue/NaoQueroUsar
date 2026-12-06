"""Deterministic two-bucket search, conservative salary evaluation, and layered ranking."""

from app.services.search.config import CONFIG_VERSION, RANKING_WEIGHTS
from app.services.search.matcher import MatchAssessment, MatchBucket, evaluate_job_match
from app.services.search.ranker import RankedJob, RankedSearchOutput, compute_job_score, rank_search_results
from app.services.search.salary import ParsedSalary, SalaryMatchState, evaluate_salary_criterion, parse_salary_evidence

__all__ = [
    "CONFIG_VERSION",
    "MatchAssessment",
    "MatchBucket",
    "ParsedSalary",
    "RANKING_WEIGHTS",
    "RankedJob",
    "RankedSearchOutput",
    "SalaryMatchState",
    "compute_job_score",
    "evaluate_job_match",
    "evaluate_salary_criterion",
    "parse_salary_evidence",
    "rank_search_results",
]
