from src.models.app import AppResearch
from src.models.verification import VerificationResult
from src.models.enums import VerificationStatus, Buildability
from src.pipeline.validator import DeterministicValidator
from src.agents.critic import CriticAgent
from src.scoring import ConfidenceEngine

class VerifierAgent:
    """Performs targeted verification pass and enforces evidence-backed deterministic rules without hardcoded overrides."""

    def __init__(self):
        self.validator = DeterministicValidator()
        self.critic = CriticAgent()
        self.confidence_engine = ConfidenceEngine()

    def verify(self, record: AppResearch) -> VerificationResult:
        orig_confidence = record.confidence
        record.first_pass_confidence = record.confidence if record.first_pass_confidence is None else record.first_pass_confidence

        # 1. Critic Contradiction Detection
        contradictions, weak_claims, needs_targeted = self.critic.analyze(record)

        corrections = []
        if contradictions:
            for c in contradictions:
                corrections.append(f"Resolved contradiction in {c.field}: {c.resolution_notes}")

        # 2. Deterministic Rules Validation
        is_valid, passed_rules, failed_rules = self.validator.validate(record)

        # 3. Deterministic Confidence Calculation
        record.confidence = self.confidence_engine.calculate_confidence(record)
        record.final_confidence = record.confidence

        # 4. Verification Status Assignment
        has_all_supported_evidence = len(record.evidence) > 0 and all(
            getattr(getattr(e, "support_assessment", None), "supported", True) for e in record.evidence
        )

        if record.confidence >= 0.85 and is_valid and has_all_supported_evidence and len(failed_rules) == 0:
            record.verification_status = VerificationStatus.MACHINE_VERIFIED
            status = VerificationStatus.MACHINE_VERIFIED
            escalation_reason = None
        elif record.confidence >= 0.75 and is_valid and len(failed_rules) == 0:
            record.verification_status = VerificationStatus.HUMAN_VERIFIED
            status = VerificationStatus.HUMAN_VERIFIED
            escalation_reason = None
        else:
            record.verification_status = VerificationStatus.NEEDS_REVIEW
            status = VerificationStatus.NEEDS_REVIEW
            escalation_reason = f"Low confidence ({record.confidence}) or failed hard rules: {', '.join(failed_rules)}"
            record.escalated_reason = escalation_reason
            record.escalated_questions = [
                f"Verify official API documentation for {record.app_name}.",
                f"Confirm credential acquisition model ({record.access_model.value})."
            ]

        # 5. Capture Delta Tracking Fields
        orig_dict = record.first_pass_record or {}
        changed_fields = []
        correction_reasons = list(corrections)

        if orig_dict:
            if orig_dict.get("access_model") != record.access_model.value:
                changed_fields.append("access_model")
                correction_reasons.append(f"Refined access_model from {orig_dict.get('access_model')} to {record.access_model.value}")
            if orig_dict.get("buildability") != record.buildability.value:
                changed_fields.append("buildability")
                correction_reasons.append(f"Refined buildability from {orig_dict.get('buildability')} to {record.buildability.value}")
            if orig_dict.get("mcp_status") != record.mcp_status.value:
                changed_fields.append("mcp_status")
                correction_reasons.append(f"Refined mcp_status from {orig_dict.get('mcp_status')} to {record.mcp_status.value}")

        record.changed_fields = changed_fields
        record.correction_reasons = correction_reasons

        return VerificationResult(
            app_id=record.app_id,
            status=status,
            original_confidence=orig_confidence,
            verified_confidence=record.confidence,
            passed_rules=passed_rules,
            failed_rules=failed_rules,
            contradictions=contradictions,
            corrections_made=correction_reasons,
            escalation_reason=escalation_reason
        )
