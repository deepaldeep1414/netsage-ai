"""Pydantic schemas.

AIDiagnosisContract is the load-bearing schema in this whole project:
it is what makes "Gemini said something" become "a diagnosis we're
willing to show". If it doesn't validate, we never store or display
the AI output -- we fall back to the rule-engine-only result instead
(PRD Section 13 / FR-05 / FR-07).
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# ---------------------------------------------------------------------------
# Enums (v4.1 fix: OSI enum now includes Layer 1, which was missing in v4 and
# would have made every "interface down" physical-layer case unrepresentable)
# ---------------------------------------------------------------------------
class OSILayer(str, Enum):
    L1 = "Layer 1"
    L2 = "Layer 2"
    L3 = "Layer 3"
    L4 = "Layer 4"
    L7 = "Layer 7"
    UNKNOWN = "Unknown"


class ConfidenceLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class EvidenceSource(str, Enum):
    SYMPTOM = "symptom"
    TOPOLOGY = "topology"
    SHOW_OUTPUT = "show_output"
    RULE_CHECKER = "rule_checker"


class ReviewDecision(str, Enum):
    ACCEPT = "accept"
    EDIT = "edit"
    REJECT = "reject"


class VerificationStatus(str, Enum):
    VERIFIED = "verified"
    NOT_VERIFIED = "not_verified"
    PENDING = "pending"


# ---------------------------------------------------------------------------
# Evidence
# ---------------------------------------------------------------------------
class Evidence(BaseModel):
    observation: str
    source: EvidenceSource
    supports: str


# ---------------------------------------------------------------------------
# The AI JSON contract (PRD Section 13)
# ---------------------------------------------------------------------------
class AIDiagnosisContract(BaseModel):
    root_cause: str
    # v4.1 fix: confidence now has an explicit numeric range so Pydantic can
    # actually reject out-of-range values instead of silently accepting them.
    confidence: float = Field(ge=0.0, le=1.0)
    confidence_level: ConfidenceLevel
    osi_layer: OSILayer
    evidence: List[Evidence] = Field(default_factory=list)
    alternative_causes: List[str] = Field(default_factory=list)
    next_command: str
    why_next_command: str
    fix_steps: List[str] = Field(default_factory=list)
    verification_steps: List[str] = Field(default_factory=list)
    safety_note: str = ""

    @field_validator("root_cause", "next_command")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("must not be blank")
        return v


# ---------------------------------------------------------------------------
# Request/response models for the API
# ---------------------------------------------------------------------------
class CaseCreate(BaseModel):
    title: str
    symptom: str
    topology_notes: str = ""
    show_outputs: str = ""
    issue_type: str
    severity: str
    concept_tag: str = ""
    expected_fault: str = ""
    osi_layer_expected: str = ""
    notes: str = ""


class CaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    symptom: str
    topology_notes: str
    show_outputs: str
    issue_type: str
    severity: str
    concept_tag: str
    expected_fault: str
    osi_layer_expected: str
    status: str
    notes: str
    created_at: datetime


class RuleResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: str
    status: str
    evidence: str
    explanation: str


class GroundingFlag(BaseModel):
    observation: str
    reason: str = "no overlap found with symptom, topology notes, or show output"


class AIDiagnosisOut(BaseModel):
    id: str
    model: str
    available: bool
    root_cause: str
    confidence: float
    confidence_level: str
    osi_layer: str
    evidence: List[Evidence]
    alternative_causes: List[str]
    next_command: str
    why_next_command: str
    fix_steps: List[str]
    verification_steps: List[str]
    safety_note: str
    grounding_flags: List[GroundingFlag]
    created_at: datetime


class DiagnoseResponse(BaseModel):
    rule_results: List[RuleResultOut]
    ai_diagnosis: Optional[AIDiagnosisOut]
    ai_unavailable_reason: Optional[str] = None


class ReviewCreate(BaseModel):
    diagnosis_id: Optional[str] = None
    decision: ReviewDecision
    corrected_result: str = ""
    correction_reason: str = ""
    reviewer_id: str = "demo-reviewer"

    @model_validator(mode="after")
    def reason_required_unless_accept(self):
        if self.decision in (ReviewDecision.EDIT, ReviewDecision.REJECT) and not self.correction_reason.strip():
            raise ValueError("correction_reason is required for edit/reject decisions")
        return self


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    diagnosis_id: Optional[str]
    decision: str
    corrected_result: str
    correction_reason: str
    reviewer_id: str
    created_at: datetime


class VerificationCreate(BaseModel):
    status: VerificationStatus
    verification_evidence: str = ""


class VerificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    status: str
    verification_evidence: str
    verified_at: datetime


class DashboardOut(BaseModel):
    total_cases: int
    issue_type_counts: dict
    severity_counts: dict
    review_decision_counts: dict
    ai_agreement_rate: float  # accept / (accept+edit+reject)
    verified_counts: dict
    grounding_flag_count: int
    ai_unavailable_count: int
