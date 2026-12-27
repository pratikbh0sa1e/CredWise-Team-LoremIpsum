#!/usr/bin/env python3
"""
Create mock models for immediate testing
"""

import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler, MinMaxScaler

def create_mock_models():
    """Create minimal mock models for testing"""
    print("🚀 Creating Mock Models for Immediate Testing")
    print("=" * 50)
    
    # Create simple mock models
    mock_models = {
        'eligibility_models': {
            'random_forest': RandomForestRegressor(n_estimators=10, random_state=42),
            'gradient_boosting': RandomForestRegressor(n_estimators=10, random_state=42),  # Using RF as mock
            'linear': RandomForestRegressor(n_estimators=10, random_state=42)  # Using RF as mock
        },
        'amount_models': {
            'random_forest': RandomForestRegressor(n_estimators=10, random_state=42),
            'gradient_boosting': RandomForestRegressor(n_estimators=10, random_state=42),
            'linear': RandomForestRegressor(n_estimators=10, random_state=42)
        },
        'rate_models': {
            'random_forest': RandomForestRegressor(n_estimators=10, random_state=42),
            'gradient_boosting': RandomForestRegressor(n_estimators=10, random_state=42),
            'linear': RandomForestRegressor(n_estimators=10, random_state=42)
        },
        'feature_scalers': {
            'main': StandardScaler()
        },
        'target_scalers': {
            'amount': MinMaxScaler()
        },
        'is_trained': True
    }
    
    # Create minimal training data (22 features: 10 base + 6 temporal + 1 horizon + 5 loan types)
    print("📊 Creating minimal training data...")
    X_mock = np.random.rand(100, 22)  # 100 samples, 22 features
    y_mock = np.random.rand(100)
    
    # Fit scalers
    mock_models['feature_scalers']['main'].fit(X_mock)
    mock_models['target_scalers']['amount'].fit(y_mock.reshape(-1, 1))
    
    # Fit models
    print("🤖 Training mock models...")
    for model_type in ['eligibility_models', 'amount_models', 'rate_models']:
        for name, model in mock_models[model_type].items():
            model.fit(X_mock, y_mock)
    
    # Save mock models
    print("💾 Saving mock models...")
    joblib.dump(mock_models, 'eligibility_forecasting_models.pkl')
    
    print("✅ Mock models created successfully!")
    print("🚀 You can now test the API endpoints immediately!")
    print("\n⚠️  Note: These are mock models for testing only.")
    print("   For production, use the full training script.")

if __name__ == "__main__":
    create_mock_models()