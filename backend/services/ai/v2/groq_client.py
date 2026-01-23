"""
GROQ LLM Client for v2 AI Services

Feature: AI Loan Recommendations (F014)
Isolation: This module is independent from core ai_models/*
"""

import os
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from dotenv import load_dotenv
load_dotenv()
logger = logging.getLogger(__name__)


@dataclass
class GroqResponse:
    """Structured response from GROQ API"""
    content: str
    model: str
    tokens_used: int
    success: bool
    error: Optional[str] = None


class GroqClientV2:
    """
    GROQ LLM Client for AI-powered loan recommendations.
    
    Uses GROQ's fast inference API for:
    - Personalized loan analysis
    - Full reasoning chain generation
    - Behavioral insights
    """
    
    def __init__(self):
        self.api_key = os.environ.get("GROQ_API_KEY")
        self.model = "openai/gpt-oss-120b"  # Updated: llama3-8b-8192 was decommissioned
        self.fallback_model = "openai/gpt-oss-120b"  # Fast fallback
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize GROQ client if API key is available"""
        if not self.api_key:
            logger.warning("GROQ_API_KEY not set - LLM features will use fallback mode")
            return
        
        try:
            from groq import Groq
            self.client = Groq(api_key=self.api_key)
            logger.info("GROQ client initialized successfully")
        except ImportError:
            logger.warning("groq package not installed - run: pip install groq")
        except Exception as e:
            logger.error(f"Failed to initialize GROQ client: {e}")
    
    def is_available(self) -> bool:
        """Check if GROQ client is available"""
        return self.client is not None
    
    async def generate_loan_analysis(
        self,
        user_profile: Dict,
        behavioral_data: Dict,
        questionnaire_responses: Optional[Dict] = None
    ) -> GroqResponse:
        """
        Generate comprehensive loan analysis with full reasoning chain.
        
        Args:
            user_profile: User's financial profile data
            behavioral_data: Computed behavioral metrics
            questionnaire_responses: Optional user questionnaire answers
        
        Returns:
            GroqResponse with analysis and recommendations
        """
        if not self.is_available():
            return self._fallback_analysis(user_profile, behavioral_data)
        
        prompt = self._build_analysis_prompt(user_profile, behavioral_data, questionnaire_responses)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": self._get_system_prompt()
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,  # Lower for more consistent analysis
                max_tokens=2000
            )
            
            return GroqResponse(
                content=response.choices[0].message.content,
                model=self.model,
                tokens_used=response.usage.total_tokens,
                success=True
            )
            
        except Exception as e:
            logger.error(f"GROQ API error: {e}")
            return self._fallback_analysis(user_profile, behavioral_data)
    
    async def generate_recommendation_reasoning(
        self,
        recommendation: Dict,
        user_context: Dict
    ) -> GroqResponse:
        """
        Generate detailed reasoning chain for a specific recommendation.
        
        Args:
            recommendation: The loan recommendation to explain
            user_context: User's profile and behavioral context
        
        Returns:
            GroqResponse with full reasoning chain
        """
        if not self.is_available():
            return self._fallback_reasoning(recommendation)
        
        prompt = f"""
Provide a complete reasoning chain for why this loan recommendation is suitable:

**Recommendation:**
- Type: {recommendation.get('loan_type', 'Personal Loan')}
- Provider: {recommendation.get('provider', 'Various')}
- Interest Rate: {recommendation.get('interest_rate', 'N/A')}
- Max Amount: ₹{recommendation.get('max_amount', 0):,.0f}
- Match Score: {recommendation.get('match_score', 0) * 100:.0f}%

**User Context:**
- Monthly Income: ₹{user_context.get('monthly_income', 0):,.0f}
- Credit Score: {user_context.get('credit_score', 650)}
- Employment Type: {user_context.get('employment_type', 'salaried')}
- Existing EMIs: ₹{user_context.get('existing_emis', 0):,.0f}
- Debt-to-Income Ratio: {user_context.get('debt_to_income_ratio', 0):.1f}%

