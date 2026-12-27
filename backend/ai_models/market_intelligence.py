"""
AI-Powered Market Intelligence and Competitive Analysis
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass
from enum import Enum
import json

logger = logging.getLogger(__name__)

class MarketTrend(Enum):
    RISING = "rising"
    FALLING = "falling"
    STABLE = "stable"
    VOLATILE = "volatile"

@dataclass
class MarketInsight:
    category: str
    insight: str
    confidence: float
    impact: str  # "positive", "negative", "neutral"
    timeframe: str
    data_points: List[str]

class MarketIntelligenceEngine:
    """
    AI-powered market intelligence system for financial products and trends
    """
    
    def __init__(self):
        # Simulated market data - in production, this would come from real APIs
        self.interest_rate_trends = self._generate_interest_rate_data()
        self.loan_demand_patterns = self._generate_loan_demand_data()
        self.competitor_analysis = self._generate_competitor_data()
        self.economic_indicators = self._generate_economic_indicators()
        
    def _generate_interest_rate_data(self) -> Dict:
        """Generate simulated interest rate trend data"""
        base_date = datetime.now() - timedelta(days=365)
        dates = [base_date + timedelta(days=i*30) for i in range(12)]
        
        # Simulate interest rate trends for different loan types
        personal_loan_rates = [12.5 + np.sin(i/2) * 2 + np.random.normal(0, 0.5) for i in range(12)]
        home_loan_rates = [8.5 + np.sin(i/3) * 1.5 + np.random.normal(0, 0.3) for i in range(12)]
        education_loan_rates = [9.5 + np.sin(i/2.5) * 1 + np.random.normal(0, 0.2) for i in range(12)]
        
        return {
            'personal_loan': {
                'dates': dates,
                'rates': personal_loan_rates,
                'current_rate': personal_loan_rates[-1],
                'trend': self._calculate_trend(personal_loan_rates[-3:])
            },
            'home_loan': {
                'dates': dates,
                'rates': home_loan_rates,
                'current_rate': home_loan_rates[-1],
                'trend': self._calculate_trend(home_loan_rates[-3:])
            },
            'education_loan': {
                'dates': dates,
                'rates': education_loan_rates,
                'current_rate': education_loan_rates[-1],
                'trend': self._calculate_trend(education_loan_rates[-3:])
            }
        }
    
    def _generate_loan_demand_data(self) -> Dict:
        """Generate simulated loan demand patterns"""
        return {
            'personal_loan': {
                'current_demand': 'high',
                'seasonal_pattern': 'peaks_in_march_december',
                'growth_rate': 15.2,  # YoY growth percentage
                'popular_purposes': ['debt_consolidation', 'medical', 'wedding', 'travel']
            },
            'home_loan': {
                'current_demand': 'moderate',
                'seasonal_pattern': 'peaks_in_october_march',
                'growth_rate': 8.7,
                'popular_purposes': ['purchase', 'construction', 'renovation']
            },
            'education_loan': {
                'current_demand': 'seasonal_high',
                'seasonal_pattern': 'peaks_in_june_august',
                'growth_rate': 22.1,
                'popular_purposes': ['higher_education', 'abroad_studies', 'professional_courses']
            }
        }
    
    def _generate_competitor_data(self) -> Dict:
        """Generate simulated competitor analysis data"""
        return {
            'market_leaders': [
                {
                    'name': 'Bank A',
                    'market_share': 25.3,
                    'strengths': ['low_rates', 'quick_approval', 'digital_experience'],
                    'weaknesses': ['limited_branches', 'strict_eligibility'],
                    'personal_loan_rate': 11.5,
                    'home_loan_rate': 8.2,
                    'processing_time': '24_hours'
                },
                {
                    'name': 'Bank B',
                    'market_share': 18.7,
                    'strengths': ['wide_network', 'customer_service', 'flexible_terms'],
                    'weaknesses': ['higher_rates', 'slow_processing'],
                    'personal_loan_rate': 13.2,
                    'home_loan_rate': 8.8,
                    'processing_time': '3_days'
                },
                {
                    'name': 'NBFC C',
                    'market_share': 12.1,
                    'strengths': ['easy_approval', 'minimal_documentation', 'fintech_integration'],
                    'weaknesses': ['higher_rates', 'limited_products'],
                    'personal_loan_rate': 15.5,
                    'home_loan_rate': 10.2,
                    'processing_time': '2_hours'
                }
            ],
            'market_gaps': [
                'underserved_rural_markets',
                'first_time_borrowers',
                'gig_economy_workers',
                'small_business_owners'
            ]
        }
    
    def _generate_economic_indicators(self) -> Dict:
        """Generate simulated economic indicators"""
        return {
            'gdp_growth': 6.8,
            'inflation_rate': 4.2,
            'unemployment_rate': 3.1,
            'repo_rate': 6.5,
            'credit_growth': 12.3,
            'npa_ratio': 2.8,
            'consumer_confidence': 78.5,
            'housing_price_index': 145.2,
            'last_updated': datetime.now()
        }
    
    def _calculate_trend(self, values: List[float]) -> MarketTrend:
        """Calculate trend direction from recent values"""
        if len(values) < 2:
            return MarketTrend.STABLE
        
        changes = [values[i] - values[i-1] for i in range(1, len(values))]
        avg_change = np.mean(changes)
        volatility = np.std(changes)
        
        if volatility > 0.5:
            return MarketTrend.VOLATILE
        elif avg_change > 0.2:
            return MarketTrend.RISING
        elif avg_change < -0.2:
            return MarketTrend.FALLING
        else:
            return MarketTrend.STABLE
    
    def get_interest_rate_forecast(self, loan_type: str, horizon_months: int = 6) -> Dict:
        """Forecast interest rates for specified loan type"""
        
        if loan_type not in self.interest_rate_trends:
            raise ValueError(f"Loan type {loan_type} not supported")
        
        current_data = self.interest_rate_trends[loan_type]
        current_rate = current_data['current_rate']
        trend = current_data['trend']
        
        # Simple forecasting based on trend
        forecast_rates = []
        base_rate = current_rate
        
        for month in range(1, horizon_months + 1):
            if trend == MarketTrend.RISING:
                change = 0.1 * month + np.random.normal(0, 0.1)
            elif trend == MarketTrend.FALLING:
                change = -0.1 * month + np.random.normal(0, 0.1)
            elif trend == MarketTrend.VOLATILE:
                change = np.random.normal(0, 0.3)
            else:  # STABLE
                change = np.random.normal(0, 0.05)
            
            forecast_rate = max(5.0, min(25.0, base_rate + change))  # Reasonable bounds
            forecast_rates.append(forecast_rate)
        
        return {
            'loan_type': loan_type,
            'current_rate': current_rate,
            'forecast_horizon_months': horizon_months,
            'forecasted_rates': forecast_rates,
            'trend_direction': trend.value,
            'confidence_level': 0.75,
            'key_factors': [
                'RBI monetary policy',
                'inflation expectations',
                'credit demand',
                'competitive pressure'
            ]
        }
    
    def analyze_market_opportunity(self, user_profile: Dict, loan_request: Dict) -> Dict:
        """Analyze market opportunity for specific user and loan request"""
        
        loan_type = loan_request.get('loan_type', 'personal_loan')
        if loan_type in ('personal', 'home', 'education', 'business', 'car'):
            loan_type = f"{loan_type}_loan"
        loan_amount = loan_request.get('loan_amount', 500000)
        user_segment = self._identify_user_segment(user_profile)
        
        # Market opportunity analysis
        demand_data = self.loan_demand_patterns.get(loan_type, {})
        rate_data = self.interest_rate_trends.get(loan_type, {})
        
        opportunity_score = 0.5  # Base score
        
        # Adjust based on demand
        if demand_data.get('current_demand') == 'high':
            opportunity_score += 0.2
        elif demand_data.get('current_demand') == 'low':
            opportunity_score -= 0.1
        
        # Adjust based on rate trends
        if rate_data.get('trend') == MarketTrend.FALLING:
            opportunity_score += 0.15  # Good time to borrow
        elif rate_data.get('trend') == MarketTrend.RISING:
            opportunity_score -= 0.1
        
        # Adjust based on user segment
        market_gaps = self.competitor_analysis['market_gaps']
        if user_segment in market_gaps:
            opportunity_score += 0.2  # Underserved segment
        
        # Seasonal adjustment
        current_month = datetime.now().month
        seasonal_pattern = demand_data.get('seasonal_pattern', '')
        
        if 'march' in seasonal_pattern and current_month == 3:
            opportunity_score += 0.1
        elif 'december' in seasonal_pattern and current_month == 12:
            opportunity_score += 0.1
        elif 'june' in seasonal_pattern and current_month in [6, 7]:
            opportunity_score += 0.1
        
        opportunity_score = max(0, min(1, opportunity_score))
        
        return {
            'opportunity_score': opportunity_score,
            'market_attractiveness': self._score_to_label(opportunity_score),
            'user_segment': user_segment,
            'demand_level': demand_data.get('current_demand', 'moderate'),
            'rate_trend': rate_data.get('trend', MarketTrend.STABLE).value,
            'seasonal_factor': self._get_seasonal_factor(loan_type, current_month),
            'recommendations': self._generate_market_recommendations(opportunity_score, loan_type, user_segment)
        }
    
    def get_competitive_positioning(self, loan_type: str) -> Dict:
        """Analyze competitive positioning for loan products"""
        
        competitors = self.competitor_analysis['market_leaders']
        
        # Calculate our competitive position (simulated)
        our_rates = {
            'personal_loan': 12.5,
            'home_loan': 8.5,
            'education_loan': 9.5
        }
        
        our_rate = our_rates.get(loan_type, 12.0)
        
        competitor_rates = []
        for comp in competitors:
            if loan_type == 'personal_loan':
                competitor_rates.append(comp['personal_loan_rate'])
            elif loan_type == 'home_loan':
                competitor_rates.append(comp['home_loan_rate'])
        
        if competitor_rates:
            avg_competitor_rate = np.mean(competitor_rates)
            min_competitor_rate = min(competitor_rates)
            max_competitor_rate = max(competitor_rates)
            
            rate_position = "competitive"
            if our_rate <= min_competitor_rate:
                rate_position = "market_leader"
            elif our_rate >= max_competitor_rate:
                rate_position = "premium_pricing"
        else:
            avg_competitor_rate = our_rate
            rate_position = "no_data"
        
        return {
            'loan_type': loan_type,
            'our_rate': our_rate,
            'market_average_rate': avg_competitor_rate,
            'rate_position': rate_position,
            'market_leaders': competitors[:3],
            'competitive_advantages': [
                'explainable_ai_decisions',
                'transparent_pricing',
                'educational_approach',
                'user_friendly_interface'
            ],
            'improvement_areas': [
                'processing_speed',
                'market_presence',
                'product_variety'
            ]
        }
    
    def generate_market_insights(self) -> List[MarketInsight]:
        """Generate comprehensive market insights"""
        
        insights = []
        
        # Interest rate insights
        for loan_type, data in self.interest_rate_trends.items():
            trend = data['trend']
            current_rate = data['current_rate']
            
            if trend == MarketTrend.FALLING:
                insights.append(MarketInsight(
                    category="Interest Rates",
                    insight=f"{loan_type.replace('_', ' ').title()} rates are declining - good time for borrowers",
                    confidence=0.8,
                    impact="positive",
                    timeframe="next_3_months",
                    data_points=[f"Current rate: {current_rate:.1f}%", f"Trend: {trend.value}"]
                ))
            elif trend == MarketTrend.RISING:
                insights.append(MarketInsight(
                    category="Interest Rates",
                    insight=f"{loan_type.replace('_', ' ').title()} rates are rising - consider applying soon",
                    confidence=0.8,
                    impact="negative",
                    timeframe="next_3_months",
                    data_points=[f"Current rate: {current_rate:.1f}%", f"Trend: {trend.value}"]
                ))
        
        # Demand insights
        for loan_type, data in self.loan_demand_patterns.items():
            growth_rate = data['growth_rate']
            
            if growth_rate > 15:
                insights.append(MarketInsight(
                    category="Market Demand",
                    insight=f"High growth in {loan_type.replace('_', ' ')} demand ({growth_rate}% YoY)",
                    confidence=0.9,
                    impact="positive",
                    timeframe="current",
                    data_points=[f"Growth rate: {growth_rate}%", f"Demand: {data['current_demand']}"]
                ))
        
        # Economic insights
        econ = self.economic_indicators
        if econ['gdp_growth'] > 6:
            insights.append(MarketInsight(
                category="Economic Environment",
                insight=f"Strong GDP growth ({econ['gdp_growth']}%) supports lending environment",
                confidence=0.85,
                impact="positive",
                timeframe="current",
                data_points=[f"GDP Growth: {econ['gdp_growth']}%", f"Credit Growth: {econ['credit_growth']}%"]
            ))
        
        if econ['inflation_rate'] > 5:
            insights.append(MarketInsight(
                category="Economic Environment",
                insight=f"High inflation ({econ['inflation_rate']}%) may lead to rate increases",
                confidence=0.7,
                impact="negative",
                timeframe="next_6_months",
                data_points=[f"Inflation: {econ['inflation_rate']}%", f"Repo Rate: {econ['repo_rate']}%"]
            ))
        
        return insights
    
    def _identify_user_segment(self, user_profile: Dict) -> str:
        """Identify user segment for market analysis"""
        age = user_profile.get('age', 30)
        income = user_profile.get('monthly_income', 50000)
        employment = user_profile.get('employment_type', 'salaried')
        credit_history = user_profile.get('credit_history_length', 5)
        
        if credit_history < 2:
            return 'first_time_borrowers'
        elif age < 30 and employment in ['freelancer', 'gig_worker']:
            return 'gig_economy_workers'
        elif employment == 'self_employed' and income < 100000:
            return 'small_business_owners'
        elif age < 25:
            return 'young_professionals'
        elif income > 150000:
            return 'high_income_segment'
        else:
            return 'mainstream_segment'
    
    def _score_to_label(self, score: float) -> str:
        """Convert opportunity score to descriptive label"""
        if score >= 0.8:
            return "Excellent"
        elif score >= 0.6:
            return "Good"
        elif score >= 0.4:
            return "Moderate"
        else:
            return "Limited"
    
    def _get_seasonal_factor(self, loan_type: str, month: int) -> str:
        """Get seasonal factor for loan type and month"""
        seasonal_patterns = {
            'personal_loan': {
                'peak_months': [3, 12],
                'low_months': [6, 7, 8]
            },
            'home_loan': {
                'peak_months': [10, 11, 12, 1, 2, 3],
                'low_months': [6, 7, 8]
            },
            'education_loan': {
                'peak_months': [6, 7, 8],
                'low_months': [12, 1, 2]
            }
        }
        
        pattern = seasonal_patterns.get(loan_type, {})
        
        if month in pattern.get('peak_months', []):
            return "Peak Season"
        elif month in pattern.get('low_months', []):
            return "Low Season"
        else:
            return "Normal Season"
    
    def _generate_market_recommendations(self, opportunity_score: float, loan_type: str, user_segment: str) -> List[str]:
        """Generate market-based recommendations"""
        recommendations = []
        
        if opportunity_score >= 0.7:
            recommendations.extend([
                "Excellent market conditions - proceed with application",
                "Consider applying for maximum eligible amount",
                "Lock in current rates if possible"
            ])
        elif opportunity_score >= 0.5:
            recommendations.extend([
                "Good market conditions for borrowing",
                "Compare offers from multiple lenders",
                "Consider timing based on seasonal patterns"
            ])
        else:
            recommendations.extend([
                "Consider waiting for better market conditions",
                "Focus on improving credit profile",
                "Monitor rate trends for optimal timing"
            ])
        
        # Segment-specific recommendations
        if user_segment == 'first_time_borrowers':
            recommendations.append("Start with smaller loan amounts to build credit history")
        elif user_segment == 'gig_economy_workers':
            recommendations.append("Consider lenders specializing in alternative income verification")
        
        return recommendations

# Global market intelligence engine instance
market_intelligence = MarketIntelligenceEngine()