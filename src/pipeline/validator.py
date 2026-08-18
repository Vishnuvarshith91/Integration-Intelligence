from typing import List, Tuple, Dict
from src.models.app import AppResearch
from src.models.evidence import Evidence
from src.models.source import FetchedSource
from src.models.enums import Buildability, AccessModel, MCPStatus, SourceTier, AuthMethod, APIBreadth, APIType, VerificationStatus

class DeterministicValidator:
    """Enforces strict evidence provenance, verbatim excerpt matching, substantive claim relevance, and dependency-aware verification rules."""

    def validate_verbatim_evidence(self, record: AppResearch) -> List[str]:
        """Validate every Evidence record against fetched sources content.
        Enforces that excerpt exists verbatim in source content, calculates offsets,
        and verifies that support_assessment.supported == True.
        """
        valid_evidence: List[Evidence] = []
        rejected_reasons: List[str] = []

        source_map: Dict[str, FetchedSource] = {}
        for src in record.fetched_sources:
            if src.url:
                source_map[src.url] = src
            if src.canonical_url:
                source_map[src.canonical_url] = src
            if src.content_hash:
                source_map[src.content_hash] = src

        for ev in record.evidence:
            if not ev.excerpt or len(ev.excerpt.strip()) < 10:
                rejected_reasons.append(f"Rejected evidence {ev.id}: excerpt is empty or under 10 chars.")
                continue

            # Substantive claim relevance check
            sa = getattr(ev, "support_assessment", None)
            if sa and not getattr(sa, "supported", True):
                rejected_reasons.append(
                    f"Rejected evidence {ev.id} ({ev.claim}): Excerpt is non-relevant or weak ({getattr(sa, 'reasoning', 'Unsupported')})."
                )
                continue

            matched_source = source_map.get(ev.url) or source_map.get(ev.source_url) or source_map.get(ev.content_hash)
            
            if not matched_source and record.fetched_sources:
                for src in record.fetched_sources:
                    if ev.excerpt in src.content:
                        matched_source = src
                        break

            if not matched_source or not matched_source.content:
                rejected_reasons.append(f"Rejected evidence {ev.id}: no fetched source text found for URL {ev.url}.")
                continue

            # Verbatim string search in source content
            pos = matched_source.content.find(ev.excerpt)
            if pos == -1:
                norm_excerpt = " ".join(ev.excerpt.split())
                norm_content = " ".join(matched_source.content.split())
                pos = norm_content.find(norm_excerpt)

            if pos != -1:
                ev.excerpt_start_offset = pos
                ev.excerpt_end_offset = pos + len(ev.excerpt)
                ev.source_content_hash = matched_source.content_hash
                ev.http_status = matched_source.http_status
                ev.source_tier = matched_source.source_tier
                ev.retrieval_timestamp = matched_source.retrieved_at
                ev.retrieval_method = matched_source.fetch_method
                valid_evidence.append(ev)
            else:
                rejected_reasons.append(
                    f"Rejected evidence {ev.id} ({ev.claim}): excerpt '{ev.excerpt[:40]}...' does not exist verbatim in source content hash {matched_source.content_hash[:8]}."
                )

        record.evidence = valid_evidence
        return rejected_reasons

    def validate(self, record: AppResearch) -> Tuple[bool, List[str], List[str]]:
        passed_rules = []
        failed_rules = []

        # 1. Verbatim Evidence & Substantive Relevance Check
        rejected = self.validate_verbatim_evidence(record)
        if rejected:
            failed_rules.extend(rejected)
        else:
            passed_rules.append("Evidence Provenance & Relevance: All evidence records matched verbatim source text and substantive claim relevance.")

        # 2. Invariant Rule: unknown_auth + READY -> REJECT
        if AuthMethod.UNKNOWN in record.auth_methods and record.buildability == Buildability.READY:
            failed_rules.append("Rule A: Inconsistent state (unknown_auth + READY). Buildability cannot be READY without verified auth mechanism.")
            record.buildability = Buildability.PARTIALLY_BUILDABLE

        # 3. Invariant Rule: unknown_api_type + BROAD -> REJECT
        if APIType.UNKNOWN in record.api_types and record.api_breadth == APIBreadth.BROAD:
            failed_rules.append("Rule B: Inconsistent state (unknown_api_type + BROAD). API breadth cannot be BROAD when API type is UNKNOWN.")
            record.api_breadth = APIBreadth.UNCLEAR

        # 4. Invariant Rule: READY verdict requires Tier 1/2 evidence for Auth and API
        if record.buildability == Buildability.READY:
            has_tier1_auth = any(
                e.source_tier in [SourceTier.TIER_1_OFFICIAL_DOCS, SourceTier.TIER_2_HELP_PRICING]
                and "auth" in e.claim.lower() for e in record.evidence
            )
            has_tier1_api = any(
                e.source_tier in [SourceTier.TIER_1_OFFICIAL_DOCS, SourceTier.TIER_2_HELP_PRICING]
                and "api" in e.claim.lower() for e in record.evidence
            )
            if has_tier1_auth and has_tier1_api:
                passed_rules.append("Rule 1: READY verdict supported by authoritative Auth & API evidence.")
            else:
                failed_rules.append("Rule 1: READY verdict lacks Tier 1/2 Auth or API evidence.")
                record.buildability = Buildability.PARTIALLY_BUILDABLE

        # 5. Invariant Rule: Official MCP claim requires Tier 1 MCP evidence
        if record.mcp_status == MCPStatus.OFFICIAL:
            has_official_mcp_evidence = any(
                e.source_tier == SourceTier.TIER_1_OFFICIAL_DOCS and "mcp" in e.claim.lower()
                for e in record.evidence
            )
            if has_official_mcp_evidence:
                passed_rules.append("Rule 2: Official MCP claim supported by Tier 1 evidence.")
            else:
                failed_rules.append("Rule 2: Official MCP claim lacks Tier 1 documentation evidence.")
                record.mcp_status = MCPStatus.THIRD_PARTY if record.community_mcp else MCPStatus.NONE_FOUND

        # 6. Invariant Rule: Self-serve claim requires direct credential access evidence
        if record.access_model in [AccessModel.SELF_SERVE_FREE, AccessModel.SELF_SERVE_TRIAL]:
            has_access_evidence = any("access" in e.claim.lower() or "free" in e.value.lower() or "self" in e.value.lower() for e in record.evidence)
            if has_access_evidence:
                passed_rules.append("Rule 3: Self-serve access claim backed by onboarding evidence.")
            else:
                failed_rules.append("Rule 3: Self-serve access claim lacks credential acquisition evidence.")

        is_valid = len(failed_rules) == 0
        return is_valid, passed_rules, failed_rules