Provide your reasoning in this structure:
1. **Why This Loan Fits**: 
2. **Financial Alignment**: 
3. **Risk Assessment**: 
4. **Potential Benefits**: 
5. **Considerations/Cautions**: 
6. **Recommendation Summary**: 
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a financial advisor providing detailed reasoning for loan recommendations. Be thorough, accurate, and helpful."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=1500
            )
            
            return GroqResponse(
                content=response.choices[0].message.content,
                model=self.model,
                tokens_used=response.usage.total_tokens,
                success=True
            )
            
        except Exception as e:
            logger.error(f"GROQ API error in reasoning: {e}")
            return self._fallback_reasoning(recommendation)
    
    def _get_system_prompt(self) -> str:
        """System prompt for loan analysis"""
        return """You are an expert financial advisor AI specializing in loan recommendations for Indian consumers.

Your role is to:
1. Analyze user's financial profile comprehensively
2. Evaluate behavioral patterns and financial discipline
3. Match suitable loan products with detailed reasoning
4. Provide transparent, explainable recommendations
5. Consider risk factors and suggest improvements
6. Provide a final summary of the entire current answer so that even a person who is new to finance can understand it very very easily.

Always structure your response as JSON with:
{
    "analysis_summary": "Brief overview of user's financial health",
    "behavioral_insights": ["insight1", "insight2"],
    "risk_factors": ["risk1", "risk2"],
    "recommendations": [
        {
            "loan_type": "string",
            "reason": "why this fits",
            "match_score": 0.0-1.0,
            "considerations": ["point1", "point2"]
        }
    ],
    "improvement_suggestions": ["suggestion1", "suggestion2"],
    "reasoning_chain": [
        {"step": 1, "observation": "...", "conclusion": "..."},
        {"step": 2, "observation": "...", "conclusion": "..."}
    ]
}

Be accurate, helpful, and transparent about limitations."""
    
    def _build_analysis_prompt(
        self,
        user_profile: Dict,
        behavioral_data: Dict,
        questionnaire: Optional[Dict]
    ) -> str:
        """Build comprehensive analysis prompt"""
        prompt = f"""
Analyze this user's financial profile and provide personalized loan recommendations:

**Financial Profile:**
- Age: {user_profile.get('age', 30)}
- Monthly Income: ₹{user_profile.get('monthly_income', 50000):,.0f}
- Monthly Expenses: ₹{user_profile.get('monthly_expenses', 25000):,.0f}
- Existing EMIs: ₹{user_profile.get('existing_emis', 0):,.0f}
- Credit Score: {user_profile.get('credit_score', 650)}
- Employment Type: {user_profile.get('employment_type', 'salaried')}

**Computed Behavioral Metrics:**
- Savings Rate: {behavioral_data.get('savings_rate', 0):.1f}%
- Expense Volatility: {behavioral_data.get('expense_volatility', 'stable')}
- Debt Management Score: {behavioral_data.get('debt_management_score', 0):.1f}/100
- Financial Discipline: {behavioral_data.get('financial_discipline', 'moderate')}
"""
        
        if questionnaire:
            prompt += f"""
**User Preferences (from questionnaire):**
- Loan Purpose: {questionnaire.get('loan_purpose', 'Not specified')}
- Preferred Tenure: {questionnaire.get('preferred_tenure', 'Flexible')}
- Risk Tolerance: {questionnaire.get('risk_tolerance', 'Moderate')}
- Priority: {questionnaire.get('priority', 'Low EMI')}
"""
        
        prompt += """
Provide your analysis with full reasoning chain in the specified JSON format.
"""
        return prompt
    
    def _fallback_analysis(self, user_profile: Dict, behavioral_data: Dict) -> GroqResponse:
        """Fallback analysis when GROQ is unavailable"""
        credit_score = user_profile.get('credit_score', 650)
        monthly_income = user_profile.get('monthly_income', 50000)
        
        if credit_score >= 750:
            analysis = "Excellent credit profile - eligible for premium loan products"
        elif credit_score >= 650:
            analysis = "Good credit profile - eligible for standard loan products"
        else:
            analysis = "Building credit - consider secured loans or credit building products"
        
        content = f"""{{
    "analysis_summary": "{analysis}",
    "behavioral_insights": ["Based on profile data analysis"],
    "risk_factors": [],
    "recommendations": [
        {{
            "loan_type": "Personal Loan",
            "reason": "Versatile option for various needs",
            "match_score": 0.75,
            "considerations": ["Compare rates from multiple lenders"]
        }}
    ],
    "improvement_suggestions": ["Maintain payment history", "Keep credit utilization low"],
    "reasoning_chain": [
        {{"step": 1, "observation": "Profile analyzed", "conclusion": "Standard recommendations apply"}}
    ],
    "fallback_mode": true
}}"""
        
        return GroqResponse(
            content=content,
            model="fallback",
            tokens_used=0,
            success=True,
            error="GROQ unavailable - using rule-based fallback"
        )
    
    def _fallback_reasoning(self, recommendation: Dict) -> GroqResponse:
        """Fallback reasoning when GROQ is unavailable"""
        content = f"""
## Loan Recommendation Reasoning

**Why This Loan Fits:**
Based on your profile, this {recommendation.get('loan_type', 'loan')} appears suitable for your needs.

**Financial Alignment:**
The loan amount and terms are within your financial capacity.

**Risk Assessment:**
Standard risk profile based on credit score and income.

**Potential Benefits:**
- Access to funds for your needs
- Competitive interest rates based on profile

**Considerations:**
- Compare offers from multiple lenders
- Ensure EMI fits comfortably in budget

**Summary:**
This recommendation is based on rule-based analysis. For personalized AI insights, ensure GROQ API is configured.
"""
        
        return GroqResponse(
            content=content,
            model="fallback",
            tokens_used=0,
            success=True,
            error="GROQ unavailable - using fallback reasoning"
        )


# Global instance
groq_client_v2 = GroqClientV2()
