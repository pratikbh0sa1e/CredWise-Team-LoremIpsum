#!/usr/bin/env python3
"""
AI Smart Assistant for Real Loan Products
Provides intelligent analysis, ranking, and recommendations for scraped bank loans
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import json
import logging
from enum import Enum

logger = logging.getLogger(__name__)

class EligibilityLevel(Enum):
    HIGH = "high"           # 80%+ chance
    MEDIUM = "medium"       # 50-80% chance  
    LOW = "low"            # 20-50% chance
    VERY_LOW = "very_low"  # <20% chance

@dataclass
class LoanAnalysis:
    """AI analysis for a specific loan product"""
    loan_id: str
    bank_name: str
    product_name: str
    loan_type: str
    
    # Eligibility Analysis
    eligibility_level: EligibilityLevel
    eligibility_probability: float  # 0-1
    eligibility_reasons: List[str]
    
    # Smart Insights
    recommendation_score: float  # 0-100 (higher = better recommendation)
    pros: List[str]
    cons: List[str]
    
    # Timing Analysis
    optimal_timing: str  # "apply_now", "wait_3_months", "wait_6_months"
    timing_reason: str
    
    # Forecasting
    probability_in_3_months: float
    probability_in_6_months: float
    probability_in_12_months: float
    
    # Improvement Suggestions
    improvement_suggestions: List[str]
    estimated_approval_amount: float
    confidence_score: float

@dataclass
class SmartRecommendation:
    """Overall smart recommendation for user"""
    recommended_loans: List[str]  # loan_ids
    avoid_loans: List[str]       # loan_ids
    wait_for_loans: List[str]    # loan_ids
    
    overall_strategy: str
    key_insights: List[str]
    next_steps: List[str]

class AILoanAssistant:
    """AI Smart Assistant for analyzing real loan products"""
    
    def __init__(self):
        # Load our trained ML models (reuse existing forecasting models)
        try:
            from ai_models.eligibility_forecasting import eligibility_forecaster
            self.ml_forecaster = eligibility_forecaster
            self.models_available = True
        except Exception as e:
            logger.warning(f"ML models not available: {e}")
            self.models_available = False
    
    def analyze_loans_for_user(self, user_profile: Dict, scraped_loans: List[Dict]) -> Tuple[List[LoanAnalysis], SmartRecommendation]:
        """
        Main function: Analyze all scraped loans for a specific user
        Returns individual loan analyses + overall smart recommendation
        """
        loan_analyses = []
        
        for loan in scraped_loans:
            try:
                analysis = self._analyze_single_loan(user_profile, loan)
                loan_analyses.append(analysis)
            except Exception as e:
                logger.error(f"Error analyzing loan {loan.get('product_name', 'Unknown')}: {e}")
        
        # Generate overall smart recommendation
        smart_recommendation = self._generate_smart_recommendation(user_profile, loan_analyses)
        
        # Sort by recommendation score (best first)
        loan_analyses.sort(key=lambda x: x.recommendation_score, reverse=True)
        
        return loan_analyses, smart_recommendation
    
    def _analyze_single_loan(self, user_profile: Dict, loan: Dict) -> LoanAnalysis:
        """Analyze a single loan product for the user"""
        
        # Basic eligibility check
        eligibility_prob = self._calculate_eligibility_probability(user_profile, loan)
        eligibility_level = self._get_eligibility_level(eligibility_prob)
        eligibility_reasons = self._get_eligibility_reasons(user_profile, loan)
        
        # Smart insights
        recommendation_score = self._calculate_recommendation_score(user_profile, loan, eligibility_prob)
        pros, cons = self._analyze_pros_cons(user_profile, loan)
        
        # Timing analysis
        optimal_timing, timing_reason = self._analyze_optimal_timing(user_profile, loan, eligibility_prob)
        
        # Future forecasting
        prob_3m, prob_6m, prob_12m = self._forecast_future_eligibility(user_profile, loan)
        
        # Improvement suggestions
        improvements = self._generate_improvement_suggestions(user_profile, loan)
        approval_amount = self._estimate_approval_amount(user_profile, loan, eligibility_prob)
        confidence = self._calculate_confidence_score(user_profile, loan)
        
        return LoanAnalysis(
            loan_id=f"{loan['bank_name']}_{loan['loan_type']}",
            bank_name=loan['bank_name'],
            product_name=loan['product_name'],
            loan_type=loan['loan_type'],
            eligibility_level=eligibility_level,
            eligibility_probability=eligibility_prob,
            eligibility_reasons=eligibility_reasons,
            recommendation_score=recommendation_score,
            pros=pros,
            cons=cons,
            optimal_timing=optimal_timing,
            timing_reason=timing_reason,
            probability_in_3_months=prob_3m,
            probability_in_6_months=prob_6m,
            probability_in_12_months=prob_12m,
            improvement_suggestions=improvements,
            estimated_approval_amount=approval_amount,
            confidence_score=confidence
        )
    
    def _calculate_eligibility_probability(self, user_profile: Dict, loan: Dict) -> float:
        """Calculate probability of loan approval"""
        score = 0.0
        factors = 0
        
        # Income check
        user_income = user_profile.get('monthly_income', 0)
        min_income = loan.get('min_income', 0)
        if user_income >= min_income:
            score += min(1.0, user_income / (min_income * 1.5))  # Bonus for higher income
        else:
            score += max(0.0, user_income / min_income)  # Partial credit
        factors += 1
        
        # Age check
        user_age = user_profile.get('age', 25)
        min_age = loan.get('min_age', 21)
        max_age = loan.get('max_age', 60)
        if min_age <= user_age <= max_age:
            score += 1.0
        else:
            score += 0.3  # Partial credit if close
        factors += 1
        
        # Credit score check
        user_credit = user_profile.get('credit_score', 650)
        min_credit = loan.get('min_credit_score', 650)
        if user_credit >= min_credit:
            score += min(1.0, user_credit / 750)  # Bonus for excellent credit
        else:
            score += max(0.0, user_credit / min_credit)
        factors += 1
        
        # Debt-to-income ratio
        existing_emis = user_profile.get('existing_emis', 0)
        dti_ratio = (existing_emis / user_income) * 100 if user_income > 0 else 100
        if dti_ratio < 30:
            score += 1.0
        elif dti_ratio < 50:
            score += 0.7
        else:
            score += 0.3
        factors += 1
        
        # Employment stability
        employment_type = user_profile.get('employment_type', 'salaried')
        if employment_type == 'salaried':
            score += 0.9
        elif employment_type == 'self_employed':
            score += 0.7
        else:
            score += 0.5
        factors += 1
        
        return min(1.0, score / factors)
    
    def _get_eligibility_level(self, probability: float) -> EligibilityLevel:
        """Convert probability to eligibility level"""
        if probability >= 0.8:
            return EligibilityLevel.HIGH
        elif probability >= 0.5:
            return EligibilityLevel.MEDIUM
        elif probability >= 0.2:
            return EligibilityLevel.LOW
        else:
            return EligibilityLevel.VERY_LOW
    
    def _get_eligibility_reasons(self, user_profile: Dict, loan: Dict) -> List[str]:
        """Get reasons for eligibility assessment"""
        reasons = []
        
        user_income = user_profile.get('monthly_income', 0)
        min_income = loan.get('min_income', 0)
        
        if user_income >= min_income * 1.5:
            reasons.append("✅ Excellent income qualification")
        elif user_income >= min_income:
            reasons.append("✅ Meets minimum income requirement")
        else:
            reasons.append("❌ Income below minimum requirement")
        
        user_credit = user_profile.get('credit_score', 650)
        min_credit = loan.get('min_credit_score', 650)
        
        if user_credit >= 750:
            reasons.append("✅ Excellent credit score")
        elif user_credit >= min_credit:
            reasons.append("✅ Good credit score")
        else:
            reasons.append("❌ Credit score needs improvement")
        
        existing_emis = user_profile.get('existing_emis', 0)
        dti_ratio = (existing_emis / user_income) * 100 if user_income > 0 else 100
        
        if dti_ratio < 30:
            reasons.append("✅ Low debt burden")
        elif dti_ratio < 50:
            reasons.append("⚠️ Moderate debt burden")
        else:
            reasons.append("❌ High debt burden")
        
        return reasons
    
    def _calculate_recommendation_score(self, user_profile: Dict, loan: Dict, eligibility_prob: float) -> float:
        """Calculate overall recommendation score (0-100)"""
        score = eligibility_prob * 40  # 40% weight for eligibility
        
        # Interest rate competitiveness (30% weight)
        loan_rate = (loan.get('min_rate', 15) + loan.get('max_rate', 20)) / 2
        if loan['loan_type'] == 'personal':
            benchmark_rate = 15.0
        elif loan['loan_type'] == 'home':
            benchmark_rate = 9.0
        else:
            benchmark_rate = 12.0
        
        rate_score = max(0, (benchmark_rate + 5 - loan_rate) / 5) * 30
        score += rate_score
        
        # Processing fee (10% weight)
        processing_fee = loan.get('processing_fee', '2% of loan amount + GST')
        if '1.5%' in processing_fee or '0.35%' in processing_fee:
            score += 10
        elif '2%' in processing_fee or '0.5%' in processing_fee:
            score += 7
        else:
            score += 5
        
        # Bank reputation and features (20% weight)
        bank_name = loan.get('bank_name', '')
        if bank_name in ['HDFC', 'ICICI']:
            score += 15  # Premium private banks
        elif bank_name == 'SBI':
            score += 12  # Trusted government bank
        else:
            score += 10
        
        # Special features bonus
        features = loan.get('special_features', [])
        if len(features) >= 3:
            score += 5
        
        return min(100, score)
    
    def _analyze_pros_cons(self, user_profile: Dict, loan: Dict) -> Tuple[List[str], List[str]]:
        """Analyze pros and cons of the loan"""
        pros = []
        cons = []
        
        # Interest rate analysis
        avg_rate = (loan.get('min_rate', 15) + loan.get('max_rate', 20)) / 2
        if loan['loan_type'] == 'personal' and avg_rate < 15:
            pros.append(f"Competitive interest rate ({avg_rate:.1f}%)")
        elif loan['loan_type'] == 'home' and avg_rate < 9:
            pros.append(f"Low home loan rate ({avg_rate:.1f}%)")
        
        # Loan amount
        max_amount = loan.get('max_amount', 0)
        if max_amount >= 5000000:  # 50 lakhs+
            pros.append(f"High loan limit (₹{max_amount/100000:.0f} lakhs)")
        
        # Processing fee
        processing_fee = loan.get('processing_fee', '')
        if '0.35%' in processing_fee or '1.5%' in processing_fee:
            pros.append("Low processing fee")
        elif '2.5%' in processing_fee:
            cons.append("High processing fee")
        
        # Bank-specific pros
        bank_name = loan.get('bank_name', '')
        if bank_name == 'HDFC':
            pros.append("Trusted private bank with quick processing")
        elif bank_name == 'SBI':
            pros.append("Government bank with wide branch network")
        elif bank_name == 'ICICI':
            pros.append("Digital-first bank with instant approvals")
        
        # Tenure flexibility
        max_tenure = loan.get('max_tenure', 60)
        if max_tenure >= 72:
            pros.append(f"Flexible tenure up to {max_tenure} months")
        
        # Eligibility-based cons
        user_income = user_profile.get('monthly_income', 0)
        min_income = loan.get('min_income', 0)
        if user_income < min_income:
            cons.append(f"Requires minimum income of ₹{min_income:,}")
        
        user_credit = user_profile.get('credit_score', 650)
        min_credit = loan.get('min_credit_score', 650)
        if user_credit < min_credit:
            cons.append(f"Requires minimum credit score of {min_credit}")
        
        return pros, cons
    
    def _analyze_optimal_timing(self, user_profile: Dict, loan: Dict, eligibility_prob: float) -> Tuple[str, str]:
        """Analyze optimal timing for loan application"""
        if eligibility_prob >= 0.8:
            return "apply_now", "High approval probability - apply immediately"
        elif eligibility_prob >= 0.5:
            return "apply_now", "Good approval chances - consider applying"
        elif eligibility_prob >= 0.3:
            return "wait_3_months", "Improve profile for 3 months to increase chances"
        else:
            return "wait_6_months", "Significant improvement needed - wait 6 months"
    
    def _forecast_future_eligibility(self, user_profile: Dict, loan: Dict) -> Tuple[float, float, float]:
        """Forecast eligibility probability for future months"""
        current_prob = self._calculate_eligibility_probability(user_profile, loan)
        
        # Simulate improvements over time
        income_growth = user_profile.get('income_growth_rate', 0.08) / 12  # Monthly
        credit_improvement = user_profile.get('credit_score_trend', 2)  # Points per month
        
        # 3 months
        future_profile_3m = user_profile.copy()
        future_profile_3m['monthly_income'] = user_profile.get('monthly_income', 50000) * (1 + income_growth * 3)
        future_profile_3m['credit_score'] = min(850, user_profile.get('credit_score', 650) + credit_improvement * 3)
        prob_3m = self._calculate_eligibility_probability(future_profile_3m, loan)
        
        # 6 months
        future_profile_6m = user_profile.copy()
        future_profile_6m['monthly_income'] = user_profile.get('monthly_income', 50000) * (1 + income_growth * 6)
        future_profile_6m['credit_score'] = min(850, user_profile.get('credit_score', 650) + credit_improvement * 6)
        prob_6m = self._calculate_eligibility_probability(future_profile_6m, loan)
        
        # 12 months
        future_profile_12m = user_profile.copy()
        future_profile_12m['monthly_income'] = user_profile.get('monthly_income', 50000) * (1 + income_growth * 12)
        future_profile_12m['credit_score'] = min(850, user_profile.get('credit_score', 650) + credit_improvement * 12)
        prob_12m = self._calculate_eligibility_probability(future_profile_12m, loan)
        
        return prob_3m, prob_6m, prob_12m
    
    def _generate_improvement_suggestions(self, user_profile: Dict, loan: Dict) -> List[str]:
        """Generate specific improvement suggestions"""
        suggestions = []
        
        user_income = user_profile.get('monthly_income', 0)
        min_income = loan.get('min_income', 0)
        if user_income < min_income:
            shortfall = min_income - user_income
            suggestions.append(f"Increase monthly income by ₹{shortfall:,} to meet minimum requirement")
        
        user_credit = user_profile.get('credit_score', 650)
        min_credit = loan.get('min_credit_score', 650)
        if user_credit < min_credit:
            improvement = min_credit - user_credit
            suggestions.append(f"Improve credit score by {improvement} points")
        
        existing_emis = user_profile.get('existing_emis', 0)
        dti_ratio = (existing_emis / user_income) * 100 if user_income > 0 else 100
        if dti_ratio > 40:
            suggestions.append("Reduce existing EMIs to improve debt-to-income ratio")
        
        if len(suggestions) == 0:
            suggestions.append("Maintain current financial profile - you're well qualified!")
        
        return suggestions
    
    def _estimate_approval_amount(self, user_profile: Dict, loan: Dict, eligibility_prob: float) -> float:
        """Estimate likely approval amount"""
        max_amount = loan.get('max_amount', 1000000)
        user_income = user_profile.get('monthly_income', 50000)
        
        # Income-based calculation
        available_income = user_income - user_profile.get('monthly_expenses', 25000) - user_profile.get('existing_emis', 0)
        max_emi = available_income * 0.5  # Conservative 50%
        
        # Convert EMI to loan amount (assuming average rate and tenure)
        avg_rate = (loan.get('min_rate', 15) + loan.get('max_rate', 20)) / 2 / 100 / 12
        avg_tenure = (loan.get('min_tenure', 12) + loan.get('max_tenure', 60)) / 2
        
        if avg_rate > 0:
            calculated_amount = max_emi * ((1 - (1 + avg_rate) ** -avg_tenure) / avg_rate)
        else:
            calculated_amount = max_emi * avg_tenure
        
        # Apply eligibility probability as a factor
        estimated_amount = calculated_amount * eligibility_prob
        
        return min(max_amount, max(0, estimated_amount))
    
    def _calculate_confidence_score(self, user_profile: Dict, loan: Dict) -> float:
        """Calculate confidence in our analysis"""
        # Higher confidence for users with complete profiles
        profile_completeness = 0
        required_fields = ['monthly_income', 'credit_score', 'age', 'employment_type']
        
        for field in required_fields:
            if field in user_profile and user_profile[field]:
                profile_completeness += 0.25
        
        # Higher confidence for well-established loan products
        bank_confidence = 0.9 if loan.get('bank_name') in ['HDFC', 'ICICI', 'SBI', 'Axis'] else 0.7
        
        return min(1.0, profile_completeness * bank_confidence)
    
    def _generate_smart_recommendation(self, user_profile: Dict, analyses: List[LoanAnalysis]) -> SmartRecommendation:
        """Generate overall smart recommendation"""
        if not analyses:
            return SmartRecommendation([], [], [], "No loans analyzed", [], [])
        
        # Categorize loans
        recommended = [a.loan_id for a in analyses if a.eligibility_level in [EligibilityLevel.HIGH, EligibilityLevel.MEDIUM] and a.recommendation_score >= 70]
        avoid = [a.loan_id for a in analyses if a.eligibility_level == EligibilityLevel.VERY_LOW or a.recommendation_score < 40]
        wait_for = [a.loan_id for a in analyses if a.optimal_timing in ["wait_3_months", "wait_6_months"]]
        
        # Generate strategy
        if len(recommended) > 0:
            strategy = f"Apply for {len(recommended)} recommended loans with high approval chances"
        elif len(wait_for) > 0:
            strategy = "Focus on profile improvement before applying"
        else:
            strategy = "Consider alternative loan options or improve financial profile"
        
        # Key insights
        insights = []
        best_loan = max(analyses, key=lambda x: x.recommendation_score)
        insights.append(f"Best option: {best_loan.product_name} with {best_loan.recommendation_score:.0f}% match")
        
        high_eligibility = [a for a in analyses if a.eligibility_level == EligibilityLevel.HIGH]
        if high_eligibility:
            insights.append(f"You have high eligibility for {len(high_eligibility)} loan products")
        
        # Next steps
        next_steps = []
        if recommended:
            next_steps.append("Apply for recommended loans in order of preference")
        if wait_for:
            next_steps.append("Work on profile improvements for better options")
        next_steps.append("Compare final offers before accepting any loan")
        
        return SmartRecommendation(
            recommended_loans=recommended[:3],  # Top 3
            avoid_loans=avoid,
            wait_for_loans=wait_for,
            overall_strategy=strategy,
            key_insights=insights,
            next_steps=next_steps
        )

def main():
    """Test the AI assistant with sample data"""
    print("🤖 Testing AI Loan Assistant")
    print("=" * 40)
    
    # Load scraped loans
    try:
        with open('scraped_loans.json', 'r') as f:
            scraped_loans = json.load(f)
    except FileNotFoundError:
        print("❌ No scraped loans found. Run loan_scraper.py first.")
        return
    
    # Sample user profile
    user_profile = {
        'monthly_income': 75000,
        'monthly_expenses': 35000,
        'existing_emis': 15000,
        'age': 32,
        'credit_score': 720,
        'employment_type': 'salaried',
        'income_growth_rate': 0.08,
        'credit_score_trend': 2
    }
    
    # Analyze loans
    assistant = AILoanAssistant()
    analyses, recommendation = assistant.analyze_loans_for_user(user_profile, scraped_loans)
    
    print(f"📊 Analyzed {len(analyses)} loan products")
    print(f"🎯 Recommended: {len(recommendation.recommended_loans)} loans")
    print(f"⏳ Wait for: {len(recommendation.wait_for_loans)} loans")
    print(f"❌ Avoid: {len(recommendation.avoid_loans)} loans")
    
    # Show top 3 recommendations
    print("\n🏆 Top 3 Recommendations:")
    for i, analysis in enumerate(analyses[:3], 1):
        print(f"{i}. {analysis.product_name}")
        print(f"   Eligibility: {analysis.eligibility_level.value.title()} ({analysis.eligibility_probability:.1%})")
        print(f"   Score: {analysis.recommendation_score:.0f}/100")
        print(f"   Timing: {analysis.optimal_timing.replace('_', ' ').title()}")
        print()

if __name__ == "__main__":
    main()