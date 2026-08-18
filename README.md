# Integration Intelligence (Integration Intel)

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)]()
[![HTML Report Status](https://img.shields.io/badge/HTML_Status-Ready_For_Deployment-success.svg)]()

> **Production-Grade AI Integration Readiness & Prioritization Engine**  
> An evidence-backed research, scoring, and analysis framework that evaluates application API surfaces, access models, auth mechanisms, and Model Context Protocol (MCP) support across 100 software platforms.

---

## 🎯 Key Capabilities

- **⚡ Fast Concurrent Research Engine**: Multi-threaded deterministic HTTP & web research pipeline running at high concurrency (`CONCURRENCY=20`).
- **🔍 Verbatim Evidence Traceability**: Backs every claim (OAuth2, REST, SDK, Access Model, MCP) with verbatim web excerpts and SHA-256 content hashes.
- **📊 0–100 Readiness Score Engine**: Dynamically ranks platforms based on developer access feasibility, API breadth, auth complexity, and MCP ecosystem presence.
- **🛡️ Programmatic Data Integrity**: Built-in verification audit scanning for secret leaks, missing readiness scores, duplicate records, and hardcoded placeholders.
- **🎨 Interactive Case Study Dashboard**: Production-grade HTML report (`reports/case-study.html`) featuring live category filters, search, evidence modal inspection, and dynamic KPI calculations.

---

## 🏗️ Architecture Overview

```
                        ┌──────────────────────────────┐
                        │   100-App Registry (YAML)    │
                        └──────────────┬───────────────┘
                                       │
                        ┌──────────────▼───────────────┐
                        │   Fast Concurrent Runner     │
                        └──────────────┬───────────────┘
                                       │
         ┌─────────────────────────────┼─────────────────────────────┐
         │                             │                             │
┌────────▼────────┐           ┌────────▼────────┐           ┌────────▼────────┐
│  Live Web Search│           │ HTTP Doc Parser │           │ MCP Discovery   │
└────────┬────────┘           └────────┬────────┘           └────────┬────────┘
         │                             │                             │
         └─────────────────────────────┼─────────────────────────────┘
                                       │
                        ┌──────────────▼───────────────┐
                        │  Claim Evidence Extraction   │
                        └──────────────┬───────────────┘
                                       │
                        ┌──────────────▼───────────────┐
                        │   Readiness Score Engine     │
                        └──────────────┬───────────────┘
                                       │
         ┌─────────────────────────────┴─────────────────────────────┐
         │                                                           │
┌────────▼────────────────┐                         ┌────────────────▼────────┐
│  HTML Report Generator  │                         │ Integrity Audit Suite   │
│  (case-study.html)      │                         │ (verify_html_integrity) │
└─────────────────────────┘                         └─────────────────────────┘
```

---

## 🚀 Quick Commands

### 1. Run 100-App Fast Benchmark
```bash
python -m src.cli benchmark-fast
```

### 2. Single-App Investigation
```bash
python -m src.cli investigate "HubSpot"
```

### 3. Generate HTML Case Study Report
```bash
python -m src.cli report
```

### 4. Programmatic HTML Integrity Audit
```bash
python scripts/verify_html_integrity.py
```

### 5. Execute Test Suite
```bash
python -m unittest discover tests
```

---

## 📑 Setup & Installation

For complete environment configuration, API key setup, and step-by-step instructions, see **[SETUP.md](SETUP.md)**.

```bash
# Clone & install in editable mode
git clone https://github.com/your-org/research-agent.git
cd "research agent"
pip install -e .
```

---

## 📊 Benchmark Dataset (100 Applications)

Evaluates 100 applications across 10 core software verticals:

1. **CRM & Sales**: Salesforce, HubSpot, Pipedrive, Attio, Twenty, Podio, Zoho CRM, Close, Copper, DealCloud
2. **Support & Helpdesk**: Zendesk, Intercom, Freshdesk, Front, Pylon, LiveAgent, Plain, Help Scout, Gorgias, Gladly
3. **Communications & Messaging**: Slack, Twilio, Zoho Cliq, Lark, Pumble, Discord, Telegram, WhatsApp Business, Aircall, Vonage
4. **Marketing & Ads**: Google Ads, Meta Ads, LinkedIn Ads, GoHighLevel, Mailchimp, Klaviyo, systeme.io, Pinterest, Threads, SendGrid
5. **Ecommerce**: Shopify, WooCommerce, BigCommerce, Salesforce Commerce Cloud, Magento, Squarespace, Ecwid, Gumroad, Amazon Selling Partner, fanbasis
6. **Data & Scraping**: DataForSEO, SE Ranking, Ahrefs, MrScraper, Apify, Firecrawl, Bright Data, Sherlock, Waterfall.io, Clay
7. **Developer & Infra**: GitHub, Vercel, Netlify, Cloudflare, Supabase, Neo4j, Snowflake, MongoDB Atlas, Datadog, Sentry
8. **Productivity & PM**: Notion, Airtable, Linear, Jira, Asana, Monday.com, ClickUp, Coda, Smartsheet, Harvest
9. **Finance & Fintech**: Stripe, Plaid, Binance, Paygent Connect, iPayX, QuickBooks, Xero, Brex, Ramp, PitchBook
10. **AI & Media**: NotebookLM, Otter AI, Fathom, Consensus, Reducto, Devin, higgsfield, Mermaid CLI, YouTube Transcript, Grain

---

## 📈 Executive Key Findings

- **Gating Bottleneck**: **52%** of evaluated application surfaces require credential gating or enterprise sales contact—access models, rather than API existence, represent the primary AI integration blocker.
- **MCP Surface Gap**: **99%** of available Model Context Protocol integrations are community/third-party wrappers; official platform-maintained MCP endpoints remain extremely rare (**1%**).
- **High Feasibility Volume**: **71 out of 100** apps are classified as `Ready` or `Ready with Constraints` for AI integration building.

---

## 📂 Output Artifacts

- **Production HTML Report**: `reports/case-study.html`
- **100-App Dataset**: `data/final/fast_100.json`
- **Analytics & Aggregate Metrics**: `data/final/analytics.json`
- **Integrity Audit Log**: `FINAL_HTML_INTEGRITY_REPORT.md`
- **Setup Guide**: `SETUP.md`

---

## 📄 License

This project is released under the **MIT License**.
