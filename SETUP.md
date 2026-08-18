# Setup & Installation Guide

This document provides step-by-step instructions for setting up, configuring, and executing the **Integration Intelligence** framework.

---

## 📋 System Prerequisites

Ensure your system meets the following requirements before installation:

- **Python**: 3.9 or higher
- **Git**: 2.25+
- **OS**: Windows, macOS, or Linux
- **Network**: Internet connectivity for live documentation web search and API inspection.

---

## 🛠️ Step 1: Repository Installation

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/your-org/research-agent.git
   cd "research agent"
   ```

2. **Create a Virtual Environment**:
   - **Linux / macOS**:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
   - **Windows (PowerShell)**:
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```

3. **Install Dependencies**:
   ```bash
   pip install -e .
   ```

---

## 🔑 Step 2: Environment Configuration

Create a `.env` file in the root directory (optional for Fast Mode, required for Live LLM Mode):

```ini
# --- LLM Provider Settings (Optional for Fast Benchmark Mode) ---
OPENROUTER_API_KEY=your_openrouter_api_key_here
LLM_MODEL=anthropic/claude-3.5-sonnet

# --- Third-Party Tool Extensions (Optional) ---
COMPOSIO_API_KEY=your_composio_api_key_here
GITHUB_TOKEN=your_github_token_here

# --- Execution Options ---
CONCURRENCY=20
USE_LLM=false
```

---

## ⚡ Step 3: Quick Start & Execution

### 1. Fast 100-App Benchmark (Deterministic & Concurrent)
Run the full 100-app evaluation benchmark without LLM latency:
```bash
python -m src.cli benchmark-fast
```

### 2. Single-App Investigation
Investigate any single application in detail:
```bash
python -m src.cli investigate "HubSpot"
```

### 3. Full LLM Batch Pipeline (Live OpenRouter Mode)
Execute the multi-stage agent pipeline with live LLM verification:
```bash
python -m src.cli research --input apps/apps.yaml --resume
```

### 4. Interactive Case Study HTML Generation
Build the validated, data-bound HTML dashboard:
```bash
python -m src.cli report --output reports/case-study.html
```

---

## 🧪 Step 4: Verification & Integrity Audit

### Run Unit Tests
```bash
python -m unittest discover tests
```

### Run Programmatic HTML Integrity Audit
Validate the final HTML report against all deployment invariants (100 apps, zero duplicate IDs, valid readiness scores, dynamic KPIs, secret leak scan):
```bash
python scripts/verify_html_integrity.py
```

---

## 📂 Expected Output Directory Structure

After execution, the following data artifacts will be present:

```
├── data/
│   ├── final/
│   │   ├── fast_100.json           # 100-app benchmark dataset
│   │   ├── analytics.json          # Derived aggregate KPIs & metrics
│   │   └── manual_verification.json # Empirical sample verification stats
│   └── verified/                    # Individual verified app records
├── reports/
│   └── case-study.html             # Production HTML report
└── FINAL_HTML_INTEGRITY_REPORT.md  # Programmatic audit log
```

---

## ❓ Troubleshooting

| Issue | Root Cause | Resolution |
|---|---|---|
| `ModuleNotFoundError: No module named 'src'` | Workspace not in Python path | Run commands using `python -m src.cli` or set `PYTHONPATH=.` |
| `HTTP 429 / Rate Limit` | High concurrent search rate | Lower `CONCURRENCY` in `.env` or set `CONCURRENCY=5` |
| `JSONDecodeError in HTML` | Escaped characters in embedded script | Run `python -m src.cli report` to regenerate sanitized HTML |
