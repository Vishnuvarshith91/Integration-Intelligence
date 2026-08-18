from datetime import datetime, timezone
from pydantic import BaseModel, Field
from typing import Optional
from .enums import SourceTier

class FetchedSource(BaseModel):
    url: str = Field(..., description="Target or seed URL requested")
    canonical_url: str = Field("", description="Resolved final URL after HTTP redirects")
    domain: str = Field("", description="Extracted domain name")
    http_status: int = Field(0, description="HTTP response status code (e.g., 200, 404)")
    retrieved_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat(), description="ISO timestamp of retrieval")
    content_hash: str = Field("", description="SHA-256 hash of fetched page content")
    source_type: str = Field("official_docs", description="Category: official_docs, auth_docs, api_ref, pricing_access, mcp_repo, github_repo")
    source_tier: SourceTier = Field(SourceTier.TIER_1_OFFICIAL_DOCS, description="Authority tier of source")
    discovered_by: str = Field("search", description="Query string or seed method used to discover URL")
    fetch_method: str = Field("httpx", description="Method used to fetch (httpx, playwright, urllib)")
    status: str = Field("UNAVAILABLE", description="Status of source: FETCHED or UNAVAILABLE")
    content: str = Field("", description="Extracted text content from fetched page")
