# Environment Configuration Specification

This document details all environment variables used by the **Integration Intelligence Research Agent** in LIVE execution mode.

---

## Environment Variable Matrix

| Variable Name | Required / Optional | Consuming Module(s) | Capability Enabled | Doctor Validated |
|---|---|---|---|---|
| `LIVE_MODE` | Optional (default: `true`) | `src.runtime.execution_gate`<br>`src.pipeline.runner`<br>`src.cli` | Toggles strict LIVE mode execution gate. When `true`, disables synthetic data and refuses execution if required external providers fail connectivity checks. | Yes (`ExecutionGate.__init__`) |
| `LLM_PROVIDER` | Optional (default: `openai`) | `src.llm.provider`<br>`src.runtime.execution_gate` | Specifies the LLM provider for structured integration fact extraction (`openai` or `auto`). | Yes (`ExecutionGate.test_llm`) |
| `OPENAI_API_KEY` | **Required** (for LIVE LLM extraction) | `src.llm.provider`<br>`src.runtime.execution_gate` | Authenticates requests to OpenAI API (`gpt-4o-mini`) for structured evidence extraction from fetched documentation. | Yes (`ExecutionGate.test_llm`) |
| `COMPOSIO_API_KEY` | Optional | `src.runtime.execution_gate` | Enables optional Composio integration tooling & ecosystem search. | Yes (`ExecutionGate.test_composio`) |

---

## Detailed Variable Specifications

### 1. `LIVE_MODE`
- **Exact Name**: `LIVE_MODE`
- **Required**: Optional (default: `true`)
- **Consuming Modules**: `src/runtime/execution_gate.py`, `src/pipeline/runner.py`, `src/cli.py`
- **Capability Enabled**: Controls whether the system operates under strict LIVE execution rules. When enabled, the system performs pre-flight connectivity checks across external capabilities (`LLM`, `Web search`, `HTTP`, `Browser`, `GitHub`, `MCP`) and fails loudly if required capabilities are missing.
- **Doctor Validates**: Yes.

### 2. `LLM_PROVIDER`
- **Exact Name**: `LLM_PROVIDER`
- **Required**: Optional (default: `openai`)
- **Consuming Modules**: `src/llm/provider.py`, `src/runtime/execution_gate.py`
- **Capability Enabled**: Configures the active LLM backend provider for structured Pydantic schema evidence extraction.
- **Doctor Validates**: Yes.

### 3. `OPENAI_API_KEY`
- **Exact Name**: `OPENAI_API_KEY`
- **Required**: **Required** in LIVE mode when `LLM_PROVIDER=openai`.
- **Consuming Modules**: `src/llm/provider.py`, `src/runtime/execution_gate.py`
- **Capability Enabled**: Provides authentication for real-time LLM evidence extraction from fetched developer documentation text.
- **Doctor Validates**: Yes. Validates presence and tests live API connectivity via `models.list()`.

### 4. `COMPOSIO_API_KEY`
- **Exact Name**: `COMPOSIO_API_KEY`
- **Required**: Optional.
- **Consuming Modules**: `src/runtime/execution_gate.py`
- **Capability Enabled**: Enables optional integration with the Composio platform for external action tool discovery.
- **Doctor Validates**: Yes. Reports status as `CONNECTED` when present, or `NOT CONFIGURED (Optional)` when absent.
