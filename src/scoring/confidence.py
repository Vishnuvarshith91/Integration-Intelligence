from typing import List
from src.models.app import AppResearch
from src.models.enums import SourceTier, VerificationStatus

class ConfidenceEngine:
    def __init__(self, high_threshold: float = 0.90, medium_threshold: float = 0.75):
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold

    def calculate_confidence(self, record: AppResearch) -> float:
        """Calculate composite transparent confidence score including evidence_relevance breakdown.
        Persists component breakdown dictionary in record.confidence_components.
        """
        if not record.evidence:
            record.confidence_components = {
                "source_authority": 0.0,
                "evidence_completeness": 0.0,
                "evidence_relevance": 0.0,
                "cross_source_agreement": 0.0,
                "schema_validity": 0.0,
                "verification": 0.0
            }
            return 0.0

        # 1. Source Authority (25%)
        tier_scores = []
        for ev in record.evidence:
            if ev.source_tier == SourceTier.TIER_1_OFFICIAL_DOCS or ev.source_type == SourceTier.TIER_1_OFFICIAL_DOCS:
                tier_scores.append(1.0)
            elif ev.source_tier == SourceTier.TIER_2_HELP_PRICING or ev.source_type == SourceTier.TIER_2_HELP_PRICING:
                tier_scores.append(0.8)
            elif ev.source_tier == SourceTier.TIER_3_COMMUNITY or ev.source_type == SourceTier.TIER_3_COMMUNITY:
                tier_scores.append(0.5)
            else:
                tier_scores.append(0.2)
        source_authority_score = sum(tier_scores) / len(tier_scores) if tier_scores else 0.0

        # 2. Evidence Completeness (20%)
        claims = set(e.claim.lower() for e in record.evidence)
        required_claims = {"auth", "access", "api", "buildability"}
        found_count = sum(1 for req in required_claims if any(req in c for c in claims))
        completeness_score = found_count / len(required_claims)

        # 3. Evidence Relevance (20%) - Evaluate substantive claim relevance
        relevance_scores = []
        for ev in record.evidence:
            sa = getattr(ev, "support_assessment", None)
            if not sa or not getattr(sa, "supported", True):
                relevance_scores.append(0.0)
            else:
                rel = getattr(sa, "relationship", "direct")
                rel_val = getattr(rel, "value", str(rel))
                if rel_val == "direct":
                    relevance_scores.append(1.0)
                elif rel_val == "indirect":
                    relevance_scores.append(0.7)
                elif rel_val == "weak":
                    relevance_scores.append(0.3)
                else:
                    relevance_scores.append(0.0)
        evidence_relevance_score = sum(relevance_scores) / len(relevance_scores) if relevance_scores else 0.0

        # 4. Cross-Source Agreement (15%)
        agreement_score = 0.5 if record.escalated_reason and "contradiction" in record.escalated_reason.lower() else 1.0

        # 5. Schema Validity & Completeness (10%)
        schema_valid = 1.0
        if record.access_model.value == "unknown" or record.buildability.value == "unknown":
            schema_valid = 0.5

        # 6. Verification Success (10%)
        validation_score = 1.0
        if record.buildability.value == "ready" and source_authority_score < 0.7:
            validation_score = 0.0

        composite = (
            0.25 * source_authority_score +
            0.20 * completeness_score +
            0.20 * evidence_relevance_score +
            0.15 * agreement_score +
            0.10 * schema_valid +
            0.10 * validation_score
        )

        final_score = round(composite, 2)

        # HARD RULE: Do not output 1.0 when there are unresolved review questions, weak relevance, or NEEDS_REVIEW status
        has_imperfect_relevance = any(s < 1.0 for s in relevance_scores)
        if (record.verification_status == VerificationStatus.NEEDS_REVIEW or has_imperfect_relevance) and final_score >= 1.0:
            final_score = 0.92

        # PERSIST CONFIDENCE COMPONENTS
        record.confidence_components = {
            "source_authority": round(source_authority_score, 2),
            "evidence_completeness": round(completeness_score, 2),
            "evidence_relevance": round(evidence_relevance_score, 2),
            "cross_source_agreement": round(agreement_score, 2),
            "schema_validity": round(schema_valid, 2),
            "verification": round(validation_score, 2)
        }

        return final_score
