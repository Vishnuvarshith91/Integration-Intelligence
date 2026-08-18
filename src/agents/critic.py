from typing import List, Tuple, Optional
from src.models.app import AppResearch
from src.models.verification import Contradiction
from src.models.enums import SourceTier

class CriticAgent:
    """Analyzes intermediate research records for weak evidence, unsupported claims, and contradictions."""

    def analyze_contradictions(self, record: AppResearch) -> List[Contradiction]:
        contradictions, _, _ = self.analyze(record)
        return contradictions

    def analyze(self, record: AppResearch) -> Tuple[List[Contradiction], List[str], bool]:
        contradictions: List[Contradiction] = []
        weak_claims: List[str] = []
        needs_targeted_research = False

        # 1. Check for missing/low-tier evidence
        if not record.evidence:
            weak_claims.append("Record has no supporting evidence snippets.")
            needs_targeted_research = True
        else:
            tier1_count = sum(1 for e in record.evidence if e.source_type == SourceTier.TIER_1_OFFICIAL_DOCS)
            if tier1_count == 0:
                weak_claims.append("Record relies entirely on Tier 3/4 non-authoritative evidence.")
                needs_targeted_research = True

        # 2. Check for auth contradiction (OAuth2 vs legacy API key or username/password)
        claims_text = " ".join(e.excerpt for e in record.evidence).lower()
        if "oauth" in claims_text and ("basic auth" in claims_text or "legacy" in claims_text):
            contradictions.append(Contradiction(
                field="auth_methods",
                claim_a="OAuth2",
                source_a=record.website,
                claim_b="Basic / Legacy Auth",
                source_b=record.website,
                resolution_notes="Modern REST API requires OAuth2; legacy API supports API key / Basic auth."
            ))

        # 3. Check for access model contradiction (free trial vs paid required)
        if "free trial" in claims_text and "credit card required" in claims_text:
            contradictions.append(Contradiction(
                field="access_model",
                claim_a="self_serve_trial",
                source_a=record.website,
                claim_b="paid_required",
                source_b=record.website,
                resolution_notes="Trial requires paid credit card verification prior to credential issuance."
            ))

        # 4. Check confidence threshold
        if record.confidence < 0.75:
            needs_targeted_research = True

        return contradictions, weak_claims, needs_targeted_research
