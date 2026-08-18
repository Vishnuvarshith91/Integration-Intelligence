import unittest
from src.models import (
    AppResearch, Evidence, AuthMethod, AccessModel,
    APIType, APIBreadth, MCPStatus, Buildability, VerificationStatus, SourceTier
)

class TestSchemas(unittest.TestCase):
    def test_app_research_defaults(self):
        record = AppResearch(
            app_id="test_app",
            app_name="Test App",
            category="CRM"
        )
        self.assertEqual(record.app_id, "test_app")
        self.assertEqual(record.auth_methods, [AuthMethod.UNKNOWN])
        self.assertEqual(record.access_model, AccessModel.UNKNOWN)
        self.assertEqual(record.buildability, Buildability.UNKNOWN)
        self.assertEqual(record.verification_status, VerificationStatus.PENDING)

    def test_evidence_model(self):
        ev = Evidence(
            claim="AuthMethod",
            value="OAuth2",
            url="https://developer.example.com",
            source_type=SourceTier.TIER_1_OFFICIAL_DOCS,
            excerpt="Example API supports OAuth2 authentication."
        )
        self.assertEqual(ev.claim, "AuthMethod")
        self.assertEqual(ev.source_type, SourceTier.TIER_1_OFFICIAL_DOCS)
        self.assertEqual(ev.relevance_score, 1.0)
