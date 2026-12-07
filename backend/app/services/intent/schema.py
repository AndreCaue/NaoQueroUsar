"""Strict schemas for NL intent extraction and deterministic mapping.

This module defines:
- LLM-candidate (untrusted) intent structures
- server-authoritative understood/applied/status contract

All models are strict (`extra="forbid"`). Fields not declared or not clearly
implied must remain ``None`` by default (no invention).
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class FieldStatus(str, Enum):
    """Per-field application status for the intent contract."""

    APLICADO = "aplicado"
    IGNORADO = "ignorado"
    APROXIMADO = "aproximado"


class WorkMode(str, Enum):
    REMOTO = "remoto"
    HIBRIDO = "hibrido"
    PRESENCIAL = "presencial"


class ContractType(str, Enum):
    CLT = "clt"
    PJ = "pj"
    ESTAGIO = "estagio"
    TEMPORARIO = "temporario"
    OUTROS = "outros"


class Seniority(str, Enum):
    ESTAGIO = "estagio"
    JUNIOR = "junior"
    PLENO = "pleno"
    SENIOR = "senior"
    OUTROS = "outros"


SortOrder = Literal["recentes", "antigas"]
ReasonCode = str


class CriterionMode(str, Enum):
    """Whether a search criterion is required, preferred, or excluded."""

    REQUIRED = "required"
    PREFERRED = "preferred"
    EXCLUDED = "excluded"


class SalaryOp(str, Enum):
    """Comparison operator for salary criteria."""

    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    RANGE = "range"
    EQ = "eq"


class BenefitCode(str, Enum):
    """Canonical benefit codes recognized in Phase 42."""

    VT = "vt"
    VR = "vr"
    VA = "va"
    PLANO_SAUDE = "plano_saude"
    ODONTO = "odonto"


class TurnOperation(str, Enum):
    """Conversational turn intent classification for stateless memory (Phase 43)."""

    NEW_SEARCH = "new_search"
    REFINE = "refine"
    REMOVE_FILTER = "remove_filter"
    RESET = "reset"
    FOLLOWUP_QUESTION = "followup_question"


class IntentSalary(BaseModel):
    """Structured salary range understood from user text (BRL by default)."""

    model_config = ConfigDict(extra="forbid")

    min: int | float | None = None
    max: int | float | None = None
    currency: str | None = "BRL"
    min_op: SalaryOp | None = None
    max_op: SalaryOp | None = None
    mode: CriterionMode | None = None
    raw: str | None = None


class IntentMode(BaseModel):
    """Work modality candidate with raw traceability."""

    model_config = ConfigDict(extra="forbid")

    value: WorkMode | None = None
    raw: str | None = None


class IntentWorkModeItem(BaseModel):
    """Work modality item with criterion mode."""

    model_config = ConfigDict(extra="forbid")

    value: WorkMode | None = None
    mode: CriterionMode | None = None
    raw: str | None = None


class IntentContractType(BaseModel):
    """Contract type candidate with raw traceability."""

    model_config = ConfigDict(extra="forbid")

    value: ContractType | None = None
    raw: str | None = None


class IntentContractItem(BaseModel):
    """Contract type item with criterion mode."""

    model_config = ConfigDict(extra="forbid")

    value: ContractType | None = None
    mode: CriterionMode | None = None
    raw: str | None = None


class IntentBenefitItem(BaseModel):
    """Benefit item with criterion mode."""

    model_config = ConfigDict(extra="forbid")

    value: BenefitCode | None = None
    mode: CriterionMode | None = None
    raw: str | None = None


class IntentExperience(BaseModel):
    """Experience requirement/no-experience signal with raw traceability."""

    model_config = ConfigDict(extra="forbid")

    no_experience: bool | None = None
    mode: CriterionMode | None = None
    raw: str | None = None


class IntentSeniority(BaseModel):
    """Seniority candidate with raw traceability."""

    model_config = ConfigDict(extra="forbid")

    value: Seniority | None = None
    raw: str | None = None


class IntentLLMOutput(BaseModel):
    """Untrusted LLM-candidate intent. Server decides final application."""

    model_config = ConfigDict(extra="forbid")

    q: str | None = None
    city: str | None = None
    cities: list[str] | None = None
    salary: IntentSalary | None = None
    work_mode: IntentMode | None = None
    work_modes: list[IntentWorkModeItem] | None = None
    contract_type: IntentContractType | None = None
    contract_types: list[IntentContractItem] | None = None
    benefits: list[IntentBenefitItem] | None = None
    experience: IntentExperience | None = None
    seniority: IntentSeniority | None = None
    schedule: str | None = None
    education: str | None = None
    cnh: str | None = None
    neighborhood: str | None = None
    sort: SortOrder | None = None
    turn_operation: TurnOperation | None = None
    remove_targets: list[str] | None = None
    cities_append: bool | None = None


class SalaryCriteria(BaseModel):
    """Validated server-authoritative salary criterion."""

    model_config = ConfigDict(extra="forbid")

    min_amount: float | None = None
    max_amount: float | None = None
    min_op: SalaryOp | None = None
    max_op: SalaryOp | None = None
    mode: CriterionMode = CriterionMode.REQUIRED


class GroupCriteria(BaseModel):
    """Required (OR within group), preferred, and excluded values for a criterion family."""

    model_config = ConfigDict(extra="forbid")

    required: list[str] = Field(default_factory=list)
    preferred: list[str] = Field(default_factory=list)
    excluded: list[str] = Field(default_factory=list)


class ExperienceCriteria(BaseModel):
    """Validated experience requirement (e.g., sem experiência / primeiro emprego)."""

    model_config = ConfigDict(extra="forbid")

    no_experience: bool = True
    mode: CriterionMode = CriterionMode.REQUIRED


class SearchCriteria(BaseModel):
    """Validated server-authoritative structured search criteria."""

    model_config = ConfigDict(extra="forbid")

    q: str | None = None
    cities: list[str] = Field(default_factory=list)
    salary: SalaryCriteria | None = None
    contract_types: GroupCriteria = Field(default_factory=GroupCriteria)
    work_modes: GroupCriteria = Field(default_factory=GroupCriteria)
    benefits: GroupCriteria = Field(default_factory=GroupCriteria)
    experience: ExperienceCriteria | None = None
    soft_signals: dict[str, str] = Field(default_factory=dict)
    sort: SortOrder | None = None


class FieldAssessment(BaseModel):
    """Auditable per-field status: understood vs applied with reason."""

    model_config = ConfigDict(extra="forbid")

    field: str
    understood: Any | None = None
    applied: Any | None = None
    status: FieldStatus
    reason_code: str
    reason: str


class AppliedParams(BaseModel):
    """Deterministic params compatible with public job search."""

    model_config = ConfigDict(extra="forbid")

    q: str | None = None
    city: str | None = None
    cities: list[str] = Field(default_factory=list)
    sort: SortOrder | None = None
    criteria: SearchCriteria | None = None


class UnderstoodIntent(BaseModel):
    """Normalized understood intent (safe representation, no invention)."""

    model_config = ConfigDict(extra="forbid")

    q: str | None = None
    city: str | None = None
    cities: list[str] | None = None
    salary: IntentSalary | None = None
    work_mode: IntentMode | None = None
    work_modes: list[IntentWorkModeItem] | None = None
    contract_type: IntentContractType | None = None
    contract_types: list[IntentContractItem] | None = None
    benefits: list[IntentBenefitItem] | None = None
    experience: IntentExperience | None = None
    seniority: IntentSeniority | None = None
    schedule: str | None = None
    education: str | None = None
    cnh: str | None = None
    neighborhood: str | None = None
    sort: SortOrder | None = None


class IntentContract(BaseModel):
    """Final server-authoritative intent contract."""

    model_config = ConfigDict(extra="forbid")

    understood: UnderstoodIntent
    field_statuses: list[FieldAssessment]
    applied_params: AppliedParams
    limitations: list[str] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)


__all__ = [
    "AppliedParams",
    "BenefitCode",
    "ContractType",
    "CriterionMode",
    "ExperienceCriteria",
    "FieldAssessment",
    "FieldStatus",
    "GroupCriteria",
    "IntentBenefitItem",
    "IntentContract",
    "IntentContractItem",
    "IntentContractType",
    "IntentExperience",
    "IntentLLMOutput",
    "IntentMode",
    "IntentSalary",
    "IntentSeniority",
    "IntentWorkModeItem",
    "ReasonCode",
    "SalaryCriteria",
    "SalaryOp",
    "SearchCriteria",
    "Seniority",
    "SortOrder",
    "TurnOperation",
    "UnderstoodIntent",
    "WorkMode",
]
