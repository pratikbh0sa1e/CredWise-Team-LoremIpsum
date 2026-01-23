"""
AI Loan Recommendation Service v2

Feature: AI Loan Recommendations (F014)
Isolation: Independent from core ai_models/*
LLM: GROQ API integration
"""

import os
import uuid
import json
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from .groq_client import groq_client_v2, GroqResponse

load_dotenv()
logger = logging.getLogger(__name__)


class LoanRecommendationServiceV2:
    """
    AI-powered loan recommendation service with:
    - GROQ LLM integration for personalized analysis
    - Behavioral profile computation from existing data
    - Questionnaire-based preference capture
    - Full reasoning chain explainability
    """
    
    def __init__(self):
        self.groq = groq_client_v2
        self.loan_products = self._initialize_loan_products()
    
    def _initialize_loan_products(self) -> List[Dict]:
        """Initialize available loan products database"""
        return [
            {
                "id": "personal_premium",
                "type": "Personal Loan - Premium",
                "provider": "Premium Lenders Network",
                "interest_rate_min": 10.5,
                "interest_rate_max": 14.0,
                "max_amount": 2500000,
                "min_credit_score": 750,
                "tenure_min": 12,
                "tenure_max": 60,
                "features": ["Quick approval", "No collateral", "Flexible repayment", "Top-up facility"],
                "suitable_for": ["personal", "medical", "wedding", "travel"]
            },
            {
                "id": "personal_standard",
                "type": "Personal Loan - Standard",
                "provider": "Multiple Banks",
                "interest_rate_min": 14.0,
                "interest_rate_max": 18.0,
                "max_amount": 1000000,
                "min_credit_score": 650,
                "tenure_min": 12,
                "tenure_max": 48,
                "features": ["Moderate processing time", "Income-based limit", "EMI flexibility"],
                "suitable_for": ["personal", "medical", "wedding", "debt_consolidation"]
            },
            {
                "id": "home_loan",
                "type": "Home Loan",
                "provider": "Major Banks & HFCs",
                "interest_rate_min": 8.5,
                "interest_rate_max": 10.5,
                "max_amount": 10000000,
                "min_credit_score": 700,
                "tenure_min": 60,
                "tenure_max": 360,
                "features": ["Tax benefits u/s 80C & 24", "Long tenure", "Balance transfer option"],
                "suitable_for": ["home"]
            },
            {
                "id": "education_loan",
                "type": "Education Loan",
                "provider": "Banks & NBFCs",
                "interest_rate_min": 8.5,
                "interest_rate_max": 12.0,
                "max_amount": 2000000,
                "min_credit_score": 600,
                "tenure_min": 60,
                "tenure_max": 180,
                "features": ["Moratorium period", "Tax benefits u/s 80E", "Covers all expenses"],
                "suitable_for": ["education"]
            },
            {
                "id": "business_loan",
                "type": "Business Loan",
                "provider": "Business Lenders",
                "interest_rate_min": 14.0,
                "interest_rate_max": 22.0,
                "max_amount": 5000000,
                "min_credit_score": 680,
                "tenure_min": 12,
                "tenure_max": 84,
                "features": ["Working capital", "Equipment purchase", "Business expansion"],
                "suitable_for": ["business"]
            },
            {
                "id": "vehicle_loan",
                "type": "Vehicle Loan",
                "provider": "Auto Financiers",
                "interest_rate_min": 8.0,
                "interest_rate_max": 14.0,
                "max_amount": 3000000,
                "min_credit_score": 650,
                "tenure_min": 12,
                "tenure_max": 84,
                "features": ["Up to 90% financing", "Quick disbursement", "Flexible EMI"],
                "suitable_for": ["vehicle"]
            },
            {
                "id": "debt_consolidation",
                "type": "Debt Consolidation Loan",
                "provider": "Specialized Lenders",
                "interest_rate_min": 12.0,
                "interest_rate_max": 16.0,
                "max_amount": 1500000,
                "min_credit_score": 620,
                "tenure_min": 12,
                "tenure_max": 60,
                "features": ["Lower overall interest", "Single EMI", "Credit score improvement"],
                "suitable_for": ["debt_consolidation", "personal"]
            },
            # Products for LOW CREDIT SCORE users (below 600)
            {
                "id": "secured_personal_loan",
                "type": "Secured Personal Loan",
                "provider": "NBFCs & Banks",
                "interest_rate_min": 12.0,
                "interest_rate_max": 18.0,
                "max_amount": 500000,
                "min_credit_score": 300,  # Available for low credit
                "tenure_min": 12,
                "tenure_max": 36,
                "features": ["Collateral-based approval", "Lower interest than unsecured", "Credit building opportunity"],
                "suitable_for": ["personal", "medical", "wedding", "debt_consolidation"]
            },
            {
                "id": "gold_loan",
                "type": "Gold Loan",
                "provider": "Gold Loan Specialists",
                "interest_rate_min": 7.0,
                "interest_rate_max": 12.0,
                "max_amount": 2000000,
                "min_credit_score": 0,  # No credit score required
                "tenure_min": 3,
                "tenure_max": 36,
                "features": ["No credit score needed", "Quick disbursement", "Lower interest rates", "Flexible repayment"],
                "suitable_for": ["personal", "medical", "wedding", "business", "emergency"]
            },
            {
                "id": "credit_builder_loan",
                "type": "Credit Builder Loan",
                "provider": "Fintech Partners",
                "interest_rate_min": 8.0,
                "interest_rate_max": 15.0,
                "max_amount": 100000,
                "min_credit_score": 0,  # Designed for no/low credit
                "tenure_min": 6,
                "tenure_max": 24,
                "features": ["Build credit history", "Small ticket size", "Monthly reporting to bureaus", "Easy approval"],
                "suitable_for": ["personal", "credit_building"]
            },
            {
                "id": "two_wheeler_loan",
                "type": "Two Wheeler Loan",
                "provider": "Auto Finance Companies",
                "interest_rate_min": 9.0,
                "interest_rate_max": 16.0,
                "max_amount": 300000,
                "min_credit_score": 400,  # Lower requirement
                "tenure_min": 12,
                "tenure_max": 48,
                "features": ["Asset-backed", "Low down payment", "Quick approval", "EMI as low as ₹2,000"],
                "suitable_for": ["vehicle", "personal"]
            }
        ]
    
    def compute_behavioral_profile(self, user_profile: Dict) -> Dict:
        """
        Compute behavioral profile from existing user data.
        
        Args:
            user_profile: User's financial profile
            
        Returns:
            Computed behavioral metrics
        """
        monthly_income = user_profile.get('monthly_income', 50000)
        monthly_expenses = user_profile.get('monthly_expenses', 25000)
        existing_emis = user_profile.get('existing_emis', 0)
        credit_score = user_profile.get('credit_score', 650)
        age = user_profile.get('age', 30)
        employment_type = user_profile.get('employment_type', 'salaried')
        
        # Calculate savings rate
        disposable = monthly_income - monthly_expenses - existing_emis
        savings_rate = (disposable / monthly_income * 100) if monthly_income > 0 else 0
        
        # Determine expense volatility (simplified - could use historical data)
        expense_ratio = monthly_expenses / monthly_income if monthly_income > 0 else 0
        if expense_ratio < 0.4:
            expense_volatility = "low"
        elif expense_ratio < 0.6:
            expense_volatility = "moderate"
        else:
            expense_volatility = "high"
        
        # Calculate debt management score
        debt_to_income = (existing_emis / monthly_income * 100) if monthly_income > 0 else 0
        if debt_to_income == 0:
            debt_score = 90
        elif debt_to_income < 20:
            debt_score = 80
        elif debt_to_income < 35:
            debt_score = 65
        elif debt_to_income < 50:
            debt_score = 45
        else:
            debt_score = 25
        
        # Factor in credit score
        credit_factor = (credit_score - 300) / 550  # Normalize to 0-1
        debt_management_score = debt_score * 0.6 + credit_factor * 100 * 0.4
        
        # Determine financial discipline
        if savings_rate > 30 and credit_score >= 750:
            financial_discipline = "excellent"
        elif savings_rate > 20 and credit_score >= 700:
            financial_discipline = "good"
        elif savings_rate > 10 and credit_score >= 600:
            financial_discipline = "moderate"
        else:
            financial_discipline = "needs_improvement"
        
        # Calculate overall risk score (lower is better)
        risk_factors = []
        risk_score = 0.3  # Base risk
        
        if credit_score < 650:
            risk_score += 0.2
            risk_factors.append("Low credit score")
        if debt_to_income > 40:
            risk_score += 0.15
            risk_factors.append("High debt-to-income ratio")
        if savings_rate < 10:
            risk_score += 0.1
            risk_factors.append("Low savings rate")
        if employment_type in ['freelancer', 'self_employed']:
            risk_score += 0.05
            risk_factors.append("Variable income source")
        if age < 25:
            risk_score += 0.05
            risk_factors.append("Limited credit history likely")
        
        risk_score = min(1.0, risk_score)
        
        return {
            "savings_rate": round(savings_rate, 1),
            "expense_volatility": expense_volatility,
            "debt_management_score": round(debt_management_score, 1),
            "financial_discipline": financial_discipline,
            "risk_score": round(risk_score, 2),
            "debt_to_income_ratio": round(debt_to_income, 1),
            "risk_factors": risk_factors
        }
    
    def match_loan_products(
        self,
        user_profile: Dict,
        behavioral_profile: Dict,
        questionnaire: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Match user with suitable loan products.
        
        Args:
            user_profile: User's financial profile
            behavioral_profile: Computed behavioral metrics
            questionnaire: User's preferences from questionnaire
            
        Returns:
            List of matched loan products with scores
        """
        credit_score = user_profile.get('credit_score', 650)
        monthly_income = user_profile.get('monthly_income', 50000)
        
        # Determine loan purpose
        loan_purpose = "personal"  # Default
        if questionnaire:
            loan_purpose = questionnaire.get('loan_purpose', 'personal')
        
        matched_products = []
        
        for product in self.loan_products:
            # Check basic eligibility
            if credit_score < product['min_credit_score']:
                continue
            
            # Check purpose match
            purpose_match = loan_purpose in product['suitable_for']
            
            # Calculate match score
            base_score = 0.5 if purpose_match else 0.2
            
            # Credit score bonus
            credit_surplus = credit_score - product['min_credit_score']
            credit_bonus = min(0.25, credit_surplus / 400)
            
            # Income capacity bonus
            max_emi_capacity = monthly_income * 0.4  # 40% of income for EMI
            if max_emi_capacity > product['max_amount'] / product['tenure_min']:
                income_bonus = 0.15
            else:
                income_bonus = 0.05
            
            # Behavioral fit
            if behavioral_profile['financial_discipline'] in ['excellent', 'good']:
                behavioral_bonus = 0.1
            else:
                behavioral_bonus = 0.0
            
            # Calculate final match score
            match_score = min(1.0, base_score + credit_bonus + income_bonus + behavioral_bonus)
            
            # Calculate behavioral fit
            behavioral_fit = 1.0 - behavioral_profile['risk_score']
            
            # Calculate max eligible amount for this user
            max_eligible = min(
                product['max_amount'],
                monthly_income * (60 if credit_score >= 750 else 40 if credit_score >= 650 else 25)
            )
            
            matched_products.append({
                "id": str(uuid.uuid4()),
                "product_id": product['id'],
                "loan_type": product['type'],
                "provider": product['provider'],
                "interest_rate_range": f"{product['interest_rate_min']}% - {product['interest_rate_max']}%",
                "max_amount": max_eligible,
                "tenure_range": f"{product['tenure_min']} - {product['tenure_max']} months",
                "match_score": round(match_score, 2),
                "behavioral_fit": round(behavioral_fit, 2),
                "risk_score": behavioral_profile['risk_score'],
                "features": product['features'],
                "considerations": self._get_considerations(product, user_profile, behavioral_profile),
                "short_reason": self._get_short_reason(product, match_score, loan_purpose)
            })
        
        # Sort by match score
        matched_products.sort(key=lambda x: x['match_score'], reverse=True)
        
        return matched_products
    
    def _get_considerations(self, product: Dict, user_profile: Dict, behavioral: Dict) -> List[str]:
        """Generate considerations for a product"""
        considerations = []
        
        credit_score = user_profile.get('credit_score', 650)
        
        if credit_score < 700:
            considerations.append("Consider improving credit score for better rates")
        
        if behavioral['debt_to_income_ratio'] > 30:
            considerations.append("Current debt load may affect approval")
        
        if product['interest_rate_max'] > 15:
            considerations.append("Compare rates across multiple lenders")
        
        if product['tenure_max'] > 120:
            considerations.append("Longer tenure means lower EMI but higher total interest")
        
        return considerations[:3]  # Limit to 3
    
    def _get_short_reason(self, product: Dict, match_score: float, purpose: str) -> str:
        """Generate short reason for recommendation"""
        if match_score >= 0.8:
            return f"Excellent match for your {purpose} needs with competitive rates"
        elif match_score >= 0.6:
            return f"Good option for {purpose} based on your profile"
        else:
            return f"Available option to consider for {purpose}"
    
    async def generate_recommendations(
        self,
        user_profile: Dict,
        questionnaire: Optional[Dict] = None,
        include_reasoning: bool = True,
        limit: int = 5
    ) -> Dict:
        """
        Generate comprehensive loan recommendations.
        
        Args:
            user_profile: User's financial profile
            questionnaire: Optional user preferences
            include_reasoning: Whether to include LLM reasoning
            limit: Maximum recommendations to return
            
        Returns:
            Complete recommendation response
        """
        # Compute behavioral profile
        behavioral_profile = self.compute_behavioral_profile(user_profile)
        
        # Match loan products
        matched_products = self.match_loan_products(
            user_profile, behavioral_profile, questionnaire
        )[:limit]
        
        # Generate LLM analysis if available and requested
        analysis_summary = "Analysis based on your financial profile and preferences."
        improvement_suggestions = [
            "Maintain consistent payment history",
            "Keep credit utilization below 30%",
            "Build an emergency fund"
        ]
        is_fallback = True
        model_used = "rule-based"
        
        if include_reasoning and self.groq.is_available():
            try:
                groq_response = await self.groq.generate_loan_analysis(
                    user_profile,
                    behavioral_profile,
                    questionnaire
                )
                
                if groq_response.success:
                    # Parse LLM response - strip markdown code fences if present
                    raw_content = groq_response.content.strip()
                    
                    # Remove markdown code fences (```json ... ```)
                    if raw_content.startswith('```'):
                        # Find the end of first line (e.g., ```json or ```)
                        first_newline = raw_content.find('\n')
                        if first_newline > 0:
                            raw_content = raw_content[first_newline + 1:]
                        # Remove trailing ```
                        if raw_content.endswith('```'):
                            raw_content = raw_content[:-3].strip()
                    
                    try:
                        llm_data = json.loads(raw_content)
                        analysis_summary = llm_data.get('analysis_summary', analysis_summary)
                        improvement_suggestions = llm_data.get('improvement_suggestions', improvement_suggestions)
                        is_fallback = llm_data.get('fallback_mode', False)
                        model_used = groq_response.model
                    except json.JSONDecodeError:
                        # Extract analysis_summary if it's in the text
                        if '"analysis_summary"' in raw_content or 'analysis_summary' in raw_content:
                            # Try to extract just the summary portion
                            import re
                            summary_match = re.search(r'"analysis_summary"\s*:\s*"([^"]+)"', raw_content)
                            if summary_match:
                                analysis_summary = summary_match.group(1)
                            else:
                                # Clean the response - remove JSON artifacts
                                clean_content = raw_content
                                clean_content = re.sub(r'```json\s*', '', clean_content)
                                clean_content = re.sub(r'```\s*', '', clean_content)
                                clean_content = re.sub(r'^\s*\{\s*', '', clean_content)
                                clean_content = re.sub(r'\s*\}\s*$', '', clean_content)
                                clean_content = re.sub(r'"[a-z_]+"\s*:\s*', '', clean_content)
                                analysis_summary = clean_content[:500] if len(clean_content) > 500 else clean_content
                        else:
                            # Use raw content, but clean it up
                            analysis_summary = raw_content[:500] if len(raw_content) > 500 else raw_content
                        model_used = groq_response.model
                        is_fallback = False
                        
            except Exception as e:
                logger.error(f"Error generating LLM analysis: {e}")
        
        return {
            "user_id": user_profile.get('user_id', 'unknown'),
            "analysis_summary": analysis_summary,
            "behavioral_profile": behavioral_profile,
            "recommendations": matched_products,
            "improvement_suggestions": improvement_suggestions,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "model_used": model_used,
            "is_fallback": is_fallback
        }
    
    async def explain_recommendation(
        self,
        recommendation: Dict,
        user_profile: Dict
    ) -> Dict:
        """
        Generate full reasoning chain for a recommendation.
        
        Args:
            recommendation: The recommendation to explain
            user_profile: User's context
            
        Returns:
            Full explanation with reasoning chain
        """
        behavioral = self.compute_behavioral_profile(user_profile)
        user_context = {**user_profile, **behavioral}
        
        if self.groq.is_available():
            try:
                groq_response = await self.groq.generate_recommendation_reasoning(
                    recommendation, user_context
                )
                
                if groq_response.success:
                    return {
                        "success": True,
                        "recommendation_id": recommendation.get('id'),
                        "explanation": groq_response.content,
                        "model_used": groq_response.model
                    }
            except Exception as e:
                logger.error(f"Error generating explanation: {e}")
        
        # Fallback explanation
        return {
            "success": True,
            "recommendation_id": recommendation.get('id'),
            "explanation": self._generate_fallback_explanation(recommendation, user_context),
            "model_used": "fallback"
        }
    
    def _generate_fallback_explanation(self, recommendation: Dict, context: Dict) -> str:
        """Generate fallback explanation without LLM"""
        return f"""
## Recommendation Analysis

### Why This {recommendation.get('loan_type', 'Loan')} Fits

Based on your credit score of {context.get('credit_score', 650)} and monthly income of ₹{context.get('monthly_income', 50000):,.0f}, this loan product is a suitable match.

### Financial Alignment
- Your debt-to-income ratio of {context.get('debt_to_income_ratio', 0):.1f}% is within acceptable limits
- Match score: {recommendation.get('match_score', 0) * 100:.0f}%
- Behavioral fit: {recommendation.get('behavioral_fit', 0) * 100:.0f}%

### Key Features
{chr(10).join('- ' + f for f in recommendation.get('features', []))}

### Things to Consider
{chr(10).join('- ' + c for c in recommendation.get('considerations', []))}

### Summary
This recommendation is generated using rule-based analysis. For AI-powered personalized insights, ensure your GROQ API key is configured.
"""


# Global instance
loan_recommendation_service_v2 = LoanRecommendationServiceV2()
