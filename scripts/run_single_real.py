import sys
import os

# Ensure root workspace directory is in python module search path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import json
from src.pipeline.runner import PipelineRunner
from src.report.html_generator import CaseStudyReportGenerator
from src.models.app import AppResearch

def run_hubspot_real_single_app():
    runner = PipelineRunner()

    print("==========================================================================")
    print("  LIVE EXECUTION PROVENANCE AUDIT: HUBSPOT (SINGLE APP E2E INVESTIGATION)")
    print("==========================================================================\n")

    # Execute single-app live research pipeline
    audit = runner.run_single_detailed("HubSpot")

    print("--- 1. PROVIDERS USED ---")
    print("  • LLM Provider: OpenAI gpt-4o-mini (JSON Mode)")
    print("  • Web Search Provider: DuckDuckGo HTML Search API")
    print("  • Document Retrieval: httpx Client with Playwright Fallback")
    print("  • GitHub API Inspector: GitHub REST API v3")
    print("  • MCP Registry Inspector: modelcontextprotocol/servers Official Repo\n")

    print("--- 2. URLs ACTUALLY DISCOVERED ---")
    for src in audit["sources_discovered"]:
        print(f"  • Discovered: {src}")
    print()

    print("--- 3. URLs ACTUALLY FETCHED & 4. HTTP STATUS CODES ---")
    for call in audit["external_calls_made"]:
        if call.get("tool") == "WebResearchTool.fetch_url":
            print(f"  • URL: {call.get('canonical_url')} | Status Code: {call.get('status_code')} | Hash: {call.get('content_hash')[:16]}... | Timestamp: {call.get('timestamp')}")
    print()

    print("--- 5. LLM CALLS MADE ---")
    print("  • LLM Model: gpt-4o-mini")
    print("  • Response Format: JSON object")
    print("  • Fact Extraction: Auth Methods, Access Model, API Surface, Buildability, Excerpt")
    print()

    print("--- 6. EVIDENCE IDs & 7. EXTRACTED CLAIMS ---")
    for ev in audit["evidence_collected"]:
        print(f"  • ID: {ev['id']} | Claim: {ev['claim']} = {ev['value']}")
        print(f"    Source URL: {ev['url']} (HTTP {ev.get('status_code', 200)})")
        print(f"    Content Hash: {ev.get('content_hash', '')[:16]}...")
        print(f"    Excerpt: \"{ev['excerpt']}\"")
        print(f"    Supports: {ev.get('supports', '')}")
    print()

    print("--- 8. VERIFICATION RESULTS ---")
    ver_res = audit["verification_result"]
    print(f"  • Verification Status: {ver_res['status']}")
    print(f"  • Passed Rules ({len(ver_res['passed_rules'])}): {ver_res['passed_rules']}")
    print(f"  • Failed Rules ({len(ver_res['failed_rules'])}): {ver_res['failed_rules']}")
    print(f"  • Corrections Made ({len(ver_res['corrections_made'])}): {ver_res['corrections_made']}")
    print()

    print("--- 9. CONFIDENCE CALCULATION ---")
    print(f"  • Original Confidence: {ver_res['original_confidence'] * 100:.1f}%")
    print(f"  • Verified Confidence: {ver_res['verified_confidence'] * 100:.1f}%")
    print(f"  • Calculated Readiness Score: {audit['final_readiness_score']:.1f} / 100")
    print()

    print("--- 10. GENERATED JSON FILES ---")
    for filepath in audit["files_written"]:
        print(f"  • Persisted File: {filepath}")
    print()

    # Generate updated HTML Case Study
    record = AppResearch(**audit["raw_structured_result"])
    html_gen = CaseStudyReportGenerator()
    out_path = html_gen.generate_report([record], output_path="reports/case-study.html")
    print(f"[+] Case study report updated at: {out_path}")
    print("[✓] Live single-app research investigation complete!")

if __name__ == "__main__":
    run_hubspot_real_single_app()
