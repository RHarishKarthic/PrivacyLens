import os
import json
import uuid
import time
import re
import requests
from google import genai
from google.genai import types
from groq import Groq, RateLimitError
from openai import OpenAI
from dotenv import load_dotenv
from schemas import DOMNode, ConsentRule, Action, UserPreferences, PolicyAnalysis, TermsAnalysis

load_dotenv()

# --- CLIENT INITIALIZATION ---
openai_key = os.environ.get("OPENAI_API_KEY")
gemini_key = os.environ.get("GEMINI_API_KEY")
groq_key = os.environ.get("GROQ_API_KEY")
ollama_model = os.environ.get("OLLAMA_MODEL", "llama3")

openai_client = OpenAI(api_key=openai_key) if openai_key else None
genai_client = genai.Client(api_key=gemini_key) if gemini_key else None
groq_client = Groq(api_key=groq_key) if groq_key else None

OLLAMA_URL = "http://localhost:11434/api/chat"
LEARNED_RULES_FILE = "learned_rules.json"

# --- HELPER FUNCTIONS ---

def _call_openai(system_prompt: str, user_message: str) -> dict:
    if not openai_client: return None
    print("Using OpenAI (GPT-4o-mini)...")
    completion = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        response_format={"type": "json_object"}
    )
    return json.loads(completion.choices[0].message.content)

def _call_gemini(system_prompt: str, user_message: str) -> dict:
    if not genai_client: return None
    print("Using Gemini (Flash)...")
    try:
        response = genai_client.models.generate_content(
            model="gemini-flash-latest",
            contents=user_message,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                system_instruction=system_prompt
            )
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"Gemini Error: {e}")
        return None

def _call_groq(system_prompt: str, user_message: str) -> dict:
    if not groq_client: return None
    print("Using Groq (Llama 3)...")
    try:
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            model="llama-3.1-8b-instant",
            temperature=0.0,
            max_tokens=2048, # Increased to prevent cut-off
            response_format={"type": "json_object"},
        )
        return json.loads(chat_completion.choices[0].message.content)
    except RateLimitError as e:
        print(f"Groq Rate Limit: {e}")
        time.sleep(2) 
        return None
    except Exception as e:
        print(f"Groq Error: {e}")
        return None

def _call_ollama(system_prompt: str, user_message: str) -> dict:
    print(f"Using Ollama (Local: {ollama_model})...")
    
    # Auto-optimize settings based on model size
    ctx_limit = 8192
    if "3.2" in ollama_model or "small" in ollama_model:
        # Smaller models are faster but might need slightly less context if RAM is tight, 
        # but 8k is usually safe for 3B models.
        pass 
    
    payload = {
        "model": ollama_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        "format": "json",
        "stream": False,
        "options": {
            "num_ctx": ctx_limit, 
            "temperature": 0.1
        }
    }
    try:
        res = requests.post(OLLAMA_URL, json=payload, timeout=120) # Increased timeout to 120s
        if res.status_code == 200:
            return json.loads(res.json()['message']['content'])
        else:
            print(f"Ollama Error: {res.status_code} - {res.text}")
            return None
    except Exception as e:
        print(f"Ollama Connection Error: {e}")
        return None

# --- LEARNING & FEEDBACK ---

def load_learned_examples(current_domain: str):
    """Load 1-2 relevant examples from learned_rules.json"""
    if not os.path.exists(LEARNED_RULES_FILE):
        return ""
    
    try:
        with open(LEARNED_RULES_FILE, 'r') as f:
            data = json.load(f)
            
        examples_text = "\nFEW-SHOT EXAMPLES (How to structure output):\n"
        count = 0
        for domain, rule in data.items():
            if domain == "stats": continue
            if domain == current_domain: continue # Don't use self as example if re-synthesizing
            
            # Simplified representation for prompt
            outcome = rule.get("outcome", "UNKNOWN")
            actions_summary = ", ".join([f"{a.get('type')} '{a.get('target_text')}'" for a in rule.get("actions", [])])
            
            examples_text += f"- Domain: {domain}\n  Outcome: {outcome}\n  Plan: {actions_summary}\n"
            count += 1
            if count >= 2: break
            
        return examples_text if count > 0 else ""
    except Exception as e:
        print(f"Error loading learned examples: {e}")
        return ""

