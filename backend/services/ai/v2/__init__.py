# AI Services v2 Package
"""
Version 2 AI services with GROQ LLM integration.
Feature: AI Loan Recommendations (F014)
"""

from .loan_recommendation_service import LoanRecommendationServiceV2, loan_recommendation_service_v2
from .groq_client import GroqClientV2, groq_client_v2

__all__ = [
    'LoanRecommendationServiceV2',
    'loan_recommendation_service_v2',
    'GroqClientV2',
    'groq_client_v2'
]
