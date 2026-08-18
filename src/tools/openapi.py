import json
import urllib.request
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from src.models.enums import APIBreadth

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

class OpenAPIInspectorError(Exception):
    """Raised when fetching or parsing OpenAPI spec fails without mock fallback."""
    pass

class OpenAPIInspectorTool:
    def __init__(self, web_tool=None):
        self.web_tool = web_tool

    def fetch_and_parse_spec(self, spec_url: str) -> Dict[str, Any]:
        """Fetch real OpenAPI/Swagger specification via HTTP and parse paths & security schemes strictly."""
        if not spec_url or not spec_url.startswith("http"):
            raise OpenAPIInspectorError("Valid HTTP spec_url is required.")

        try:
            req = urllib.request.Request(spec_url, headers={"User-Agent": "Mozilla/5.0 IntegrationIntel/1.0"})
            retrieved_at = datetime.now(timezone.utc).isoformat()
            with urllib.request.urlopen(req, timeout=10) as resp:
                content = resp.read().decode('utf-8', errors='ignore')
                status_code = resp.getcode()

            content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()

            if spec_url.endswith(".yaml") or spec_url.endswith(".yml"):
                if not HAS_YAML:
                    raise OpenAPIInspectorError("PyYAML package is required to parse YAML OpenAPI specifications.")
                data = yaml.safe_load(content)
            else:
                data = json.loads(content)

            if not isinstance(data, dict):
                raise OpenAPIInspectorError("Invalid OpenAPI spec content format (expected dictionary).")

            paths = data.get("paths", {}) or {}
            path_count = len(paths)

            # Extract security schemes strictly
            components = data.get("components", {}) or data.get("securityDefinitions", {})
            sec_schemes = components.get("securitySchemes", {}) if isinstance(components, dict) else {}

            auth_found = []
            for scheme_name, scheme_data in sec_schemes.items():
                if isinstance(scheme_data, dict):
                    s_type = scheme_data.get("type", "").lower()
                    if "oauth" in s_type:
                        auth_found.append("OAuth2")
                    elif "apikey" in s_type or "key" in s_type:
                        auth_found.append("API_key")
                    elif "http" in s_type and scheme_data.get("scheme") == "bearer":
                        auth_found.append("bearer_token")

            breadth = APIBreadth.BROAD if path_count >= 15 else (APIBreadth.NARROW if path_count > 0 else APIBreadth.UNCLEAR)

            # STRICT RULE: No auth_found or ["OAuth2"] fallback. Return ONLY detected schemes.
            return {
                "spec_url": spec_url,
                "valid_spec": True,
                "status_code": status_code,
                "retrieved_at": retrieved_at,
                "content_hash": content_hash,
                "path_count": path_count,
                "auth_schemes": auth_found,  # Returns [] if none detected
                "breadth": breadth,
                "raw_title": data.get("info", {}).get("title", "") if isinstance(data.get("info"), dict) else ""
            }
        except Exception as e:
            raise OpenAPIInspectorError(f"Failed to fetch or parse OpenAPI spec from '{spec_url}': {str(e)}")
