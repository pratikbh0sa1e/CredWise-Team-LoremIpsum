#!/usr/bin/env python3
"""
Fast training script for Smart Eligibility Forecasting models
"""

import os
import sys
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

def train_models_fast():
    """Train the forecasting models with minimal data for testing"""
    print("🔮 Fast Training Smart Eligibility Forecasting Models")
    print("=" * 60)
    
    try:
        # Import after setting path
        from ai_models.eligibility_forecasting import SmartEligibilityForecaster
        
        # Create forecaster
        forecaster = SmartEligibilityForecaster()
        
        # Generate much smaller training dataset
        print("📊 Generating minimal training data (500 base samples)...")
        training_data = forecaster.generate_training_data(n_samples=500)  # This will create 500*5*4 = 10,000 samples
        print(f"✅ Generated {len(training_data)} training samples")
        
        # Train models
        print("\n🤖 Training ML models (this may take 2-3 minutes)...")
        results = forecaster.train_models(training_data)
        
        print("\n📈 Training Results:")
        for name, score in results.items():
            if 'mae' in name:
                print(f"  {name}: MAE = {score:.4f}")
            elif 'r2' in name:
                print(f"  {name}: R² = {score:.4f}")
        
        # Save models
        print("\n💾 Saving trained models...")
        forecaster.save_models()
        print("✅ Models saved to eligibility_forecasting_models.pkl")
        
        print("\n" + "=" * 60)
        print("🎉 Smart Eligibility Forecasting Models Trained Successfully!")
        print("✅ Ready for use in the API")
        
        return True
        
    except Exception as e:
        print(f"❌ Error training models: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = train_models_fast()
    if success:
        print("\n🚀 You can now restart the server to use the trained models!")
    else:
        print("\n💡 Please check the error messages above and try again.")