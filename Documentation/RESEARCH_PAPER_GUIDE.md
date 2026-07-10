# Research Paper Guide: PrivacyLens

This guide maps your existing project onto a standard academic paper structure. Each section explains what to write, what evidence you already have, and what gaps to address before submission.

---

## Suggested Title

> **PrivacyLens: An Autonomous LLM-Powered Browser Agent for Cookie Consent Management and Privacy Policy Analysis**

Alternative (more formal):
> **Automating Privacy Preference Enforcement on the Web: A Large Language Model Approach**

---

## Target Venues

| Venue | Type | Fit |
|-------|------|-----|
| USENIX Security | Conference | Strong — privacy + systems |
| IEEE S&P (Oakland) | Conference | Strong — strong evaluation needed |
| PETS (Privacy Enhancing Technologies) | Workshop/Journal | Very strong — directly on-topic |
| WWW / TheWebConf | Conference | Good — browser/web focus |
| ACM CCS | Conference | Good — security + usability |
| CHI | Conference | Good if you focus on UX + user study |

For a first paper or course project, aim for a **workshop** at USENIX/CCS or a **short paper** at PETS.

---

## Paper Structure

### 1. Abstract (150–200 words)

Write this last. It should answer:
- What problem? (Cookie consent is broken — dark patterns, user fatigue, GDPR compliance burden)
- What did you build? (A browser extension + local LLM backend)
- What is the key technical contribution? (Multi-provider LLM cascade + DOM-aware rule synthesis)
- What did you evaluate? (X websites, Y% success rate, Z ms latency)
- What is the takeaway?

**You need**: Final evaluation numbers to fill in X, Y, Z.

---

### 2. Introduction (~1 page)

