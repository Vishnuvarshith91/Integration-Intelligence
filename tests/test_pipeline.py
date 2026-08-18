import unittest
import os
from unittest.mock import patch
from src.pipeline.runner import PipelineRunner
from src.models.source import FetchedSource
from src.models.enums import SourceTier

class TestPipeline(unittest.TestCase):
    @patch("src.tools.discovery.SourceDiscoveryEngine.discover_and_fetch_sources")
    @patch("src.runtime.execution_gate.ExecutionGate.enforce_live_gate")
    @patch("src.llm.provider.LLMProvider.extract_evidence")
    @patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-key"})
    def test_single_app_pipeline(self, mock_extract, mock_gate, mock_discover):
        mock_discover.return_value = [
            FetchedSource(
                url="https://developers.hubspot.com/docs/api/overview",
                canonical_url="https://developers.hubspot.com/docs/api/overview",
                domain="developers.hubspot.com",
                http_status=200,
                retrieved_at="2026-08-18T11:13:00Z",
                content_hash="abc123hash",
                source_type="official_docs",
                source_tier=SourceTier.TIER_1_OFFICIAL_DOCS,
                discovered_by="search",
                fetch_method="httpx",
                status="FETCHED",
                content="HubSpot developer documentation text."
            )
        ]
        mock_extract.return_value = {
            "auth_methods": ["OAuth2"],
            "access_model": "self_serve_free",
            "api_types": ["rest"],
            "api_breadth": "broad",
            "buildability": "ready",
            "excerpt": "HubSpot developer documentation excerpt."
        }
        runner = PipelineRunner()
        record = runner.run_single("HubSpot")
        self.assertEqual(record.app_id, "hubspot")
        self.assertEqual(record.app_name, "HubSpot")
        self.assertGreater(len(record.evidence), 0)
        self.assertGreater(len(record.fetched_sources), 0)
        self.assertGreater(record.confidence, 0.0)
        self.assertGreater(record.readiness_score, 0.0)
