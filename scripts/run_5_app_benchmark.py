import os
import sys

# Ensure project root directory is in sys.path when running scripts directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import json
from datetime import datetime, timezone
from src.pipeline.runner import PipelineRunner
from src.models.app import AppResearch

def run_5_app_benchmark():
    print("=== STARTING 5-APP GENERALIZATION BENCHMARK ===")
    runner = PipelineRunner()
    
    target_apps = ["hubspot", "salesforce", "slack", "twenty", "stripe"]
    benchmark_results = []
    
    for i, app_id in enumerate(target_apps):
        print(f"\n[{i+1}/5] Processing App: {app_id.upper()}...")
        try:
            audit = runner.run_single_detailed(app_id)
            verified_file = f"data/verified/{app_id}.json"
            
            with open(verified_file, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
            record = AppResearch(**raw_data)
            
            benchmark_results.append({
                "app_id": record.app_id,
                "app_name": record.app_name,
                "auth_methods": [m.value for m in record.auth_methods],
                "access_model": record.access_model.value,
                "api_types": [t.value for t in record.api_types],
                "api_breadth": record.api_breadth.value,
                "mcp_status": record.mcp_status.value,
                "buildability": record.buildability.value,
                "confidence": record.confidence,
                "readiness_score": record.readiness_score,
                "verification_status": record.verification_status.value,
                "evidence_count": len(record.evidence),
                "fetched_sources_count": len(record.fetched_sources),
                "status": "PASS" if record.verification_status.value in ["machine_verified", "human_verified", "verified"] else "NEEDS_REVIEW"
            })
            print(f"  ✓ {record.app_name}: Status={record.verification_status.value}, Confidence={record.confidence}, Buildability={record.buildability.value}, Evidence={len(record.evidence)}")
        except Exception as e:
            print(f"  ✗ {app_id.upper()} FAILED: {str(e)}")
            benchmark_results.append({
                "app_id": app_id,
                "app_name": app_id,
                "status": "FAIL",
                "error": str(e)
            })

    print("\n=== 5-APP GENERALIZATION BENCHMARK SUMMARY ===")
    print(f"{'App ID':<15} | {'Verification':<18} | {'Confidence':<10} | {'Buildability':<15} | {'Evidence':<10}")
    print("-" * 75)
    for res in benchmark_results:
        if res.get("status") != "FAIL":
            print(f"{res['app_id']:<15} | {res['verification_status']:<18} | {res['confidence']:<10.2f} | {res['buildability']:<15} | {res['evidence_count']:<10}")
        else:
            print(f"{res['app_id']:<15} | {'FAILED':<18} | {'N/A':<10} | {'N/A':<15} | {'0':<10}")

    out_file = "data/5_app_benchmark_results.json"
    os.makedirs("data", exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(benchmark_results, f, indent=2)
    print(f"\nSaved benchmark results to {out_file}")

if __name__ == "__main__":
    run_5_app_benchmark()
