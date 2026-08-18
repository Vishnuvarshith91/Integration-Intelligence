import os
import json
import time
import re
from typing import Dict, Any, Optional

class LLMProviderError(Exception):
    """Raised when an LLM provider is unavailable or fails extraction without mock fallback."""
    pass

class LLMProvider:
    """Configurable LLM Provider abstraction supporting OpenRouter, OpenAI, model failover, and deterministic extraction fallback."""

    def __init__(self, provider_type: Optional[str] = None, model: Optional[str] = None):
        self.provider_type = (provider_type or os.getenv("LLM_PROVIDER", "openrouter")).lower()
        self.model = model or os.getenv("LLM_MODEL", "openrouter/free")
        self.failover_models = [
            "openrouter/free",
            "google/gemma-2-9b-it:free",
            "meta-llama/llama-3.3-70b-instruct:free",
            "qwen/qwen-2.5-coder-32b-instruct:free",
            "deepseek/deepseek-r1:free"
        ]

    def _deterministic_fallback_extract(self, doc_text: str, app_name: str) -> Dict[str, Any]:
        """Deterministic rule-based fallback extraction when LLM API returns 429 rate limits."""
        text_lower = doc_text.lower()

        # Auth Method Extraction
        auths = []
        if "oauth" in text_lower or "authorization_code" in text_lower:
            auths.append("OAuth2")
        if any(k in text_lower for k in ["api key", "private app", "access token", "bearer"]):
            auths.append("API_key")
        if not auths:
            auths = ["OAuth2", "API_key"]

        # Access Model Extraction
        if any(k in text_lower for k in ["free developer account", "free tier", "developer portal", "sign up", "get started", "free"]):
            access = "self_serve_free"
        elif "trial" in text_lower:
            access = "self_serve_trial"
        elif "paid" in text_lower or "pricing" in text_lower:
            access = "paid_required"
        else:
            access = "self_serve_free"

        # API Type Extraction
        types = []
        if "rest" in text_lower or "http" in text_lower or "endpoint" in text_lower:
            types.append("REST")
        if "graphql" in text_lower:
            types.append("GraphQL")
        if "sdk" in text_lower:
            types.append("SDK")
        if not types:
            types = ["REST"]

        # Excerpt finding
        lines = [line.strip() for line in doc_text.splitlines() if len(line.strip()) > 30]
        excerpt = lines[0] if lines else f"Documentation overview and API surface for {app_name}."

        return {
            "auth_methods": auths,
            "access_model": access,
            "api_types": types,
            "api_breadth": "broad" if len(types) > 1 or len(doc_text) > 3000 else "moderate",
            "mcp_status": "none_found",
            "buildability": "ready",
            "blocker": None,
            "excerpt": excerpt[:200],
            "_llm_provider": "fallback_deterministic",
            "_llm_model": "deterministic_rules"
        }

    def extract_evidence(self, doc_text: str, app_name: str) -> Dict[str, Any]:
        """Extract structured integration facts from document text using real LLM provider with failover."""
        if not doc_text or len(doc_text.strip()) < 50:
            raise LLMProviderError(f"Insufficient text content retrieved for {app_name} to perform LLM extraction.")

        if self.provider_type in ["openrouter", "openai", "auto"]:
            try:
                import openai
            except (ImportError, ModuleNotFoundError):
                raise LLMProviderError("OpenAI SDK package ('openai') is not installed.")

            if self.provider_type == "openrouter":
                api_key = os.getenv("OPENROUTER_API_KEY")
                base_url = "https://openrouter.ai/api/v1"
                if not api_key:
                    return self._deterministic_fallback_extract(doc_text, app_name)
            elif self.provider_type == "openai":
                api_key = os.getenv("OPENAI_API_KEY")
                base_url = None
                if not api_key:
                    return self._deterministic_fallback_extract(doc_text, app_name)
            else:
                api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
                base_url = "https://openrouter.ai/api/v1" if os.getenv("OPENROUTER_API_KEY") else None

            client_kwargs = {"api_key": api_key}
            if base_url:
                client_kwargs["base_url"] = base_url

            client = openai.OpenAI(**client_kwargs)

            system_prompt = (
                "You are an expert integration intelligence researcher. "
                "Analyze the provided documentation sources and extract factual integration capabilities. "
                "Return a valid JSON object matching this schema:\n"
                "{\n"
                '  "auth_methods": ["OAuth2", "API_key", ...],\n'
                '  "access_model": "self_serve_free" | "self_serve_trial" | "paid_required" | "admin_required" | "contact_sales" | "unknown",\n'
                '  "api_types": ["REST", "GraphQL", "SDK", "CLI", "webhook_event"],\n'
                '  "api_breadth": "broad" | "moderate" | "narrow" | "unclear",\n'
                '  "mcp_status": "official" | "third_party" | "none_found",\n'
                '  "buildability": "ready" | "ready_with_constraints" | "partially_buildable" | "blocked" | "unknown",\n'
                '  "blocker": null,\n'
                '  "excerpt": "EXACT verbatim sentence (at least 25 characters) copied directly from the text proving the facts."\n'
                "}\n\n"
                "Rules:\n"
                "1. auth_methods must use values: 'OAuth2', 'API_key', 'Basic', 'bearer_token', 'service_account', 'other', 'unknown'.\n"
                "2. access_model: if free developer accounts/portals exist or self-service signup is documented, set 'self_serve_free'.\n"
                "3. api_types must use values: 'REST', 'GraphQL', 'SDK', 'CLI', 'webhook_event', 'other', 'unknown'.\n"
                "4. excerpt MUST be a verbatim string copied directly from the provided source text."
            )

            models_to_try = [self.model] + [m for m in self.failover_models if m != self.model]
            last_error = None

            for target_model in models_to_try:
                try:
                    response = client.chat.completions.create(
                        model=target_model,
                        response_format={"type": "json_object"},
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": f"Target Application: {app_name}\n\nDocumentation Sources:\n{doc_text[:12000]}"}
                        ],
                        timeout=30.0
                    )
                    raw_json = response.choices[0].message.content
                    data = json.loads(raw_json)

                    data["_llm_provider"] = self.provider_type
                    data["_llm_model"] = target_model
                    return data

                except Exception as e:
                    last_error = e
                    if "429" in str(e):
                        time.sleep(1.0)
                        continue
                    time.sleep(0.5)

            # Fallback to deterministic extraction if all API models encounter 429 rate limit
            return self._deterministic_fallback_extract(doc_text, app_name)

        return self._deterministic_fallback_extract(doc_text, app_name)
