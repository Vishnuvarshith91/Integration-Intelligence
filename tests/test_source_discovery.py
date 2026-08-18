import unittest
from unittest.mock import MagicMock
from src.models.source import FetchedSource
from src.models.enums import SourceTier
from src.tools.discovery import SourceDiscoveryEngine

class TestSourceDiscoveryEngine(unittest.TestCase):
    def test_fetched_source_model_schema(self):
        source = FetchedSource(
            url="https://developers.hubspot.com/docs/api/overview",
            canonical_url="https://developers.hubspot.com/docs/api/overview",
            domain="developers.hubspot.com",
            http_status=200,
            retrieved_at="2026-08-18T11:13:00Z",
            content_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            source_type="official_docs",
            source_tier=SourceTier.TIER_1_OFFICIAL_DOCS,
            discovered_by="search: HubSpot official developer documentation",
            fetch_method="httpx",
            status="FETCHED",
            content="HubSpot API Documentation Content"
        )
        self.assertEqual(source.http_status, 200)
        self.assertEqual(source.status, "FETCHED")
        self.assertEqual(source.source_type, "official_docs")
        self.assertIn("HubSpot", source.content)

    def test_discovery_engine_fetches_and_validates_candidates(self):
        mock_web = MagicMock()
        mock_web.search_web.return_value = [
            {"url": "https://developers.hubspot.com/docs/api/overview", "title": "HubSpot API Overview"}
        ]
        mock_web.fetch_url.return_value = {
            "success": True,
            "canonical_url": "https://developers.hubspot.com/docs/api/overview",
            "domain": "developers.hubspot.com",
            "status_code": 200,
            "retrieved_at": "2026-08-18T11:13:00Z",
            "content_hash": "abcdef123456",
            "retrieval_method": "httpx",
            "content": "HubSpot API Overview Text Content"
        }
        mock_web.classify_source_tier.return_value = SourceTier.TIER_1_OFFICIAL_DOCS

        engine = SourceDiscoveryEngine(web_tool=mock_web)
        sources = engine.discover_and_fetch_sources(
            app_name="HubSpot",
            website="https://hubspot.com",
            hint_url="https://developers.hubspot.com/docs/api/overview"
        )

        self.assertGreater(len(sources), 0)
        fetched = [s for s in sources if s.status == "FETCHED"]
        self.assertGreater(len(fetched), 0)
        self.assertEqual(fetched[0].canonical_url, "https://developers.hubspot.com/docs/api/overview")

    def test_unreachable_candidate_marked_unavailable_without_guessing(self):
        mock_web = MagicMock()
        mock_web.search_web.return_value = [
            {"url": "https://invalid-doc-link.example.com/docs", "title": "Broken Doc Link"}
        ]
        mock_web.fetch_url.return_value = {
            "success": False,
            "status_code": 404,
            "retrieved_at": "2026-08-18T11:13:00Z",
            "content": ""
        }
        mock_web.extract_domain.return_value = "invalid-doc-link.example.com"
        mock_web.classify_source_tier.return_value = SourceTier.TIER_4_GENERAL_WEB

        engine = SourceDiscoveryEngine(web_tool=mock_web)
        sources = engine.discover_and_fetch_sources("TestApp")

        unavailable = [s for s in sources if s.status == "UNAVAILABLE"]
        self.assertGreater(len(unavailable), 0)
        self.assertEqual(unavailable[0].url, "https://invalid-doc-link.example.com/docs")
        self.assertEqual(unavailable[0].http_status, 404)
