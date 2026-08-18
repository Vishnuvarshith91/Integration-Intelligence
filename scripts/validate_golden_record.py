import os
import sys

# Ensure project root directory is in sys.path when running scripts directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import json
from datetime import datetime, timezone
from src.models.app import AppResearch
from src.models.enums import SourceTier, Buildability, VerificationStatus

def validate_app_record(app_id: str):
    verified_file = f"data/verified/{app_id}.json"
    if not os.path.exists(verified_file):
        return False, f"Verified record file {verified_file} does not exist.", {}

    with open(verified_file, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    record = AppResearch(**raw_data)
    checks = {}
    all_passed = True

    # 1. Evidence Provenance Validation
    source_content_map = {s.content_hash: s.content for s in record.fetched_sources if s.content_hash}
    source_url_map = {s.canonical_url or s.url: s.content for s in record.fetched_sources if s.content}

    provenance_failures = []
    for ev in record.evidence:
        src_text = source_content_map.get(ev.source_content_hash) or source_url_map.get(ev.source_url) or source_url_map.get(ev.url)
        if not src_text:
            provenance_failures.append(f"{ev.id} ({ev.claim}): Source content text missing for hash {ev.source_content_hash[:8]}")
            continue

        if ev.excerpt not in src_text:
            norm_excerpt = " ".join(ev.excerpt.split())
            norm_content = " ".join(src_text.split())
            if norm_excerpt not in norm_content:
                provenance_failures.append(f"{ev.id} ({ev.claim}): Excerpt '{ev.excerpt[:40]}...' not found verbatim in source content.")

        forbidden_prefixes = ["extracted developer access model:", "extracted api types:", "buildability classification:"]
        if any(ev.excerpt.lower().startswith(p) for p in forbidden_prefixes):
            provenance_failures.append(f"{ev.id} ({ev.claim}): Generated meta-summary string stored as source evidence: '{ev.excerpt}'")

    checks["1_evidence_provenance"] = {
        "passed": len(provenance_failures) == 0,
        "evidence_count": len(record.evidence),
        "failures": provenance_failures
    }
    if len(provenance_failures) > 0:
        all_passed = False

    # 2. Auth Research Consistency
    auth_claims = [e for e in record.evidence if "auth" in e.claim.lower()]
    auth_valid = len(auth_claims) > 0 and record.auth_methods and "unknown" not in [m.value for m in record.auth_methods]
    checks["2_auth_research"] = {
        "passed": auth_valid,
        "auth_methods": [m.value for m in record.auth_methods]
    }
    if not auth_valid:
        all_passed = False

    # 3. Access Model Consistency
    access_claims = [e for e in record.evidence if "access" in e.claim.lower()]
    access_valid = len(access_claims) > 0 and record.access_model.value != "unknown"
    checks["3_access_model"] = {
        "passed": access_valid,
        "access_model": record.access_model.value
    }
    if not access_valid:
        all_passed = False

    # 4. API Surface Consistency
    api_claims = [e for e in record.evidence if "api" in e.claim.lower()]
    api_valid = len(api_claims) > 0 and record.api_types and "unknown" not in [t.value for t in record.api_types]
    checks["4_api_surface"] = {
        "passed": api_valid,
        "api_types": [t.value for t in record.api_types],
        "api_breadth": record.api_breadth.value
    }
    if not api_valid:
        all_passed = False

    # 5. MCP Classification
    mcp_valid = hasattr(record, "official_mcp") and hasattr(record, "community_mcp") and hasattr(record, "composio_mcp")
    checks["5_mcp_dimensions"] = {
        "passed": mcp_valid,
        "mcp_status": record.mcp_status.value
    }
    if not mcp_valid:
        all_passed = False

    # 6. Source Tiering
    tier_failures = []
    for s in record.fetched_sources:
        if app_id in s.domain and s.source_tier not in [SourceTier.TIER_1_OFFICIAL_DOCS, SourceTier.TIER_2_HELP_PRICING]:
            tier_failures.append(f"Source {s.url} domain {s.domain} incorrectly classified as {s.source_tier}")

    checks["6_source_tiering"] = {
        "passed": len(tier_failures) == 0,
        "failures": tier_failures
    }
    if len(tier_failures) > 0:
        all_passed = False

    # 7. Buildability Invariants
    build_valid = True
    build_reason = "Valid buildability verdict"
    if "unknown" in [m.value for m in record.auth_methods] and record.buildability == Buildability.READY:
        build_valid = False
        build_reason = "Inconsistent: unknown_auth + READY"

    checks["7_buildability_invariants"] = {
        "passed": build_valid,
        "buildability": record.buildability.value,
        "reason": build_reason
    }
    if not build_valid:
        all_passed = False

    # 8. Confidence Components
    comp_keys = {"source_authority", "evidence_completeness", "evidence_relevance", "cross_source_agreement", "schema_validity", "verification"}
    conf_valid = record.confidence_components and comp_keys.issubset(set(record.confidence_components.keys()))
    checks["8_confidence_components"] = {
        "passed": bool(conf_valid),
        "confidence": record.confidence
    }
    if not conf_valid:
        all_passed = False

    # 9. First-Pass vs Verified
    first_pass_valid = record.first_pass_record is not None and record.verified_record is not None
    checks["9_first_pass_vs_verified"] = {
        "passed": bool(first_pass_valid)
    }
    if not first_pass_valid:
        all_passed = False

    # 10. Self-Auditing
    audit_valid = record.app_id == app_id and len(record.evidence) > 0 and record.readiness_score > 0
    checks["10_self_auditing"] = {
        "passed": audit_valid
    }
    if not audit_valid:
        all_passed = False

    # 11. Claim Relevance
    relevance_failures = []
    for ev in record.evidence:
        sa = getattr(ev, "support_assessment", None)
        if not sa:
            relevance_failures.append(f"{ev.id} ({ev.claim}): Missing support_assessment object.")
        elif not getattr(sa, "supported", True):
            relevance_failures.append(f"{ev.id} ({ev.claim}): Unsupported excerpt.")

    checks["11_claim_relevance"] = {
        "passed": len(relevance_failures) == 0,
        "failures": relevance_failures
    }
    if len(relevance_failures) > 0:
        all_passed = False

    # 12. Verification Alignment
    verif_status_val = record.verification_status.value if hasattr(record.verification_status, "value") else str(record.verification_status)
    status_aligned = verif_status_val in ["machine_verified", "human_verified", "verified", "needs_review"]
    checks["12_verification_alignment"] = {
        "passed": status_aligned,
        "verification_status": verif_status_val
    }
    if not status_aligned:
        all_passed = False

    return all_passed, record, checks

def validate_golden_record():
    print("=== STARTING 5-APP BENCHMARK AUTOMATED VALIDATION ===")
    target_apps = ["hubspot", "salesforce", "slack", "twenty", "stripe"]
    
    overall_passed = True
    summary_report = []

    for app_id in target_apps:
        passed, record_or_err, checks = validate_app_record(app_id)
        if passed:
            print(f"  ✓ [{app_id.upper()}] ALL 12 VALIDATION RULES PASSED!")
            summary_report.append({"app_id": app_id, "status": "PASS", "checks": checks})
        else:
            print(f"  ✗ [{app_id.upper()}] VALIDATION FAILED: {record_or_err if isinstance(record_or_err, str) else 'Rule check failures'}")
            overall_passed = False
            summary_report.append({"app_id": app_id, "status": "FAIL", "error": str(record_or_err), "checks": checks})

    print(f"\nOVERALL 5-APP BENCHMARK VALIDATION RESULT: {'PASS' if overall_passed else 'FAIL'}")
    return 0 if overall_passed else 1

if __name__ == "__main__":
    ret = validate_golden_record()
    sys.exit(ret)
