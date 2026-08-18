import json
import urllib.request
from typing import Dict, Any, Optional

class GitHubInspectorTool:
    def __init__(self, web_tool=None):
        self.web_tool = web_tool

    def inspect_repository(self, repo_owner_repo: str) -> Dict[str, Any]:
        """Query real GitHub REST API for repository info, stars, license, and README content."""
        api_url = f"https://api.github.com/repos/{repo_owner_repo}"
        try:
            req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0 IntegrationIntel/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode('utf-8', errors='ignore'))

            stargazers = data.get("stargazers_count", 0)
            is_fork = data.get("fork", False)
            license_name = data.get("license", {}).get("name") if data.get("license") else None

            # Fetch README raw text
            readme_url = f"https://raw.githubusercontent.com/{repo_owner_repo}/main/README.md"
            readme_text = ""
            try:
                r_req = urllib.request.Request(readme_url, headers={"User-Agent": "Mozilla/5.0 IntegrationIntel/1.0"})
                with urllib.request.urlopen(r_req, timeout=5) as r_resp:
                    readme_text = r_resp.read().decode('utf-8', errors='ignore')
            except Exception:
                pass

            return {
                "repo": repo_owner_repo,
                "found": True,
                "stars": stargazers,
                "license": license_name,
                "is_open_source": license_name is not None and not is_fork,
                "readme_snippet": readme_text[:500],
                "has_cli": "cli" in readme_text.lower() or "cmd" in readme_text.lower()
            }
        except Exception as e:
            return {
                "repo": repo_owner_repo,
                "found": False,
                "error": str(e),
                "stars": 0,
                "license": None,
                "is_open_source": False
            }
