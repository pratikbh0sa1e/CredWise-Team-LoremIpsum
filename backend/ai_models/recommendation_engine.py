"""
AI-Powered Recommendation Engine for Financial Products and Advice
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class RecommendationType(Enum):
    CREDIT_IMPROVEMENT = "credit_improvement"
    LOAN_OPTIMIZATION = "loan_optimization"
    FINANCIAL_PLANNING = "financial_planning"
    RISK_MITIGATION = "risk_mitigation"

@dataclass
class Recommendation:
    type: RecommendationType
    title: str
    description: str
    priority: int  # 1-5, 5 being highest
    impact_score: float  # 0-1, expected improvement
    timeframe: str  # "immediate", "short_term", "long_term"
    action_items: List[str]
    expected_outcome: str

class PersonalizedRecommendationEngine:
    """
    Advanced AI-powered recommendation engine for personalized financial advice
    """
    
    def __init__(self):
        self.user_segments = {
            'first_time_borrower': {
                'criteria': lambda u: u.get('credit_history_length', 0) < 2,
                'focus_areas': ['credit_building', 'financial_literacy', 'small_loans']
            },
            'young_professional': {
                'criteria': lambda u: 22 <= u.get('age', 30) <= 30 and u.get('monthly_income', 0) > 40000,
                'focus_areas': ['career_growth', 'investment', 'emergency_fund']
            },
            'established_earner': {
                'criteria': lambda u: 30 < u.get('age', 30) <= 45 and u.get('monthly_income', 0) > 75000,
                'focus_areas': ['wealth_building', 'tax_optimization', 'major_purchases']
            },
            'high_risk': {
                'criteria': lambda u: u.get('debt_to_income_ratio', 0) > 40 or u.get('credit_score', 700) < 600,
                'focus_areas': ['debt_management', 'credit_repair', 'budgeting']
            },
            'conservative': {
                'criteria': lambda u: u.get('debt_to_income_ratio', 0) < 20 and u.get('credit_score', 700) > 750,
                'focus_areas': ['investment', 'insurance', 'retirement_planning']
            }
        }
    
    def segment_user(self, user_profile: Dict) -> List[str]:
        """Identify user segments for personalized recommendations"""
        segments = []
        
        for segment_name, segment_info in self.user_segments.items():
            if segment_info['criteria'](user_profile):
                segments.append(segment_name)
        
        return segments if segments else ['general']
    
    def generate_credit_improvement_recommendations(self, user_profile: Dict, credit_analysis: Dict) -> List[Recommendation]:
        """Generate recommendations for improving credit score"""
        recommendations = []
        current_score = user_profile.get('credit_score', 650)
        
        # Payment history recommendations
        if user_profile.get('payment_history_score', 75) < 80:
            recommendations.append(Recommendation(
                type=RecommendationType.CREDIT_IMPROVEMENT,
                title="Improve Payment History",
                description="Payment history is the most important factor in your credit score (35% weight)",
                priority=5,
                impact_score=0.8,
                timeframe="immediate",
                action_items=[
                    "Set up automatic payments for all bills",
                    "Pay at least minimum amounts on time",
                    "Consider paying twice monthly to improve payment frequency",
                    "Set calendar reminders 3 days before due dates"
                ],
                expected_outcome=f"Could improve credit score by 30-50 points in 3-6 months"
            ))
        
        # Credit utilization recommendations
        if user_profile.get('credit_utilization_ratio', 30) > 30:
            recommendations.append(Recommendation(
                type=RecommendationType.CREDIT_IMPROVEMENT,
                title="Reduce Credit Utilization",
                description="High credit utilization negatively impacts your score (30% weight)",
                priority=4,
                impact_score=0.6,
                timeframe="short_term",
                action_items=[
                    f"Pay down balances to below 30% of credit limits",
                    "Consider making multiple payments per month",
                    "Request credit limit increases on existing cards",
                    "Avoid closing old credit cards"
                ],
                expected_outcome=f"Could improve credit score by 20-40 points in 1-3 months"
            ))
        
        # Credit history length
        if user_profile.get('credit_history_length', 5) < 5:
            recommendations.append(Recommendation(
                type=RecommendationType.CREDIT_IMPROVEMENT,
                title="Build Credit History",
                description="Longer credit history demonstrates reliability (15% weight)",
                priority=3,
                impact_score=0.4,
                timeframe="long_term",
                action_items=[
                    "Keep oldest credit accounts open",
                    "Use old cards occasionally to keep them active",
                    "Consider becoming an authorized user on family member's account",
                    "Avoid opening too many new accounts quickly"
                ],
                expected_outcome=f"Gradual improvement over 12-24 months"
            ))
        
        # Credit mix recommendations
        recommendations.append(Recommendation(
            type=RecommendationType.CREDIT_IMPROVEMENT,
            title="Diversify Credit Mix",
            description="Having different types of credit shows you can manage various financial products",
            priority=2,
            impact_score=0.3,
            timeframe="long_term",
            action_items=[
                "Consider a small personal loan if you only have credit cards",
                "Look into a secured credit card if you're building credit",
                "Maintain a mix of revolving and installment credit",
                "Only apply for credit you actually need"
            ],
            expected_outcome=f"Minor but consistent improvement over 6-12 months"
        ))
        
        return recommendations
    
    def generate_loan_optimization_recommendations(self, user_profile: Dict, loan_request: Dict) -> List[Recommendation]:
        """Generate recommendations for optimizing loan terms"""
        recommendations = []
        
        monthly_income = user_profile.get('monthly_income', 50000)
        requested_amount = loan_request.get('loan_amount', 500000)
        requested_tenure = loan_request.get('tenure_months', 36)
        
        # EMI optimization
        emi_ratio = (loan_request.get('monthly_emi', 15000) / monthly_income) * 100
        
        if emi_ratio > 35:
            recommendations.append(Recommendation(
                type=RecommendationType.LOAN_OPTIMIZATION,
                title="Optimize EMI Burden",
                description="Your EMI-to-income ratio is high, which could strain your finances",
                priority=5,
                impact_score=0.7,
                timeframe="immediate",
                action_items=[
                    f"Consider extending tenure to {int(requested_tenure * 1.3)} months",
                    f"Reduce loan amount by ₹{int(requested_amount * 0.2):,}",
                    "Increase down payment if applicable",
                    "Look for loans with lower interest rates"
                ],
                expected_outcome=f"Reduce EMI by ₹{int(loan_request.get('monthly_emi', 15000) * 0.2):,} per month"
            ))
        
        # Interest rate optimization
        credit_score = user_profile.get('credit_score', 650)
        if credit_score < 750:
            recommendations.append(Recommendation(
                type=RecommendationType.LOAN_OPTIMIZATION,
                title="Improve Credit Score for Better Rates",
                description="Higher credit scores qualify for lower interest rates",
                priority=4,
                impact_score=0.6,
                timeframe="short_term",
                action_items=[
                    "Wait 3-6 months while improving credit score",
                    "Pay down existing debts before applying",
                    "Check credit report for errors and dispute them",
                    "Consider a co-signer with better credit"
                ],
                expected_outcome=f"Could save ₹{int(requested_amount * 0.02):,} in total interest"
            ))
        
        # Loan type optimization
        loan_type = loan_request.get('loan_type', 'personal')
        if loan_type == 'personal' and requested_amount > 1000000:
            recommendations.append(Recommendation(
                type=RecommendationType.LOAN_OPTIMIZATION,
                title="Consider Secured Loan Options",
                description="Large personal loans have higher interest rates than secured loans",
                priority=3,
                impact_score=0.5,
                timeframe="immediate",
                action_items=[
                    "Explore home equity loans if you own property",
                    "Consider loan against securities/FD",
                    "Look into gold loans for lower rates",
                    "Compare with business loans if for business use"
                ],
                expected_outcome=f"Could save 2-5% in interest rates"
            ))
        
        return recommendations
    
    def generate_financial_planning_recommendations(self, user_profile: Dict) -> List[Recommendation]:
        """Generate comprehensive financial planning recommendations"""
        recommendations = []
        
        monthly_income = user_profile.get('monthly_income', 50000)
        monthly_expenses = user_profile.get('monthly_expenses', 30000)
        age = user_profile.get('age', 30)
        
        # Emergency fund
        emergency_fund_months = user_profile.get('emergency_fund_months', 0)
        if emergency_fund_months < 6:
            recommendations.append(Recommendation(
                type=RecommendationType.FINANCIAL_PLANNING,
                title="Build Emergency Fund",
                description="Emergency fund protects you from unexpected financial shocks",
                priority=5,
                impact_score=0.9,
                timeframe="short_term",
                action_items=[
                    f"Save ₹{int(monthly_expenses * 6):,} for 6-month emergency fund",
                    f"Start with ₹{int(monthly_income * 0.1):,} per month",
                    "Keep emergency fund in liquid savings account",
                    "Automate transfers to emergency fund"
                ],
                expected_outcome="Financial security and peace of mind"
            ))
        
        # Investment recommendations
        investment_ratio = user_profile.get('investment_ratio', 0)
        if investment_ratio < 20 and age < 50:
            recommendations.append(Recommendation(
                type=RecommendationType.FINANCIAL_PLANNING,
                title="Start Investment Portfolio",
                description="Investing early helps build long-term wealth through compounding",
                priority=4,
                impact_score=0.8,
                timeframe="immediate",
                action_items=[
                    f"Start SIP of ₹{int(monthly_income * 0.15):,} per month",
                    "Begin with diversified equity mutual funds",
                    "Consider ELSS funds for tax benefits",
                    "Increase investment amount by 10% annually"
                ],
                expected_outcome=f"Could accumulate ₹{int((monthly_income * 0.15) * ((((1 + 0.01) ** 240) - 1) / 0.01) * 1.01):,} in 20 years (est. 12% p.a. SIP)"
            ))
        
        # Insurance recommendations
        if not user_profile.get('has_life_insurance', False):
            recommendations.append(Recommendation(
                type=RecommendationType.FINANCIAL_PLANNING,
                title="Get Life Insurance Coverage",
                description="Life insurance protects your family's financial future",
                priority=4,
                impact_score=0.7,
                timeframe="immediate",
                action_items=[
                    f"Get term insurance for ₹{int(monthly_income * 12 * 10):,}",
                    "Choose pure term insurance over investment plans",
                    "Buy insurance while young for lower premiums",
                    "Review coverage every 5 years"
                ],
                expected_outcome="Financial protection for family"
            ))
        
        # Retirement planning
        if age > 25 and not user_profile.get('has_retirement_plan', False):
            recommendations.append(Recommendation(
                type=RecommendationType.FINANCIAL_PLANNING,
                title="Start Retirement Planning",
                description="Early retirement planning ensures comfortable golden years",
                priority=3,
                impact_score=0.8,
                timeframe="long_term",
                action_items=[
                    "Maximize EPF contributions",
                    "Open NPS account for additional tax benefits",
                    "Consider PPF for 15-year tax-free returns",
                    f"Target saving {65-age}% of current income for retirement"
                ],
                expected_outcome="Comfortable retirement lifestyle"
            ))
        
        return recommendations
    
    def generate_risk_mitigation_recommendations(self, user_profile: Dict, risk_analysis: Dict) -> List[Recommendation]:
        """Generate recommendations for mitigating financial risks"""
        recommendations = []
        
        risk_level = risk_analysis.get('risk_level', 'Medium')
        
        if risk_level == 'High':
            recommendations.append(Recommendation(
                type=RecommendationType.RISK_MITIGATION,
                title="Immediate Risk Reduction Required",
                description="Your current financial profile shows high risk factors",
                priority=5,
                impact_score=0.9,
                timeframe="immediate",
                action_items=[
                    "Stop taking new debt immediately",
                    "Create strict budget to reduce expenses",
                    "Consider debt consolidation options",
                    "Seek financial counseling if needed"
                ],
                expected_outcome="Stabilize financial situation within 3-6 months"
            ))
        
        # Debt consolidation
        if user_profile.get('debt_to_income_ratio', 0) > 40:
            recommendations.append(Recommendation(
                type=RecommendationType.RISK_MITIGATION,
                title="Consider Debt Consolidation",
                description="High debt burden can be managed through consolidation",
                priority=4,
                impact_score=0.7,
                timeframe="short_term",
                action_items=[
                    "List all current debts with interest rates",
                    "Look for balance transfer options",
                    "Consider personal loan for high-interest debt",
                    "Negotiate with creditors for better terms"
                ],
                expected_outcome="Reduce overall interest burden and simplify payments"
            ))
        
        # Income diversification
        if user_profile.get('income_sources', 1) == 1:
            recommendations.append(Recommendation(
                type=RecommendationType.RISK_MITIGATION,
                title="Diversify Income Sources",
                description="Single income source creates financial vulnerability",
                priority=3,
                impact_score=0.6,
                timeframe="long_term",
                action_items=[
                    "Develop skills for freelance opportunities",
                    "Consider part-time consulting work",
                    "Explore passive income investments",
                    "Build emergency fund to 12 months expenses"
                ],
                expected_outcome="Increased financial stability and security"
            ))
        
        return recommendations
    
    def get_personalized_recommendations(self, user_profile: Dict, loan_request: Optional[Dict] = None, 
                                       credit_analysis: Optional[Dict] = None) -> Dict:
        """Generate comprehensive personalized recommendations"""
        
        # Identify user segments
        segments = self.segment_user(user_profile)
        
        all_recommendations = []
        
        # Generate different types of recommendations
        if credit_analysis:
            all_recommendations.extend(
                self.generate_credit_improvement_recommendations(user_profile, credit_analysis)
            )
        
        if loan_request:
            all_recommendations.extend(
                self.generate_loan_optimization_recommendations(user_profile, loan_request)
            )
        
        all_recommendations.extend(
            self.generate_financial_planning_recommendations(user_profile)
        )
        
        if credit_analysis:
            all_recommendations.extend(
                self.generate_risk_mitigation_recommendations(user_profile, credit_analysis)
            )
        
        # Sort by priority and impact
        all_recommendations.sort(key=lambda x: (x.priority, x.impact_score), reverse=True)
        
        # Group by timeframe
        recommendations_by_timeframe = {
            'immediate': [r for r in all_recommendations if r.timeframe == 'immediate'],
            'short_term': [r for r in all_recommendations if r.timeframe == 'short_term'],
            'long_term': [r for r in all_recommendations if r.timeframe == 'long_term']
        }
        
        return {
            'user_segments': segments,
            'total_recommendations': len(all_recommendations),
            'high_priority_count': len([r for r in all_recommendations if r.priority >= 4]),
            'recommendations_by_timeframe': recommendations_by_timeframe,
            'top_recommendations': all_recommendations[:5],  # Top 5 recommendations
            'all_recommendations': all_recommendations
        }
    
    def get_loan_product_recommendations(self, user_profile: Dict, loan_purpose: str) -> List[Dict]:
        """Recommend suitable loan products based on user profile"""
        
        credit_score = user_profile.get('credit_score', 650)
        monthly_income = user_profile.get('monthly_income', 50000)
        employment_type = user_profile.get('employment_type', 'salaried')
        
        loan_products = []
        
        # Personal Loans
        if loan_purpose in ['personal', 'medical', 'travel', 'wedding']:
            if credit_score >= 700:
                loan_products.append({
                    'type': 'Premium Personal Loan',
                    'interest_rate_range': '10.5% - 14%',
                    'max_amount': min(monthly_income * 60, 2000000),
                    'tenure_range': '12 - 60 months',
                    'features': ['Quick approval', 'No collateral', 'Flexible repayment'],
                    'eligibility_score': 0.9
                })
            else:
                loan_products.append({
                    'type': 'Standard Personal Loan',
                    'interest_rate_range': '14% - 18%',
                    'max_amount': min(monthly_income * 40, 1000000),
                    'tenure_range': '12 - 48 months',
                    'features': ['Moderate approval time', 'Income-based limit'],
                    'eligibility_score': 0.7
                })
        
        # Home Loans
        if loan_purpose in ['home', 'property', 'construction']:
            if employment_type == 'salaried' and credit_score >= 650:
                loan_products.append({
                    'type': 'Home Loan',
                    'interest_rate_range': '8.5% - 11%',
                    'max_amount': min(monthly_income * 200, 10000000),
                    'tenure_range': '120 - 360 months',
                    'features': ['Tax benefits', 'Long tenure', 'Property as collateral'],
                    'eligibility_score': 0.85
                })
        
        # Education Loans
        if loan_purpose in ['education', 'study']:
            loan_products.append({
                'type': 'Education Loan',
                'interest_rate_range': '9% - 13%',
                'max_amount': 2000000,
                'tenure_range': '60 - 180 months',
                'features': ['Moratorium period', 'Tax benefits', 'Covers tuition and living'],
                'eligibility_score': 0.8
            })
        
        # Business Loans
        if loan_purpose in ['business', 'working_capital']:
            if employment_type == 'self_employed':
                loan_products.append({
                    'type': 'Business Loan',
                    'interest_rate_range': '12% - 20%',
                    'max_amount': min(monthly_income * 100, 5000000),
                    'tenure_range': '12 - 84 months',
                    'features': ['Business growth', 'Working capital', 'Equipment purchase'],
                    'eligibility_score': 0.75
                })
        
        # Sort by eligibility score
        loan_products.sort(key=lambda x: x['eligibility_score'], reverse=True)
        
        return loan_products

# Global recommendation engine instance
recommendation_engine = PersonalizedRecommendationEngine()