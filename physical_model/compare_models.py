"""
Compare baseline classification model vs improved regression model

Shows the key differences and performance metrics
"""

import json
from pathlib import Path
import pandas as pd

def load_model_metadata(model_name):
    """Load model metadata"""
    metadata_path = Path('models') / model_name / 'metadata.json'
    with open(metadata_path, 'r') as f:
        return json.load(f)

def compare_models():
    """Compare baseline vs improved models"""
    
    print("="*80)
    print("MODEL COMPARISON: BASELINE vs IMPROVED")
    print("="*80)
    print("")
    
    # Load metadata
    try:
        baseline = load_model_metadata('quickstart_model')
        print("[BASELINE] Model loaded")
    except Exception as e:
        print(f"[BASELINE] Could not load: {e}")
        baseline = None
    
    try:
        improved = load_model_metadata('improved_regression')
        print("[IMPROVED] Model loaded")
    except Exception as e:
        print(f"[IMPROVED] Could not load: {e}")
        improved = None
    
    print("")
    print("="*80)
    print("ARCHITECTURE DIFFERENCES")
    print("="*80)
    print("")
    
    # Baseline
    print("BASELINE (Classification):")
    print("  Agent 1: Logistic Regression")
    print("  Target: Direction classes (0=down, 1=flat, 2=up)")
    print("  Features: 39 features including volatility")
    print("  Metric: Classification accuracy (75.65%)")
    print("  Position Sizing: Confidence-based")
    print("  Problem: Learns to avoid volatility, not find alpha")
    print("")
    
    # Improved
    print("IMPROVED (Regression):")
    print("  Agent 1: Ridge Regression")
    print("  Target: Expected forward returns (%)")
    print("  Features: 32 features (NO volatility contamination)")
    print("  Metric: R² and MAE")
    
    if improved:
        print(f"  R²: {improved.get('agent1_r2', 'N/A'):.4f}")
        print(f"  MAE: {improved.get('agent1_mae', 'N/A'):.4f}%")
        print(f"  Direction Accuracy: {improved.get('agent1_direction_accuracy', 'N/A'):.2%}")
    
    print("  Position Sizing: Kelly Criterion")
    print("  Goal: Optimize for PROFIT, not classification accuracy")
    print("")
    
    print("="*80)
    print("KEY IMPROVEMENTS")
    print("="*80)
    print("")
    
    if improved and 'improvements' in improved:
        for i, improvement in enumerate(improved['improvements'], 1):
            print(f"{i}. {improvement}")
    print("")
    
    print("="*80)
    print("PROFESSIONAL FEEDBACK ADDRESSED")
    print("="*80)
    print("")
    print("[OK] Changed from classification to regression")
    print("[OK] Removed volatility contamination from Agent 1")
    print("[OK] Agent 1 predicts expected returns, not direction")
    print("[OK] Added Kelly criterion position sizing")
    print("[PENDING] Multi-stock training (still training on GOOGL only)")
    print("[PENDING] Cross-sectional ranking (not implemented yet)")
    print("")
    
    print("="*80)
    print("EXPECTED BEHAVIOR CHANGE")
    print("="*80)
    print("")
    print("Baseline:")
    print("  - High accuracy (~75%) but lags market in bull runs")
    print("  - Good defensive properties (-6.7% better in bear market)")
    print("  - Avoids trades due to volatility filtering")
    print("  - Optimized for 'being right', not 'making money'")
    print("")
    print("Improved:")
    print("  - Lower direction accuracy (~42%) but optimized for returns")
    print("  - More selective trading (93% sell signals on test)")
    print("  - Focuses on expected returns, not volatility avoidance")
    print("  - Should perform better in validation if signal is real")
    print("")
    
    print("="*80)
    print("NEXT STEPS")
    print("="*80)
    print("")
    print("1. Backtest both models on AAPL:")
    print("   python validate.py models/quickstart_model")
    print("   python validate.py models/improved_regression")
    print("")
    print("2. Compare returns:")
    print("   - Baseline should be defensive (good in bear, lag in bull)")
    print("   - Improved should follow expected returns")
    print("")
    print("3. If improved underperforms:")
    print("   - Problem: Signal is too weak (R² = -1.52)")
    print("   - Solution: Need multi-stock training or better features")
    print("")
    print("4. If improved performs well:")
    print("   - Validates that accuracy ≠ profitability")
    print("   - Next: Multi-stock training to improve signal")
    print("="*80)


if __name__ == '__main__':
    compare_models()
