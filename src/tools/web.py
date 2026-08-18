import time
import urllib.parse
import urllib.request
import re
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup
from src.models.enums import SourceTier

try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False

try:
    from playwright.sync_api import sync_playwright
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

KNOWN_VENDOR_DOMAINS = {
    "hubspot": ["hubspot.com"],
    "salesforce": ["salesforce.com", "force.com"],
    "zendesk": ["zendesk.com"],
    "stripe": ["stripe.com"],
    "github": ["github.com"],
    "jira": ["atlassian.com"],
    "confluence": ["atlassian.com"],
    "slack": ["slack.com", "slack.dev"],
    "shopify": ["shopify.com"],
    "twenty": ["twenty.com", "twenty.com"],
    "notion": ["notion.so", "notion.site"],
}

class WebResearchTool:
    def __init__(self, cache=None):
        self.cache = cache
        self.external_calls_log: List[Dict[str, Any]] = []
        if HAS_HTTPX:
            self.client = httpx.Client(
                timeout=12.0,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                }
            )
        else:
            self.client = None

    def search_web(self, query: str) -> List[Dict[str, str]]:
        """Perform real DuckDuckGo web search using POST request to discover live developer documentation."""
        search_url = "https://html.duckduckgo.com/html/"
        start_time = time.time()
        results = []

        try:
            if HAS_HTTPX and self.client:
                resp = self.client.post(search_url, data={"q": query})
                html_content = resp.text
                status_code = resp.status_code
            else:
                data = urllib.parse.urlencode({"q": query}).encode("utf-8")
                req = urllib.request.Request(
                    search_url,
                    data=data,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
                )
                with urllib.request.urlopen(req, timeout=10) as response:
                    html_content = response.read().decode('utf-8', errors='ignore')
                    status_code = response.getcode()

            self.external_calls_log.append({
                "tool": "WebResearchTool.search_web",
                "target": search_url,
                "query": query,
                "status_code": status_code,
                "duration_ms": int((time.time() - start_time) * 1000),
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

            soup = BeautifulSoup(html_content, "html.parser")
            for a in soup.find_all("a", class_="result__url", limit=5):
                raw_href = a.get("href", "")
                title_elem = a.find_parent("div", class_="result__body")
                title = title_elem.find("a", class_="result__a").get_text(strip=True) if title_elem and title_elem.find("a", class_="result__a") else "Documentation Result"
                snippet = title_elem.find("a", class_="result__snippet").get_text(strip=True) if title_elem and title_elem.find("a", class_="result__snippet") else ""
                
                # Unquote DuckDuckGo redirect URL if present
                if "/l/?" in raw_href and "uddg=" in raw_href:
                    parsed_qs = urllib.parse.parse_qs(urllib.parse.urlparse(raw_href).query)
                    final_url = parsed_qs.get("uddg", [raw_href])[0]
                else:
                    final_url = raw_href

                if final_url.startswith("http"):
                    results.append({"title": title, "url": final_url, "snippet": snippet})

        except Exception as e:
            self.external_calls_log.append({
                "tool": "WebResearchTool.search_web",
                "target": search_url,
                "query": query,
                "status_code": 0,
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

        return results

    def fetch_url(self, url: str, app_name: str = "") -> Dict[str, Any]:
        """Fetch URL content via HTTP with BeautifulSoup parsing and Playwright JS fallback."""
        if self.cache and self.cache.has(url):
            return self.cache.get(url)

        start_time = time.time()
        retrieval_timestamp = datetime.now(timezone.utc).isoformat()
        content_text = ""
        success = False
        status_code = 0
        used_playwright = False
        canonical_url = url

        # Attempt 1: Fast HTTP GET via httpx or urllib
        try:
            if HAS_HTTPX and self.client:
                resp = self.client.get(url)
                status_code = resp.status_code
                canonical_url = str(resp.url)
                raw_html = resp.text
            else:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
                with urllib.request.urlopen(req, timeout=10) as response:
                    raw_html = response.read().decode('utf-8', errors='ignore')
                    status_code = response.getcode()
                    canonical_url = response.geturl()

            if status_code == 200:
                soup = BeautifulSoup(raw_html, "html.parser")
                for tag in soup(["script", "style", "nav", "header", "footer"]):
                    tag.decompose()
                content_text = re.sub(r"\s+", " ", soup.get_text(separator=" ")).strip()
                success = len(content_text) > 100
        except Exception as e:
            status_code = 0

        # Attempt 2: Playwright Fallback for JavaScript-rendered SPA documentation
        if not success and HAS_PLAYWRIGHT:
            try:
                used_playwright = True
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True)
                    page = browser.new_page()
                    page.goto(url, timeout=15000, wait_until="domcontentloaded")
                    canonical_url = page.url
                    page_html = page.content()
                    browser.close()

                    soup = BeautifulSoup(page_html, "html.parser")
                    for tag in soup(["script", "style", "nav", "header", "footer"]):
                        tag.decompose()
                    content_text = re.sub(r"\s+", " ", soup.get_text(separator=" ")).strip()
                    success = len(content_text) > 100
                    status_code = 200 if success else 404
            except Exception as e:
                pass

        content_hash = hashlib.sha256(content_text.encode('utf-8')).hexdigest() if content_text else ""
        source_tier = self.classify_source_tier(canonical_url, app_name=app_name)

        result = {
            "url": url,
            "canonical_url": canonical_url,
            "status_code": status_code,
            "content": content_text,
            "content_hash": content_hash,
            "domain": self.extract_domain(canonical_url),
            "source_tier": source_tier.value,
            "retrieved_at": retrieval_timestamp,
            "retrieval_method": "playwright" if used_playwright else ("httpx" if HAS_HTTPX else "urllib"),
            "used_playwright": used_playwright,
            "success": success
        }

        self.external_calls_log.append({
            "tool": "WebResearchTool.fetch_url",
            "target": url,
            "canonical_url": canonical_url,
            "status_code": status_code,
            "retrieval_method": result["retrieval_method"],
            "content_length": len(content_text),
            "content_hash": content_hash,
            "timestamp": retrieval_timestamp,
            "duration_ms": int((time.time() - start_time) * 1000)
        })

        if self.cache and success:
            self.cache.set(url, result)

        return result

    def extract_domain(self, url: str) -> str:
        return urllib.parse.urlparse(url).netloc.lower()

    def is_vendor_domain(self, domain: str, app_name: str) -> bool:
        if not domain or not app_name:
            return False
        domain = domain.lower().strip()
        app_clean = app_name.lower().replace(" ", "").replace("-", "")
        vendor_list = KNOWN_VENDOR_DOMAINS.get(app_clean, [f"{app_clean}.com", f"{app_clean}.io", f"{app_clean}.org", f"{app_clean}.dev", f"{app_clean}.app"])
        return any(domain == vd or domain.endswith("." + vd) for vd in vendor_list)

    def classify_source_tier(self, url: str, app_name: str = "") -> SourceTier:
        domain = self.extract_domain(url)
        path = urllib.parse.urlparse(url).path.lower()
        
        if app_name and self.is_vendor_domain(domain, app_name):
            if any(k in domain or k in path for k in ["developer", "docs", "api", "reference"]):
                return SourceTier.TIER_1_OFFICIAL_DOCS
            return SourceTier.TIER_2_HELP_PRICING

        parts = domain.split(".")
        if len(parts) >= 2:
            base_domain = parts[-2]
            if app_name and base_domain == app_name.lower():
                if any(k in domain or k in path for k in ["developer", "docs", "api", "reference"]):
                    return SourceTier.TIER_1_OFFICIAL_DOCS
                return SourceTier.TIER_2_HELP_PRICING

        if "github.com" in domain:
            if "github.com/modelcontextprotocol" in url.lower():
                return SourceTier.TIER_1_OFFICIAL_DOCS
            if app_name and f"github.com/{app_name.lower()}" in url.lower():
                return SourceTier.TIER_1_OFFICIAL_DOCS
            return SourceTier.TIER_3_COMMUNITY

        if any(k in domain for k in ["help.", "support.", "knowledge.", "pricing"]):
            return SourceTier.TIER_2_HELP_PRICING
        
        return SourceTier.TIER_3_COMMUNITY
