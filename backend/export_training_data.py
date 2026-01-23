#!/usr/bin/env python3
"""
Export training data to CSV for demonstration and analysis
"""

import os
import sys
import pandas as pd
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

def export_training_data_to_csv():
    """Generate and export 100,000 training data points to CSV"""
    print("📊 Generating 100,000 Training Data Points for CredWise ML Models")
    print("=" * 70)
    
    try:
        # Import after setting path
        from ai_models.eligibility_forecasting import SmartEligibilityForecaster
        
        # Create forecaster
        forecaster = SmartEligibilityForecaster()
        
        # Generate full training dataset (same as used for model training)
        print("🔄 Generating comprehensive training data...")
        print("   - Base samples: 5,000")
        print("   - Loan types: 4 (Personal, Home, Education, Car)")
        print("   - Time horizons: 4 (1, 3, 6, 12 months)")
        print("   - Total combinations: 5,000 × 4 × 4 = 80,000 records")
        print("   - With variations: ~100,000 records")
        
        # Generate the same data used for training
        training_data = forecaster.generate_training_data(n_samples=5000)
        
        print(f"✅ Generated {len(training_data):,} training records")
        print(f"📋 Features: {len(training_data.columns)} columns")
        
        # Display sample statistics
        print("\n📈 Dataset Statistics:")
        print(f"   - Income range: ₹{training_data['monthly_income'].min():,.0f} - ₹{training_data['monthly_income'].max():,.0f}")
        print(f"   - Credit score range: {training_data['credit_score'].min():.0f} - {training_data['credit_score'].max():.0f}")
        print(f"   - Age range: {training_data['age'].min():.0f} - {training_data['age'].max():.0f}")
        print(f"   - Loan types: {training_data['loan_type'].unique()}")
        print(f"   - Time horizons: {sorted(training_data['horizon_months'].unique())} months")
        
        # Export to CSV
        csv_filename = "credwise_training_data_100k.csv"
        csv_path = backend_dir / csv_filename
        
        print(f"\n💾 Exporting to CSV: {csv_filename}")
        training_data.to_csv(csv_path, index=False)
        
        # Get file size
        file_size_mb = csv_path.stat().st_size / (1024 * 1024)
        
        print(f"✅ Successfully exported to: {csv_path}")
        print(f"📁 File size: {file_size_mb:.1f} MB")
        
        # Display column information
        print(f"\n📊 Dataset Schema ({len(training_data.columns)} columns):")
        print("=" * 50)
        
        # Group columns by category
        base_features = ['monthly_income', 'monthly_expenses', 'existing_emis', 'age', 'credit_score', 'employment_type']
        temporal_features = ['income_growth_rate', 'expense_trend', 'emi_reduction_timeline', 'credit_score_trend', 'market_rate_trend', 'seasonal_factor']
        derived_features = ['debt_to_income_ratio', 'employment_stability', 'credit_history_length', 'payment_history_score', 'credit_utilization_ratio']
        target_features = ['loan_type', 'horizon_months']
        ml_targets = ['eligibility_probability', 'max_loan_amount', 'estimated_interest_rate']
        
        print("🏠 Base Financial Features:")
        for col in base_features:
            if col in training_data.columns:
                print(f"   - {col}")
        
        print("\n⏰ Temporal Features:")
        for col in temporal_features:
            if col in training_data.columns:
                print(f"   - {col}")
        
        print("\n📈 Derived Features:")
        for col in derived_features:
            if col in training_data.columns:
                print(f"   - {col}")
        
        print("\n🎯 Target Variables:")
        for col in target_features + ml_targets:
            if col in training_data.columns:
                print(f"   - {col}")
        
        # Sample data preview
        print(f"\n👀 Sample Data (first 3 rows):")
        print("=" * 50)
        sample_cols = ['monthly_income', 'credit_score', 'age', 'loan_type', 'horizon_months', 'eligibility_probability', 'max_loan_amount']
        available_cols = [col for col in sample_cols if col in training_data.columns]
        print(training_data[available_cols].head(3).to_string(index=False))
        
        print(f"\n🎉 Training Data Export Complete!")
        print(f"📁 Location: {csv_path}")
        print(f"📊 Records: {len(training_data):,}")
        print(f"💾 Size: {file_size_mb:.1f} MB")
        
        return csv_path
        
    except Exception as e:
        print(f"❌ Error generating training data: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    export_training_data_to_csv()