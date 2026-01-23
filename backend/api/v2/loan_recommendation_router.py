"""
AI Loan Recommendations API Router v2

Feature: AI Loan Recommendations (F014)
Endpoints: /api/v2/loan-recommendations/*
Isolation: Independent from core routes in server.py
"""

import sys
import os
import logging
from typing import Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from models.v2.loan_recommendation_models import (
    LoanRecommendationRequest,
    RecommendationExplainRequest,
    BehavioralQuestionnaire,
    LoanRecommendationResponse,
    ExplainResponse
)
from services.ai.v2.loan_recommendation_service import loan_recommendation_service_v2
from config.feature_flags import is_feature_enabled

logger = logging.getLogger(__name__)

# Security scheme for auth
security = HTTPBearer()

# Create isolated router with v2 prefix
loan_recommendation_router = APIRouter(
    prefix="/v2/loan-recommendations",
    tags=["v2-loan-recommendations"],
    responses={
        404: {"description": "Not found"},
        403: {"description": "Feature not enabled"}
    }
)


# ==================== DEPENDENCY FUNCTIONS ====================

async def get_current_user_v2(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Get current user from JWT token.
    Re-uses the auth logic from server.py
    """
    try:
        # Import dependencies from server.py (read-only)
        from server import SECRET_KEY, ALGORITHM, get_user_by_email
        import jwt
        
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
        try:
            payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
            email: str = payload.get("sub")
            token_type: str = payload.get("type")
            
            if email is None or token_type != "access":
                raise credentials_exception
                
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.PyJWTError:
            raise credentials_exception
        
        user = await get_user_by_email(email)
        if user is None:
            raise credentials_exception
        
        return user
        
    except ImportError as e:
        logger.error(f"Could not import auth dependencies: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service unavailable"
        )


async def get_user_profile(user_id: str) -> Optional[Dict]:
    """
    Fetch user profile from database by user_id
    Also checks file-based storage as fallback
    """
    import json
    from pathlib import Path
    
    try:
        from server import DATABASE_AVAILABLE, db, user_profiles, ROOT_DIR
        
        # 1. Try MongoDB
        if DATABASE_AVAILABLE:
            profile = await db.user_profiles.find_one({"user_id": user_id}, {"_id": 0})
            if profile:
                logger.info(f"Found profile in DB for {user_id}")
                return profile
        
        # 2. Try in-memory storage
        if user_id in user_profiles:
            return user_profiles[user_id]
        
        for profile in user_profiles.values():
            if profile.get("user_id") == user_id:
                return profile
        
        # 3. Try JSON file storage (fallback)
        try:
            profiles_file = ROOT_DIR / 'user_profiles.json'
            if profiles_file.exists():
                with open(profiles_file, 'r') as f:
                    profiles_data = json.load(f)
                
                if user_id in profiles_data:
                    return profiles_data[user_id]
                
                for key, profile in profiles_data.items():
                    if profile.get('user_id') == user_id:
                        return profile
        except Exception as file_error:
            logger.warning(f"Could not read profiles file: {file_error}")
        
        logger.warning(f"No profile found for user_id: {user_id}")
        return None
        
    except Exception as e:
        logger.error(f"Error fetching profile: {e}")
        return None


def check_feature_enabled():
    """Dependency to check if feature is enabled"""
    if not is_feature_enabled("v2_ai_loan_recommendations"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="AI Loan Recommendations feature is not enabled"
        )
    return True


# ==================== API ENDPOINTS ====================

@loan_recommendation_router.get(
    "/",
    response_model=Dict,
    summary="Get personalized loan recommendations",
    description="Get AI-powered personalized loan recommendations based on user profile"
)
async def get_loan_recommendations(
    limit: int = 5,
    include_reasoning: bool = True,
    _feature_check: bool = Depends(check_feature_enabled),
    current_user: dict = Depends(get_current_user_v2)
):
    """
    Get personalized loan recommendations.
    
    - **limit**: Maximum number of recommendations (1-10)
    - **include_reasoning**: Include LLM-powered analysis
    """
    try:
        # Fetch actual user profile from database
        user_profile = await get_user_profile(current_user['id'])
        
        if not user_profile:
            # Use basic profile from user data if profile not found
            logger.warning(f"No profile found for user {current_user['id']}, using default values")
            user_profile = {
                "user_id": current_user['id'],
                "name": current_user.get('full_name', 'User'),
                "age": 25,  # Default
                "monthly_income": 50000,
                "monthly_expenses": 25000,
                "existing_emis": 0,
                "credit_score": 650,
                "employment_type": "salaried"
            }
        else:
            # Add user_id to profile if not present
            user_profile['user_id'] = current_user['id']
        
        result = await loan_recommendation_service_v2.generate_recommendations(
            user_profile=user_profile,
            questionnaire=None,
            include_reasoning=include_reasoning,
            limit=min(limit, 10)
        )
        
        return {
            "success": True,
            "data": result,
            "profile_used": {
                "age": user_profile.get('age'),
                "monthly_income": user_profile.get('monthly_income'),
                "credit_score": user_profile.get('credit_score'),
                "employment_type": user_profile.get('employment_type')
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate recommendations: {str(e)}"
        )


@loan_recommendation_router.post(
    "/analyze",
    response_model=Dict,
    summary="Deep loan analysis with questionnaire",
    description="Get comprehensive loan analysis with behavioral questionnaire"
)
async def analyze_with_questionnaire(
    request: LoanRecommendationRequest,
    _feature_check: bool = Depends(check_feature_enabled),
    current_user: dict = Depends(get_current_user_v2)
):
    """
    Generate deep loan analysis with user questionnaire.
    
    Includes:
    - Behavioral profile computation
    - Questionnaire-based preference matching
    - Full LLM-powered reasoning chain
    """
    try:
        # Fetch actual user profile from database
        user_profile = await get_user_profile(current_user['id'])
        
        if not user_profile:
            # Use provided profile or default
            user_profile = request.user_profile or {
                "user_id": current_user['id'],
                "age": 25,
                "monthly_income": 50000,
                "monthly_expenses": 25000,
                "existing_emis": 0,
                "credit_score": 650,
                "employment_type": "salaried"
            }
        else:
            user_profile['user_id'] = current_user['id']
            logger.info(f"Using actual profile for {current_user['id']}: age={user_profile.get('age')}")
        
        # Convert questionnaire to dict if provided
        questionnaire_dict = None
        if request.questionnaire:
            questionnaire_dict = {
                "loan_purpose": request.questionnaire.loan_purpose.value,
                "preferred_tenure": request.questionnaire.preferred_tenure_months,
                "risk_tolerance": request.questionnaire.risk_tolerance.value,
                "priority": request.questionnaire.priority.value,
                "urgency": request.questionnaire.urgency,
                "previous_loan_experience": request.questionnaire.previous_loan_experience,
                "preferred_emi_percentage": request.questionnaire.preferred_emi_percentage
            }
        
        result = await loan_recommendation_service_v2.generate_recommendations(
            user_profile=user_profile,
            questionnaire=questionnaire_dict,
            include_reasoning=request.include_reasoning,
            limit=request.limit
        )
        
        return {
            "success": True,
            "data": result,
            "questionnaire_used": questionnaire_dict is not None,
            "profile_used": {
                "age": user_profile.get('age'),
                "monthly_income": user_profile.get('monthly_income'),
                "credit_score": user_profile.get('credit_score')
            }
        }
        
    except Exception as e:
        logger.error(f"Error in loan analysis: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze: {str(e)}"
        )


@loan_recommendation_router.post(
    "/explain",
    response_model=Dict,
    summary="Get full reasoning chain for recommendation",
    description="Generate detailed explanation for why a recommendation was made"
)
async def explain_recommendation(
    request: RecommendationExplainRequest,
    _feature_check: bool = Depends(check_feature_enabled),
    current_user: dict = Depends(get_current_user_v2)
):
    """
    Generate full reasoning chain explanation.
    
    - **recommendation_id**: ID of the recommendation to explain
    - **detail_level**: basic, detailed, or full
    """
    try:
        # Fetch actual user profile
        user_profile = await get_user_profile(current_user['id'])
        
        if not user_profile:
            user_profile = {
                "user_id": current_user['id'],
                "monthly_income": 50000,
                "credit_score": 650,
                "employment_type": "salaried",
                "existing_emis": 0
            }
        
        # Create recommendation context
        sample_recommendation = {
            "id": request.recommendation_id,
            "loan_type": "Personal Loan - Premium",
            "provider": "Premium Lenders Network",
            "interest_rate": "10.5% - 14%",
            "max_amount": 1500000,
            "match_score": 0.85,
            "behavioral_fit": 0.80,
            "features": ["Quick approval", "No collateral", "Flexible repayment"]
        }
        
        result = await loan_recommendation_service_v2.explain_recommendation(
            recommendation=sample_recommendation,
            user_profile=user_profile
        )
        
        return {
            "success": True,
            "data": result,
            "detail_level": request.detail_level
        }
        
    except Exception as e:
        logger.error(f"Error explaining recommendation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate explanation: {str(e)}"
        )


@loan_recommendation_router.get(
    "/behavioral-profile",
    response_model=Dict,
    summary="Get computed behavioral profile",
    description="Get user's computed behavioral profile based on financial data"
)
async def get_behavioral_profile(
    _feature_check: bool = Depends(check_feature_enabled),
    current_user: dict = Depends(get_current_user_v2)
):
    """
    Get computed behavioral profile.
    
    Returns:
    - Savings rate
    - Expense volatility
    - Debt management score
    - Financial discipline rating
    - Risk factors
    """
    try:
        # Fetch actual user profile
        user_profile = await get_user_profile(current_user['id'])
        
        if not user_profile:
            return {
                "success": False,
                "error": "Profile not found. Please complete your profile setup first.",
                "data": None
            }
        
        behavioral = loan_recommendation_service_v2.compute_behavioral_profile(user_profile)
        
        return {
            "success": True,
            "data": {
                "user_id": current_user['id'],
                "profile_summary": {
                    "name": user_profile.get('name', 'User'),
                    "age": user_profile.get('age'),
                    "monthly_income": user_profile.get('monthly_income'),
                    "credit_score": user_profile.get('credit_score')
                },
                "behavioral_profile": behavioral
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting behavioral profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to compute profile: {str(e)}"
        )


@loan_recommendation_router.get(
    "/health",
    summary="Health check for v2 loan recommendations API",
    description="Check if the API and its dependencies are healthy"
)
async def health_check():
    """Health check endpoint (no auth required)"""
    from services.ai.v2.groq_client import groq_client_v2
    
    return {
        "status": "healthy",
        "feature": "v2_ai_loan_recommendations",
        "groq_available": groq_client_v2.is_available(),
        "version": "2.0.0"
    }
