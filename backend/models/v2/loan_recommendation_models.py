"""
Pydantic Models for AI Loan Recommendations v2

Feature: AI Loan Recommendations (F014)
Isolation: Independent from core models in server.py
"""

from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum


class LoanPurpose(str, Enum):
    """Loan purpose categories"""
    PERSONAL = "personal"
    HOME = "home"
    EDUCATION = "education"
    BUSINESS = "business"
    VEHICLE = "vehicle"
    MEDICAL = "medical"
    WEDDING = "wedding"
    TRAVEL = "travel"
    DEBT_CONSOLIDATION = "debt_consolidation"
    OTHER = "other"


class RiskTolerance(str, Enum):
    """User's risk tolerance level"""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class Priority(str, Enum):
    """User's loan priority"""
    LOW_EMI = "low_emi"
    LOW_INTEREST = "low_interest"
    QUICK_APPROVAL = "quick_approval"
    FLEXIBLE_TENURE = "flexible_tenure"
    MAX_AMOUNT = "max_amount"


# ==================== REQUEST MODELS ====================

class BehavioralQuestionnaire(BaseModel):
    """User questionnaire for behavioral analysis"""
    loan_purpose: LoanPurpose = Field(..., description="Primary purpose for the loan")
    preferred_tenure_months: Optional[int] = Field(None, ge=6, le=360, description="Preferred loan tenure in months")
    risk_tolerance: RiskTolerance = Field(default=RiskTolerance.MODERATE)
    priority: Priority = Field(default=Priority.LOW_EMI)
    urgency: Optional[str] = Field(None, description="How soon do you need the funds?")
    previous_loan_experience: Optional[bool] = Field(None, description="Has taken loans before?")
    preferred_emi_percentage: Optional[float] = Field(None, ge=0, le=50, description="Max % of income for EMI")


class LoanRecommendationRequest(BaseModel):
    """Request model for loan recommendations"""
    user_profile: Optional[Dict] = Field(None, description="User's financial profile (optional, fetched from DB)")
    questionnaire: Optional[BehavioralQuestionnaire] = Field(None, description="User's preferences questionnaire")
    include_reasoning: bool = Field(default=True, description="Include full reasoning chain")
    limit: int = Field(default=5, ge=1, le=10, description="Max recommendations to return")


class RecommendationExplainRequest(BaseModel):
    """Request for explaining a specific recommendation"""
    recommendation_id: str = Field(..., description="ID of recommendation to explain")
    detail_level: str = Field(default="full", description="Level of detail: basic, detailed, full")


# ==================== RESPONSE MODELS ====================

class BehavioralProfile(BaseModel):
    """Computed behavioral profile"""
    savings_rate: float = Field(..., description="Percentage of income saved")
    expense_volatility: str = Field(..., description="stable, moderate, high")
    debt_management_score: float = Field(..., ge=0, le=100)
    financial_discipline: str = Field(..., description="poor, moderate, good, excellent")
    risk_score: float = Field(..., ge=0, le=1)


class ReasoningStep(BaseModel):
    """Single step in reasoning chain"""
    step: int
    observation: str
    conclusion: str


class LoanRecommendation(BaseModel):
    """Single loan recommendation"""
    id: str = Field(..., description="Unique recommendation ID")
    loan_type: str = Field(...)
    provider: str = Field(default="Various Lenders")
    interest_rate_range: str = Field(...)
    max_amount: float = Field(...)
    tenure_range: str = Field(...)
    match_score: float = Field(..., ge=0, le=1, description="How well this matches user")
    behavioral_fit: float = Field(..., ge=0, le=1, description="Behavioral compatibility")
    risk_score: float = Field(..., ge=0, le=1, description="Risk assessment")
    features: List[str] = Field(default_factory=list)
    considerations: List[str] = Field(default_factory=list)
    short_reason: str = Field(..., description="Brief reason for recommendation")


class RecommendationExplanation(BaseModel):
    """Full reasoning chain explanation"""
    recommendation_id: str
    reasoning_chain: List[ReasoningStep]
    why_this_fits: str
    financial_alignment: str
    risk_assessment: str
    potential_benefits: List[str]
    cautions: List[str]
    summary: str


class LoanRecommendationResponse(BaseModel):
    """Complete recommendation response"""
    user_id: str
    analysis_summary: str
    behavioral_profile: BehavioralProfile
    recommendations: List[LoanRecommendation]
    improvement_suggestions: List[str]
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    model_used: str = Field(default="groq")
    is_fallback: bool = Field(default=False)


class ExplainResponse(BaseModel):
    """Response for recommendation explanation"""
    success: bool
    explanation: Optional[RecommendationExplanation]
    error: Optional[str] = None


# ==================== DATABASE MODELS ====================

class StoredRecommendation(BaseModel):
    """Model for storing recommendations in DB"""
    id: str
    user_id: str
    recommendations: List[LoanRecommendation]
    behavioral_profile: BehavioralProfile
    questionnaire_data: Optional[Dict] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime


class UserBehavioralData(BaseModel):
    """Stored behavioral data for user"""
    user_id: str
    financial_actions: List[Dict] = Field(default_factory=list)
    computed_metrics: BehavioralProfile
    updated_at: datetime = Field(default_factory=datetime.utcnow)
