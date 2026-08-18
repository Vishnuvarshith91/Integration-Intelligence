from src.models.app import AppResearch
from src.models.enums import AccessModel, APIType, APIBreadth, MCPStatus, AuthMethod

class ReadinessScoreEngine:
    def calculate_readiness(self, record: AppResearch) -> float:
        """Calculate 0-100 Integration Readiness Score based on PRD Section 9.1 weighting."""
        
        # 1. API Availability (25%)
        api_score = 0
        if any(t in record.api_types for t in [APIType.REST, APIType.GRAPHQL, APIType.REST_GRAPHQL, APIType.SDK]):
            api_score = 100
        elif any(t in record.api_types for t in [APIType.CLI, APIType.WEBHOOK_EVENT]):
            api_score = 60
        elif APIType.UNKNOWN not in record.api_types:
            api_score = 30
        
        # 2. Authentication Feasibility (20%)
        auth_score = 0
        if any(m in record.auth_methods for m in [AuthMethod.OAUTH2, AuthMethod.API_KEY]):
            auth_score = 100
        elif any(m in record.auth_methods for m in [AuthMethod.BEARER_TOKEN, AuthMethod.BASIC]):
            auth_score = 80
        elif AuthMethod.SERVICE_ACCOUNT in record.auth_methods:
            auth_score = 60
        elif AuthMethod.UNKNOWN not in record.auth_methods:
            auth_score = 40
            
        # 3. Credential Accessibility (20%)
        acc_map = {
            AccessModel.SELF_SERVE_FREE: 100,
            AccessModel.SELF_SERVE_TRIAL: 85,
            AccessModel.PAID_REQUIRED: 70,
            AccessModel.ADMIN_REQUIRED: 50,
            AccessModel.PARTNER_GATED: 25,
            AccessModel.CONTACT_SALES: 0,
            AccessModel.UNKNOWN: 0
        }
        access_score = acc_map.get(record.access_model, 0)
        
        # 4. API Breadth (15%)
        breadth_map = {
            APIBreadth.BROAD: 100,
            APIBreadth.MODERATE: 70,
            APIBreadth.NARROW: 40,
            APIBreadth.UNCLEAR: 10
        }
        breadth_score = breadth_map.get(record.api_breadth, 10)
        
        # 5. MCP / Agent Surface (10%)
        mcp_map = {
            MCPStatus.OFFICIAL: 100,
            MCPStatus.THIRD_PARTY: 70,
            MCPStatus.NONE_FOUND: 20,
            MCPStatus.UNKNOWN: 0
        }
        mcp_score = mcp_map.get(record.mcp_status, 0)
        
        # 6. Documentation Quality (10%)
        # Estimated based on evidence sources
        has_tier1 = any(e.source_type.value == "tier_1_official_docs" for e in record.evidence)
        doc_score = 100 if has_tier1 else 50

        total = (
            0.25 * api_score +
            0.20 * auth_score +
            0.20 * access_score +
            0.15 * breadth_score +
            0.10 * mcp_score +
            0.10 * doc_score
        )

        return round(total, 1)
