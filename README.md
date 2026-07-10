# PrivacyLens

An AI-powered Chrome extension that autonomously handles cookie consent banners and analyzes privacy policies and terms of service using large language models.

## What It Does

When you visit a website, PrivacyLens:
1. Detects cookie consent banners automatically
2. Reads your preferences (marketing, analytics, functional, data sale)
3. Sends the banner's DOM structure to a local AI backend
4. Executes the correct toggle/click actions to apply your preferences
5. Analyzes the site's privacy policy and terms of service, giving you a risk score

All processing happens locally first (via Ollama), with cloud LLM fallback (OpenAI → Gemini → Groq) if needed.

## Architecture

```
Browser Extension (Chrome MV3)
├── content.js       — DOM analysis, banner detection, action execution
├── background.js    — Service worker, routes messages to backend
├── popup.html/js    — Dashboard UI (settings, logs, risk scores)
└── manifest.json

Backend (Python / FastAPI)
├── main.py          — REST API (5 endpoints)
├── llm_engine.py    — Multi-provider LLM cascade
├── database.py      — SQLite caching layer
└── schemas.py       — Pydantic data models
```

## Requirements

**Backend**
- Python 3.9+
- [Ollama](https://ollama.com) (optional, for local inference)
- At least one API key: OpenAI, Gemini, or Groq

**Extension**
- Google Chrome (Manifest V3)

## Setup

### 1. Backend

```bash
cd backend
pip install -r requirements.txt
```

Create a `.env` file:

```
OPENAI_API_KEY=sk-...        # optional
GEMINI_API_KEY=...           # optional
GROQ_API_KEY=gsk_...         # optional
OLLAMA_MODEL=llama3          # optional, defaults to llama3
```

Start the server:

```bash
python main.py
# Server runs at http://127.0.0.1:8000
```

### 2. Chrome Extension

1. Open Chrome and go to `chrome://extensions`
2. Enable **Developer mode** (top right)
3. Click **Load unpacked** and select the `extension/` folder
4. The PrivacyLens icon appears in your toolbar

## Usage

1. Visit any website with a cookie consent banner
2. PrivacyLens detects and processes it automatically
3. Click the extension icon to see the dashboard:
   - **Action Log**: what was clicked/toggled and why
   - **Policy Score**: 0–100 privacy risk score
   - **Terms Risk**: LOW / MEDIUM / HIGH

### Settings

| Option | Description |
|--------|-------------|
| Marketing | Accept/reject marketing & tracking cookies |
| Analytics | Accept/reject analytics & performance cookies |
| Functional | Accept/reject personalization cookies |
| Data Sale | Accept/reject selling your data (CCPA) |
| Review Mode | Preview actions before they execute |
| Dark Mode | Toggle UI theme |

## API Endpoints

All endpoints are at `http://127.0.0.1:8000`.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health check |
| POST | `/synthesize` | Generate consent rule from DOM |
| POST | `/analyze_policy` | Score a privacy policy |
| POST | `/analyze_terms` | Analyze terms & conditions |
| POST | `/feedback` | Store a successful rule for future use |

## How Banner Detection Works

The extension scores each page element to find consent banners:

- **+points** for keywords: "cookie", "consent", "privacy", "gdpr"
- **+points** for known CMP selectors: OneTrust, TrustArc, Usercentrics, etc.
- **+points** for high `z-index`, fixed/sticky positioning
- Threshold: **25 points** to qualify as a banner

## LLM Cascade Priority

| Priority | Provider | Notes |
|----------|----------|-------|
| 1st | Ollama (local) | Fastest, private, truncates to 15k chars |
| 2nd | OpenAI GPT-4o-mini | Full context |
| 3rd | Gemini Flash | Full context |
| 4th | Groq Llama 3.1 | Budget fallback, truncates to 6k chars |

## Caching

Results are cached in SQLite (`backend/privacylens.db`) using SHA-256 hashes of the DOM, preferences, and policy text. The cache is invalidated automatically if any input changes.

## Learning

When a rule executes successfully and you confirm it, PrivacyLens saves it to `backend/learned_rules.json`. These examples are injected as few-shot context into future prompts, improving accuracy over time.

## Project Structure

```
PrivacyLens-main/
├── backend/
│   ├── main.py
│   ├── llm_engine.py
│   ├── database.py
│   ├── schemas.py
│   ├── requirements.txt
│   ├── learned_rules.json
│   └── privacylens.db
├── extension/
│   ├── manifest.json
│   ├── content.js
│   ├── background.js
│   ├── popup.html
│   ├── popup.js
│   ├── popup.css
│   └── icons/
└── Documentation/
```

## Limitations

- The backend must be running locally; the extension does not work without it
- Ollama requires a GPU or sufficient RAM for acceptable speed
- Highly dynamic banners (JavaScript-rendered after scroll) may be missed
- Shadow DOM traversal adds latency on complex pages
- Cloud LLM keys are billed per use
