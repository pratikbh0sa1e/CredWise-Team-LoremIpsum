#!/usr/bin/env python3
"""
Regenerate AI models with current sklearn version to fix compatibility warnings
Includes the new Smart Eligibility Forecasting system
"""

import os
import sys
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

def regenerate_credit_models():
    """Regenerate credit scoring models"""
    print("🔄 Regenerating Credit Scoring Models...")
    
    from ai_models.credit_scoring_model import CreditScoringModel
    import joblib
    
    # Create new model instance
    model = CreditScoringModel()
    
    # Train with synthetic data
    print("📊 Training models with synthetic data...")
    results = model.train_models()
    
    print("📈 Training Results:")
    for name, score in results.items():
        print(f"  {name}: AUC = {score:.4f}")
    
    # Save the new models
    model_path = backend_dir / 'credit_models.pkl'
    model.save_models(str(model_path))
    print(f"💾 Models saved to {model_path}")
    
    return model

def regenerate_forecasting_models():
    """Regenerate smart eligibility forecasting models"""
    print("\n🔮 Regenerating Smart Eligibility Forecasting Models...")
    
    from ai_models.eligibility_forecasting import SmartEligibilityForecaster
    
    # Create new forecaster instance
    forecaster = SmartEligibilityForecaster()
    
    # Train with synthetic data
    print("📊 Training forecasting models with synthetic data...")
    results = forecaster.train_models()
    
    print("📈 Training Results:")
    for name, score in results.items():
        if 'mae' in name:
            print(f"  {name}: MAE = {score:.4f}")
        elif 'r2' in name:
            print(f"  {name}: R² = {score:.4f}")
    
    # Save the new models
    model_path = backend_dir / 'eligibility_forecasting_models.pkl'
    forecaster.save_models(str(model_path))
    print(f"💾 Forecasting models saved to {model_path}")
    
    return forecaster

def test_forecasting_models(forecaster):
    """Test the forecasting models"""
    print("\n🧪 Testing Forecasting Models...")
    
    test_profile = {
        'monthly_income': 75000,
        'monthly_expenses': 35000,
        'existing_emis': 15000,
        'age': 32,
        'credit_score': 720,
        'employment_stability': 3,
        'credit_history_length': 8,
        'payment_history_score': 85,
        'credit_utilization_ratio': 25,
        'debt_to_income_ratio': 20,
        'income_growth_rate': 0.08,
        'expense_trend': 0.05,
        'credit_score_trend': 2,
        'market_rate_trend': -0.1,
        'seasonal_factor': 0,
        'emi_reduction_timeline': 24
    }
    
    # Test eligibility forecasting
    from ai_models.eligibility_forecasting import LoanType, ForecastHorizon
    forecasts = forecaster.predict_eligibility_forecast(
        test_profile, 
        [LoanType.PERSONAL, LoanType.HOME], 
        [ForecastHorizon.THREE_MONTHS, ForecastHorizon.SIX_MONTHS]
    )
    
    print("✅ Sample Forecasts:")
    for forecast in forecasts[:2]:  # Show first 2 forecasts
        print(f"  {forecast.loan_type.value} ({forecast.horizon_months}m): "
              f"{forecast.eligibility_probability:.3f} probability, "
              f"₹{forecast.max_loan_amount:,.0f} max amount")
    
    # Test optimal timing
    optimal_timings = forecaster.find_optimal_timing(test_profile, [LoanType.PERSONAL])
    if optimal_timings:
        timing = optimal_timings[0]
        print(f"✅ Optimal timing for {timing.loan_type.value}: {timing.optimal_month} months")

def regenerate_all_models():
    """Regenerate all AI models"""
    print("🚀 Regenerating All AI Models")
    print("=" * 60)
    
    # Regenerate credit models
    credit_model = regenerate_credit_models()
    
    # Regenerate forecasting models
    forecaster = regenerate_forecasting_models()
    
    # Test the credit models
    print("\n🧪 Testing Credit Models...")
    test_data = {
        'monthly_income': 75000,
        'monthly_expenses': 35000,
        'existing_emis': 15000,
        'age': 32,
        'employment_stability': 3,
        'credit_history_length': 8,
        'payment_history_score': 85,
        'credit_utilization_ratio': 25,
        'debt_to_income_ratio': 20,
        'loan_amount_ratio': 150
    }
    
    prediction = credit_model.predict_default_probability(test_data)
    print(f"✅ Test prediction: {prediction['ensemble']:.4f} default probability")
    
    # Test forecasting models
    test_forecasting_models(forecaster)
    
    print("\n" + "=" * 60)
    print("✅ Model regeneration completed successfully!")
    print("🎯 All models are now compatible with current sklearn version")
    print("\nAvailable Models:")
    print("  • Credit Scoring Model - Predicts credit scores and default risk")
    print("  • Smart Eligibility Forecasting - Multi-horizon loan eligibility prediction")
    print("  • Fraud Detection Engine - Detects fraudulent applications")
    print("  • Recommendation Engine - Provides personalized financial advice")
    print("  • Market Intelligence - Analyzes market trends and opportunities")

if __name__ == "__main__":
    regenerate_all_models()