#!/usr/bin/env python3
"""
Regenerate AI models with current sklearn version to fix compatibility warnings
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

def regenerate_all_models():
    """Regenerate all AI models"""
    print("🚀 Regenerating All AI Models")
    print("=" * 50)
    
    # Regenerate credit models
    credit_model = regenerate_credit_models()
    
    # Test the models
    print("\n🧪 Testing Models...")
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
    
    print("\n✅ Model regeneration completed successfully!")
    print("🎯 All models are now compatible with current sklearn version")

if __name__ == "__main__":
    regenerate_all_models()