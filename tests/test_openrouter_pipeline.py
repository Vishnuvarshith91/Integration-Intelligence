import unittest
import os
import sys
from unittest.mock import patch, MagicMock

from src.llm.provider import LLMProvider, LLMProviderError
from src.runtime.execution_gate import ExecutionGate, ExecutionGateError
from src.tools.mcp import MCPInspectorTool
from src.tools.web import WebResearchTool
from src.pipeline.runner import PipelineRunner
from src.models.evidence import Evidence
from src.models.source import FetchedSource
from src.models.enums import SourceTier, AuthMethod, AccessModel, APIType, APIBreadth, MCPStatus, Buildability, VerificationStatus

class TestOpenRouterPipeline(unittest.TestCase):
    def test_openrouter_provider_unconfigured_key_raises_error(self):
        provider = LLMProvider(provider_type="openrouter")
        sample_doc = "HubSpot developer documentation text sample for live test. This documentation snippet has more than 50 characters."
        with patch.dict(os.environ, {"LLM_PROVIDER": "openrouter"}, clear=True):
            with self.assertRaises(LLMProviderError) as ctx:
                provider.extract_evidence(sample_doc, "HubSpot")
            self.assertIn("OPENROUTER_API_KEY", str(ctx.exception))

    def test_openrouter_provider_extraction_mock_client(self):
        mock_openai = MagicMock()
        mock_client = MagicMock()
        mock_openai.OpenAI.return_value = mock_client
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content='{"auth_methods": ["OAuth2"], "access_model": "self_serve_free", "buildability": "ready", "excerpt": "Supports OAuth2."}'))
        ]
        mock_client.chat.completions.create.return_value = mock_response

        sample_doc = "HubSpot developer documentation text sample for live test. This documentation snippet has more than 50 characters."
        with patch.dict(sys.modules, {"openai": mock_openai}), patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-or-v1-test-key", "LLM_PROVIDER": "openrouter"}):
            provider = LLMProvider(provider_type="openrouter", model="openrouter/free")
            res = provider.extract_evidence(sample_doc, "HubSpot")
            self.assertIn("OAuth2", res["auth_methods"])
            self.assertEqual(res["_llm_provider"], "openrouter")
            self.assertEqual(res["_llm_model"], "openrouter/free")

    def test_execution_gate_openrouter_unconfigured(self):
        gate = ExecutionGate()
        with patch.dict(os.environ, {"LLM_PROVIDER": "openrouter"}, clear=True):
            status, details = gate.test_llm()
            self.assertEqual(status.value, "NOT CONFIGURED")
            self.assertIn("OPENROUTER_API_KEY", details)

    def test_composio_mcp_inspector(self):
        tool = MCPInspectorTool()
        with patch.dict(os.environ, {"COMPOSIO_API_KEY": ""}):
            res = tool.check_mcp_availability("HubSpot")
            self.assertIn("mcp_status", res)
            self.assertIsNone(res.get("composio_metadata"))

    def test_pipeline_runner_creates_run_artifacts(self):
        mock_discover = MagicMock()
        mock_discover.return_value = [
            FetchedSource(
                url="https://developers.hubspot.com/docs/api/overview",
                canonical_url="https://developers.hubspot.com/docs/api/overview",
                domain="developers.hubspot.com",
                http_status=200,
                retrieved_at="2026-08-18T12:00:00Z",
                content_hash="hash123",
                source_type="official_docs",
                source_tier=SourceTier.TIER_1_OFFICIAL_DOCS,
                discovered_by="search",
                fetch_method="httpx",
                status="FETCHED",
                content="HubSpot developer portal supporting OAuth2 authentication."
            )
        ]

        mock_extract = MagicMock()
        mock_extract.return_value = {
            "auth_methods": ["OAuth2"],
            "access_model": "self_serve_free",
            "api_types": ["rest"],
            "api_breadth": "broad",
            "mcp_status": "no_mcp_found",
            "buildability": "ready",
            "excerpt": "HubSpot developer portal supporting OAuth2 authentication."
        }

        with patch("src.tools.discovery.SourceDiscoveryEngine.discover_and_fetch_sources", mock_discover), \
             patch("src.llm.provider.LLMProvider.extract_evidence", mock_extract), \
             patch("src.runtime.execution_gate.ExecutionGate.enforce_live_gate"), \
             patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-or-v1-test", "LLM_PROVIDER": "openrouter"}):

            runner = PipelineRunner()
            audit = runner.run_single_detailed("HubSpot")

            self.assertEqual(audit["app_id"], "hubspot")
            self.assertIn("run_id", audit)
            self.assertIn("run_dir", audit)
            self.assertTrue(os.path.exists(audit["run_dir"]))
            self.assertTrue(os.path.exists(os.path.join(audit["run_dir"], "manifest.json")))