def learn_from_feedback(url: str, rule: ConsentRule):
    """Save successful rule to learned_rules.json"""
    try:
        data = {}
        if os.path.exists(LEARNED_RULES_FILE):
            with open(LEARNED_RULES_FILE, 'r') as f:
                try:
                    data = json.load(f)
                except json.JSONDecodeError:
                    data = {}
        
        # We store the successful rule, keyed by domain
        # We convert pydantic model to dict
        data[url] = rule.dict()
        
        with open(LEARNED_RULES_FILE, 'w') as f:
            json.dump(data, f, indent=2)
            
        print(f"Learned new rule for {url}")
    except Exception as e:
        print(f"Error saving feedback: {e}")

# --- MAIN LOGIC ---

def synthesize_rule_from_dom(dom: DOMNode, url: str, prefs: UserPreferences) -> ConsentRule:
    dom_json = dom.dict(exclude_none=True)
    
    # Load learned context
    few_shot_context = load_learned_examples(url)

    prompt_context = f"""
    USER PREFERENCES (True=ACCEPT, False=REJECT):
    - Marketing: {prefs.marketing}
    - Analytics: {prefs.analytics}
    - Functional: {prefs.functional}
    - Data Sale: {prefs.data_sale}
    """

    SYSTEM_PROMPT = f"""
    You are PrivacyLens, a Master Privacy Agent.
    {prompt_context}

    GOAL: Apply User Preferences exactly.
    
    {few_shot_context}

    RESTRICTIONS (CRITICAL):
    - DO NOT CLICK "Privacy Policy", "Cookie Policy", "Legal Notice", "Terms and Conditions", "Terms of Service" or "Partners List" links. These navigate away.
    - ONLY CLICK "Manage", "Customize", "Settings", or "Options".
    - If you are unsure, do NOTHING (return empty actions).

    PATTERNS:
    1. ACCORDION: If categories (e.g., "Performance") are headings, CLICK them to reveal toggles.
    2. HIDDEN TOGGLE: If "Marketing" is just a label, the toggle is likely a SIBLING. Target the Label with 'toggle_off'.
    3. SAVE: You MUST click "Save", "Confirm", "Update" or "Allow Selection" to exit.
    
    DECISION LOGIC:
    1. REJECT ALL: Only if "Reject All" button exists AND user wants to reject all.
    2. CUSTOMIZE (Priority):
       - If "Reject All" missing OR mixed prefs.
       - MATCH Categories:
         * User 'Marketing' -> Site 'Targeting', 'Advertising', 'Partners'.
         * User 'Analytics' -> Site 'Performance', 'Statistics'.
         * User 'Functional' -> Site 'Preferences'.
       - ACTION: 'toggle_off'/'toggle_on' matching elements.
       - FINAL: Click 'Save'.
    3. OPEN OPTIONS: If only "Accept" & "Manage" visible, click "Manage".

    JSON OUTPUT:
    {{
      "confidence": <float>,
      "outcome": "CUSTOMIZED" | "REJECT_ALL" | "OPEN_OPTIONS",
      "summary": "Plan: 1. Toggle Marketing 2. Click Save.",
      "actions": [
        {{ "step": 1, "type": "toggle_off", "selector": "...", "target_text": "Marketing Cookies" }},
        {{ "step": 2, "type": "click", "selector": "...", "target_text": "Confirm My Choices" }}
      ]
    }}
    """
    
    user_message = f"Analyze DOM for {url}:\n{json.dumps(dom_json, indent=2)}"
    
    ai_data = None
    
    # Priority Cascade: Local First -> Cloud Fallback
    # Truncating to ~15k chars ensures we stay within the 8k token limit (roughly)
    if not ai_data: ai_data = _call_ollama(SYSTEM_PROMPT, user_message[:15000]) 
    if not ai_data: ai_data = _call_openai(SYSTEM_PROMPT, user_message)
    if not ai_data: ai_data = _call_gemini(SYSTEM_PROMPT, user_message)
    if not ai_data: ai_data = _call_groq(SYSTEM_PROMPT, user_message[:6000]) 

    if ai_data:
        return ConsentRule(
            id=str(uuid.uuid4()),
            domain=url,
            confidence=ai_data.get("confidence", 0.5),
            outcome=ai_data.get("outcome", "UNKNOWN"),
            summary=ai_data.get("summary", "Analysis complete."),
            actions=[Action(**act) for act in ai_data.get("actions", [])]
        )
    else:
        return ConsentRule(id="error", domain=url, confidence=0.0, outcome="ERROR", actions=[])


