from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from schemas import RuleRequest, ConsentRule, AnalyzePolicyRequest, PolicyAnalysis, FeedbackRequest, AnalyzeTermsRequest, TermsAnalysis
from llm_engine import synthesize_rule_from_dom, analyze_privacy_policy, learn_from_feedback, analyze_terms_and_conditions
import database
import json

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    database.init_db()

@app.get("/")
def health_check():
    return {"status": "PrivacyLens Brain Online"}

@app.post("/synthesize", response_model=ConsentRule)
def synthesize_rule(request: RuleRequest):
    print(f"PrivacyLens processing: {request.url}")
    
    # 1. Check Cache
    dom_str = json.dumps(request.dom_structure.dict(exclude_none=True))
    prefs_str = json.dumps(request.user_preferences.dict())
    
    cached_rule = database.get_cached_rule(request.url, dom_str, prefs_str)
    if cached_rule:
        print("Cache HIT - Returning stored rule.")
        return cached_rule

    try:
        # 2. Generate Rule (AI)
        rule = synthesize_rule_from_dom(request.dom_structure, request.url, request.user_preferences)
        
        # 3. Save to Cache
        if rule and rule.outcome != "ERROR":
            database.save_cached_rule(request.url, dom_str, prefs_str, rule.dict())
            
        return rule
    except Exception as e:
        print(f"Server Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze_policy", response_model=PolicyAnalysis)
def analyze_policy_endpoint(request: AnalyzePolicyRequest):
    print(f"Analyzing policy for: {request.url}")
    
    # 1. Check Cache
    cached_analysis = database.get_cached_policy(request.url, request.text)
    if cached_analysis:
        print("Cache HIT - Returning stored analysis.")
        return cached_analysis
        
    try:
        analysis = analyze_privacy_policy(request.text, request.url)
        
        # 2. Save to Cache
        if analysis and analysis.risk_level != "UNKNOWN":
            database.save_cached_policy(request.url, request.text, analysis.dict())
            
        return analysis
    except Exception as e:
        print(f"Policy Analysis Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/feedback")
def receive_feedback(feedback: FeedbackRequest, background_tasks: BackgroundTasks):
    print(f"Received feedback for {feedback.url}")
    # Run learning in background to not block client
    background_tasks.add_task(learn_from_feedback, feedback.url, feedback.rule)
    return {"status": "Feedback received"}

@app.post("/analyze_terms", response_model=TermsAnalysis)
def analyze_terms_endpoint(request: AnalyzeTermsRequest):
    print(f"Analyzing terms for: {request.url}")
    
    # 1. Check Cache
    cached_analysis = database.get_cached_terms(request.url, request.text)
    if cached_analysis:
        print("Cache HIT - Returning stored analysis.")
        return cached_analysis
        
    try:
        analysis = analyze_terms_and_conditions(request.text, request.url)
        
        # 2. Save to Cache
        if analysis and analysis.risk_level != "UNKNOWN":
            database.save_cached_terms(request.url, request.text, analysis.dict())
            
        return analysis
    except Exception as e:
        print(f"Terms Analysis Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
