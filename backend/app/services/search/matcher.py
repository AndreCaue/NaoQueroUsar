"""Pure deterministic two-bucket job matcher (Phase 42 D-04, D-05, D-07, D-08, D-09, D-12)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any, Literal

from app.services.intent.schema import CriterionMode, GroupCriteria, SearchCriteria
from app.services.search.config import (
    BENEFIT_PATTERNS,
    CONTRACT_PATTERNS,
    EQUIVALENT_SYNONYM_GROUPS,
    EXPERIENCE_NO_EXP_PATTERNS,
    EXPERIENCE_REQUIRED_PATTERNS,
    RELATED_ROLE_FAMILIES,
    WORK_MODE_PATTERNS,
)
from app.services.search.salary import evaluate_salary_criterion, parse_salary_evidence

MatchBucket = Literal["exact", "approximate", "excluded"]
QMatchType = Literal["none", "exact", "tokens", "equivalent", "related", "fuzzy"]

_STOPWORDS = {"de", "da", "do", "das", "dos", "e", "em", "na", "no", "para", "com", "ou", "a", "o"}

_BENEFIT_LABELS = {
    "vt": "Vale-transporte",
    "vr": "Vale-refeição",
    "va": "Vale-alimentação",
    "plano_saude": "Plano de saúde",
    "odonto": "Plano odontológico",
}


@dataclass
class MatchAssessment:
    """Auditable match evaluation for a single job against SearchCriteria."""

    bucket: MatchBucket
    confirmed: list[str] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    conflicting_preferences: list[str] = field(default_factory=list)
    reasons_ptbr: list[str] = field(default_factory=list)
    q_match_type: QMatchType = "none"
    matched_preferences: int = 0
    matched_soft_signals: int = 0
    city_confirmed: bool = False
    salary_confirmed: bool = False
    contract_confirmed: bool = False
    work_mode_confirmed: bool = False
    experience_confirmed: bool = False
    benefits_confirmed: int = 0


def normalize_text(value: str | None) -> str:
    """Fold accents, lowercase, and collapse punctuation/whitespace."""
    if not value:
        return ""
    nfd = unicodedata.normalize("NFD", str(value))
    no_accents = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    cleaned = re.sub(r"[^a-z0-9\s]+", " ", no_accents.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _job_field(job: Any, attr: str) -> str:
    val = getattr(job, attr, None)
    return str(val).strip() if val else ""


def _build_full_text(job: Any) -> str:
    search_text = _job_field(job, "search_text")
    if search_text:
        return normalize_text(search_text)
    parts = [
        _job_field(job, "title"),
        _job_field(job, "company"),
        _job_field(job, "activities"),
        _job_field(job, "requirements"),
        _job_field(job, "benefits"),
    ]
    return normalize_text(" ".join(p for p in parts if p))


def _build_detail_text(job: Any) -> str:
    parts = [
        _job_field(job, "title"),
        _job_field(job, "activities"),
        _job_field(job, "requirements"),
        _job_field(job, "benefits"),
    ]
    return normalize_text(" ".join(p for p in parts if p))


def _trigrams(text: str) -> set[str]:
    """Return pg_trgm-compatible padded 3-grams for pure-Python fuzzy fallback."""
    s = normalize_text(text)
    if not s:
        return set()
    padded = f"  {s} "
    return {padded[i : i + 3] for i in range(len(padded) - 2)}


def fuzzy_similarity(query_norm: str, target_norm: str) -> float:
    """Compute deterministic similarity in [0, 1] using 3-gram Jaccard + SequenceMatcher."""
    q = normalize_text(query_norm)
    t = normalize_text(target_norm)
    if not q or not t:
        return 0.0
    q_tri = _trigrams(q)
    t_tri = _trigrams(t)
    union = q_tri | t_tri
    jaccard = (len(q_tri & t_tri) / len(union)) if union else 0.0
    seq_ratio = SequenceMatcher(None, q, t).ratio()
    return 0.65 * jaccard + 0.35 * seq_ratio


def _match_phrase_groups(q_norm: str, full_norm: str, groups: tuple[tuple[str, ...], ...]) -> bool:
    for group in groups:
        norm_phrases = [normalize_text(p) for p in group]
        norm_phrases = [p for p in norm_phrases if p]
        if any(phrase == q_norm or re.search(rf"\b{re.escape(phrase)}\b", q_norm) for phrase in norm_phrases):
            for candidate_phrase in norm_phrases:
                if re.search(rf"\b{re.escape(candidate_phrase)}\b", full_norm):
                    return True
    return False


def _match_q(
    q: str,
    title_norm: str,
    full_norm: str,
    *,
    trigram_score: float | None = None,
) -> QMatchType:
    q_norm = normalize_text(q)
    if not q_norm:
        return "none"

    if re.search(rf"\b{re.escape(q_norm)}\b", title_norm) or re.search(rf"\b{re.escape(q_norm)}\b", full_norm):
        return "exact"

    tokens = [t for t in q_norm.split() if t and t not in _STOPWORDS]
    if tokens and all(re.search(rf"\b{re.escape(t)}\b", full_norm) for t in tokens):
        return "tokens"

    if _match_phrase_groups(q_norm, full_norm, EQUIVALENT_SYNONYM_GROUPS):
        return "equivalent"

    if _match_phrase_groups(q_norm, full_norm, RELATED_ROLE_FAMILIES):
        return "related"

    if len(q_norm) >= 4:
        if trigram_score is not None and trigram_score >= 0.42:
            return "fuzzy"
        if title_norm and fuzzy_similarity(q_norm, title_norm) >= 0.62:
            return "fuzzy"
        title_tokens = [tok for tok in title_norm.split() if len(tok) >= 4]
        if any(fuzzy_similarity(q_norm, tok) >= 0.72 for tok in title_tokens):
            return "fuzzy"

    return "none"


def _detect_patterns(text_norm: str, pattern_map: dict[str, tuple[re.Pattern[str], ...]]) -> set[str]:
    found: set[str] = set()
    if not text_norm:
        return found
    for key, patterns in pattern_map.items():
        if any(p.search(text_norm) for p in patterns):
            found.add(key)
    return found


def _evaluate_group(
    *,
    group: GroupCriteria,
    detected: set[str],
    field_label: str,
    mutually_exclusive: bool,
    confirmed: list[str],
    unknown: list[str],
    conflicts: list[str],
    reasons: list[str],
) -> tuple[bool, bool, bool]:
    """Return (is_excluded, has_unknown_required_or_excl, has_confirmed_required)."""
    is_excluded = False
    has_unknown = False
    has_confirmed = False

    # 1. Exclusions
    for excl in group.excluded:
        if excl in detected:
            is_excluded = True
            return is_excluded, has_unknown, has_confirmed
        if not detected and mutually_exclusive:
            has_unknown = True
            unknown.append(f"{field_label}:{excl}")
            reasons.append(f"{field_label.capitalize()} não informado para descartar {excl.upper()}")
        elif not mutually_exclusive:
            # e.g. benefit exclusion without explicit mention
            if not detected:
                has_unknown = True
                unknown.append(f"{field_label}:{excl}")

    # 2. Required (OR within field)
    if group.required:
        matched_req = [r for r in group.required if r in detected]
        if matched_req:
            has_confirmed = True
            for m in matched_req:
                confirmed.append(f"{field_label}:{m}")
                label = _BENEFIT_LABELS.get(m, m.upper())
                reasons.append(f"{label} confirmado")
        elif detected and mutually_exclusive:
            # Job explicitly states a different mutually exclusive regime/modality
            is_excluded = True
            return is_excluded, has_unknown, has_confirmed
        else:
            has_unknown = True
            for r in group.required:
                unknown.append(f"{field_label}:{r}")
                label = _BENEFIT_LABELS.get(r, r.upper())
                reasons.append(f"{label} não informado na vaga")

    # 3. Preferred (never excludes)
    for pref in group.preferred:
        if pref in detected:
            confirmed.append(f"{field_label}:{pref}")
            label = _BENEFIT_LABELS.get(pref, pref.upper())
            reasons.append(f"Preferência atendida: {label}")
        elif detected and mutually_exclusive:
            conflicts.append(f"{field_label}:{pref}")
            reasons.append(f"Preferência divergente: prefere {pref.upper()}")

    return is_excluded, has_unknown, has_confirmed


def evaluate_job_match(
    job: Any,
    criteria: SearchCriteria,
    *,
    trigram_score: float | None = None,
) -> MatchAssessment:
    """Evaluate a job deterministically into exact, approximate, or excluded."""
    confirmed: list[str] = []
    unknown: list[str] = []
    conflicts: list[str] = []
    reasons: list[str] = []
    has_unknown_required = False

    job_title = _job_field(job, "title")
    title_norm = normalize_text(job_title)
    full_norm = _build_full_text(job)
    detail_norm = _build_detail_text(job)
    benefits_norm = normalize_text(_job_field(job, "benefits"))
    benefits_fallback_norm = normalize_text(
        f"{_job_field(job, 'benefits')} {_job_field(job, 'activities')} {_job_field(job, 'requirements')}"
    )

    # 1. Role / q
    q_match: QMatchType = "none"
    if criteria.q:
        q_match = _match_q(criteria.q, title_norm, full_norm, trigram_score=trigram_score)
        if q_match == "none":
            return MatchAssessment(bucket="excluded", reasons_ptbr=["Cargo/palavras-chave não encontrados"])
        if q_match == "exact":
            confirmed.append("q")
            reasons.append("Cargo compatível")
        elif q_match == "tokens":
            confirmed.append("q")
            reasons.append("Palavras-chave do cargo encontradas")
        elif q_match == "equivalent":
            confirmed.append("q")
            reasons.append("Cargo equivalente compatível")
        elif q_match == "related":
            has_unknown_required = True
            unknown.append("q_related")
            reasons.append(f"Cargo relacionado: {job_title or 'vaga similar'}")
        else:
            has_unknown_required = True
            unknown.append("q_fuzzy")
            reasons.append(f"Correspondência aproximada por similaridade: {job_title or 'vaga similar'}")

    # 2. Cities (OR within list)
    city_confirmed = False
    if criteria.cities:
        job_city = _job_field(job, "city")
        if job_city in criteria.cities:
            city_confirmed = True
            confirmed.append(f"city:{job_city}")
            reasons.append(f"Cidade confirmada: {job_city}")
        elif not job_city:
            has_unknown_required = True
            unknown.append("city")
            reasons.append("Cidade não informada na vaga")
        else:
            return MatchAssessment(bucket="excluded", reasons_ptbr=[f"Cidade fora da busca ({job_city})"])

    # 3. Salary (strict > vs >= via search/salary.py)
    salary_confirmed = False
    if criteria.salary is not None:
        parsed_sal = parse_salary_evidence(_job_field(job, "salary"))
        sal_state = evaluate_salary_criterion(parsed_sal, criteria.salary)
        if criteria.salary.mode == CriterionMode.REQUIRED:
            if sal_state == "violated":
                return MatchAssessment(bucket="excluded", reasons_ptbr=["Salário abaixo do critério exigido"])
            if sal_state == "confirmed":
                salary_confirmed = True
                confirmed.append("salary")
                reasons.append("Salário atende ao critério")
            else:
                has_unknown_required = True
                unknown.append("salary")
                reasons.append("Salário a combinar / não confirmado")
        else:  # PREFERRED
            if sal_state == "confirmed":
                salary_confirmed = True
                confirmed.append("salary")
                reasons.append("Salário atende à preferência")
            elif sal_state == "violated":
                conflicts.append("salary")
                reasons.append("Salário abaixo da preferência")

    # 4. Contract types
    detected_contracts = _detect_patterns(detail_norm, CONTRACT_PATTERNS)
    excl_c, unk_c, conf_c = _evaluate_group(
        group=criteria.contract_types,
        detected=detected_contracts,
        field_label="contrato",
        mutually_exclusive=True,
        confirmed=confirmed,
        unknown=unknown,
        conflicts=conflicts,
        reasons=reasons,
    )
    if excl_c:
        return MatchAssessment(bucket="excluded", reasons_ptbr=["Tipo de contrato incompatível"])
    if unk_c:
        has_unknown_required = True

    # 5. Work modes
    detected_modes = _detect_patterns(detail_norm, WORK_MODE_PATTERNS)
    excl_w, unk_w, conf_w = _evaluate_group(
        group=criteria.work_modes,
        detected=detected_modes,
        field_label="modalidade",
        mutually_exclusive=True,
        confirmed=confirmed,
        unknown=unknown,
        conflicts=conflicts,
        reasons=reasons,
    )
    if excl_w:
        return MatchAssessment(bucket="excluded", reasons_ptbr=["Modalidade de trabalho incompatível"])
    if unk_w:
        has_unknown_required = True

    # 6. Benefits (field-targeted: job.benefits first, then activities/requirements)
    detected_benefits = _detect_patterns(benefits_norm, BENEFIT_PATTERNS)
    if not detected_benefits:
        detected_benefits = _detect_patterns(benefits_fallback_norm, BENEFIT_PATTERNS)
    excl_b, unk_b, _ = _evaluate_group(
        group=criteria.benefits,
        detected=detected_benefits,
        field_label="beneficio",
        mutually_exclusive=False,
        confirmed=confirmed,
        unknown=unknown,
        conflicts=conflicts,
        reasons=reasons,
    )
    if excl_b:
        return MatchAssessment(bucket="excluded", reasons_ptbr=["Benefício excluído presente na vaga"])
    if unk_b:
        has_unknown_required = True
    benefits_confirmed_count = sum(1 for c in confirmed if c.startswith("beneficio:"))

    # 7. Experience (negation-before-positive guard)
    experience_confirmed = False
    if criteria.experience is not None and criteria.experience.no_experience:
        has_no_exp = any(p.search(detail_norm) for p in EXPERIENCE_NO_EXP_PATTERNS)
        has_req_exp = False if has_no_exp else any(p.search(detail_norm) for p in EXPERIENCE_REQUIRED_PATTERNS)

        if criteria.experience.mode == CriterionMode.REQUIRED:
            if has_req_exp:
                return MatchAssessment(bucket="excluded", reasons_ptbr=["Vaga exige experiência prévia"])
            if has_no_exp:
                experience_confirmed = True
                confirmed.append("experience:no_experience")
                reasons.append("Não exige experiência")
            else:
                has_unknown_required = True
                unknown.append("experience:no_experience")
                reasons.append("Exigência de experiência não informada")
        else:
            if has_no_exp:
                experience_confirmed = True
                confirmed.append("experience:no_experience")
                reasons.append("Não exige experiência")
            elif has_req_exp:
                conflicts.append("experience:no_experience")
                reasons.append("Vaga exige experiência")

    # 8. Soft signals (never exclude, boost score if found)
    matched_soft = 0
    for sig_key, sig_val in criteria.soft_signals.items():
        sig_norm = normalize_text(sig_val)
        if sig_norm and sig_norm in full_norm:
            matched_soft += 1
            confirmed.append(f"soft:{sig_key}")
            reasons.append(f"Sinal compatível: {sig_val}")

    matched_prefs = sum(
        1
        for c in confirmed
        if any(
            c.startswith(prefix)
            for prefix in ("contrato:", "modalidade:", "beneficio:", "salary", "experience:")
        )
    )

    bucket: MatchBucket = "approximate" if has_unknown_required else "exact"

    return MatchAssessment(
        bucket=bucket,
        confirmed=confirmed,
        unknown=unknown,
        conflicting_preferences=conflicts,
        reasons_ptbr=reasons[:6],
        q_match_type=q_match,
        matched_preferences=matched_prefs,
        matched_soft_signals=matched_soft,
        city_confirmed=city_confirmed,
        salary_confirmed=salary_confirmed,
        contract_confirmed=conf_c,
        work_mode_confirmed=conf_w,
        experience_confirmed=experience_confirmed,
        benefits_confirmed=benefits_confirmed_count,
    )
