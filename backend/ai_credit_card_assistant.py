#!/usr/bin/env python3
"""
AI Credit Card Assistant
Analyzes credit cards and provides personalized recommendations
"""

import json
import math
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class EligibilityLevel(Enum):
    VERY_HIGH = "very_high"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    VERY_LOW = "very_low"

class CardCategory(Enum):
    CASHBACK = "cashback"
    REWARDS = "rewards"
    TRAVEL = "travel"
    SHOPPING = "shopping"
    FUEL = "fuel"
    DINING = "dining"
    PREMIUM = "premium"
    BASIC = "basic"

@dataclass
class CreditCardAnalysis:
    """Analysis result for a single credit card"""
    card_id: str
    bank_name: str
    card_name: str
    card_type: str
    eligibility_level: EligibilityLevel
    eligibility_probability: float
    eligibility_reasons: List[str]
    recommendation_score: float
    pros: List[str]
    cons: List[str]
    optimal_timing: str
    timing_reason: str
    estimated_credit_limit: int
    annual_value: float  # Estimated annual value in ₹
    confidence_score: float
    spending_match_score: float  # How well it matches user's spending pattern

@dataclass
class CreditCardRecommendation:
    """Overall recommendation for the user"""
    top_recommended: List[str]  # Card IDs
    avoid_cards: List[str]
    budget_friendly: List[str]
    premium_options: List[str]
    overall_strategy: str
    key_insights: List[str]
    next_steps: List[str]
    spending_optimization: Dict[str, str]

