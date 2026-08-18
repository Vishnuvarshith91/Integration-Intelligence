import unittest
from src.models import (
    AppResearch, Evidence, AuthMethod, AccessModel,
    APIType, APIBreadth, MCPStatus, Buildability, SourceTier
)
from src.scoring import ConfidenceEngine, ReadinessScoreEngine

class TestScoring(unittest.TestCase):
    def test_confidence_engine(self):
        engine = ConfidenceEngine()
        record = AppResearch(
            app_id="hubspot",
            app_name="HubSpot",
            category="CRM and Sales",
            auth_methods=[AuthMethod.OAUTH2],
            access_model=AccessModel.SELF_SERVE_FREE,
            buildability=Buildability.READY,
            evidence=[
                Evidence(
                    claim="AuthMethod",
                    value="OAuth2",
                    url="https://developers.hubspot.com",
                    source_type=SourceTier.TIER_1_OFFICIAL_DOCS,
                    excerpt="HubSpot uses OAuth2."
                ),
                Evidence(
                    claim="AccessModel",
                    value="self_serve_free",
                    url="https://developers.hubspot.com",
                    source_type=SourceTier.TIER_1_OFFICIAL_DOCS,
                    excerpt="Create a free developer account."
                ),
                Evidence(
                    claim="APISurface",
                    value="REST (broad)",
                    url="https://developers.hubspot.com",
                    source_type=SourceTier.TIER_1_OFFICIAL_DOCS,
                    excerpt="REST endpoints for CRM objects."
                ),
                Evidence(
                    claim="Buildability",
                    value="ready",
                    url="https://developers.hubspot.com",
                    source_type=SourceTier.TIER_1_OFFICIAL_DOCS,
                    excerpt="Integration is fully buildable."
                )
            ]
        )

        conf = engine.calculate_confidence(record)
        self.assertGreaterEqual(conf, 0.90)

    def test_readiness_score_engine(self):
        readiness_engine = ReadinessScoreEngine()
        record = AppResearch(
            app_id="hubspot",
            app_name="HubSpot",
            category="CRM and Sales",
            auth_methods=[AuthMethod.OAUTH2],
            access_model=AccessModel.SELF_SERVE_FREE,
            api_types=[APIType.REST],
            api_breadth=APIBreadth.BROAD,
            mcp_status=MCPStatus.THIRD_PARTY,
            buildability=Buildability.READY,
            evidence=[
                Evidence(
                    claim="Auth",
                    value="OAuth2",
                    url="https://developers.hubspot.com",
                    source_type=SourceTier.TIER_1_OFFICIAL_DOCS,
                    excerpt="OAuth2"
                )
            ]
        )
        score = readiness_engine.calculate_readiness(record)
        self.assertGreaterEqual(score, 70.0)