**Story to tell:**
- Cookie consent banners are legally required (GDPR, CCPA) but universally frustrating
- Most users click "Accept All" rather than customizing — this is the exact failure mode GDPR tried to prevent
- Existing tools (uBlock, I Don't Care About Cookies) use static rule lists that require constant maintenance
- PrivacyLens takes a different approach: use an LLM to understand the banner semantics and act on behalf of the user

**Claims to stake (pick 2–3):**
1. LLM-based rule synthesis generalizes to unseen banners without site-specific rules
2. A local-first LLM cascade preserves privacy while maintaining robustness
3. Few-shot learning from user feedback improves accuracy over time

**End with**: a crisp list of contributions, e.g.:
> We make the following contributions:
> - A DOM sanitization pipeline that reduces token usage by X% while preserving banner structure
> - A multi-provider LLM cascade with deterministic fallback
> - An empirical evaluation across N websites from M categories

---

### 3. Background & Related Work (~1.5 pages)

#### 3.1 Cookie Consent Mechanisms
- GDPR Article 7 requirements (freely given, specific, informed, unambiguous)
- Consent Management Platforms (CMPs): OneTrust, TrustArc, Cookiebot
- Dark patterns in consent UIs (Nouwens et al., 2020; Utz et al., 2019)

#### 3.2 Automated Consent Tools
- **Static blockers**: I Don't Care About Cookies, uBlock Origin — cite their limitations (list staleness, maintenance burden)
- **Consent-o-Matic**: Academic browser extension using declarative rules (cite: Khandelwal et al., 2023)
- **SuperAgent**: Another automated tool — compare directly

#### 3.3 LLMs for Web Interaction
- WebGPT, WebAgent, SeeAct — LLMs acting on web pages
- DOM understanding with LLMs — discuss token constraints
- Structured output / JSON mode — why it matters for reliability

#### 3.4 Privacy Policy Analysis
- PrivacyCheck, Polisis, APP-350 dataset
- Automated NLP for policy comprehension

**Gap you fill**: None of the above combines *automated consent execution* + *LLM-generalized rule synthesis* + *local inference* in a single deployable extension.

---

### 4. System Design (~2 pages)

This is where you describe what you built. Use your existing code directly.

#### 4.1 Overview
Include a system diagram:
```
[Browser Tab] → [content.js: Banner Detection]
                        ↓
               [DOM Sanitization Pipeline]
                        ↓
              [background.js: Service Worker]
                        ↓
           [FastAPI Backend: /synthesize]
                        ↓
           [LLM Engine: Cascade (Ollama→OpenAI→Gemini→Groq)]
                        ↓
           [ConsentRule (JSON)] → [Action Executor]
```

#### 4.2 Banner Detection
Describe your scoring algorithm:
- Known CMP selector matching (9 CMPs)
- Keyword scoring: "cookie", "privacy", "gdpr", "consent"
- Layout heuristics: z-index > 500, fixed/sticky positioning
- Threshold: 25 points
- Shadow DOM traversal

#### 4.3 DOM Sanitization
Key design decisions to justify:
- **Depth limit (12 levels)**: Why? Without it, a typical page DOM exceeds 100k tokens
- **Tag allowlist**: Only interactive tags — reduces noise
- **Class truncation (max 5)**: Prevents token bloat from utility CSS frameworks
- **Keyword filtering**: Only subtrees containing privacy-relevant terms

Present a table: average DOM size before vs. after sanitization.

#### 4.4 LLM Rule Synthesis
Describe the prompt structure:
- System prompt: user preferences, decision logic, output schema
- Few-shot examples: injected from `learned_rules.json`
- User message: sanitized DOM as JSON

Explain the cascade:
- Why Ollama first? Privacy + no API cost
- Why the fallback order? Cost vs. reliability tradeoff

Show the output schema (ConsentRule with typed actions).

#### 4.5 Action Execution
- CSS selector matching with text fallback
- Event simulation (mouseover → mousedown → mouseup → click)
- Safety check: blocks navigation to policy links

#### 4.6 Caching
- SHA-256 hash of (DOM, preferences) for consent rules
- SHA-256 hash of policy text for analyses
- Cache hit avoids LLM call entirely

#### 4.7 Privacy Policy & Terms Analysis
Describe the two secondary endpoints and their output schemas.

---

### 5. Implementation (~0.5 pages)

Short section, just facts:
- Chrome Extension: Manifest V3, ~8,000 lines JS
- Backend: FastAPI + Python 3.9+, ~600 lines
- Storage: SQLite3 (caching), JSON file (learned rules)
- LLM providers: Ollama (llama3), GPT-4o-mini, Gemini Flash, Groq Llama 3.1-8b

---

### 6. Evaluation (~2 pages)

**This is your weakest section right now** — the `PrivacyLens_Visual_Benchmark_Report.pdf` has some results but you need to structure them formally. Here is the evaluation plan:

#### 6.1 Dataset
Select a benchmark set of websites. Suggested approach:
- Top 100 Alexa/Tranco sites that show consent banners
- Sample across categories: news, e-commerce, social, gov
- Include known CMP types: OneTrust, TrustArc, custom

#### 6.2 Metrics
| Metric | Definition |
|--------|-----------|
| Detection Rate | % of banners correctly identified |
| Action Success Rate | % of rules executed without error |
| Preference Accuracy | % of toggled elements matching user intent |
| Latency (p50/p95) | End-to-end time from page load to action complete |
| Cache Hit Rate | % of repeat visits served from cache |
| LLM Provider Distribution | % calls handled by each provider |

#### 6.3 Baseline Comparisons
Compare against:
- **Consent-o-Matic**: gold standard academic tool
- **I Don't Care About Cookies**: popular extension
- **Manual**: human clicking as upper bound

#### 6.4 Ablation Studies
Run with and without:
- Few-shot learning (does `learned_rules.json` help?)
- DOM sanitization (what happens with full DOM?)
- Cascade (what if Ollama-only? Cloud-only?)

#### 6.5 Privacy Policy Analysis Quality
- Compare LLM risk scores against human expert labels on a sample of 20–30 policies
- Report agreement rate (Cohen's kappa or simple %)

---

### 7. Discussion (~1 page)

#### 7.1 Generalization vs. Accuracy Tradeoff
LLMs generalize to new banners but may hallucinate selectors. Static rule lists (Consent-o-Matic) are precise but require maintenance. Where does PrivacyLens sit?

#### 7.2 Privacy of the Privacy Tool
Irony: analyzing privacy policies while sending DOM data to cloud APIs. Address this:
- Ollama-first design mitigates this
- DOM sanitization removes PII (user content, form values)
- No user browsing history leaves the device

#### 7.3 Adversarial Banners
Websites could detect PrivacyLens and present a different UI. Discuss this threat model and potential defenses.

#### 7.4 GDPR Compliance of Automated Consent
Legal question: does automated consent constitute "freely given" consent under GDPR? Cite legal literature. This is an open question.

---

### 8. Limitations (~0.5 pages)

Be honest — reviewers will raise these anyway:
- Requires local backend; not plug-and-play for non-technical users
- Cloud LLM fallback has per-call cost and latency
- Highly dynamic banners (appear after scroll/interaction) may be missed
- Shadow DOM traversal is best-effort — some implementations are too deep
- No user study — unknown if users trust/understand the tool's decisions
- Evaluation on English-language sites only

---

### 9. Conclusion (~0.5 pages)

- Restate the problem
- Summarize what you built and showed
- One sentence on the broader implication (LLMs can viably replace hand-crafted rule lists for web automation)
- Future work: user study, mobile browsers, on-device models (Phi-3, Gemma)

---

## What You Need to Do Before Submitting

### Must-Have (Blockers)

- [ ] **Formal evaluation**: Run against 50–100 real websites, record action success rate per CMP type
- [ ] **Baseline comparison**: Run Consent-o-Matic on the same sites for head-to-head numbers
- [ ] **Latency measurements**: Record p50/p95 end-to-end time per LLM provider
- [ ] **Read your existing PDFs**: `PrivacyLens_Visual_Benchmark_Report.pdf` likely has some results — extract and formalize them

### Should-Have

- [ ] **DOM size table**: Before/after sanitization token counts on 10 sample sites
- [ ] **Ablation on few-shot learning**: Does the learned_rules.json actually help? Run with/without
- [ ] **Policy analysis quality check**: Expert labels on 20 privacy policies vs. LLM scores

### Nice-to-Have

- [ ] **User study** (5–10 participants): Do users trust the decisions? Do they understand the UI?
- [ ] **Error analysis**: Categorize the failure cases — wrong selector? Wrong intent? Missing banner?

---

## Suggested Paper Length

| Venue type | Length |
|------------|--------|
| Full conference paper | 10–12 pages (ACM) or 14–16 (IEEE) |
| Short/workshop paper | 4–6 pages |
| Course project report | 8–12 pages |

---

## Improvement Suggestions for the System

The following changes would strengthen both the paper and the tool:

### High Impact

1. **Confidence calibration**: The `confidence` field is returned by the LLM but never validated. Add a post-hoc check: did the selectors actually resolve in the DOM? Use this to recalibrate confidence and detect hallucinations.

2. **Provider-aware truncation**: Ollama truncates to 15k chars and Groq to 6k, but this is a hard cut — it may slice mid-element. Replace with a smarter subtree pruner that keeps complete DOM nodes up to a token budget.

3. **Action verification**: After executing actions, verify the banner is gone (DOM check). If still present, retry with a modified prompt. This closes the feedback loop automatically without user input.

4. **Structured logging**: Currently logs go to the console. Write structured JSON logs to a file for offline analysis — essential for your evaluation section.

### Medium Impact

5. **Cache TTL**: The SQLite cache has no expiry. Websites update their banners. Add a 7-day TTL.

6. **Shadow DOM fallback**: When shadow DOM traversal fails, fall back to `innerText` extraction of the host element. Some CMPs (Cookiebot) use deep shadow trees.

7. **Selector confidence**: When the LLM returns a selector that matches 0 or >5 elements, flag it. Ambiguous selectors cause wrong clicks.

### Lower Impact

8. **OpenAI model update**: The code uses `gpt-4o-mini`. Consider making the model name configurable in `.env` so users can swap to `gpt-4o` or a future model without editing code.

9. **Review mode UX**: Currently review mode just delays execution. Show the user a diff of what will be toggled (on/off) before confirming — makes it more transparent.

10. **CCPA vs. GDPR detection**: Use the site's geo-IP or `.com`/`.eu` TLD to tailor the prompt — CCPA banners have different semantics (opt-out vs. opt-in).

---

## References to Cite

These are real, citable papers for your related work section:

- Nouwens et al. (2020). *Dark Patterns after the GDPR: Scraping Consent Pop-ups and Demonstrating their Influence.* CHI 2020.
- Utz et al. (2019). *(Un)informed Consent: Studying GDPR Consent Notices in the Field.* CCS 2019.
- Matte et al. (2020). *Do Cookie Banners Respect my Choice? Measuring Legal Compliance of Banners from IAB Europe's Transparency and Consent Framework.* IEEE S&P 2020.
- Khandelwal et al. (2023). *Consent-o-Matic: Automatically Answering Consent Popups.* (Look up exact citation)
- Habib et al. (2022). *Okay, Whatever: An Analysis of Apathy Toward Privacy Notices.* CHI 2022.
- Liu et al. (2023). *SeeAct: GPT-4V(ision) is a Generalist Web Agent, if Backed by Web-Grounding.* (For web agent background)
- Zimmeck et al. (2017). *Automated Analysis of Privacy Requirements for Mobile Apps.* NDSS 2017. (For policy analysis background)
