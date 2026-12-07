"""Deterministic two-bucket search, conservative salary evaluation, and layered ranking."""

from app.services.search.config import CONFIG_VERSION, RANKING_WEIGHTS
from app.services.search.followup import FollowupComparisonItem, FollowupResult, handle_followup_question
from app.services.search.matcher import MatchAssessment, MatchBucket, evaluate_job_match
from app.services.search.ranker import RankedJob, RankedSearchOutput, compute_job_score, rank_search_results
from app.services.search.relaxation import RelaxationOption, collect_zero_result_alternatives, diagnose_no_results
from app.services.search.responder import build_assistant_message
from app.services.search.salary import ParsedSalary, SalaryMatchState, evaluate_salary_criterion, parse_salary_evidence

__all__ = [
    "CONFIG_VERSION",
    "FollowupComparisonItem",
    "FollowupResult",
    "MatchAssessment",
    "MatchBucket",
    "ParsedSalary",
    "RANKING_WEIGHTS",
    "RankedJob",
    "RankedSearchOutput",
    "RelaxationOption",
    "SalaryMatchState",
    "build_assistant_message",
    "collect_zero_result_alternatives",
    "compute_job_score",
    "diagnose_no_results",
    "evaluate_job_match",
    "evaluate_salary_criterion",
    "handle_followup_question",
    "parse_salary_evidence",
    "rank_search_results",
]
