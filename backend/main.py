from fastapi import FastAPI
from pydantic import BaseModel
from groq import Groq
from fastapi.middleware.cors import CORSMiddleware
import json

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = Groq(api_key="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")

class PolicyData(BaseModel):
    text: str
    url: str

@app.post("/analyze")
async def analyze_policy(data: PolicyData):
    prompt = (
        "Analyze this privacy policy text. Return ONLY a JSON object with keys: "
        "'risk_score' (1-10), 'verdict' (SAFE/RISKY), and 'summary' (array of 3 strings)."
    )
    
    completion = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": data.text[:4000]}
        ],
        response_format={"type": "json_object"}
    )
    return json.loads(completion.choices[0].message.content)