class AICreditCardAssistant:
    """AI assistant for credit card analysis and recommendations"""
    
    def __init__(self):
        self.analysis_cache = {}
    
    def analyze_cards_for_user(
        self, 
        user_profile: Dict[str, Any], 
        credit_cards: List[Dict[str, Any]]
    ) -> Tuple[List[CreditCardAnalysis], CreditCardRecommendation]:
        """Analyze all credit cards for a specific user profile"""
        
        logger.info(f"🤖 Starting AI credit card analysis for user profile")
        logger.info(f"📊 Analyzing {len(credit_cards)} credit cards")
        
        analyses = []
        
        for card in credit_cards:
            try:
                analysis = self._analyze_single_card(user_profile, card)
                analyses.append(analysis)
            except Exception as e:
                logger.error(f"Error analyzing card {card.get('card_name', 'Unknown')}: {e}")
                continue
        
        # Sort by recommendation score (highest first)
        analyses.sort(key=lambda x: x.recommendation_score, reverse=True)
        
        # Generate overall recommendation
        recommendation = self._generate_overall_recommendation(user_profile, analyses)
        
        logger.info(f"✅ Completed analysis of {len(analyses)} credit cards")
        return analyses, recommendation
    
    def _analyze_single_card(
        self, 
        user_profile: Dict[str, Any], 
        card: Dict[str, Any]
    ) -> CreditCardAnalysis:
        """Analyze a single credit card for the user"""
        
        # Extract user profile data
        monthly_income = user_profile.get('monthly_income', 50000)
        annual_income = monthly_income * 12
        age = user_profile.get('age', 30)
        credit_score = user_profile.get('credit_score', 650)
        employment_type = user_profile.get('employment_type', 'salaried')
        monthly_expenses = user_profile.get('monthly_expenses', 25000)
        existing_cards = user_profile.get('existing_cards', 0)
        
        # Calculate spending pattern (estimated)
        spending_pattern = self._estimate_spending_pattern(user_profile)
        
        # 1. Eligibility Analysis
        eligibility_level, eligibility_prob, eligibility_reasons = self._calculate_eligibility(
            user_profile, card
        )
        
        # 2. Calculate recommendation score
        recommendation_score = self._calculate_recommendation_score(
            user_profile, card, spending_pattern
        )
        
        # 3. Generate pros and cons
        pros, cons = self._generate_pros_cons(user_profile, card)
        
        # 4. Determine optimal timing
        optimal_timing, timing_reason = self._determine_optimal_timing(
            user_profile, card, eligibility_prob
        )
        
        # 5. Estimate credit limit
        estimated_limit = self._estimate_credit_limit(user_profile, card)
        
        # 6. Calculate annual value
        annual_value = self._calculate_annual_value(user_profile, card, spending_pattern)
        
        # 7. Calculate confidence score
        confidence_score = self._calculate_confidence_score(user_profile, card)
        
        # 8. Calculate spending match score
        spending_match_score = self._calculate_spending_match(spending_pattern, card)
        
        return CreditCardAnalysis(
            card_id=card['card_id'],
            bank_name=card['bank_name'],
            card_name=card['card_name'],
            card_type=card['card_type'],
            eligibility_level=eligibility_level,
            eligibility_probability=eligibility_prob,
            eligibility_reasons=eligibility_reasons,
            recommendation_score=recommendation_score,
            pros=pros,
            cons=cons,
            optimal_timing=optimal_timing,
            timing_reason=timing_reason,
            estimated_credit_limit=estimated_limit,
            annual_value=annual_value,
            confidence_score=confidence_score,
            spending_match_score=spending_match_score
        )
    
    def _calculate_eligibility(
        self, 
        user_profile: Dict[str, Any], 
        card: Dict[str, Any]
    ) -> Tuple[EligibilityLevel, float, List[str]]:
        """Calculate eligibility level and probability"""
        
        monthly_income = user_profile.get('monthly_income', 50000)
        annual_income = monthly_income * 12
        age = user_profile.get('age', 30)
        credit_score = user_profile.get('credit_score', 650)
        employment_type = user_profile.get('employment_type', 'salaried')
        
        reasons = []
        score = 0.0
        
        # Income check
        min_income = card.get('min_income', 200000)
        if annual_income >= min_income * 1.5:
            score += 0.3
            reasons.append(f"Income ₹{annual_income:,} well above minimum ₹{min_income:,}")
        elif annual_income >= min_income:
            score += 0.2
            reasons.append(f"Income ₹{annual_income:,} meets minimum requirement")
        else:
            score -= 0.2
            reasons.append(f"Income ₹{annual_income:,} below minimum ₹{min_income:,}")
        
        # Age check
        min_age = card.get('min_age', 21)
        max_age = card.get('max_age', 65)
        if min_age <= age <= max_age:
            score += 0.1
            reasons.append(f"Age {age} within eligible range")
        else:
            score -= 0.3
            reasons.append(f"Age {age} outside eligible range ({min_age}-{max_age})")
        
        # Credit score check
        required_score = card.get('credit_score_required', 650)
        if credit_score >= required_score + 100:
            score += 0.3
            reasons.append(f"Excellent credit score {credit_score} (required: {required_score})")
        elif credit_score >= required_score + 50:
            score += 0.2
            reasons.append(f"Good credit score {credit_score} (required: {required_score})")
        elif credit_score >= required_score:
            score += 0.1
            reasons.append(f"Credit score {credit_score} meets requirement")
        else:
            score -= 0.2
            reasons.append(f"Credit score {credit_score} below required {required_score}")
        
        # Employment type bonus
        if employment_type == 'salaried':
            score += 0.1
            reasons.append("Salaried employment preferred by banks")
        
        # Convert score to probability
        probability = max(0.0, min(1.0, score + 0.5))
        
        # Determine eligibility level
        if probability >= 0.8:
            level = EligibilityLevel.VERY_HIGH
        elif probability >= 0.6:
            level = EligibilityLevel.HIGH
        elif probability >= 0.4:
            level = EligibilityLevel.MEDIUM
        elif probability >= 0.2:
            level = EligibilityLevel.LOW
        else:
            level = EligibilityLevel.VERY_LOW
        
        return level, probability, reasons
    
    def _calculate_recommendation_score(
        self, 
        user_profile: Dict[str, Any], 
        card: Dict[str, Any],
        spending_pattern: Dict[str, float]
    ) -> float:
        """Calculate overall recommendation score (0-100)"""
        
        score = 0.0
        
        # 1. Value proposition (40% weight)
        annual_value = self._calculate_annual_value(user_profile, card, spending_pattern)
        annual_fee = card.get('annual_fee', 0)
        net_value = annual_value - annual_fee
        
        if net_value > 5000:
            score += 40
        elif net_value > 2000:
            score += 30
        elif net_value > 0:
            score += 20
        elif net_value > -1000:
            score += 10
        
        # 2. Eligibility match (25% weight)
        _, eligibility_prob, _ = self._calculate_eligibility(user_profile, card)
        score += eligibility_prob * 25
        
        # 3. Spending pattern match (20% weight)
        spending_match = self._calculate_spending_match(spending_pattern, card)
        score += spending_match * 20
        
        # 4. Card features and benefits (10% weight)
        features_score = self._calculate_features_score(card)
        score += features_score * 10
        
        # 5. Bank reputation and service (5% weight)
        service_score = card.get('customer_service_rating', 3.5) / 5.0
        score += service_score * 5
        
        return min(100.0, max(0.0, score))
    
    def _estimate_spending_pattern(self, user_profile: Dict[str, Any]) -> Dict[str, float]:
        """Estimate user's spending pattern based on profile"""
        
        monthly_expenses = user_profile.get('monthly_expenses', 25000)
        age = user_profile.get('age', 30)
        
        # Estimate spending distribution
        pattern = {}
        
        if age < 30:
            # Young professionals - more online, dining, entertainment
            pattern = {
                'online': monthly_expenses * 0.3,
                'dining': monthly_expenses * 0.15,
                'groceries': monthly_expenses * 0.2,
                'fuel': monthly_expenses * 0.1,
                'bills': monthly_expenses * 0.15,
                'others': monthly_expenses * 0.1
            }
        elif age < 45:
            # Mid-career - balanced spending
            pattern = {
                'online': monthly_expenses * 0.25,
                'dining': monthly_expenses * 0.1,
                'groceries': monthly_expenses * 0.25,
                'fuel': monthly_expenses * 0.15,
                'bills': monthly_expenses * 0.15,
                'others': monthly_expenses * 0.1
            }
        else:
            # Senior professionals - more traditional spending
            pattern = {
                'online': monthly_expenses * 0.2,
                'dining': monthly_expenses * 0.08,
                'groceries': monthly_expenses * 0.3,
                'fuel': monthly_expenses * 0.2,
                'bills': monthly_expenses * 0.15,
                'others': monthly_expenses * 0.07
            }
        
        return pattern
    
    def _calculate_annual_value(
        self, 
        user_profile: Dict[str, Any], 
        card: Dict[str, Any],
        spending_pattern: Dict[str, float]
    ) -> float:
        """Calculate estimated annual value from the card"""
        
        total_value = 0.0
        
        # Welcome bonus value
        welcome_bonus = card.get('welcome_bonus', '')
        if 'cashback' in welcome_bonus.lower():
            # Extract cashback amount
            import re
            amounts = re.findall(r'₹(\d+)', welcome_bonus)
            if amounts:
                total_value += int(amounts[0])
        elif 'points' in welcome_bonus.lower():
            # Assume 1 point = ₹0.25
            import re
            points = re.findall(r'(\d+)', welcome_bonus)
            if points:
                total_value += int(points[0]) * 0.25
        
        # Cashback/rewards value
        categories = card.get('categories', {})
        cashback_rate = card.get('cashback_rate', 0)
        
        for category, monthly_spend in spending_pattern.items():
            annual_spend = monthly_spend * 12
            
            if category in categories:
                rate = categories[category] / 100  # Convert percentage to decimal
                total_value += annual_spend * rate
            elif 'all' in categories:
                rate = categories['all'] / 100
                total_value += annual_spend * rate
            elif 'others' in categories:
                rate = categories['others'] / 100
                total_value += annual_spend * rate
            else:
                # Default cashback rate
                total_value += annual_spend * (cashback_rate / 100)
        
        # Additional benefits value (estimated)
        benefits = card.get('key_benefits', [])
        for benefit in benefits:
            if 'lounge' in benefit.lower():
                total_value += 1000  # Estimated value of lounge access
            elif 'movie' in benefit.lower():
                total_value += 500   # Estimated value of movie benefits
            elif 'fuel' in benefit.lower():
                total_value += 800   # Estimated fuel surcharge waiver value
        
        return total_value
    
    def _calculate_spending_match(
        self, 
        spending_pattern: Dict[str, float], 
        card: Dict[str, Any]
    ) -> float:
        """Calculate how well the card matches user's spending pattern (0-1)"""
        
        categories = card.get('categories', {})
        if not categories:
            return 0.5  # Neutral if no category info
        
        total_spend = sum(spending_pattern.values())
        if total_spend == 0:
            return 0.5
        
        weighted_score = 0.0
        
        for category, monthly_spend in spending_pattern.items():
            spend_weight = monthly_spend / total_spend
            
            if category in categories:
                reward_rate = categories[category]
                # Higher reward rate = better match
                category_score = min(1.0, reward_rate / 5.0)  # Normalize to 0-1
            elif 'all' in categories:
                category_score = min(1.0, categories['all'] / 2.0)
            else:
                category_score = 0.2  # Low score if category not covered
            
            weighted_score += spend_weight * category_score
        
        return weighted_score
    
    def _calculate_features_score(self, card: Dict[str, Any]) -> float:
        """Calculate score based on card features (0-1)"""
        
        score = 0.0
        
        # Annual fee consideration
        annual_fee = card.get('annual_fee', 0)
        if annual_fee == 0:
            score += 0.3  # Bonus for free cards
        elif card.get('annual_fee_waiver'):
            score += 0.2  # Bonus for waivable fee
        
        # Foreign markup
        foreign_markup = card.get('foreign_markup', 3.5)
        if foreign_markup == 0:
            score += 0.2
        elif foreign_markup < 2:
            score += 0.1
        
        # Technology features
        if card.get('contactless_payment'):
            score += 0.1
        if card.get('chip_pin'):
            score += 0.1
        
        # App rating
        app_rating = card.get('mobile_app_rating', 3.0)
        score += (app_rating - 3.0) / 2.0 * 0.2  # Normalize 3-5 to 0-0.2
        
        return min(1.0, max(0.0, score))
    
    def _generate_pros_cons(
        self, 
        user_profile: Dict[str, Any], 
        card: Dict[str, Any]
    ) -> Tuple[List[str], List[str]]:
        """Generate pros and cons for the card"""
        
        pros = []
        cons = []
        
        # Annual fee
        annual_fee = card.get('annual_fee', 0)
        if annual_fee == 0:
            pros.append("Lifetime free - no annual fee")
        elif card.get('annual_fee_waiver'):
            pros.append(f"Annual fee ₹{annual_fee} waivable with spending")
        else:
            cons.append(f"Annual fee ₹{annual_fee} with no waiver option")
        
        # Cashback/rewards
        cashback_rate = card.get('cashback_rate', 0)
        if cashback_rate >= 5:
            pros.append(f"High {cashback_rate}% cashback on select categories")
        elif cashback_rate >= 2:
            pros.append(f"Good {cashback_rate}% cashback rate")
        
        # Welcome bonus
        welcome_bonus = card.get('welcome_bonus', '')
        if welcome_bonus:
            pros.append(f"Welcome bonus: {welcome_bonus}")
        
        # Foreign markup
        foreign_markup = card.get('foreign_markup', 3.5)
        if foreign_markup == 0:
            pros.append("Zero foreign transaction fees")
        elif foreign_markup > 3.5:
            cons.append(f"High {foreign_markup}% foreign transaction fee")
        
        # Income requirement
        min_income = card.get('min_income', 200000)
        user_income = user_profile.get('monthly_income', 50000) * 12
        if user_income < min_income:
            cons.append(f"High income requirement ₹{min_income:,} annually")
        
        # Credit score requirement
        required_score = card.get('credit_score_required', 650)
        user_score = user_profile.get('credit_score', 650)
        if user_score < required_score:
            cons.append(f"Requires credit score {required_score}+ (you have {user_score})")
        
        # Approval time
        approval_time = card.get('approval_time', '')
        if 'instant' in approval_time.lower():
            pros.append("Instant approval available")
        elif 'days' in approval_time and '3' in approval_time:
            pros.append("Quick approval process")
        
        # Customer service
        service_rating = card.get('customer_service_rating', 3.5)
        if service_rating >= 4.0:
            pros.append("Excellent customer service rating")
        elif service_rating < 3.5:
            cons.append("Below average customer service rating")
        
        return pros[:5], cons[:3]  # Limit to top items
    
    def _determine_optimal_timing(
        self, 
        user_profile: Dict[str, Any], 
        card: Dict[str, Any],
        eligibility_prob: float
    ) -> Tuple[str, str]:
        """Determine optimal timing for application"""
        
        if eligibility_prob >= 0.7:
            return "apply_now", "High approval probability with current profile"
        elif eligibility_prob >= 0.5:
            return "apply_soon", "Good approval chances, consider applying within 1-2 months"
        elif eligibility_prob >= 0.3:
            return "improve_profile", "Improve credit score or income before applying"
        else:
            return "wait_longer", "Significant profile improvement needed before applying"
    
    def _estimate_credit_limit(
        self, 
        user_profile: Dict[str, Any], 
        card: Dict[str, Any]
    ) -> int:
        """Estimate likely credit limit"""
        
        monthly_income = user_profile.get('monthly_income', 50000)
        credit_score = user_profile.get('credit_score', 650)
        
        # Base limit as multiple of monthly income
        if credit_score >= 750:
            multiplier = 4.0
        elif credit_score >= 700:
            multiplier = 3.0
        elif credit_score >= 650:
            multiplier = 2.5
        else:
            multiplier = 2.0
        
        # Card type adjustment
        card_type = card.get('card_type', 'basic')
        if card_type in ['premium', 'rewards']:
            multiplier *= 1.2
        elif card_type in ['basic', 'entry_level']:
            multiplier *= 0.8
        
        estimated_limit = int(monthly_income * multiplier)
        
        # Round to nearest 10,000
        return round(estimated_limit / 10000) * 10000
    
    def _calculate_confidence_score(
        self, 
        user_profile: Dict[str, Any], 
        card: Dict[str, Any]
    ) -> float:
        """Calculate confidence in the analysis (0-1)"""
        
        score = 0.8  # Base confidence
        
        # Reduce confidence for missing data
        if not user_profile.get('monthly_income'):
            score -= 0.1
        if not user_profile.get('credit_score'):
            score -= 0.1
        if not card.get('categories'):
            score -= 0.1
        
        return max(0.5, min(1.0, score))
    
    def _generate_overall_recommendation(
        self, 
        user_profile: Dict[str, Any], 
        analyses: List[CreditCardAnalysis]
    ) -> CreditCardRecommendation:
        """Generate overall recommendation based on all analyses"""
        
        if not analyses:
            return CreditCardRecommendation(
                top_recommended=[],
                avoid_cards=[],
                budget_friendly=[],
                premium_options=[],
                overall_strategy="No suitable cards found for your profile",
                key_insights=[],
                next_steps=[],
                spending_optimization={}
            )
        
        # Sort by recommendation score
        sorted_analyses = sorted(analyses, key=lambda x: x.recommendation_score, reverse=True)
        
        # Top recommended (score > 70)
        top_recommended = [a.card_id for a in sorted_analyses if a.recommendation_score > 70][:3]
        
        # Cards to avoid (score < 30)
        avoid_cards = [a.card_id for a in sorted_analyses if a.recommendation_score < 30]
        
        # Budget friendly (no annual fee or low fee)
        budget_friendly = []
        premium_options = []
        
        for analysis in sorted_analyses:
            card_data = next((c for c in analyses if c.card_id == analysis.card_id), None)
            if card_data:
                # This is a simplified check - in real implementation, you'd access the original card data
                if analysis.card_type in ['basic', 'entry_level'] or 'free' in analysis.card_name.lower():
                    budget_friendly.append(analysis.card_id)
                elif analysis.card_type in ['premium', 'rewards']:
                    premium_options.append(analysis.card_id)
        
        # Generate strategy
        monthly_income = user_profile.get('monthly_income', 50000)
        credit_score = user_profile.get('credit_score', 650)
        
        if monthly_income < 30000:
            strategy = "Focus on entry-level cards to build credit history. Avoid premium cards with high fees."
        elif monthly_income < 50000:
            strategy = "Consider cashback cards with low fees. Build credit score for better options later."
        elif monthly_income < 100000:
            strategy = "Mix of cashback and rewards cards. Look for cards matching your spending patterns."
        else:
            strategy = "Premium cards with high rewards. Consider multiple cards for category optimization."
        
        # Key insights
        insights = []
        if credit_score < 650:
            insights.append("Improve credit score to access better card options")
        if len(top_recommended) > 0:
            insights.append(f"You have {len(top_recommended)} excellent card options")
        if monthly_income > 75000:
            insights.append("Your income qualifies you for premium cards with better rewards")
        
        # Next steps
        next_steps = []
        if top_recommended:
            next_steps.append(f"Apply for {sorted_analyses[0].card_name} - highest recommended")
        if credit_score < 700:
            next_steps.append("Work on improving credit score for better options")
        next_steps.append("Compare annual fees vs benefits for your spending pattern")
        
        # Spending optimization
        spending_opt = {
            "online": "Use cards with high online cashback rates",
            "dining": "Look for dining-specific rewards cards",
            "fuel": "Consider fuel-focused cards for regular commuters"
        }
        
        return CreditCardRecommendation(
            top_recommended=top_recommended,
            avoid_cards=avoid_cards,
            budget_friendly=budget_friendly[:3],
            premium_options=premium_options[:3],
            overall_strategy=strategy,
            key_insights=insights,
            next_steps=next_steps,
            spending_optimization=spending_opt
        )

def main():
    """Test the AI Credit Card Assistant"""
    
    # Sample user profile
    user_profile = {
        'monthly_income': 60000,
        'monthly_expenses': 35000,
        'age': 28,
        'credit_score': 720,
        'employment_type': 'salaried',
        'existing_cards': 1
    }
    
    # Load sample credit card data
    import os
    cards_file = os.path.join(os.path.dirname(__file__), 'scraped_credit_cards.json')
    
    if os.path.exists(cards_file):
        with open(cards_file, 'r') as f:
            data = json.load(f)
            cards = data.get('cards', [])
    else:
        print("❌ Credit card data not found. Run credit_card_scraper.py first.")
        return
    
    # Run analysis
    assistant = AICreditCardAssistant()
    analyses, recommendation = assistant.analyze_cards_for_user(user_profile, cards)
    
    print(f"\n🎯 AI Credit Card Analysis Results")
    print(f"📊 Analyzed {len(analyses)} cards")
    print(f"🏆 Top recommendation: {analyses[0].card_name if analyses else 'None'}")
    print(f"💯 Recommendation score: {analyses[0].recommendation_score:.1f}/100" if analyses else "")

if __name__ == "__main__":
    main()