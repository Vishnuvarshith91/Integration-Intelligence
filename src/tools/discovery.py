import hashlib
from typing import List, Dict, Any, Optional, Set
from src.models.source import FetchedSource
from src.models.enums import SourceTier
from src.tools.web import WebResearchTool

class SourceDiscoveryEngine:
    """Independent 10-step multi-query source discovery, validation, and retrieval engine."""

    def __init__(self, web_tool: Optional[WebResearchTool] = None):
        self.web_tool = web_tool or WebResearchTool()

    def discover_and_fetch_sources(
        self,
        app_name: str,
        website: Optional[str] = None,
        hint_url: Optional[str] = None
    ) -> List[FetchedSource]:
        """Perform 6-query discovery, candidate validation, live HTTP retrieval, and source record creation."""
        fetched_sources: List[FetchedSource] = []
        processed_urls: Set[str] = set()

        targeted_queries = [
            (f"{app_name} official developer documentation", "official_docs"),
            (f"{app_name} official authentication documentation", "auth_docs"),
            (f"{app_name} official API documentation", "api_ref"),
            (f"{app_name} official developer pricing access requirements", "pricing_access"),
            (f"{app_name} official MCP server documentation repository", "mcp_repo"),
            (f"{app_name} official GitHub repository", "github_repo"),
        ]

        seed_candidates = []
        if hint_url and hint_url.startswith("http"):
            seed_candidates.append((hint_url, "hint_seed", "seed_hint_url"))
        if website and website.startswith("http"):
            seed_candidates.append((website, "website_seed", "seed_website"))

        discovered_candidates = []
        for query_str, source_type in targeted_queries:
            results = self.web_tool.search_web(query_str)
            for res in results[:3]:
                candidate_url = res.get("url")
                if candidate_url and candidate_url.startswith("http"):
                    discovered_candidates.append((candidate_url, source_type, f"search: {query_str}"))

        all_candidates = seed_candidates + discovered_candidates

        for candidate_url, source_type, discovered_by in all_candidates:
            if candidate_url in processed_urls:
                continue
            processed_urls.add(candidate_url)

            # Live HTTP page retrieval with app_name domain tiering
            fetch_result = self.web_tool.fetch_url(candidate_url, app_name=app_name)

            if fetch_result.get("success") and fetch_result.get("content"):
                tier = self.web_tool.classify_source_tier(fetch_result.get("canonical_url", candidate_url), app_name=app_name)
                fetched_sources.append(FetchedSource(
                    url=candidate_url,
                    canonical_url=fetch_result.get("canonical_url", candidate_url),
                    domain=fetch_result.get("domain", ""),
                    http_status=fetch_result.get("status_code", 200),
                    retrieved_at=fetch_result.get("retrieved_at", ""),
                    content_hash=fetch_result.get("content_hash", ""),
                    source_type=source_type,
                    source_tier=tier,
                    discovered_by=discovered_by,
                    fetch_method=fetch_result.get("retrieval_method", "httpx"),
                    status="FETCHED",
                    content=fetch_result.get("content", "")
                ))
            else:
                tier = self.web_tool.classify_source_tier(candidate_url, app_name=app_name)
                fetched_sources.append(FetchedSource(
                    url=candidate_url,
                    canonical_url=candidate_url,
                    domain=self.web_tool.extract_domain(candidate_url),
                    http_status=fetch_result.get("status_code", 0),
                    retrieved_at=fetch_result.get("retrieved_at", ""),
                    content_hash="",
                    source_type=source_type,
                    source_tier=tier,
                    discovered_by=discovered_by,
                    fetch_method="httpx",
                    status="UNAVAILABLE",
                    content=""
                ))

        return fetched_sources
