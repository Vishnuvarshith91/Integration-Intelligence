from pydantic import BaseModel, Field
from typing import List, Optional
from .enums import VerificationStatus

class Contradiction(BaseModel):
    field: str
    claim_a: str
    source_a: str
    claim_b: str
    source_b: str
    resolution_notes: Optional[str] = None

class VerificationResult(BaseModel):
    app_id: str
    status: VerificationStatus
    original_confidence: float
    verified_confidence: float
    passed_rules: List[str] = Field(default_factory=list)
    failed_rules: List[str] = Field(default_factory=list)
    contradictions: List[Contradiction] = Field(default_factory=list)
    corrections_made: List[str] = Field(default_factory=list)
    escalation_reason: Optional[str] = None
