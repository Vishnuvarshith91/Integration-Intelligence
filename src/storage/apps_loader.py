import yaml
from typing import List, Dict, Any
from pathlib import Path

def load_apps_registry(yaml_path: str = "apps/apps.yaml") -> List[Dict[str, Any]]:
    path = Path(yaml_path)
    if not path.is_absolute():
        path = Path.cwd() / yaml_path
    
    if not path.exists():
        raise FileNotFoundError(f"Apps registry file not found at: {path}")
        
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
        
    return data.get("apps", [])

if __name__ == "__main__":
    apps = load_apps_registry()
    print(f"Successfully loaded {len(apps)} applications from registry.")
    categories = set(a["category"] for a in apps)
    print(f"Categories ({len(categories)}):", categories)
