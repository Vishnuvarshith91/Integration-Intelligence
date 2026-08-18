from enum import Enum

class AuthMethod(str, Enum):
    OAUTH2 = "OAuth2"
    API_KEY = "API_key"
    BASIC = "Basic"
    BEARER_TOKEN = "bearer_token"
    SERVICE_ACCOUNT = "service_account"
    OTHER = "other"
    UNKNOWN = "unknown"

class AccessModel(str, Enum):
    SELF_SERVE_FREE = "self_serve_free"
    SELF_SERVE_TRIAL = "self_serve_trial"
    PAID_REQUIRED = "paid_required"
    ADMIN_REQUIRED = "admin_required"
    PARTNER_GATED = "partner_gated"
    CONTACT_SALES = "contact_sales"
    UNKNOWN = "unknown"

class APIType(str, Enum):
    REST = "REST"
    GRAPHQL = "GraphQL"
    REST_GRAPHQL = "REST_GraphQL"
    SDK = "SDK"
    CLI = "CLI"
    WEBHOOK_EVENT = "webhook_event"
    OTHER = "other"
    UNKNOWN = "unknown"

class APIBreadth(str, Enum):
    BROAD = "broad"
    MODERATE = "moderate"
    NARROW = "narrow"
    UNCLEAR = "unclear"

class MCPStatus(str, Enum):
    OFFICIAL = "official"
    THIRD_PARTY = "third_party"
    NONE_FOUND = "none_found"
    UNKNOWN = "unknown"

class Buildability(str, Enum):
    READY = "ready"
    READY_WITH_CONSTRAINTS = "ready_with_constraints"
    PARTIALLY_BUILDABLE = "partially_buildable"
    BLOCKED = "blocked"
    UNKNOWN = "unknown"

class VerificationStatus(str, Enum):
    PENDING = "pending"
    MACHINE_VERIFIED = "machine_verified"
    HUMAN_VERIFIED = "human_verified"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"

class SourceTier(str, Enum):
    TIER_1_OFFICIAL_DOCS = "tier_1_official_docs"      # Developer / API / Auth docs / Official GitHub & MCP
    TIER_2_HELP_PRICING = "tier_2_help_pricing"        # Official Help Center / Pricing / Engineering posts
    TIER_3_COMMUNITY = "tier_3_community"              # Community repos, directories, technical refs
    TIER_4_GENERAL_WEB = "tier_4_general_web"          # Search snippets, forums, general web
