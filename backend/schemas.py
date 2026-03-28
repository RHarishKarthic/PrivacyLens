from pydantic import BaseModel
from typing import List, Optional, Dict

class DOMNode(BaseModel):
    tag: str
    classes: List[str] = []
    id: Optional[str] = None
    attributes: Dict[str, str] = {}
    text_preview: Optional[str] = None
    children: List['DOMNode'] = []

class UserPreferences(BaseModel):
    marketing: bool = False
    analytics: bool = False
    functional: bool = False
    data_sale: bool = False

class Action(BaseModel):
    step: int
    type: str
    selector: str
    target_text: Optional[str] = None
    description: Optional[str] = ""

class ConsentRule(BaseModel):
    id: str
    domain: str
    confidence: float
    outcome: str = "UNKNOWN"
    summary: str = "Processing..."
    actions: List[Action]

class RuleRequest(BaseModel):
    url: str
    dom_structure: DOMNode
    user_preferences: UserPreferences

class AnalyzePolicyRequest(BaseModel):
    url: str
    text: str

class FeedbackRequest(BaseModel):
    url: str
    rule: ConsentRule
    user_preferences: UserPreferences

class PolicyAnalysis(BaseModel):
    score: int
    summary: str
    risk_level: str

class AnalyzeTermsRequest(BaseModel):
    url: str
    text: str

class TermsAnalysis(BaseModel):
    summary: str
    key_points: List[str]
    risk_level: str

DOMNode.update_forward_refs()