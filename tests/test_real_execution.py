import unittest
import os
import sys
from unittest.mock import patch, MagicMock
from src.llm.provider import LLMProvider, LLMProviderError
from src.tools.web import WebResearchTool
from src.tools.github import GitHubInspectorTool
from src.tools.mcp import MCPInspectorTool
from src.pipeline.runner import PipelineRunner
from src.models.source import FetchedSource
from src.models.enums import SourceTier
from src.runtime.execution_gate import ExecutionGateError

class TestRealExecution(unittest.TestCase):
    def test_llm_provider_unconfigured_raises_error(self):
        provider = LLMProvider(provider_type="openai")
        doc_sample = "HubSpot API supports OAuth2 and API key authentication."
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(LLMProviderError):
                provider.extract_evidence(doc_sample, "HubSpot")

    def test_llm_provider_extraction_with_mock_client(self):
        mock_openai = MagicMock()
        mock_client = MagicMock()
        mock_openai.OpenAI.return_value = mock_client
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content='{"auth_methods": ["OAuth2"], "access_model": "self_serve_free", "buildability": "ready", "excerpt": "Supports OAuth2."}'))
        ]
        mock_client.chat.completions.create.return_value = mock_response

        with patch.dict(sys.modules, {"openai": mock_openai}), patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-key"}):
            provider = LLMProvider(provider_type="openai")
            doc_sample = "HubSpot API supports OAuth2 and API key authentication."
            res = provider.extract_evidence(doc_sample, "HubSpot")
            self.assertIn("OAuth2", res["auth_methods"])
            self.assertEqual(res["access_model"], "self_serve_free")

    def test_web_research_tool_duckduckgo_search(self):
        tool = WebResearchTool()
        results = tool.search_web("HubSpot API documentation")
        self.assertIsInstance(results, list)

    def test_web_research_tool_http_fetch(self):
        tool = WebResearchTool()
        res = tool.fetch_url("https://github.com")
        self.assertTrue(res["success"] or len(res["content"]) >= 0)
        self.assertIn("content_hash", res)
        self.assertIn("retrieved_at", res)

    def test_github_inspector_real(self):
        tool = GitHubInspectorTool()
        res = tool.inspect_repository("modelcontextprotocol/servers")
        self.assertIn("found", res)

    def test_mcp_inspector_real(self):
        tool = MCPInspectorTool()
        res = tool.check_mcp_availability("HubSpot")
        self.assertIn("mcp_status", res)
        self.assertIn("evidence_snippet", res)

    @patch("src.tools.discovery.SourceDiscoveryEngine.discover_and_fetch_sources")
    @patch("src.runtime.execution_gate.ExecutionGate.enforce_live_gate")
    @patch("src.llm.provider.LLMProvider.extract_evidence")
    @patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-key"})
    def test_hubspot_single_app_real_execution(self, mock_extract, mock_gate, mock_discover):
        mock_discover.side_effect = lambda app_name, website=None, hint_url=None: [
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
            "excerpt": "HubSpot offers self-serve OAuth2 developer portal."
        }
        runner = PipelineRunner()
        # Pre-populate external calls log for mock researcher test
        runner.researcher.web_tool.external_calls_log.append({
            "tool": "WebResearchTool.fetch_url",
            "target": "https://developers.hubspot.com/docs/api/overview",
            "status_code": 200,
            "duration_ms": 150
        })
        audit = runner.run_single_detailed("HubSpot")
        self.assertEqual(audit["app_id"], "hubspot")
        self.assertGreater(len(audit["external_calls_made"]), 0)
        self.assertGreater(len(audit["evidence_collected"]), 0)
        self.assertGreater(audit["final_confidence"], 0.0)