def analyze_privacy_policy(text: str, url: str) -> PolicyAnalysis:
    SYSTEM_PROMPT = """
    You are a Privacy Policy Auditor. Analyze the provided privacy policy text. 
    
    Task:
    1. Assess the privacy risk (1-100, where 100 is Safest/Most Private, 0 is Risky).
    2. Identify key risks (Data selling, tracking, excessive collection).
    3. Summarize in 3 bullet points.
    4. Assign a Risk Level: "SAFE", "MODERATE", "RISKY", "DANGEROUS".

    Output JSON:
    {
      "score": <int>,
      "risk_level": "SAFE" | "MODERATE" | "RISKY" | "DANGEROUS",
      "summary": "<Markdown string with bullets>"
    }
    """
    
    ai_data = None
    
    # Priority Cascade (Truncate appropriately for each model context)
    if not ai_data: ai_data = _call_ollama(SYSTEM_PROMPT, f"Policy for {url}:\n{text[:6000]}")
    if not ai_data: ai_data = _call_openai(SYSTEM_PROMPT, f"Policy for {url}:\n{text[:50000]}")
    if not ai_data: ai_data = _call_gemini(SYSTEM_PROMPT, f"Policy for {url}:\n{text[:50000]}")
    if not ai_data: ai_data = _call_groq(SYSTEM_PROMPT, f"Policy for {url}:\n{text[:6000]}")

    if ai_data:
        return PolicyAnalysis(**ai_data)
    else:
        return PolicyAnalysis(score=0, risk_level="UNKNOWN", summary="Could not analyze policy.")

def analyze_terms_and_conditions(text: str, url: str) -> TermsAnalysis:
    SYSTEM_PROMPT = """
    You are a Terms and Conditions Analyzer. Analyze the provided text.

    Task:
    1. Summarize the key points of the terms and conditions.
    2. Identify any unusual or potentially harmful clauses (e.g., related to content ownership, liability, arbitration).
    3. Extract the 3-5 most important points as a list of strings.
    4. Assign a Risk Level: "LOW", "MEDIUM", "HIGH".

    Output JSON:
    {
      "summary": "<string>",
      "key_points": ["<string>", "<string>", ...],
      "risk_level": "LOW" | "MEDIUM" | "HIGH"
    }
    """
    
    ai_data = None
    
    # Priority Cascade (Truncate appropriately for each model context)
    if not ai_data: ai_data = _call_ollama(SYSTEM_PROMPT, f"Terms for {url}:\n{text[:6000]}")
    if not ai_data: ai_data = _call_openai(SYSTEM_PROMPT, f"Terms for {url}:\n{text[:50000]}")
    if not ai_data: ai_data = _call_gemini(SYSTEM_PROMPT, f"Terms for {url}:\n{text[:50000]}")
    if not ai_data: ai_data = _call_groq(SYSTEM_PROMPT, f"Terms for {url}:\n{text[:6000]}")

    if ai_data:
        return TermsAnalysis(**ai_data)
    else:
        return TermsAnalysis(summary="Could not analyze terms and conditions.", key_points=[], risk_level="UNKNOWN")

