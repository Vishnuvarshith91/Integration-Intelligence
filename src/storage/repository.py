import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from src.models.app import AppResearch

class DataRepository:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw"
        self.verified_dir = self.data_dir / "verified"
        self.reports_dir = self.data_dir / "reports"

        for d in [self.raw_dir, self.verified_dir, self.reports_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def save_app_raw(self, record: AppResearch):
        filepath = self.raw_dir / f"{record.app_id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(record.model_dump_json(indent=2))

    def save_app_verified(self, record: AppResearch):
        filepath = self.verified_dir / f"{record.app_id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(record.model_dump_json(indent=2))

    def load_app_verified(self, app_id: str) -> Optional[AppResearch]:
        filepath = self.verified_dir / f"{app_id}.json"
        if not filepath.exists():
            return None
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            return AppResearch(**data)

    def load_all_verified(self) -> List[AppResearch]:
        records = []
        for p in self.verified_dir.glob("*.json"):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    records.append(AppResearch(**json.load(f)))
            except Exception:
                pass
        return records
