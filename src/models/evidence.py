from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional
import uuid
from .enums import SourceTier

class SupportRelationship(str, Enum):
    DIRECT = "direct"
    INDIRECT = "indirect"
    WEAK = "weak"
    CONTRADICTORY = "contradictory"
    UNSUPPORTED = "unsupported"

class SupportAssessment(BaseModel):
    supported: bool = Field(True, description="Whether the evidence excerpt substantively supports the claim")
    relationship: SupportRelationship = Field(SupportRelationship.DIRECT, description="Relationship category of excerpt to claim")
    reasoning: str = Field("Excerpt directly supports claim dimension", description="Explanation of relevance evaluation")

class Evidence(BaseModel):
    id: str = Field(default_factory=lambda: f"EVID-{uuid.uuid4().hex[:6].upper()}", description="Unique evidence ID (e.g., EVID-0001)")
    source_id: Optional[str] = Field(None, description="Identifier of source document")
    claim: str = Field(..., description="Target claim dimension being supported")
    value: str = Field(..., description="Extracted claim value")
    claim_type: str = Field("", description="Explicit claim type descriptor")
    claim_value: str = Field("", description="Explicit claim value descriptor")
    url: str = Field(..., description="Source URL where evidence was found")
    source_url: str = Field("", description="Canonical source URL")
    status_code: int = Field(200, description="HTTP status code")
    http_status: int = Field(200, description="HTTP status code of source")
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat(), description="ISO timestamp of retrieval")
    retrieval_timestamp: str = Field("", description="ISO timestamp of source retrieval")
    content_hash: str = Field("", description="SHA-256 hash of fetched page content")
    source_content_hash: str = Field("", description="SHA-256 hash of source content")
    source_tier: SourceTier = Field(SourceTier.TIER_4_GENERAL_WEB, description="Authority tier of source")
    source_type: SourceTier = Field(SourceTier.TIER_4_GENERAL_WEB, description="Legacy authority tier alias")
    source_domain: str = Field("", description="Extracted domain name")
    retrieval_method: str = Field("httpx", description="Method used to retrieve source")
    excerpt: str = Field(..., description="Verbatim quote text snippet from source")
    excerpt_start_offset: int = Field(-1, description="Start character offset of excerpt in source content")
    excerpt_end_offset: int = Field(-1, description="End character offset of excerpt in source content")
    supports: str = Field("", description="Explanation of support")
    relevance_score: float = Field(1.0, ge=0.0, le=1.0, description="Relevance score")
    support_assessment: SupportAssessment = Field(default_factory=SupportAssessment, description="Substantive claim relevance assessment")

    def model_post_init(self, __context):
        if not self.source_url:
            self.source_url = self.url
        if not self.http_status:
            self.http_status = self.status_code
        if not self.retrieval_timestamp:
            self.retrieval_timestamp = self.timestamp
        if not self.source_content_hash:
            self.source_content_hash = self.content_hash
        if not self.claim_type:
            self.claim_type = self.claim
        if not self.claim_value:
            self.claim_value = self.value
