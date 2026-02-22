"""
Quick Start Script
One-command setup to train and validate the system
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from train import train_system
from validate import validate_system


def quick_start():
    """
    Quick start: Train on GOOGL and validate on AAPL
    """
    
    print("""
    ╔════════════════════════════════════════════════════════════════╗
    ║                                                                ║
    ║           AI TRADING SYSTEM - QUICK START                      ║
    ║                                                                ║
    ║  This script will:                                             ║
    ║  1. Train Agent System on GOOGL (2021-2025)                    ║
    ║  2. Validate on AAPL (2022, 2023, 2024)                        ║
    ║  3. Show you the complete results                              ║
    ║                                                                ║
    ╚════════════════════════════════════════════════════════════════╝
    """)
    
    input("Press Enter to start...")
    
    # Step 1: Train
    print("\n" + "="*70)
    print("STEP 1: TRAINING ON GOOGL")
    print("="*70)
    
    train_results = train_system(
        ticker='GOOGL',
        save_model=True,
        model_name='quickstart_model'
    )
    
    print(f"\n✅ Training complete!")
    print(f"   Model: {train_results['model_name']}")
    print(f"   Test Accuracy: {train_results['test_metrics']['accuracy']:.2%}")
    
    # Step 2: Validate
    print("\n" + "="*70)
    print("STEP 2: VALIDATING ON AAPL")
    print("="*70)
    
    model_path = f"models/{train_results['model_name']}"
    validation_results = validate_system(
        model_path=model_path,
        stocks=['AAPL'],
        years=[2022, 2023, 2024],
        save_results=True
    )
    
    # Step 3: Summary
    print("\n" + "="*70)
    print("🎉 QUICK START COMPLETE!")
    print("="*70)
    
    print(f"""
    
Summary:
--------
✅ Trained Agent System on GOOGL
   - Model saved to: {model_path}
   - Test accuracy: {train_results['test_metrics']['accuracy']:.2%}

✅ Validated on AAPL across 3 years
   - Total tests: {validation_results['total_tests']}
   - Passed tests: {validation_results['passed_tests']}
   - Pass rate: {validation_results['pass_rate']:.1%}
   - Status: {'✅ PASSED' if validation_results['validation_passed'] else '❌ FAILED'}

Next Steps:
-----------
1. View detailed results in 'results/' folder
2. Experiment with more stocks:
   python validate.py {model_path} --stocks MSFT NVDA TSLA

3. Try different configurations:
   - Edit config/features.yaml to add/remove features
   - Edit config/agents.yaml to change models/strategies
   - Run: python train.py --model-name my_experiment

4. Run pre-built experiments:
   python experiment.py --list
   python experiment.py --run with_technical_indicators

5. Read README.md for comprehensive guide

Happy Trading! 🚀📈
    """)


if __name__ == "__main__":
    quick_start()
