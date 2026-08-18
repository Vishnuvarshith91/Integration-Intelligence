from typing import List, Tuple, Dict, Any
from src.models.app import AppResearch
from src.models.enums import Buildability, AuthMethod, AccessModel, APIType, APIBreadth

class BuildabilityEngine:
    """Derives buildability verdict strictly from verified atomic facts and evidence claims."""

    def derive_buildability(self, record: AppResearch) -> Tuple[Buildability, List[str], List[str], List[str]]:
        """Derive buildability verdict, returning: (verdict, derived_from_claims, blocking_factors, supporting_evidence_ids)"""
        derived_claims = []
        blocking_factors = []
        supporting_evidence_ids = []

        # 1. Evaluate Auth Fact
        has_known_auth = len(record.auth_methods) > 0 and AuthMethod.UNKNOWN not in record.auth_methods
        if has_known_auth:
            derived_claims.append(f"auth_known: {', '.join(m.value for m in record.auth_methods)}")
            auth_evs = [e.id for e in record.evidence if "auth" in e.claim.lower()]
            supporting_evidence_ids.extend(auth_evs)
        else:
            blocking_factors.append("auth_unknown: Authentication mechanism is unverified")

        # 2. Evaluate Credential Access Fact
        has_credential_access = record.developer_self_serve or record.developer_trial or record.product_free or record.access_model in [AccessModel.SELF_SERVE_FREE, AccessModel.SELF_SERVE_TRIAL]
        if has_credential_access:
            derived_claims.append(f"credential_access: {record.access_model.value}")
            access_evs = [e.id for e in record.evidence if "access" in e.claim.lower()]
            supporting_evidence_ids.extend(access_evs)
        else:
            if record.paid_required:
                blocking_factors.append("paid_required: Developer access requires paid subscription")
            elif record.contact_sales_required:
                blocking_factors.append("contact_sales_required: Credentials require sales team contact")
            elif record.partner_required:
                blocking_factors.append("partner_required: Credentials require formal partner program")
            elif record.admin_required:
                blocking_factors.append("admin_required: Credentials require enterprise admin approval")

        # 3. Evaluate Usable API Surface Fact
        has_usable_api = len(record.api_types) > 0 and APIType.UNKNOWN not in record.api_types
        if has_usable_api:
            derived_claims.append(f"usable_api: {', '.join(t.value for t in record.api_types)} ({record.api_breadth.value})")
            api_evs = [e.id for e in record.evidence if "api" in e.claim.lower()]
            supporting_evidence_ids.extend(api_evs)
        else:
            blocking_factors.append("usable_api_unknown: API surface type is unknown or unverified")

        # 4. Check for explicit blocker string
        if record.blocker:
            blocking_factors.append(f"explicit_blocker: {record.blocker}")

        # 5. Deterministic Invariant Derivation Rules
        if not has_usable_api and len(blocking_factors) > 0 and "usable_api_unknown" in blocking_factors:
            verdict = Buildability.BLOCKED
        elif not has_known_auth and not has_credential_access:
            verdict = Buildability.NEEDS_HUMAN
        elif has_usable_api and has_known_auth and has_credential_access and len(blocking_factors) == 0:
            verdict = Buildability.READY
        elif has_usable_api and has_known_auth and (record.paid_required or record.admin_required or record.partner_required):
            verdict = Buildability.READY_WITH_CONSTRAINTS
        elif has_usable_api and (has_known_auth or has_credential_access):
            verdict = Buildability.PARTIALLY_BUILDABLE
        else:
            verdict = Buildability.NEEDS_HUMAN

        # Remove duplicate IDs
        supporting_evidence_ids = list(dict.fromkeys(supporting_evidence_ids))

        return verdict, derived_claims, blocking_factors, supporting_evidence_ids
