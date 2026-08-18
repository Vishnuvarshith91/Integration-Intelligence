from datetime import datetime, timezone
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from .enums import (
    AuthMethod, AccessModel, APIType, APIBreadth,
    MCPStatus, Buildability, VerificationStatus
)
from .evidence import Evidence
from .source import FetchedSource

class AppResearch(BaseModel):
    app_id: str = Field(..., description="Unique app key / identifier")
    app_name: str = Field(..., description="Display name of application")
    category: str = Field(..., description="Application category")
    description: str = Field("", description="Short app summary")
    website: str = Field("", description="Official app URL")
    hint_url: Optional[str] = Field(None, description="Provided assignment hint URL")
    
    auth_methods: List[AuthMethod] = Field(default_factory=lambda: [AuthMethod.UNKNOWN])
    access_model: AccessModel = Field(AccessModel.UNKNOWN)
    api_types: List[APIType] = Field(default_factory=lambda: [APIType.UNKNOWN])
    api_breadth: APIBreadth = Field(APIBreadth.UNCLEAR)

    # Decomposed Access Model Atomic Facts
    product_free: bool = Field(False, description="Whether the end-user product has a free tier")
    developer_self_serve: bool = Field(False, description="Whether developer accounts/credentials are self-serve")
    developer_trial: bool = Field(False, description="Whether developer access is trial-based")
    paid_required: bool = Field(False, description="Whether developer API access requires a paid subscription")
    admin_required: bool = Field(False, description="Whether admin approval is required to get API credentials")
    partner_required: bool = Field(False, description="Whether partner registration is required")
    contact_sales_required: bool = Field(False, description="Whether sales contact is required for access")

    # Objective API Surface Metrics
    endpoint_count: Optional[int] = Field(None, description="Discovered or parsed count of API endpoints")
    resource_count: Optional[int] = Field(None, description="Discovered count of distinct API resources")
    api_group_count: Optional[int] = Field(None, description="Count of distinct API product groups")
    
    # Explicit Multi-dimensional MCP Classification
    official_mcp: Optional[str] = Field(None, description="URL of official vendor-backed MCP server")
    community_mcp: Optional[str] = Field(None, description="URL of community-maintained MCP repository")
    composio_mcp: Optional[str] = Field(None, description="Active Composio session MCP router URL")
    mcp_status: MCPStatus = Field(MCPStatus.UNKNOWN)
    
    # Fact-Derived Buildability
    buildability: Buildability = Field(Buildability.UNKNOWN)
    blocker: Optional[str] = Field(None, description="Primary integration blocker if constrained/blocked")
    derived_from_claims: List[str] = Field(default_factory=list, description="Atomic claims used to derive buildability")
    blocking_factors: List[str] = Field(default_factory=list, description="Explicit factors preventing READY verdict")
    supporting_evidence_ids: List[str] = Field(default_factory=list, description="Evidence IDs backing buildability verdict")
    
    evidence: List[Evidence] = Field(default_factory=list)
    fetched_sources: List[FetchedSource] = Field(default_factory=list, description="Independently discovered and verified fetched sources")
    confidence: float = Field(0.0, ge=0.0, le=1.0, description="Transparent composite confidence score")
    confidence_components: Dict[str, float] = Field(default_factory=dict, description="Deterministic component scores calculation breakdown")
    readiness_score: float = Field(0.0, ge=0.0, le=100.0, description="Calculated 0-100 Integration Readiness score")
    
    verification_status: VerificationStatus = Field(VerificationStatus.PENDING)
    escalated_reason: Optional[str] = Field(None, description="Reason for escalation to human review")
    escalated_questions: List[str] = Field(default_factory=list, description="Target questions for human reviewer")
    
    # First-Pass vs Verification Delta Tracking
    first_pass_record: Optional[Dict[str, Any]] = Field(None, description="Snapshot of first-pass research record prior to verification")
    verified_record: Optional[Dict[str, Any]] = Field(None, description="Final state after critic, deterministic validation, and re-research")
    changed_fields: List[str] = Field(default_factory=list, description="Fields changed during verification pass")
    correction_reasons: List[str] = Field(default_factory=list, description="Reasons for changes between first-pass and verified records")
    first_pass_confidence: Optional[float] = Field(None, description="First pass confidence score")
    final_confidence: Optional[float] = Field(None, description="Final confidence score after verification")
    
    retrieved_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    research_run_id: str = Field("default-run", description="UUID/ID of the execution run")
