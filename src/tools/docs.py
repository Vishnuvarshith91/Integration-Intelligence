from typing import Dict, Any, List
from .web import WebResearchTool
from src.models.enums import SourceTier

class DocumentationDiscoveryTool:
    def __init__(self, web_tool: WebResearchTool):
        self.web_tool = web_tool

    def discover_developer_portals(self, app_name: str, website: str = None, hint_url: str = None) -> List[Dict[str, Any]]:
        """Discover primary developer portals via web search and return candidate dictionary list. Returns REAL candidates only."""
        candidates = []

        # Hint URL acts as a seed URL, subject to live HTTP retrieval
        if hint_url and hint_url.startswith("http"):
            tier = self.web_tool.classify_source_tier(hint_url, is_official=True)
            candidates.append({"type": "hint", "url": hint_url, "tier": tier})

        dev_search = self.web_tool.search_web(f"{app_name} developer API documentation")
        for res in dev_search:
            tier = self.web_tool.classify_source_tier(res["url"], is_official=True)
            candidates.append({
                "type": "search_result",
                "url": res["url"],
                "title": res.get("title", ""),
                "snippet": res.get("snippet", ""),
                "tier": tier
            })

        # STRICT RULE: No synthetic fallback appending website URL as developer documentation.
        return candidates

    def discover_all_docs(self, app_name: str, website: str = None, hint_url: str = None) -> Dict[str, Any]:
        candidates = self.discover_developer_portals(app_name, website, hint_url)
        return {
            "app_name": app_name,
            "website": website,
            "status": "FOUND" if candidates else "NOT_FOUND",
            "discovered_urls": candidates
        }
