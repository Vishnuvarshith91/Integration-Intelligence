import unittest
from src.models import AppResearch, Evidence, Buildability, SourceTier
from src.pipeline.validator import DeterministicValidator

class TestValidator(unittest.TestCase):
    def test_deterministic_validator_ready_rule(self):
        validator = DeterministicValidator()
        
        # Invalid READY record without Tier 1 Auth evidence
        invalid_record = AppResearch(
            app_id="bad_app",
            app_name="Bad App",
            category="CRM",
            buildability=Buildability.READY,
            evidence=[]
        )
        is_valid, passed, failed = validator.validate(invalid_record)
        self.assertFalse(is_valid)
        self.assertGreater(len(failed), 0)

        # Valid READY record with Tier 1 Auth & API evidence
        valid_record = AppResearch(
            app_id="good_app",
            app_name="Good App",
            category="CRM",
            buildability=Buildability.READY,
            evidence=[
                Evidence(
                    claim="AuthMethod",
                    value="OAuth2",
                    url="https://developer.goodapp.com",
                    source_type=SourceTier.TIER_1_OFFICIAL_DOCS,
                    excerpt="OAuth2 supported."
                ),
                Evidence(
                    claim="APISurface",
                    value="REST",
                    url="https://developer.goodapp.com",
                    source_type=SourceTier.TIER_1_OFFICIAL_DOCS,
                    excerpt="REST API supported."
                )
            ]
        )
        is_valid_g, passed_g, failed_g = validator.validate(valid_record)
        self.assertTrue(is_valid_g)
