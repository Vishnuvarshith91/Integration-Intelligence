import json
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional

class PageCache:
    def __init__(self, cache_dir: str = ".cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _hash_key(self, url: str) -> str:
        return hashlib.md5(url.encode("utf-8")).hexdigest()

    def has(self, url: str) -> bool:
        cache_file = self.cache_dir / f"{self._hash_key(url)}.json"
        return cache_file.exists()

    def get(self, url: str) -> Optional[Dict[str, Any]]:
        if not self.has(url):
            return None
        cache_file = self.cache_dir / f"{self._hash_key(url)}.json"
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def set(self, url: str, data: Dict[str, Any]):
        cache_file = self.cache_dir / f"{self._hash_key(url)}.json"
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass
