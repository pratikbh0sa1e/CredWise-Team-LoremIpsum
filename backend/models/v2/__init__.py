# Models v2 Package
"""
Pydantic models for v2 features.
These are independent from core models in server.py.
"""

from .loan_recommendation_models import (
    LoanPurpose,
    RiskTolerance,
    Priority,
    BehavioralQuestionnaire,
    LoanRecommendationRequest,
    RecommendationExplainRequest,
    BehavioralProfile,
    ReasoningStep,
    LoanRecommendation,
    RecommendationExplanation,
    LoanRecommendationResponse,
    ExplainResponse,
    StoredRecommendation,
    UserBehavioralData
)

__all__ = [
    'LoanPurpose',
    'RiskTolerance',
    'Priority',
    'BehavioralQuestionnaire',
    'LoanRecommendationRequest',
    'RecommendationExplainRequest',
    'BehavioralProfile',
    'ReasoningStep',
    'LoanRecommendation',
    'RecommendationExplanation',
    'LoanRecommendationResponse',
    'ExplainResponse',
    'StoredRecommendation',
    'UserBehavioralData'
]
