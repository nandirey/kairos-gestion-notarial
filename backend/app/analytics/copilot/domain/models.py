from enum import Enum
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class Intent(str, Enum):
    PERFORMANCE = "PERFORMANCE"
    OPERATIONS = "OPERATIONS"
    FINANCIAL = "FINANCIAL"
    RISK = "RISK"
    FORECAST = "FORECAST"
    AMBIGUOUS_INTENT = "AMBIGUOUS_INTENT"
    UNKNOWN = "UNKNOWN"

class ResponseStatus(str, Enum):
    ANSWERED = "ANSWERED"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    REJECTED = "REJECTED" # INVALID_EVIDENCE
    AMBIGUOUS_INTENT = "AMBIGUOUS_INTENT"
    SYSTEM_ERROR = "SYSTEM_ERROR"
    FALLBACK = "FALLBACK" # Used when LLM response is rejected and we fallback to deterministic

class EvidenceStatus(str, Enum):
    VALID = "VALID"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    INVALID = "INVALID"
    INCONSISTENT = "INCONSISTENT"

class Confidence(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

class Evidence(BaseModel):
    status: EvidenceStatus
    confidence: Optional[Confidence] = None
    reason: Optional[str] = None
    sample_count: Optional[int] = 0

class EvidenceProvenance(BaseModel):
    metric_name: str
    metric_version: int
    source_projection: str
    period_from: str
    period_to: str
    unit: str
    record_count: int

class TrustedMetric(BaseModel):
    name: str
    value: Any
    unit: str
    version: int
    provenance: EvidenceProvenance

class QueryPlan(BaseModel):
    intent: Intent
    metrics: List[str]
    dimensions: List[str]
    period: str
    filters: Dict[str, Any] = Field(default_factory=dict)
    query_plan_hash: Optional[str] = None

class Period(BaseModel):
    from_date: str = Field(alias="from")
    to_date: str = Field(alias="to")

    class Config:
        populate_by_name = True

class TrustedContext(BaseModel):
    context_version: int = 1
    generated_at: str
    intent: str
    period: Period
    dimensions: Dict[str, str]
    metrics: List[TrustedMetric]
    metric_versions: List[int]
    evidence: Evidence
    trusted_context_hash: Optional[str] = None

class GenerativeContext(BaseModel):
    intent: str
    period: Period
    dimensions: Dict[str, str]
    metrics: List[Dict[str, Any]]
    evidence: Dict[str, Any]
    generative_context_hash: Optional[str] = None

class CopilotResponseDto(BaseModel):
    status: ResponseStatus
    reason: Optional[str] = None
    response_text: Optional[str] = None
    confidence: Optional[Confidence] = None
    trusted_context_hash: Optional[str] = None
    generative_context_hash: Optional[str] = None
    query_plan_hash: Optional[str] = None
    possible_intents: Optional[List[Intent]] = None

class ClaimType(str, Enum):
    SUPPORTED = "SUPPORTED"
    DERIVED = "DERIVED"
    UNSUPPORTED = "UNSUPPORTED"

class NumericClaim(BaseModel):
    value: Any
    unit: str
    currency: Optional[str] = None
    evidence_ref: str

class Claim(BaseModel):
    claim_id: str
    text: str
    type: ClaimType
    evidence_refs: List[str] = Field(default_factory=list)
    numeric_claims: List[NumericClaim] = Field(default_factory=list)

class Observation(BaseModel):
    text: str
    evidence_refs: List[str] = Field(default_factory=list)
    claims: List[Claim] = Field(default_factory=list)

class GeneratedResponse(BaseModel):
    summary: str
    observations: List[Observation] = Field(default_factory=list)
    claims: List[Claim] = Field(default_factory=list)
    renderer: str
    model: str
    generation_id: str
    # generated_at intentionally omitted from structure here to keep it distinct from context

class GuardStatus(str, Enum):
    PASS = "PASS"
    REJECT = "REJECT"

class ResponseGuardResult(BaseModel):
    status: GuardStatus
    violations: List[str] = Field(default_factory=list)
    validated_claims: List[str] = Field(default_factory=list)
    validated_numbers: List[str] = Field(default_factory=list)
    context_hash: str
    guard_version: str = "1.0"
    validated_at: str
