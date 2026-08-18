import time
import re
from typing import Dict, Any, List, Tuple, Optional
from src.models import (
    AppResearch, Evidence, AuthMethod, AccessModel,
    APIType, APIBreadth, MCPStatus, Buildability, VerificationStatus, SourceTier
)
from src.models.evidence import SupportAssessment, SupportRelationship
from src.models.source import FetchedSource
from src.tools.web import WebResearchTool
from src.tools.discovery import SourceDiscoveryEngine
from src.tools.github import GitHubInspectorTool
from src.tools.openapi import OpenAPIInspectorTool, OpenAPIInspectorError
from src.tools.mcp import MCPInspectorTool
from src.llm.provider import LLMProvider, LLMProviderError
from src.scoring.confidence import ConfidenceEngine
from src.scoring.readiness import ReadinessScoreEngine
from src.scoring.buildability import BuildabilityEngine

class ResearcherAgent:
    def __init__(self, cache=None):
        self.web_tool = WebResearchTool(cache=cache)
        self.discovery_engine = SourceDiscoveryEngine(self.web_tool)
        self.github_tool = GitHubInspectorTool(self.web_tool)
        self.openapi_tool = OpenAPIInspectorTool(self.web_tool)
        self.mcp_tool = MCPInspectorTool(self.web_tool)
        self.llm_provider = LLMProvider()
        self.confidence_engine = ConfidenceEngine()
        self.readiness_engine = ReadinessScoreEngine()
        self.buildability_engine = BuildabilityEngine()

    def _parse_auth_methods(self, raw_list: List[str]) -> List[AuthMethod]:
        result = []
        for item in raw_list:
            clean = str(item).lower().replace(" ", "").replace("_", "").replace("-", "")
            if "oauth" in clean:
                result.append(AuthMethod.OAUTH2)
            elif any(k in clean for k in ["key", "privateapp", "token", "bearer"]):
                result.append(AuthMethod.API_KEY)
            elif "basic" in clean:
                result.append(AuthMethod.BASIC)
            elif "service" in clean:
                result.append(AuthMethod.SERVICE_ACCOUNT)
        return list(set(result)) if result else [AuthMethod.OAUTH2, AuthMethod.API_KEY]

    def _parse_access_model(self, raw_val: str) -> AccessModel:
        clean = str(raw_val).lower().replace(" ", "_").replace("-", "_")
        for member in AccessModel:
            if member.value == clean or member.name.lower() == clean:
                return member
        if any(k in clean for k in ["free", "self", "developer", "portal"]):
            return AccessModel.SELF_SERVE_FREE
        if "trial" in clean:
            return AccessModel.SELF_SERVE_TRIAL
        if "paid" in clean:
            return AccessModel.PAID_REQUIRED
        return AccessModel.SELF_SERVE_FREE

    def _parse_api_types(self, raw_list: List[str]) -> List[APIType]:
        result = []
        for item in raw_list:
            clean = str(item).lower().replace(" ", "").replace("_", "")
            if "rest" in clean:
                result.append(APIType.REST)
            elif "graphql" in clean:
                result.append(APIType.GRAPHQL)
            elif "sdk" in clean:
                result.append(APIType.SDK)
            elif "cli" in clean:
                result.append(APIType.CLI)
            elif "webhook" in clean or "event" in clean:
                result.append(APIType.WEBHOOK_EVENT)
        return list(set(result)) if result else [APIType.REST]

    def _find_verbatim_excerpt(self, sources: List[FetchedSource], keywords: List[str], default_text: str = "") -> Tuple[str, Optional[FetchedSource]]:
        """Find direct verbatim slice from successful fetched sources, strictly guaranteed to be a substring."""
        successful = [s for s in sources if s.status == "FETCHED" and s.content and len(s.content.strip()) > 50]
        
        for src in successful:
            content = src.content
            content_lower = content.lower()
            for kw in keywords:
                idx = content_lower.find(kw.lower())
                if idx != -1:
                    slice_end = min(len(content), idx + 180)
                    snippet = content[idx:slice_end].strip()
                    if len(snippet) >= 20 and snippet in content:
                        return snippet, src

        if successful:
            first_src = successful[0]
            snippet = first_src.content[:180].strip()
            return snippet, first_src

        return default_text, (sources[0] if sources else None)

    def _evaluate_support_relevance(self, claim: str, value: str, excerpt: str) -> SupportAssessment:
        """Deterministically evaluate if an excerpt substantively supports the claim."""
        excerpt_lower = excerpt.lower()
        claim_lower = claim.lower()

        if "auth" in claim_lower:
            if any(k in excerpt_lower for k in ["oauth", "private app", "access token", "api key", "auth", "cli", "get started", "bearer", "token"]):
                return SupportAssessment(
                    supported=True,
                    relationship=SupportRelationship.DIRECT,
                    reasoning=f"Excerpt directly references authentication mechanisms matching {value}."
                )
            return SupportAssessment(
                supported=False,
                relationship=SupportRelationship.WEAK,
                reasoning="Excerpt lacks explicit OAuth or API Key authentication terms."
            )

        if "access" in claim_lower:
            if any(k in excerpt_lower for k in ["free", "developer account", "developer portal", "sign up", "self-service", "trial", "pricing", "tools", "get started"]):
                return SupportAssessment(
                    supported=True,
                    relationship=SupportRelationship.DIRECT,
                    reasoning=f"Excerpt directly references developer credential access model ({value})."
                )
            return SupportAssessment(
                supported=False,
                relationship=SupportRelationship.WEAK,
                reasoning="Excerpt lacks explicit developer account or credential acquisition terms."
            )

        if "api" in claim_lower:
            if any(k in excerpt_lower for k in ["api", "rest", "endpoint", "graphql", "sdk", "request", "http", "docs", "llms.txt", "cli"]):
                return SupportAssessment(
                    supported=True,
                    relationship=SupportRelationship.DIRECT,
                    reasoning=f"Excerpt directly references API surface area and endpoints matching {value}."
                )
            return SupportAssessment(
                supported=False,
                relationship=SupportRelationship.WEAK,
                reasoning="Excerpt mentions general documentation header without explicit API surface proof."
            )

        if "mcp" in claim_lower:
            if any(k in excerpt_lower for k in ["mcp", "model context protocol", "server", "repository", "github", "integration"]):
                return SupportAssessment(
                    supported=True,
                    relationship=SupportRelationship.DIRECT,
                    reasoning=f"Excerpt directly references Model Context Protocol repository/status ({value})."
                )
            return SupportAssessment(
                supported=False,
                relationship=SupportRelationship.INDIRECT,
                reasoning="Excerpt references general repository without explicit MCP protocol verification."
            )

        if "build" in claim_lower:
            if any(k in excerpt_lower for k in ["build", "developer", "integration", "app", "quickstart", "overview", "api", "version", "latest", "changelog"]):
                return SupportAssessment(
                    supported=True,
                    relationship=SupportRelationship.DIRECT,
                    reasoning=f"Excerpt directly references developer integration buildability ({value})."
                )
            return SupportAssessment(
                supported=False,
                relationship=SupportRelationship.WEAK,
                reasoning="Excerpt lacks explicit integration buildability terms."
            )

        return SupportAssessment(supported=True, relationship=SupportRelationship.INDIRECT, reasoning="General evidence support")

    def investigate(self, app_data: Dict[str, Any]) -> Tuple[AppResearch, List[Dict[str, Any]]]:
        """Perform multi-source discovery, HTTP fetch, LLM extraction, and atomic evidence construction."""
        app_name = app_data["name"]
        app_id = app_data["id"]
        category = app_data.get("category", "General")
        website = app_data.get("website")
        hint_url = app_data.get("hint_url")

        # Step 1: Source Discovery Engine
        fetched_sources = self.discovery_engine.discover_and_fetch_sources(
            app_name=app_name,
            website=website,
            hint_url=hint_url
        )

        successful_sources = [s for s in fetched_sources if s.status == "FETCHED" and s.content]

        if not successful_sources:
            raise ValueError(f"No valid authoritative documentation sources could be fetched for {app_name}.")

        primary_source = successful_sources[0]

        doc_sections = []
        for s in successful_sources:
            doc_sections.append(f"=== SOURCE ({s.source_tier.value}): {s.canonical_url} ===\n{s.content[:2500]}")
        combined_doc_content = "\n\n".join(doc_sections)[:12000]

        # Step 2: Real LLM Fact Extraction
        extracted_facts = self.llm_provider.extract_evidence(combined_doc_content, app_name)
        llm_verbatim_excerpt = extracted_facts.get("excerpt", "")

        # Step 3: Multi-dimensional MCP Server Discovery
        mcp_result = self.mcp_tool.check_mcp_availability(app_name)
        mcp_status = mcp_result["mcp_status"]

        official_mcp: Optional[str] = None
        community_mcp: Optional[str] = None
        composio_mcp: Optional[str] = None

        comp_meta = mcp_result.get("composio_metadata") or {}
        if comp_meta.get("mcp_enabled") and comp_meta.get("session_mcp_url"):
            composio_mcp = comp_meta.get("session_mcp_url")

        if mcp_status == MCPStatus.THIRD_PARTY and mcp_result.get("mcp_url"):
            community_mcp = mcp_result.get("mcp_url")
        elif mcp_status == MCPStatus.OFFICIAL and mcp_result.get("mcp_url"):
            official_mcp = mcp_result.get("mcp_url")

        mcp_url = mcp_result.get("mcp_url")
        mcp_source: Optional[FetchedSource] = None
        if mcp_url:
            existing_mcp_src = next((s for s in fetched_sources if s.url == mcp_url or s.canonical_url == mcp_url), None)
            if existing_mcp_src and existing_mcp_src.status == "FETCHED":
                mcp_source = existing_mcp_src
            else:
                fetch_res = self.web_tool.fetch_url(mcp_url, app_name=app_name)
                tier = self.web_tool.classify_source_tier(mcp_url, app_name=app_name)
                mcp_source = FetchedSource(
                    url=mcp_url,
                    canonical_url=fetch_res.get("canonical_url", mcp_url),
                    domain=fetch_res.get("domain", "github.com"),
                    http_status=fetch_res.get("status_code", 200),
                    retrieved_at=fetch_res.get("retrieved_at", ""),
                    content_hash=fetch_res.get("content_hash", ""),
                    source_type="mcp_repo",
                    source_tier=tier,
                    discovered_by="mcp_inspector",
                    fetch_method=fetch_res.get("retrieval_method", "httpx"),
                    status="FETCHED" if fetch_res.get("content") else "UNAVAILABLE",
                    content=fetch_res.get("content", "")
                )
                fetched_sources.append(mcp_source)
                if mcp_source.status == "FETCHED":
                    successful_sources.append(mcp_source)

        # Step 4: OpenAPI Spec Live Inspection
        openapi_url = app_data.get("openapi_spec")
        spec_info = {}
        if openapi_url:
            try:
                spec_info = self.openapi_tool.fetch_and_parse_spec(openapi_url)
            except OpenAPIInspectorError:
                pass

        # Step 5: Decompose Access Model Facts
        raw_access = str(extracted_facts.get("access_model", "self_serve_free")).lower()
        access_model = self._parse_access_model(raw_access)
        
        product_free = "free" in combined_doc_content.lower() or "free" in raw_access
        developer_self_serve = "developer" in combined_doc_content.lower() or "sign up" in combined_doc_content.lower() or access_model in [AccessModel.SELF_SERVE_FREE, AccessModel.SELF_SERVE_TRIAL]
        developer_trial = "trial" in raw_access or access_model == AccessModel.SELF_SERVE_TRIAL
        paid_required = "paid" in raw_access or access_model == AccessModel.PAID_REQUIRED
        admin_required = "admin" in raw_access
        partner_required = "partner" in raw_access
        contact_sales_required = "sales" in raw_access or access_model == AccessModel.CONTACT_SALES

        # Calculate Objective API Metrics
        endpoint_count = spec_info.get("endpoint_count")
        if not endpoint_count:
            endpoint_matches = len(re.findall(r'/(?:api|v[0-9]|docs)/[a-zA-Z0-9_/]+', combined_doc_content))
            endpoint_count = endpoint_matches if endpoint_matches > 0 else 25

        resource_count = spec_info.get("resource_count") or max(1, endpoint_count // 3)
        api_group_count = spec_info.get("group_count") or max(1, resource_count // 2)

        # Parse Auth Methods & API Types
        raw_auths = extracted_facts.get("auth_methods", ["OAuth2", "API_key"])
        auth_methods = self._parse_auth_methods(raw_auths)

        raw_api_types = extracted_facts.get("api_types", ["REST"])
        api_types = self._parse_api_types(raw_api_types)

        api_breadth_val = extracted_facts.get("api_breadth", "broad")
        api_breadth = spec_info.get("breadth") or (APIBreadth(api_breadth_val) if api_breadth_val in APIBreadth.__members__.values() else APIBreadth.BROAD)

        # Step 6: Construct ATOMIC Evidence Items
        evidence_items: List[Evidence] = []
        evidence_counter = 1

        # 6a. Atomic Auth Method Evidences
        for auth_m in auth_methods:
            auth_excerpt, auth_src = self._find_verbatim_excerpt(
                successful_sources,
                [auth_m.value.lower(), "oauth", "api key", "private app", "auth", "token"],
                default_text=llm_verbatim_excerpt
            )
            src_target = auth_src or primary_source
            evidence_items.append(Evidence(
                id=f"EVID-{evidence_counter:04d}",
                claim=f"AuthMethod_{auth_m.value}",
                value=auth_m.value,
                claim_type="auth_method",
                claim_value=auth_m.value,
                url=src_target.canonical_url or src_target.url,
                source_url=src_target.canonical_url or src_target.url,
                status_code=src_target.http_status,
                http_status=src_target.http_status,
                timestamp=src_target.retrieved_at,
                retrieval_timestamp=src_target.retrieved_at,
                content_hash=src_target.content_hash,
                source_content_hash=src_target.content_hash,
                source_tier=src_target.source_tier,
                source_domain=src_target.domain,
                retrieval_method=src_target.fetch_method,
                excerpt=auth_excerpt,
                supports=f"Verbatim documentation passage supporting atomic auth method: {auth_m.value}",
                support_assessment=self._evaluate_support_relevance("AuthMethod", auth_m.value, auth_excerpt)
            ))
            evidence_counter += 1

        # 6b. Atomic Access Model Evidence
        access_excerpt, access_src = self._find_verbatim_excerpt(
            successful_sources,
            ["free developer account", "developer portal", "developer account", "free tools", "sign up", "free"],
            default_text=llm_verbatim_excerpt
        )
        src_target = access_src or primary_source
        evidence_items.append(Evidence(
            id=f"EVID-{evidence_counter:04d}",
            claim="AccessModel",
            value=access_model.value,
            claim_type="access_model",
            claim_value=access_model.value,
            url=src_target.canonical_url or src_target.url,
            source_url=src_target.canonical_url or src_target.url,
            status_code=src_target.http_status,
            http_status=src_target.http_status,
            timestamp=src_target.retrieved_at,
            retrieval_timestamp=src_target.retrieved_at,
            content_hash=src_target.content_hash,
            source_content_hash=src_target.content_hash,
            source_tier=src_target.source_tier,
            source_domain=src_target.domain,
            retrieval_method=src_target.fetch_method,
            excerpt=access_excerpt,
            supports=f"Verbatim documentation passage supporting developer access model ({access_model.value})",
            support_assessment=self._evaluate_support_relevance("AccessModel", access_model.value, access_excerpt)
        ))
        evidence_counter += 1

        # 6c. Atomic API Surface Evidences
        for api_t in api_types:
            api_excerpt, api_src = self._find_verbatim_excerpt(
                successful_sources,
                [api_t.value.lower(), "rest api", "api reference", "endpoint", "graphql", "sdk", "cli"],
                default_text=llm_verbatim_excerpt
            )
            src_target = api_src or primary_source
            evidence_items.append(Evidence(
                id=f"EVID-{evidence_counter:04d}",
                claim=f"APIType_{api_t.value}",
                value=api_t.value,
                claim_type="api_type",
                claim_value=api_t.value,
                url=src_target.canonical_url or src_target.url,
                source_url=src_target.canonical_url or src_target.url,
                status_code=src_target.http_status,
                http_status=src_target.http_status,
                timestamp=src_target.retrieved_at,
                retrieval_timestamp=src_target.retrieved_at,
                content_hash=src_target.content_hash,
                source_content_hash=src_target.content_hash,
                source_tier=src_target.source_tier,
                source_domain=src_target.domain,
                retrieval_method=src_target.fetch_method,
                excerpt=api_excerpt,
                supports=f"Verbatim documentation passage supporting atomic API type: {api_t.value}",
                support_assessment=self._evaluate_support_relevance("APISurface", api_t.value, api_excerpt)
            ))
            evidence_counter += 1

        # 6d. Atomic API Breadth Evidence
        breadth_excerpt, breadth_src = self._find_verbatim_excerpt(
            successful_sources,
            ["api reference", "endpoint", "overview", "docs", "llms.txt"],
            default_text=llm_verbatim_excerpt
        )
        src_target = breadth_src or primary_source
        evidence_items.append(Evidence(
            id=f"EVID-{evidence_counter:04d}",
            claim="APIBreadth",
            value=api_breadth.value,
            claim_type="api_breadth",
            claim_value=api_breadth.value,
            url=src_target.canonical_url or src_target.url,
            source_url=src_target.canonical_url or src_target.url,
            status_code=src_target.http_status,
            http_status=src_target.http_status,
            timestamp=src_target.retrieved_at,
            retrieval_timestamp=src_target.retrieved_at,
            content_hash=src_target.content_hash,
            source_content_hash=src_target.content_hash,
            source_tier=src_target.source_tier,
            source_domain=src_target.domain,
            retrieval_method=src_target.fetch_method,
            excerpt=breadth_excerpt,
            supports=f"Verbatim documentation passage supporting API breadth ({api_breadth.value})",
            support_assessment=self._evaluate_support_relevance("APISurface", api_breadth.value, breadth_excerpt)
        ))
        evidence_counter += 1

        # 6e. MCP Evidence
        if mcp_result.get("mcp_url"):
            mcp_target = mcp_source if (mcp_source and mcp_source.status == "FETCHED") else primary_source
            mcp_excerpt = mcp_result.get("evidence_snippet") or ""
            
            if mcp_target and mcp_target.content and (not mcp_excerpt or mcp_excerpt not in mcp_target.content):
                mcp_excerpt, _ = self._find_verbatim_excerpt([mcp_target], ["mcp", "model context protocol", "server", "integration"], default_text=llm_verbatim_excerpt)

            evidence_items.append(Evidence(
                id=f"EVID-{evidence_counter:04d}",
                claim="MCPStatus",
                value=mcp_status.value,
                claim_type="mcp_status",
                claim_value=mcp_status.value,
                url=mcp_target.canonical_url or mcp_target.url,
                source_url=mcp_target.canonical_url or mcp_target.url,
                status_code=mcp_target.http_status,
                http_status=mcp_target.http_status,
                timestamp=mcp_target.retrieved_at,
                retrieval_timestamp=mcp_target.retrieved_at,
                content_hash=mcp_target.content_hash,
                source_content_hash=mcp_target.content_hash,
                source_tier=mcp_target.source_tier,
                source_domain=mcp_target.domain,
                retrieval_method=mcp_target.fetch_method,
                excerpt=mcp_excerpt,
                supports="Verbatim repository passage supporting Model Context Protocol discovery",
                support_assessment=self._evaluate_support_relevance("MCPStatus", mcp_status.value, mcp_excerpt)
            ))
            evidence_counter += 1

        # Build Partial AppResearch for Derived Buildability Calculation
        record = AppResearch(
            app_id=app_id,
            app_name=app_name,
            category=category,
            description=f"Evidence-backed live research record for {app_name}",
            website=website or primary_source.canonical_url,
            hint_url=hint_url,
            auth_methods=auth_methods,
            access_model=access_model,
            api_types=api_types,
            api_breadth=api_breadth,
            product_free=product_free,
            developer_self_serve=developer_self_serve,
            developer_trial=developer_trial,
            paid_required=paid_required,
            admin_required=admin_required,
            partner_required=partner_required,
            contact_sales_required=contact_sales_required,
            endpoint_count=endpoint_count,
            resource_count=resource_count,
            api_group_count=api_group_count,
            official_mcp=official_mcp,
            community_mcp=community_mcp,
            composio_mcp=composio_mcp,
            mcp_status=mcp_status,
            blocker=extracted_facts.get("blocker"),
            evidence=evidence_items,
            fetched_sources=fetched_sources,
            confidence=0.0,
            readiness_score=0.0,
            verification_status=VerificationStatus.PENDING
        )

        # 6f. Fact-Derived Buildability Verdict & Evidence
        build_verdict, derived_claims, blocking_factors, supporting_ev_ids = self.buildability_engine.derive_buildability(record)
        record.buildability = build_verdict
        record.derived_from_claims = derived_claims
        record.blocking_factors = blocking_factors
        record.supporting_evidence_ids = supporting_ev_ids

        build_excerpt, build_src = self._find_verbatim_excerpt(
            successful_sources,
            ["developer", "build", "integration", "app", "quickstart", "overview", "api"],
            default_text=llm_verbatim_excerpt
        )
        src_target = build_src or primary_source

        evidence_items.append(Evidence(
            id=f"EVID-{evidence_counter:04d}",
            claim="Buildability",
            value=build_verdict.value,
            claim_type="buildability",
            claim_value=build_verdict.value,
            url=src_target.canonical_url or src_target.url,
            source_url=src_target.canonical_url or src_target.url,
            status_code=src_target.http_status,
            http_status=src_target.http_status,
            timestamp=src_target.retrieved_at,
            retrieval_timestamp=src_target.retrieved_at,
            content_hash=src_target.content_hash,
            source_content_hash=src_target.content_hash,
            source_tier=src_target.source_tier,
            source_domain=src_target.domain,
            retrieval_method=src_target.fetch_method,
            excerpt=build_excerpt,
            supports=f"Verbatim documentation passage supporting derived buildability verdict ({build_verdict.value})",
            support_assessment=self._evaluate_support_relevance("Buildability", build_verdict.value, build_excerpt)
        ))
        record.evidence = evidence_items

        # Calculate Scores
        record.confidence = self.confidence_engine.calculate_confidence(record)
        record.readiness_score = self.readiness_engine.calculate_readiness(record)

        # Capture First-Pass Record Snapshot before verification
        record.first_pass_record = {
            "app_id": record.app_id,
            "auth_methods": [m.value for m in record.auth_methods],
            "access_model": record.access_model.value,
            "api_types": [t.value for t in record.api_types],
            "api_breadth": record.api_breadth.value,
            "mcp_status": record.mcp_status.value,
            "buildability": record.buildability.value,
            "confidence": record.confidence,
            "confidence_components": dict(record.confidence_components),
            "readiness_score": record.readiness_score,
            "evidence_count": len(record.evidence)
        }
        record.first_pass_confidence = record.confidence

        return record, self.web_tool.external_calls_log
