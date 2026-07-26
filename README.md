# PrivacyLens 🛡️⚡

> **An Autonomous, AI-Powered Browser System for Cookie Consent Automation & Legal Agreement Risk Analysis**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-brightgreen.svg)](https://www.python.org/)
[![Chrome MV3](https://img.shields.io/badge/Chrome-Manifest%20V3-yellowgreen.svg)](https://developer.chrome.com/docs/extensions/mv3/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)

---

## 📌 Overview

**PrivacyLens** is an intelligent, multi-provider AI system that automates online privacy protection. It consists of a **Chrome Manifest V3 Extension** working alongside a **FastAPI microservice backend** to:

1. **Detect & Handle Cookie Consent Banners**: Dynamically detects CMP (Consent Management Platform) banners via scoring algorithms and Shadow DOM traversal, synthesizing execution steps to match user privacy preferences.
2. **Analyze Legal Documents**: Analyzes complex Privacy Policies and Terms of Service (ToS) documents in real time to generate quantitative 0–100 risk scores, risk levels (LOW/MEDIUM/HIGH), and key takeaway summaries.
3. **Multi-Provider LLM Cascade**: Prioritizes privacy-first, zero-cost local inference via [Ollama](https://ollama.com) and seamlessly falls back through cloud providers (**OpenAI** → **Gemini** → **Groq**).
4. **Learning & Rule Caching**: Stores successful DOM extraction rules and caches LLM responses in SQLite (`privacylens.db`) using SHA-256 signatures, building a few-shot learned rule repository (`learned_rules.json`).
5. **Benchmark & Research Suite**: Features a comprehensive benchmarking engine to evaluate automated banner handling against real-world test sites and includes IEEE / Scientific Reports LaTeX paper sources.

---

## 🏗️ Architecture & Component Workflow

```
                             ┌───────────────────────────────┐
                             │    User / Web Browser Page    │
                             └──────────────┬────────────────┘
                                            │ DOM / Banners
                                            ▼
 ┌─────────────────────────────────────────────────────────────────────────────────────────┐
 │ Browser Extension (Chrome MV3)                                                          │
 │  ├── content.js      ──► Heuristic Banner Scoring (+CMP, z-index, keywords)           │
 │  │                       Shadow DOM Traversal & Preference Action Execution             │
 │  ├── background.js   ──► Service Worker API Gateway & Extension Messaging               │
 │  └── popup.html/js   ──► Dashboard UI (Preferences, Risk Scores, Action Logs)          │
 └──────────────────────────────────────────┬──────────────────────────────────────────────┘
                                            │ REST API Requests (HTTP / JSON)
                                            ▼
 ┌─────────────────────────────────────────────────────────────────────────────────────────┐
 │ Backend Server (Python / FastAPI)                                                       │
 │  ├── main.py          ──► REST Endpoints (/synthesize, /analyze_policy, /analyze_terms) │
 │  ├── llm_engine.py    ──► Cascade Manager: Ollama ➔ OpenAI ➔ Gemini ➔ Groq               │
 │  ├── database.py      ──► SQLite Cache Layer (privacylens.db) & SHA-256 Invalidation    │
 │  ├── logger.py        ──► Centralized Logging Module                                    │
 │  └── schemas.py       ──► Pydantic Input/Output Schemas & Validation                    │
 └─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## ✨ Features

- 🤖 **Autonomous Banner Resolution**: Solves complex cookie consent banners without manual intervention.
- ⚙️ **Customizable Privacy Preferences**: Configure precise preferences across four categories:
  - **Marketing & Tracking**
  - **Analytics & Performance**
  - **Functional & Personalization**
  - **Data Sale (CCPA/CPRA)**
- 👁️ **Review Mode**: Optional manual review mode allowing users to preview AI action plans prior to DOM execution.
- 🔒 **Privacy-First Local Processing**: Runs completely offline using local LLMs via Ollama when configured.
- ⚡ **Multi-Tier Cascade Resilience**: Automatically fails over across providers (Ollama → OpenAI GPT-4o-mini → Gemini Flash → Groq Llama 3.1) if quota or connection limits are reached.
- 🚀 **High-Speed Caching**: SHA-256 database hashing avoids redundant LLM API calls on identical DOM structures or policies.
- 📊 **Empirical Benchmark Suite**: Built-in automated Playwright benchmark tool (`benchmark/run_benchmark.py`) to evaluate detection accuracy and execution latency across top web domains.

---

## 🛠️ Project Structure

```
PrivacyLens/
├── backend/                  # FastAPI REST Service & LLM Logic
│   ├── main.py               # API endpoints & application startup
│   ├── llm_engine.py         # Provider cascade, prompt templates & fallback logic
│   ├── database.py           # SQLite caching layer & database manager
│   ├── logger.py             # Application logging configuration
│   ├── schemas.py            # Pydantic data models & request/response contracts
│   ├── requirements.txt      # Backend Python dependencies
│   ├── learned_rules.json    # Few-shot learned DOM action rules
│   └── privacylens.db        # SQLite cache storage
│
├── extension/                # Chrome Extension (Manifest V3)
│   ├── manifest.json         # Extension configuration & permissions
│   ├── content.js            # Content script: DOM scoring, banner detection, action executor
│   ├── background.js         # Service worker & background request router
│   ├── popup.html            # Extension popup markup
│   ├── popup.js              # Popup interface script & settings manager
│   ├── popup.css             # Glassmorphism modern dashboard styling
│   └── icons/                # Extension logos & icons
│
├── benchmark/                # Automated Evaluation Framework
│   ├── run_benchmark.py      # Playwright-driven benchmark execution runner
│   ├── analyze_results.py    # Metric aggregation & visualization script
│   ├── sites.py              # Test site configurations & CMP targets
│   └── requirements.txt      # Benchmark engine Python dependencies
│
├── paper/                    # Academic Research & Publication Source
│   ├── privacylens_ieee.tex   # IEEE Conference format LaTeX paper
│   ├── privacylens_overleaf.tex # Overleaf unified LaTeX master
│   ├── privacylens_scirep_*.tex # Scientific Reports format LaTeX variants
│   ├── references.bib        # BibTeX bibliography reference file
│   └── generate_figures.py   # Script generating research paper charts & graphics
│
└── Documentation/            # Research Reports & Documentation Assets
```

---

## 🚀 Quick Start & Setup

### 1. Prerequisites

- **Python**: `3.9` or higher
- **Browser**: Google Chrome or any Chromium-based browser supporting Manifest V3
- **Local LLM (Optional)**: [Ollama](https://ollama.com) installed with `llama3` pull completed (`ollama pull llama3`)

---

### 2. Backend Setup

1. **Navigate to the backend directory and install dependencies**:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables**:
   Create a `.env` file inside the `backend/` directory:
   ```env
   # API Keys (Provide at least one cloud provider or run Ollama locally)
   OPENAI_API_KEY=sk-...
   GEMINI_API_KEY=AIzaSy...
   GROQ_API_KEY=gsk_...

   # Optional Ollama Configuration
   OLLAMA_MODEL=llama3
   ```

3. **Launch the Server**:
   ```bash
   python main.py
   ```
   The backend API will start at **`http://127.0.0.1:8000`**. You can view interactive API documentation at `http://127.0.0.1:8000/docs`.

---

### 3. Extension Installation

1. Open Chrome and navigate to `chrome://extensions`.
2. Toggle on **Developer mode** in the top-right corner.
3. Click **Load unpacked**.
4. Select the `extension/` directory from this repository.
5. The **PrivacyLens** shield icon will appear in your Chrome extension toolbar.

---

## 📖 Usage Guide

1. Ensure the **PrivacyLens Backend** is running (`http://127.0.0.1:8000`).
2. Pin and click the **PrivacyLens** extension icon in your Chrome toolbar.
3. Adjust your cookie categories (**Marketing**, **Analytics**, **Functional**, **Data Sale**) according to your privacy preferences.
4. Visit any web page containing a cookie banner (e.g., news sites, e-commerce platforms):
   - PrivacyLens automatically detects the consent container.
   - It extracts the banner structure, requests action synthesis from the backend, and executes the optimal clicks/toggles.
   - Open the popup to inspect the **Action Log**, **Privacy Policy Risk Score (0–100)**, and **Terms of Service Risk Level**.

---

## 🔌 API Reference

| Endpoint | Method | Input Payload | Description |
| :--- | :---: | :--- | :--- |
| `/` | `GET` | None | Service health check status |
| `/synthesize` | `POST` | `DOMRequest` | Analyzes DOM snippet and synthesizes action steps based on user preferences |
| `/analyze_policy` | `POST` | `PolicyRequest` | Calculates risk score (0–100) and extracts key concerns from privacy policy text |
| `/analyze_terms` | `POST` | `TermsRequest` | Evaluates terms & conditions text to assess overall risk level (LOW/MED/HIGH) |
| `/feedback` | `POST` | `FeedbackRequest` | Accepts verified DOM action rules and persists them into `learned_rules.json` |

---

## 🧪 Benchmark & Research Evaluation

PrivacyLens includes a dedicated evaluation framework under `benchmark/` to measure detection rate, execution time, and accuracy across popular real-world websites.

To run the benchmark suite:

```bash
cd benchmark
pip install -r requirements.txt
python -m playwright install
python run_benchmark.py
python analyze_results.py
```

Results and summary metrics will be saved in `benchmark/results/`.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

