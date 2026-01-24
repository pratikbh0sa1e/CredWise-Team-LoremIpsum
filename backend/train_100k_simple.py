#!/usr/bin/env python3
"""
100K Model Training Script (Simple approach - temporarily disables auto-init)
"""

import os
import sys
import time
import shutil
from pathlib import Path
from tqdm import tqdm as tqdm_bar

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

def disable_auto_init():
    """Temporarily disable auto-initialization in eligibility_forecasting.py"""
    forecasting_file = Path("ai_models/eligibility_forecasting.py")
    backup_file = Path("ai_models/eligibility_forecasting.py.backup")
    
    print("🔧 Temporarily disabling auto-initialization...")
    
    # Create backup
    shutil.copy2(forecasting_file, backup_file)
    
    # Read the file
    with open(forecasting_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Comment out the auto-init lines
    modified_content = content.replace(
        '# Auto-initialize when imported (but handle errors gracefully)\nif __name__ != "__main__":\n    try:\n        initialize_eligibility_forecaster()\n    except Exception as e:\n        logger.warning(f"Could not auto-initialize forecasting system: {e}")',
        '# Auto-initialize when imported (but handle errors gracefully) - TEMPORARILY DISABLED\n# if __name__ != "__main__":\n#     try:\n#         initialize_eligibility_forecaster()\n#     except Exception as e:\n#         logger.warning(f"Could not auto-initialize forecasting system: {e}")'
    )
    
    # Write back
    with open(forecasting_file, 'w', encoding='utf-8') as f:
        f.write(modified_content)
    
    print("✅ Auto-initialization disabled")
    return backup_file

def restore_auto_init(backup_file):
    """Restore the original file"""
    forecasting_file = Path("ai_models/eligibility_forecasting.py")
    
    print("🔧 Restoring original file...")
    shutil.copy2(backup_file, forecasting_file)
    backup_file.unlink()  # Delete backup
    print("✅ Original file restored")

def train_100k_models():
    """Train 100K models"""
    backup_file = None
    
    try:
        # Disable auto-init
        backup_file = disable_auto_init()
        
        print("\n🔮 Training Smart Eligibility Forecasting Models - 100K Dataset")
        print("=" * 70)
        
        # Now import without auto-init
        from ai_models.eligibility_forecasting import SmartEligibilityForecaster
        
        print("✅ Forecaster imported successfully (no auto-init)")
        
        # Create forecaster
        forecaster = SmartEligibilityForecaster()
        
        # Generate 100K training data
        print(f"\n📊 Generating 100K Training Dataset")
        print(f"   Base samples: 5,000")
        print(f"   Total samples: 5,000 × 5 loan types × 4 horizons = 100,000")
        
        start_time = time.time()
        
        # Use tqdm for progress tracking
        with tqdm_bar(total=1, desc="📊 Generating data", bar_format="{desc}: {elapsed}") as pbar:
            training_data = forecaster.generate_training_data(n_samples=5000)
            pbar.update(1)
        
        generation_time = time.time() - start_time
        
        print(f"\n✅ Generated {len(training_data):,} samples in {generation_time:.1f} seconds")
        print(f"📊 Dataset size: {training_data.memory_usage(deep=True).sum() / 1024 / 1024:.1f} MB")
        
        # Display statistics
        print(f"\n📈 Dataset Statistics:")
        print(f"   Features: {len(training_data.columns)} columns")
        print(f"   Loan types: {training_data['loan_type'].nunique()}")
        print(f"   Time horizons: {training_data['horizon_months'].nunique()}")
        print(f"   Credit score range: {training_data['credit_score'].min():.0f} - {training_data['credit_score'].max():.0f}")
        print(f"   Income range: ₹{training_data['monthly_income'].min():,.0f} - ₹{training_data['monthly_income'].max():,.0f}")
        
        # Train models
        print(f"\n🤖 Training ML Models...")
        start_time = time.time()
        
        with tqdm_bar(total=1, desc="🤖 Training models", bar_format="{desc}: {elapsed}") as pbar:
            results = forecaster.train_models(training_data)
            pbar.update(1)
        
        training_time = time.time() - start_time
        
        print(f"\n✅ Training completed in {training_time:.1f} seconds")
        
        # Display results
        print(f"\n📈 Training Results:")
        print("-" * 50)
        
        # Show best R² scores
        r2_scores = {k: v for k, v in results.items() if 'r2' in k}
        for name, score in r2_scores.items():
            print(f"   {name}: R² = {score:.4f} ({score*100:.2f}%)")
        
        # Save models
        print(f"\n💾 Saving models...")
        save_start = time.time()
        
        with tqdm_bar(total=1, desc="💾 Saving", bar_format="{desc}: {elapsed}") as pbar:
            forecaster.save_models()
            pbar.update(1)
        
        save_time = time.time() - save_start
        
        # Check file
        model_file = Path("eligibility_forecasting_models.pkl")
        if model_file.exists():
            file_size_mb = model_file.stat().st_size / 1024 / 1024
            print(f"✅ Models saved: eligibility_forecasting_models.pkl ({file_size_mb:.1f} MB)")
        
        # Summary
        total_time = generation_time + training_time + save_time
        print(f"\n" + "=" * 70)
        print(f"🎉 100K Model Training Completed Successfully!")
        print(f"📊 Dataset: {len(training_data):,} samples")
        print(f"⏱️  Total time: {total_time:.1f} seconds ({total_time/60:.1f} minutes)")
        print(f"💾 Model file: {file_size_mb:.1f} MB")
        print(f"✅ Ready for production use!")
        
        return True
        
    except Exception as e:
        print(f"❌ Training failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Always restore the original file
        if backup_file and backup_file.exists():
            restore_auto_init(backup_file)

if __name__ == "__main__":
    print("🚀 100K Model Training (Simple Auto-Init Fix)")
    print("⏱️  Estimated time: 8-15 minutes")
    print("💾 Memory required: ~3GB RAM")
    print("📁 Output: eligibility_forecasting_models.pkl")
    print()
    print("ℹ️  This script temporarily modifies eligibility_forecasting.py")
    print("   and restores it after training completes.")
    print()
    
    # Install tqdm if needed
    try:
        from tqdm import tqdm as tqdm_bar
    except ImportError:
        print("📦 Installing tqdm...")
        os.system("pip install tqdm>=4.64.0")
        from tqdm import tqdm as tqdm_bar
    
    # Confirm
    response = input("Start 100K model training? (y/N): ").strip().lower()
    if response not in ['y', 'yes']:
        print("❌ Training cancelled.")
        sys.exit(0)
    
    # Change to backend directory if not already there
    if not Path("ai_models").exists():
        print("🔧 Changing to backend directory...")
        os.chdir("backend")
    
    # Train
    success = train_100k_models()
    
    if success:
        print(f"\n🚀 Training complete! You can now start the server.")
        print(f"The models will load without the NumPy compatibility error.")
    else:
        print(f"\n💡 Check the errors above and try again.")