"""
Smart Eligibility Forecasting System
Advanced ML-powered loan eligibility prediction and optimal timing recommendations
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import logging
import json
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

class LoanType(Enum):
    PERSONAL = "personal_loan"
    HOME = "home_loan"
    EDUCATION = "education_loan"
    BUSINESS = "business_loan"
    CAR = "car_loan"

class ForecastHorizon(Enum):
    ONE_MONTH = 1
    THREE_MONTHS = 3
    SIX_MONTHS = 6
    TWELVE_MONTHS = 12

class EligibilityStatus(Enum):
    HIGHLY_ELIGIBLE = "highly_eligible"  # 80-100% probability
    ELIGIBLE = "eligible"                # 60-80% probability
    MODERATELY_ELIGIBLE = "moderately_eligible"  # 40-60% probability
    LOW_ELIGIBILITY = "low_eligibility"  # 20-40% probability
    NOT_ELIGIBLE = "not_eligible"        # 0-20% probability

@dataclass
class EligibilityForecast:
    loan_type: LoanType
    horizon_months: int
    eligibility_probability: float  # 0-1
    eligibility_status: EligibilityStatus
    max_loan_amount: float
    estimated_interest_rate: float
    confidence_score: float  # 0-1
    key_factors: List[str]
    improvement_potential: float  # 0-1

@dataclass
class OptimalTiming:
    loan_type: LoanType
    optimal_month: int  # months from now
    optimal_date: datetime
    probability_improvement: float
    reasons: List[str]
    expected_benefits: List[str]

@dataclass
class ImprovementPath:
    factor: str
    current_value: float
    target_value: float
    timeline_months: int
    impact_on_eligibility: float
    action_items: List[str]

@dataclass
class WhatIfScenario:
    scenario_name: str
    changes: Dict[str, float]
    forecasts: List[EligibilityForecast]
    improvement_summary: str

class SmartEligibilityForecaster:
    """
    Advanced ML system for predicting loan eligibility across multiple time horizons
    and providing optimal application timing recommendations
    """
    
    def __init__(self):
        # ML Models for different prediction tasks
        self.eligibility_models = {}  # Models for each loan type
        self.amount_models = {}       # Models for loan amount prediction
        self.rate_models = {}         # Models for interest rate prediction
        
        # Scalers for feature normalization
        self.feature_scalers = {}
        self.target_scalers = {}
        
        # Model configuration
        self.loan_types = list(LoanType)
        self.horizons = list(ForecastHorizon)
        
        # Feature definitions
        self.base_features = [
            'monthly_income', 'monthly_expenses', 'existing_emis', 'age',
            'employment_stability', 'credit_history_length', 'payment_history_score',
            'credit_utilization_ratio', 'debt_to_income_ratio', 'credit_score'
        ]
        
        self.temporal_features = [
            'income_growth_rate', 'expense_trend', 'emi_reduction_timeline',
            'credit_score_trend', 'market_rate_trend', 'seasonal_factor'
        ]
        
        # Loan type specific parameters
        self.loan_parameters = {
            LoanType.PERSONAL: {
                'min_amount': 50000, 'max_amount': 2000000,
                'min_rate': 10.5, 'max_rate': 24.0,
                'min_tenure': 12, 'max_tenure': 60,
                'min_income': 25000, 'max_dti': 50
            },
            LoanType.HOME: {
                'min_amount': 500000, 'max_amount': 10000000,
                'min_rate': 8.5, 'max_rate': 12.0,
                'min_tenure': 120, 'max_tenure': 360,
                'min_income': 40000, 'max_dti': 60
            },
            LoanType.EDUCATION: {
                'min_amount': 100000, 'max_amount': 2000000,
                'min_rate': 9.0, 'max_rate': 15.0,
                'min_tenure': 60, 'max_tenure': 180,
                'min_income': 20000, 'max_dti': 40
            },
            LoanType.BUSINESS: {
                'min_amount': 200000, 'max_amount': 5000000,
                'min_rate': 11.0, 'max_rate': 18.0,
                'min_tenure': 12, 'max_tenure': 84,
                'min_income': 50000, 'max_dti': 45
            },
            LoanType.CAR: {
                'min_amount': 100000, 'max_amount': 2000000,
                'min_rate': 8.0, 'max_rate': 14.0,
                'min_tenure': 12, 'max_tenure': 84,
                'min_income': 30000, 'max_dti': 50
            }
        }
        
        self.is_trained = False
        
    def generate_training_data(self, n_samples: int = 50000) -> pd.DataFrame:
        """Generate comprehensive synthetic training data for forecasting models"""
        np.random.seed(42)
        
        data = []
        for _ in range(n_samples):
            # Base user profile
            monthly_income = max(20000, np.random.normal(75000, 30000))
            age = max(18, min(65, np.random.normal(35, 12)))
            
            # Employment and stability factors
            employment_stability = max(0, np.random.exponential(3))
            credit_history_length = max(0, min(age - 18, np.random.exponential(5)))
            
            # Financial health indicators
            expense_ratio = np.random.beta(2, 3) * 0.8
            monthly_expenses = monthly_income * expense_ratio
            
            existing_emis = np.random.exponential(8000) if np.random.random() > 0.4 else 0
            existing_emis = min(existing_emis, monthly_income * 0.5)
            
            # Credit profile
            payment_history_score = np.random.beta(6, 2) * 100
            credit_utilization_ratio = np.random.beta(2, 5) * 100
            debt_to_income_ratio = (existing_emis / monthly_income) * 100
            
            # Calculate base credit score
            credit_score = self._calculate_synthetic_credit_score(
                payment_history_score, credit_utilization_ratio, 
                credit_history_length, debt_to_income_ratio, employment_stability
            )
            
            # Temporal factors (simulate growth/decline patterns)
            income_growth_rate = np.random.normal(0.08, 0.05)  # 8% average growth
            expense_trend = np.random.normal(0.05, 0.03)       # 5% average expense growth
            credit_score_trend = np.random.normal(2, 5)        # Monthly credit score change
            
            # Market factors
            market_rate_trend = np.random.normal(-0.1, 0.5)    # Slight declining trend
            seasonal_factor = np.sin(np.random.uniform(0, 2*np.pi)) * 0.1
            
            # EMI reduction timeline (when existing EMIs will be paid off)
            emi_reduction_timeline = 0
            if existing_emis > 0:
                emi_reduction_timeline = np.random.uniform(6, 60)  # 6 months to 5 years
            
            base_record = {
                'monthly_income': monthly_income,
                'monthly_expenses': monthly_expenses,
                'existing_emis': existing_emis,
                'age': age,
                'employment_stability': employment_stability,
                'credit_history_length': credit_history_length,
                'payment_history_score': payment_history_score,
                'credit_utilization_ratio': credit_utilization_ratio,
                'debt_to_income_ratio': debt_to_income_ratio,
                'credit_score': credit_score,
                'income_growth_rate': income_growth_rate,
                'expense_trend': expense_trend,
                'emi_reduction_timeline': emi_reduction_timeline,
                'credit_score_trend': credit_score_trend,
                'market_rate_trend': market_rate_trend,
                'seasonal_factor': seasonal_factor
            }
            
            # Generate forecasts for each loan type and horizon
            for loan_type in self.loan_types:
                for horizon in self.horizons:
                    record = base_record.copy()
                    record['loan_type'] = loan_type.value
                    record['horizon_months'] = horizon.value
                    
                    # Project future financial state
                    future_state = self._project_future_state(record, horizon.value)
                    
                    # Calculate eligibility metrics
                    eligibility_prob = self._calculate_eligibility_probability(
                        future_state, loan_type
                    )
                    max_loan_amount = self._calculate_max_loan_amount(
                        future_state, loan_type
                    )
                    estimated_rate = self._calculate_estimated_rate(
                        future_state, loan_type
                    )
                    
                    record.update({
                        'future_monthly_income': future_state['monthly_income'],
                        'future_credit_score': future_state['credit_score'],
                        'future_debt_to_income': future_state['debt_to_income_ratio'],
                        'eligibility_probability': eligibility_prob,
                        'max_loan_amount': max_loan_amount,
                        'estimated_interest_rate': estimated_rate
                    })
                    
                    data.append(record)
        
        return pd.DataFrame(data)
    
    def _calculate_synthetic_credit_score(self, payment_history: float, 
                                        credit_utilization: float, 
                                        credit_history_length: float,
                                        debt_to_income: float, 
                                        employment_stability: float) -> float:
        """Calculate synthetic credit score based on financial factors"""
        
        # Payment history (35% weight)
        payment_component = (payment_history / 100) * 0.35
        
        # Credit utilization (30% weight) - lower is better
        utilization_component = (1 - min(credit_utilization / 100, 1)) * 0.30
        
        # Credit history length (15% weight)
        history_component = min(credit_history_length / 10, 1) * 0.15
        
        # Debt burden (10% weight) - lower is better
        debt_component = (1 - min(debt_to_income / 100, 1)) * 0.10
        
        # Employment stability (10% weight)
        employment_component = min(employment_stability / 5, 1) * 0.10
        
        # Calculate base score (300-850 range)
        base_score = (payment_component + utilization_component + 
                     history_component + debt_component + employment_component)
        
        credit_score = 300 + (base_score * 550)  # Scale to 300-850
        
        # Add some noise
        credit_score += np.random.normal(0, 20)
        
        return max(300, min(850, credit_score))
    
    def _project_future_state(self, current_state: Dict, months: int) -> Dict:
        """Project user's financial state into the future"""
        future_state = current_state.copy()
        
        # Project income growth (more pronounced over time)
        monthly_growth = current_state['income_growth_rate'] / 12
        future_income = current_state['monthly_income'] * (1 + monthly_growth) ** months
        
        # Project expense growth (slower than income)
        expense_growth = current_state['expense_trend'] / 12
        future_expenses = current_state['monthly_expenses'] * (1 + expense_growth) ** months
        
        # Project EMI reduction
        future_emis = current_state['existing_emis']
        if current_state['emi_reduction_timeline'] > 0 and months >= current_state['emi_reduction_timeline']:
            future_emis = 0  # EMIs paid off
        else:
            # Gradual EMI reduction over time (people pay down debt)
            emi_reduction_factor = min(0.1, months * 0.01)  # 1% reduction per month, max 10%
            future_emis = future_emis * (1 - emi_reduction_factor)
        
        # Project credit score improvement (more significant over time)
        base_improvement = current_state['credit_score_trend'] * months
        # Add compound improvement (good payment history builds over time)
        compound_factor = 1 + (months * 0.002)  # 0.2% compound improvement per month
        credit_score_change = base_improvement * compound_factor
        future_credit_score = min(850, max(300, current_state['credit_score'] + credit_score_change))
        
        # Add market conditions impact (rates improve over time)
        market_improvement = months * 0.5  # 0.5% improvement per month
        
        # Recalculate derived metrics
        future_debt_to_income = (future_emis / future_income) * 100 if future_income > 0 else 0
        
        # Add employment stability bonus (longer employment = better eligibility)
        employment_bonus = min(months * 0.01, 0.1)  # Up to 10% bonus for long employment
        
        future_state.update({
            'monthly_income': future_income,
            'monthly_expenses': future_expenses,
            'existing_emis': future_emis,
            'credit_score': future_credit_score,
            'debt_to_income_ratio': future_debt_to_income,
            'market_improvement_factor': market_improvement,
            'employment_stability_bonus': employment_bonus
        })
        
        return future_state
    
    def _calculate_eligibility_probability(self, financial_state: Dict, 
                                         loan_type: LoanType) -> float:
        """Calculate loan eligibility probability based on financial state"""
        params = self.loan_parameters[loan_type]
        
        # Income requirement (capped at 1.0 so its 25% weight doesn't saturate probability at 1.0)
        income_score = min(financial_state['monthly_income'] / params['min_income'], 1.0)
        
        # Credit score requirement
        credit_score = financial_state['credit_score']
        if credit_score >= 750:
            credit_score_factor = 1.0
        elif credit_score >= 700:
            credit_score_factor = 0.8
        elif credit_score >= 650:
            credit_score_factor = 0.6
        elif credit_score >= 600:
            credit_score_factor = 0.4
        else:
            credit_score_factor = 0.2
        
        # Debt-to-income ratio
        dti = financial_state['debt_to_income_ratio']
        if dti <= params['max_dti'] * 0.5:
            dti_factor = 1.0
        elif dti <= params['max_dti'] * 0.7:
            dti_factor = 0.8
        elif dti <= params['max_dti']:
            dti_factor = 0.6
        else:
            dti_factor = 0.2
        
        # Employment stability
        employment_stability = financial_state.get('employment_stability', 1)
        employment_factor = min(employment_stability / 2, 1.0)
        
        # Calculate weighted probability
        probability = (
            income_score * 0.25 +
            credit_score_factor * 0.35 +
            dti_factor * 0.25 +
            employment_factor * 0.15
        )
        
        return min(1.0, probability)
    
    def _calculate_max_loan_amount(self, financial_state: Dict, 
                                 loan_type: LoanType) -> float:
        """Calculate maximum eligible loan amount"""
        params = self.loan_parameters[loan_type]
        
        # Income-based calculation
        available_income = financial_state['monthly_income'] - financial_state['monthly_expenses'] - financial_state['existing_emis']
        max_emi = available_income * 0.6  # 60% of available income
        
        # Assume average interest rate and tenure for calculation
        avg_rate = (params['min_rate'] + params['max_rate']) / 2 / 100 / 12
        avg_tenure = (params['min_tenure'] + params['max_tenure']) / 2
        
        if avg_rate > 0:
            # EMI to loan amount conversion
            loan_amount = max_emi * ((1 - (1 + avg_rate) ** -avg_tenure) / avg_rate)
        else:
            loan_amount = max_emi * avg_tenure
        
        # Apply credit score multiplier
        credit_score = financial_state['credit_score']
        if credit_score >= 750:
            multiplier = 1.2
        elif credit_score >= 700:
            multiplier = 1.0
        elif credit_score >= 650:
            multiplier = 0.8
        else:
            multiplier = 0.6
        
        loan_amount *= multiplier
        
        # Only return amount if it meets minimum threshold, otherwise 0
        if loan_amount >= params['min_amount']:
            return min(params['max_amount'], loan_amount)
        else:
            return 0.0  # User doesn't qualify for minimum loan amount
    
    def _calculate_estimated_rate(self, financial_state: Dict, 
                                loan_type: LoanType) -> float:
        """Calculate estimated interest rate based on risk profile"""
        params = self.loan_parameters[loan_type]
        
        # Base rate (market rate)
        base_rate = (params['min_rate'] + params['max_rate']) / 2
        
        # Credit score adjustment
        credit_score = financial_state['credit_score']
        if credit_score >= 750:
            rate_adjustment = -1.5  # 1.5% discount
        elif credit_score >= 700:
            rate_adjustment = -0.5  # 0.5% discount
        elif credit_score >= 650:
            rate_adjustment = 0.0   # No adjustment
        elif credit_score >= 600:
            rate_adjustment = 1.0   # 1% premium
        else:
            rate_adjustment = 2.5   # 2.5% premium
        
        # DTI adjustment
        dti = financial_state['debt_to_income_ratio']
        if dti <= 20:
            dti_adjustment = -0.5
        elif dti <= 40:
            dti_adjustment = 0.0
        else:
            dti_adjustment = 1.0
        
        # Employment stability adjustment
        employment_stability = financial_state.get('employment_stability', 1)
        if employment_stability >= 3:
            employment_adjustment = -0.25
        elif employment_stability >= 1:
            employment_adjustment = 0.0
        else:
            employment_adjustment = 0.5
        
        final_rate = base_rate + rate_adjustment + dti_adjustment + employment_adjustment
        
        return max(params['min_rate'], min(params['max_rate'], final_rate))
    
    def train_models(self, data: Optional[pd.DataFrame] = None) -> Dict[str, float]:
        """Train all forecasting models"""
        if data is None:
            logger.info("Generating synthetic training data...")
            data = self.generate_training_data()
        
        logger.info(f"Training models with {len(data)} samples...")
        
        # Prepare features
        feature_columns = self.base_features + self.temporal_features + ['horizon_months']
        X = data[feature_columns].copy()
        
        # Add loan type encoding
        loan_type_encoded = pd.get_dummies(data['loan_type'], prefix='loan_type')
        X = pd.concat([X, loan_type_encoded], axis=1)
        
        # Train/test split so reported metrics reflect held-out generalization
        from sklearn.model_selection import train_test_split
        X_train, X_test, y_elig_train, y_elig_test, y_amt_train, y_amt_test, y_rate_train, y_rate_test = train_test_split(
            X,
            data['eligibility_probability'],
            data['max_loan_amount'],
            data['estimated_interest_rate'],
            test_size=0.2,
            random_state=42,
        )

        # Scale features on training fold only
        self.feature_scalers['main'] = StandardScaler()
        X_train_scaled = pd.DataFrame(
            self.feature_scalers['main'].fit_transform(X_train),
            columns=X.columns,
        )
        X_test_scaled = pd.DataFrame(
            self.feature_scalers['main'].transform(X_test),
            columns=X.columns,
        )
        
        results = {}
        rf_params = dict(n_estimators=50, max_depth=14, min_samples_leaf=5, random_state=42, n_jobs=-1)
        
        # Train eligibility probability models
        logger.info("Training eligibility probability models...")
        self.eligibility_models = {
            'random_forest': RandomForestRegressor(**rf_params),
            'gradient_boosting': GradientBoostingRegressor(n_estimators=80, max_depth=5, random_state=42),
            'linear': LinearRegression()
        }
        
        for name, model in self.eligibility_models.items():
            model.fit(X_train_scaled, y_elig_train)
            y_pred = model.predict(X_test_scaled)
            mae = mean_absolute_error(y_elig_test, y_pred)
            r2 = r2_score(y_elig_test, y_pred)
            results[f'eligibility_{name}_mae'] = mae
            results[f'eligibility_{name}_r2'] = r2
            logger.info(f"Eligibility {name} (test): MAE={mae:.4f}, R2={r2:.4f}")
        
        # Train loan amount models
        logger.info("Training loan amount models...")
        # Scale target on training fold only
        self.target_scalers['amount'] = MinMaxScaler()
        y_amt_train_scaled = self.target_scalers['amount'].fit_transform(y_amt_train.values.reshape(-1, 1)).flatten()
        
        self.amount_models = {
            'random_forest': RandomForestRegressor(**rf_params),
            'gradient_boosting': GradientBoostingRegressor(n_estimators=80, max_depth=5, random_state=42),
            'linear': LinearRegression()
        }
        
        for name, model in self.amount_models.items():
            model.fit(X_train_scaled, y_amt_train_scaled)
            y_pred_scaled = model.predict(X_test_scaled)
            y_pred = self.target_scalers['amount'].inverse_transform(y_pred_scaled.reshape(-1, 1)).flatten()
            mae = mean_absolute_error(y_amt_test, y_pred)
            r2 = r2_score(y_amt_test, y_pred)
            results[f'amount_{name}_mae'] = mae
            results[f'amount_{name}_r2'] = r2
            logger.info(f"Amount {name} (test): MAE={mae:.0f}, R2={r2:.4f}")
        
        # Train interest rate models
        logger.info("Training interest rate models...")
        self.rate_models = {
            'random_forest': RandomForestRegressor(**rf_params),
            'gradient_boosting': GradientBoostingRegressor(n_estimators=80, max_depth=5, random_state=42),
            'linear': LinearRegression()
        }
        
        for name, model in self.rate_models.items():
            model.fit(X_train_scaled, y_rate_train)
            y_pred = model.predict(X_test_scaled)
            mae = mean_absolute_error(y_rate_test, y_pred)
            r2 = r2_score(y_rate_test, y_pred)
            results[f'rate_{name}_mae'] = mae
            results[f'rate_{name}_r2'] = r2
            logger.info(f"Rate {name} (test): MAE={mae:.4f}, R2={r2:.4f}")
        
        self.is_trained = True
        logger.info("Model training completed successfully!")
        
        return results
    
    def predict_eligibility_forecast(self, user_profile: Dict, 
                                   loan_types: Optional[List[LoanType]] = None,
                                   horizons: Optional[List[ForecastHorizon]] = None) -> List[EligibilityForecast]:
        """Generate eligibility forecasts for specified loan types and horizons"""
        
        if not self.is_trained:
            logger.warning("Models not trained. Training with synthetic data...")
            self.train_models()
        
        if loan_types is None:
            loan_types = self.loan_types
        if horizons is None:
            horizons = self.horizons
        
        forecasts = []
        
        for loan_type in loan_types:
            for horizon in horizons:
                # Prepare scaled features for model inference and raw values for rule-based explanations
                features = self._prepare_features(user_profile, loan_type, horizon.value)
                raw_features = self._extract_raw_features(user_profile, horizon.value)
                
                # Make predictions using ensemble
                eligibility_prob = self._predict_ensemble(self.eligibility_models, features)
                max_amount = self._predict_ensemble(self.amount_models, features, scale_target='amount')
                interest_rate = self._predict_ensemble(self.rate_models, features)
                
                # Calculate confidence score using RAW (unscaled) features
                confidence = self._calculate_confidence_score(raw_features, loan_type, horizon.value)
                
                # Determine eligibility status
                status = self._get_eligibility_status(eligibility_prob)
                
                # Identify key factors using RAW (unscaled) features
                key_factors = self._identify_key_factors(raw_features, loan_type)
                
                # Calculate improvement potential
                improvement_potential = self._calculate_improvement_potential(user_profile, loan_type)
                
                forecast = EligibilityForecast(
                    loan_type=loan_type,
                    horizon_months=horizon.value,
                    eligibility_probability=max(0, min(1, eligibility_prob)),
                    eligibility_status=status,
                    max_loan_amount=max(0, max_amount),
                    estimated_interest_rate=max(0, interest_rate),
                    confidence_score=confidence,
                    key_factors=key_factors,
                    improvement_potential=improvement_potential
                )
                
                forecasts.append(forecast)
        
        return forecasts
    
    def find_optimal_timing(self, user_profile: Dict, 
                          loan_types: Optional[List[LoanType]] = None) -> List[OptimalTiming]:
        """Find optimal timing for loan applications"""
        
        if loan_types is None:
            loan_types = self.loan_types
        
        optimal_timings = []
        
        for loan_type in loan_types:
            # Get forecasts for all horizons
            forecasts = self.predict_eligibility_forecast(
                user_profile, [loan_type], self.horizons
            )
            
            # Find the horizon with best eligibility probability
            best_forecast = max(forecasts, key=lambda f: f.eligibility_probability)
            
            # Calculate improvement from current state
            current_forecast = next(f for f in forecasts if f.horizon_months == 1)
            probability_improvement = best_forecast.eligibility_probability - current_forecast.eligibility_probability
            
            # Generate reasons and benefits
            reasons = self._generate_timing_reasons(user_profile, best_forecast)
            benefits = self._generate_expected_benefits(current_forecast, best_forecast)
            
            # Calculate optimal date
            optimal_date = datetime.now() + timedelta(days=best_forecast.horizon_months * 30)
            
            timing = OptimalTiming(
                loan_type=loan_type,
                optimal_month=best_forecast.horizon_months,
                optimal_date=optimal_date,
                probability_improvement=probability_improvement,
                reasons=reasons,
                expected_benefits=benefits
            )
            
            optimal_timings.append(timing)
        
        return optimal_timings
    
    def generate_improvement_paths(self, user_profile: Dict, 
                                 target_loan_type: LoanType,
                                 target_horizon: int = 6) -> List[ImprovementPath]:
        """Generate actionable improvement paths for better eligibility"""
        
        improvement_paths = []
        
        # Current eligibility
        current_forecasts = self.predict_eligibility_forecast(
            user_profile, [target_loan_type], [ForecastHorizon.ONE_MONTH]
        )
        current_prob = current_forecasts[0].eligibility_probability
        
        # Test different improvement scenarios
        improvement_scenarios = [
            {
                'factor': 'Credit Score Improvement',
                'changes': {'credit_score': user_profile.get('credit_score', 650) + 50},
                'timeline': 6,
                'actions': [
                    'Pay all bills on time for 6 months',
                    'Reduce credit utilization below 30%',
                    'Avoid new credit inquiries',
                    'Consider becoming authorized user on family member\'s account'
                ]
            },
            {
                'factor': 'Income Enhancement',
                'changes': {'monthly_income': user_profile.get('monthly_income', 50000) * 1.2},
                'timeline': 3,
                'actions': [
                    'Negotiate salary increase with current employer',
                    'Take on freelance or part-time work',
                    'Develop new skills for promotion',
                    'Consider job switch for higher salary'
                ]
            },
            {
                'factor': 'Debt Reduction',
                'changes': {'existing_emis': user_profile.get('existing_emis', 10000) * 0.5},
                'timeline': 12,
                'actions': [
                    'Pay off high-interest debts first',
                    'Consider debt consolidation',
                    'Avoid taking new loans',
                    'Use windfalls (bonus, tax refund) for debt repayment'
                ]
            },
            {
                'factor': 'Employment Stability',
                'changes': {'employment_stability': user_profile.get('employment_stability', 1) + 1},
                'timeline': 12,
                'actions': [
                    'Stay in current job for at least 2 years',
                    'Maintain consistent employment record',
                    'Avoid frequent job changes',
                    'Build strong professional references'
                ]
            },
            {
                'factor': 'Expense Optimization',
                'changes': {'monthly_expenses': user_profile.get('monthly_expenses', 30000) * 0.8},
                'timeline': 3,
                'actions': [
                    'Create and stick to a monthly budget',
                    'Reduce discretionary spending',
                    'Negotiate better rates for utilities and subscriptions',
                    'Consider lifestyle changes to reduce costs'
                ]
            }
        ]
        
        for scenario in improvement_scenarios:
            # Create modified profile
            modified_profile = user_profile.copy()
            modified_profile.update(scenario['changes'])
            
            # Get improved forecast
            improved_forecasts = self.predict_eligibility_forecast(
                modified_profile, [target_loan_type], [ForecastHorizon(target_horizon)]
            )
            improved_prob = improved_forecasts[0].eligibility_probability
            
            # Calculate impact
            impact = improved_prob - current_prob
            
            if impact > 0.01:  # Include minor improvements (>1%)
                changed_key, target_val = next(iter(scenario['changes'].items()))
                path = ImprovementPath(
                    factor=scenario['factor'],
                    current_value=float(user_profile.get(changed_key, 0) or 0),
                    target_value=float(target_val),
                    timeline_months=scenario['timeline'],
                    impact_on_eligibility=impact,
                    action_items=scenario['actions']
                )
                improvement_paths.append(path)
        
        # Sort by impact (highest first)
        improvement_paths.sort(key=lambda p: p.impact_on_eligibility, reverse=True)
        
        return improvement_paths
    
    def analyze_what_if_scenarios(self, user_profile: Dict, 
                                scenarios: List[Dict]) -> List[WhatIfScenario]:
        """Analyze multiple what-if scenarios"""
        
        results = []
        
        for scenario in scenarios:
            # Apply changes to profile
            modified_profile = user_profile.copy()
            modified_profile.update(scenario.get('changes', {}))
            
            # Get forecasts for modified profile
            forecasts = self.predict_eligibility_forecast(modified_profile)
            
            # Generate improvement summary
            original_forecasts = self.predict_eligibility_forecast(user_profile)
            improvement_summary = self._generate_improvement_summary(original_forecasts, forecasts)
            
            what_if = WhatIfScenario(
                scenario_name=scenario.get('name', 'Unnamed Scenario'),
                changes=scenario.get('changes', {}),
                forecasts=forecasts,
                improvement_summary=improvement_summary
            )
            
            results.append(what_if)
        
        return results
    
    def _prepare_features(self, user_profile: Dict, loan_type: LoanType, horizon_months: int) -> np.ndarray:
        """Prepare feature vector for prediction"""
        
        # Project future state
        future_state = self._project_future_state(user_profile, horizon_months)
        
        # Base features
        features = []
        for feature in self.base_features:
            features.append(future_state.get(feature, 0))
        
        # Temporal features
        features.extend([
            user_profile.get('income_growth_rate', 0.08),
            user_profile.get('expense_trend', 0.05),
            user_profile.get('emi_reduction_timeline', 0),
            user_profile.get('credit_score_trend', 2),
            user_profile.get('market_rate_trend', -0.1),
            user_profile.get('seasonal_factor', 0)
        ])
        
        # Horizon
        features.append(horizon_months)
        
        # Loan type encoding (one-hot)
        for lt in self.loan_types:
            features.append(1 if lt == loan_type else 0)
        
        # Scale features
        features_array = np.array(features).reshape(1, -1)
        if 'main' in self.feature_scalers:
            features_scaled = self.feature_scalers['main'].transform(features_array)
            return features_scaled[0]
        
        return features_array[0]
    
    def _extract_raw_features(self, user_profile: Dict, horizon_months: int) -> np.ndarray:
        """Extract raw unscaled base features (indices 0..9) for confidence & explanation checks."""
        future_state = self._project_future_state(user_profile, horizon_months)
        return np.array([
            future_state.get('monthly_income', user_profile.get('monthly_income', 50000)),
            future_state.get('monthly_expenses', user_profile.get('monthly_expenses', 25000)),
            future_state.get('existing_emis', user_profile.get('existing_emis', 0)),
            future_state.get('age', user_profile.get('age', 30)),
            future_state.get('employment_stability', user_profile.get('employment_stability', 2)),
            future_state.get('credit_history_length', user_profile.get('credit_history_length', 5)),
            future_state.get('payment_history_score', user_profile.get('payment_history_score', 85)),
            future_state.get('credit_utilization_ratio', user_profile.get('credit_utilization_ratio', 25)),
            future_state.get('debt_to_income_ratio', user_profile.get('debt_to_income_ratio', 20)),
            future_state.get('credit_score', user_profile.get('credit_score', 650)),
        ], dtype=float)

    def _predict_ensemble(self, models: Dict, features: np.ndarray, 
                         scale_target: Optional[str] = None) -> float:
        """Make ensemble prediction"""
        predictions = []
        weights = {'random_forest': 0.4, 'gradient_boosting': 0.4, 'linear': 0.2}
        
        for name, model in models.items():
            pred = model.predict(features.reshape(1, -1))[0]
            predictions.append(pred * weights[name])
        
        ensemble_pred = sum(predictions)
        
        # Inverse scale if needed
        if scale_target and scale_target in self.target_scalers:
            ensemble_pred = self.target_scalers[scale_target].inverse_transform([[ensemble_pred]])[0][0]
        
        return ensemble_pred
    
    def _calculate_confidence_score(self, features: np.ndarray, 
                                  loan_type: LoanType, horizon_months: int) -> float:
        """Calculate prediction confidence score"""
        
        # Base confidence decreases with horizon
        base_confidence = max(0.5, 1.0 - (horizon_months - 1) * 0.1)
        
        # Adjust based on data quality
        income = features[0] if len(features) > 0 else 50000
        credit_score = features[9] if len(features) > 9 else 650
        
        # Higher confidence for typical profiles
        if 30000 <= income <= 200000 and 600 <= credit_score <= 800:
            confidence_adjustment = 0.1
        else:
            confidence_adjustment = -0.1
        
        return max(0.3, min(1.0, base_confidence + confidence_adjustment))
    
    def _get_eligibility_status(self, probability: float) -> EligibilityStatus:
        """Convert probability to eligibility status"""
        if probability >= 0.8:
            return EligibilityStatus.HIGHLY_ELIGIBLE
        elif probability >= 0.6:
            return EligibilityStatus.ELIGIBLE
        elif probability >= 0.4:
            return EligibilityStatus.MODERATELY_ELIGIBLE
        elif probability >= 0.2:
            return EligibilityStatus.LOW_ELIGIBILITY
        else:
            return EligibilityStatus.NOT_ELIGIBLE
    
    def _identify_key_factors(self, features: np.ndarray, loan_type: LoanType) -> List[str]:
        """Identify key factors affecting eligibility"""
        factors = []
        
        # Extract key metrics from features
        if len(features) >= 10:
            income = features[0]
            credit_score = features[9]
            dti_ratio = features[8]
            employment_stability = features[4]
            
            if credit_score >= 750:
                factors.append("Excellent credit score")
            elif credit_score < 600:
                factors.append("Low credit score needs improvement")
            
            if income >= 100000:
                factors.append("Strong income profile")
            elif income < 30000:
                factors.append("Income below minimum requirement")
            
            if dti_ratio <= 30:
                factors.append("Low debt burden")
            elif dti_ratio > 50:
                factors.append("High debt-to-income ratio")
            
            if employment_stability >= 2:
                factors.append("Stable employment history")
            elif employment_stability < 1:
                factors.append("Limited employment stability")
        
        return factors[:3]  # Return top 3 factors
    
    def _calculate_improvement_potential(self, user_profile: Dict, loan_type: LoanType) -> float:
        """Calculate potential for improvement"""
        
        current_credit_score = user_profile.get('credit_score', 650)
        current_dti = user_profile.get('debt_to_income_ratio', 30)
        current_income = user_profile.get('monthly_income', 50000)
        
        # Calculate improvement potential (0-1 scale)
        credit_potential = (850 - current_credit_score) / 200  # Potential credit score improvement
        dti_potential = max(0, current_dti - 20) / 50  # Potential DTI improvement
        income_potential = min(0.5, (200000 - current_income) / 400000)  # Potential income growth
        
        # Weighted average
        improvement_potential = (
            credit_potential * 0.4 +
            dti_potential * 0.3 +
            income_potential * 0.3
        )
        
        return max(0, min(1, improvement_potential))
    
    def _generate_timing_reasons(self, user_profile: Dict, best_forecast: EligibilityForecast) -> List[str]:
        """Generate reasons for optimal timing"""
        reasons = []
        
        if best_forecast.horizon_months > 1:
            reasons.append(f"Waiting {best_forecast.horizon_months} months allows for financial improvement")
            
            if user_profile.get('existing_emis', 0) > 0:
                reasons.append("Existing EMIs may be reduced or paid off")
            
            if user_profile.get('credit_score', 650) < 700:
                reasons.append("Credit score has time to improve with good payment behavior")
            
            if user_profile.get('employment_stability', 1) < 2:
                reasons.append("Employment stability will strengthen over time")
        else:
            reasons.append("Current financial profile is already strong for this loan type")
            reasons.append("Market conditions are favorable for immediate application")
        
        return reasons
    
    def _generate_expected_benefits(self, current: EligibilityForecast, 
                                  optimal: EligibilityForecast) -> List[str]:
        """Generate expected benefits of waiting"""
        benefits = []
        
        prob_improvement = optimal.eligibility_probability - current.eligibility_probability
        if prob_improvement > 0.1:
            benefits.append(f"Approval probability increases by {prob_improvement*100:.1f}%")
        
        amount_improvement = optimal.max_loan_amount - current.max_loan_amount
        if amount_improvement > 50000:
            benefits.append(f"Maximum loan amount increases by ₹{amount_improvement:,.0f}")
        
        rate_improvement = current.estimated_interest_rate - optimal.estimated_interest_rate
        if rate_improvement > 0.5:
            benefits.append(f"Interest rate decreases by {rate_improvement:.1f}%")
        
        if not benefits:
            benefits.append("Maintains current strong eligibility profile")
        
        return benefits
    
    def _generate_improvement_summary(self, original: List[EligibilityForecast], 
                                    modified: List[EligibilityForecast]) -> str:
        """Generate summary of improvements from scenario"""
        
        # Calculate average improvement
        avg_prob_improvement = 0
        count = 0
        
        for orig, mod in zip(original, modified):
            if orig.loan_type == mod.loan_type and orig.horizon_months == mod.horizon_months:
                avg_prob_improvement += mod.eligibility_probability - orig.eligibility_probability
                count += 1
        
        if count > 0:
            avg_prob_improvement /= count
            
            if avg_prob_improvement > 0.1:
                return f"Significant improvement: Average eligibility increases by {avg_prob_improvement*100:.1f}%"
            elif avg_prob_improvement > 0.05:
                return f"Moderate improvement: Average eligibility increases by {avg_prob_improvement*100:.1f}%"
            elif avg_prob_improvement > 0:
                return f"Minor improvement: Average eligibility increases by {avg_prob_improvement*100:.1f}%"
            else:
                return "No significant improvement in eligibility"
        
        return "Unable to calculate improvement"
    
    def save_models(self, filepath: str = None):
        """Save trained models to file"""
        if not self.is_trained:
            raise ValueError("Models must be trained before saving")
        
        if filepath is None:
            # Use backend directory (parent of ai_models)
            import os
            ai_models_dir = os.path.dirname(os.path.abspath(__file__))
            backend_dir = os.path.dirname(ai_models_dir)  # Go up one level to backend/
            filepath = os.path.join(backend_dir, "eligibility_forecasting_models.pkl")
        
        model_data = {
            'eligibility_models': self.eligibility_models,
            'amount_models': self.amount_models,
            'rate_models': self.rate_models,
            'feature_scalers': self.feature_scalers,
            'target_scalers': self.target_scalers,
            'is_trained': self.is_trained
        }
        
        joblib.dump(model_data, filepath)
        logger.info(f"Models saved to {filepath}")
    
    def load_models(self, filepath: str = None):
        """Load trained models from file"""
        try:
            if filepath is None:
                # Use backend directory (parent of ai_models)
                import os
                ai_models_dir = os.path.dirname(os.path.abspath(__file__))
                backend_dir = os.path.dirname(ai_models_dir)  # Go up one level to backend/
                filepath = os.path.join(backend_dir, "eligibility_forecasting_models.pkl")
            
            # Debug: Print the path being used
            print(f"🔍 Attempting to load models from: {filepath}")
            print(f"🔍 File exists: {os.path.exists(filepath)}")
            
            if not os.path.exists(filepath):
                # Try alternative paths
                alternative_paths = [
                    "eligibility_forecasting_models.pkl",  # Current directory
                    "backend/eligibility_forecasting_models.pkl",  # From root
                    os.path.join(os.getcwd(), "backend", "eligibility_forecasting_models.pkl"),  # Absolute from cwd
                ]
                
                for alt_path in alternative_paths:
                    print(f"🔍 Trying alternative path: {alt_path}")
                    if os.path.exists(alt_path):
                        filepath = alt_path
                        print(f"✅ Found models at: {filepath}")
                        break
                else:
                    raise FileNotFoundError(f"Model file not found at {filepath} or alternative paths")
            
            model_data = joblib.load(filepath)
            
            self.eligibility_models = model_data['eligibility_models']
            self.amount_models = model_data['amount_models']
            self.rate_models = model_data['rate_models']
            self.feature_scalers = model_data['feature_scalers']
            self.target_scalers = model_data['target_scalers']
            self.is_trained = model_data['is_trained']
            
            logger.info(f"Models loaded from {filepath}")
            print(f"✅ Models loaded successfully from {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            print(f"❌ Failed to load models: {e}")
            print(f"🔍 Current working directory: {os.getcwd()}")
            print(f"🔍 AI models directory: {os.path.dirname(os.path.abspath(__file__))}")
            return False

# Global instance
eligibility_forecaster = SmartEligibilityForecaster()

def initialize_eligibility_forecaster():
    """Initialize the eligibility forecasting system"""
    try:
        print("🔮 Initializing Smart Eligibility Forecasting System...")
        
        # Try to load existing models
        if not eligibility_forecaster.load_models():
            print("⚠️ No existing models found. Training new models...")
            logger.info("No existing models found. Training new models...")
            eligibility_forecaster.train_models()
            eligibility_forecaster.save_models()
        
        print("✅ Eligibility forecasting system initialized successfully!")
        logger.info("Eligibility forecasting system initialized successfully!")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize eligibility forecasting system: {e}")
        logger.error(f"Failed to initialize eligibility forecasting system: {e}")
        return False

# Explicit initialization is called once in server.py startup (avoid double 1.2GB loads on import)