"""
CRITICAL VALIDATION TEST: Walk-Forward Cross-Stock Validation

This test answers THE question:
"Does my 73.3% pass rate hold when I eliminate look-ahead bias?"

Current problem:
- Trained on GOOGL 2021-2023
- Tested on GOOGL 2023-2025
- Same stock = potential overfitting

Walk-forward approach:
- Train on Stock A (2021-2022)
- Test on Stock B (2023-2024)
- Ensures no overlap between train and test

If pass rate holds (60%+) → System is REAL
If pass rate drops (40-60%) → System is MARGINAL
If pass rate collapses (<40%) → System is LUCK
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from src.data.data_loader import DataLoader
from src.features.feature_engineering import FeatureEngineer
from src.agents.agent1_momentum import Agent1MomentumPredictor
from src.agents.agent2_confidence import Agent2ConfidenceRisk
from src.agents.agent3_trading import Agent3TradingDecision
from src.backtesting.backtester import Backtester, ValidationFramework


def load_configs():
    """Load configuration files"""
    import yaml
    
    with open('config/features.yaml', 'r') as f:
        features_config = yaml.safe_load(f)
    
    with open('config/agents.yaml', 'r') as f:
        agents_config = yaml.safe_load(f)
    
    with open('config/backtesting.yaml', 'r') as f:
        backtest_config = yaml.safe_load(f)
    
    return features_config, agents_config, backtest_config


def train_on_stock(train_stock, train_start, train_end, features_config, agents_config):
    """
    Train system on ONE stock
    
    Returns trained agents
    """
    print(f"\n[TRAIN] {train_stock} ({train_start} to {train_end})")
    
    # Load data
    data_loader = DataLoader()
    df = data_loader.download_stock_data(train_stock, train_start, train_end)
    
    # Engineer features
    feature_engineer = FeatureEngineer(features_config)
    df = feature_engineer.engineer_features(df)
    
    # Initialize agents
    agent1 = Agent1MomentumPredictor(agents_config['agent1_momentum_predictor'])
    agent2 = Agent2ConfidenceRisk(agents_config['agent2_confidence_risk'])
    agent3 = Agent3TradingDecision(agents_config['agent3_trading_decision'])
    
    # Create target
    target = agent1.create_target(df)
    df['Target'] = target
    
    # Get feature columns (use columns from dataframe, excluding non-features)
    exclude_cols = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'Target', 
                    'Adj Close', 'Daily_Return', 'Return', 'Ticker']
    feature_cols = [col for col in df.columns if col not in exclude_cols]
    
    print(f"[TRAIN] Using {len(feature_cols)} features: {feature_cols[:5]}...")
    
    # Remove NaN
    valid_rows = df[feature_cols + ['Target']].notna().all(axis=1)
    df_clean = df[valid_rows].copy()
    
    # Train/val split (80/20)
    n = len(df_clean)
    train_size = int(n * 0.8)
    
    train_df = df_clean.iloc[:train_size]
    val_df = df_clean.iloc[train_size:]
    
    X_train = train_df[feature_cols].values
    y_train = train_df['Target'].values
    
    X_val = val_df[feature_cols].values
    y_val = val_df['Target'].values
    
    # Train Agent 1
    agent1.train(X_train, y_train, X_val, y_val)
    
    # Train Agent 2 & 3 (rule-based, no training)
    agent2.train(None, None)
    agent3.train(None, None)
    
    print(f"[TRAIN] Complete: {len(train_df)} train, {len(val_df)} val samples")
    
    return agent1, agent2, agent3, feature_cols


def test_on_stock(test_stock, test_start, test_end, agent1, agent2, agent3, 
                 feature_cols, features_config, agents_config, backtest_config):
    """
    Test trained system on DIFFERENT stock
    
    Returns: PASS/FAIL and metrics
    """
    
    print(f"\n[TEST] {test_stock} ({test_start} to {test_end})")
    
    # Load test data
    data_loader = DataLoader()
    df = data_loader.download_stock_data(test_stock, test_start, test_end)
    
    # Engineer features
    feature_engineer = FeatureEngineer(features_config)
    df = feature_engineer.engineer_features(df)
    
    # Create agent system
    from src.agents import AgentSystem
    agent_system = AgentSystem(agents_config)
    agent_system.agent1 = agent1
    agent_system.agent2 = agent2
    agent_system.agent3 = agent3
    
    # Get predictions
    X_test = df[feature_cols]
    predictions = agent_system.predict(X_test)
    signals = predictions['final_signals']
    position_sizes = predictions['final_position_sizes']
    
    # Backtest
    backtester = Backtester(backtest_config)
    agent_results = backtester.backtest_strategy(df, signals, position_sizes)
    bh_results = backtester.backtest_buy_and_hold(df)
    
    # Calculate gap and determine pass/fail
    gap = agent_results['total_return'] - bh_results['total_return']
    
    # Determine pass/fail based on validation criteria
    validator = ValidationFramework(backtest_config)
    year = int(test_start.split('-')[0])  # Extract year from test_start
    passed = validator._check_pass_fail(gap, year)
    
    result = 'PASS' if passed else 'FAIL'
    system_return = agent_results['total_return']
    bh_return = bh_results['total_return']
    
    print(f"[TEST] System: {system_return:+.2f}% | B&H: {bh_return:+.2f}% | Gap: {gap:+.2f}% | Result: {result}")
    
    return {
        'train_stock': 'N/A',  # Will be filled in by caller
        'test_stock': test_stock,
        'test_period': f"{test_start} to {test_end}",
        'result': result,
        'system_return': system_return,
        'bh_return': bh_return,
        'gap': gap,
        'trades': len(agent_results['trades'])
    }


def run_walk_forward_validation():
    """
    Run complete walk-forward cross-stock validation
    """
    print("="*80)
    print("WALK-FORWARD CROSS-STOCK VALIDATION")
    print("="*80)
    print("\nTesting if 73.3% pass rate holds when:")
    print("  1. Training on Stock A (2021-2022)")
    print("  2. Testing on Stock B (2023-2024)")
    print("  3. No overlap between train and test")
    print("")
    print("This eliminates look-ahead bias.")
    print("="*80)
    
    # Configuration
    stocks = ['GOOGL', 'AAPL', 'MSFT', 'NVDA', 'TSLA']
    train_start = '2021-01-01'
    train_end = '2022-12-31'
    test_start = '2023-01-01'
    test_end = '2024-12-31'
    
    # Load configs
    features_config, agents_config, backtest_config = load_configs()
    
    # Results storage
    all_results = []
    
    # Walk-forward loop
    for i, test_stock in enumerate(stocks):
        # Train on PREVIOUS stock (circular)
        train_stock = stocks[(i - 1) % len(stocks)]
        
        print(f"\n{'='*80}")
        print(f"ROUND {i+1}/5: Train on {train_stock} → Test on {test_stock}")
        print("="*80)
        
        try:
            # Train on train_stock (2021-2022)
            agent1, agent2, agent3, feature_cols = train_on_stock(
                train_stock, 
                train_start, 
                train_end,
                features_config,
                agents_config
            )
            
            # Test on test_stock (2023-2024)
            result = test_on_stock(
                test_stock,
                test_start,
                test_end,
                agent1,
                agent2,
                agent3,
                feature_cols,
                features_config,
                agents_config,
                backtest_config
            )
            
            result['train_stock'] = train_stock
            all_results.append(result)
            
        except Exception as e:
            print(f"\n[ERROR] Round {i+1} failed: {e}")
            all_results.append({
                'train_stock': train_stock,
                'test_stock': test_stock,
                'result': 'ERROR',
                'error': str(e)
            })
    
    # Summary
    print("\n" + "="*80)
    print("WALK-FORWARD VALIDATION RESULTS")
    print("="*80)
    
    print(f"\n{'Round':<8} {'Train On':<10} {'Test On':<10} {'Result':<10} {'System':<10} {'B&H':<10} {'Diff':<10}")
    print("-"*80)
    
    passes = 0
    errors = 0
    
    for i, result in enumerate(all_results, 1):
        if result['result'] == 'ERROR':
            print(f"{i:<8} {result['train_stock']:<10} {result['test_stock']:<10} ERROR")
            errors += 1
        else:
            status = result['result']
            system_ret = result['system_return']
            bh_ret = result['bh_return']
            gap = result['gap']
            
            print(f"{i:<8} {result['train_stock']:<10} {result['test_stock']:<10} {status:<10} {system_ret:>6.2f}%   {bh_ret:>6.2f}%   {gap:>+6.2f}%")
            
            if status == 'PASS':
                passes += 1
    
    print("="*80)
    
    valid_tests = len(all_results) - errors
    
    if valid_tests > 0:
        walk_forward_pass_rate = passes / valid_tests
        
        print(f"\n[ORIGINAL] Pass Rate: 73.3% (11/15 tests)")
        print(f"[WALK-FORWARD] Pass Rate: {walk_forward_pass_rate:.1%} ({passes}/{valid_tests} tests)")
        print("")
        
        # Statistical significance
        print("="*80)
        print("STATISTICAL SIGNIFICANCE TEST")
        print("="*80)
        
        from scipy import stats
        
        # Binomial test (null hypothesis: 50% pass rate)
        p_value = stats.binomtest(passes, valid_tests, 0.50, alternative='greater').pvalue
        
        print(f"\nNull Hypothesis: System has 50% pass rate (random chance)")
        print(f"Alternative: System has >50% pass rate (real effect)")
        print(f"\nResult:")
        print(f"  Pass Rate: {walk_forward_pass_rate:.1%}")
        print(f"  p-value: {p_value:.4f}")
        
        if p_value < 0.05:
            print(f"  Significance: ✅ SIGNIFICANT at α=0.05")
            print(f"  Interpretation: System is REAL, not luck")
        else:
            print(f"  Significance: ❌ NOT SIGNIFICANT at α=0.05")
            print(f"  Interpretation: Could be luck/noise")
        
        # Confidence interval
        from statsmodels.stats.proportion import proportion_confint
        ci_low, ci_high = proportion_confint(passes, valid_tests, alpha=0.05, method='wilson')
        
        print(f"\n95% Confidence Interval: [{ci_low:.1%}, {ci_high:.1%}]")
        
        # Verdict
        print("\n" + "="*80)
        print("FINAL VERDICT")
        print("="*80)
        
        if walk_forward_pass_rate >= 0.60 and p_value < 0.05:
            print("\n✅ SYSTEM IS REAL")
            print(f"   Pass rate: {walk_forward_pass_rate:.1%} (statistically significant)")
            print(f"   Recommendation: Continue to Option B or C (rigor + publication)")
            print(f"   Time investment: Worth 5 weeks for publication-quality")
        
        elif walk_forward_pass_rate >= 0.40:
            print("\n⚠️ SYSTEM IS MARGINAL")
            print(f"   Pass rate: {walk_forward_pass_rate:.1%}")
            print(f"   Recommendation: Do Option B only (basic rigor)")
            print(f"   Time investment: 1 week max, don't pursue publication")
        
        else:
            print("\n❌ SYSTEM IS LUCK")
            print(f"   Pass rate: {walk_forward_pass_rate:.1%} (below 40%)")
            print(f"   Recommendation: Accept limitations and move on")
            print(f"   Time investment: Don't invest more time")
        
        print("="*80)
        
        # Save results
        results_df = pd.DataFrame(all_results)
        output_file = Path('results/experiments/walk_forward_validation.csv')
        output_file.parent.mkdir(parents=True, exist_ok=True)
        results_df.to_csv(output_file, index=False)
        
        print(f"\n[SAVED] Results to {output_file}")
    
    else:
        print("\n[ERROR] All tests failed. Cannot compute statistics.")
    
    return all_results


if __name__ == '__main__':
    print("\n" + "="*80)
    print("CRITICAL VALIDATION: 1-Day Sanity Check")
    print("="*80)
    print("\nThis test determines if your 73.3% pass rate is REAL or BIASED.")
    print("\nEstimated time: 2-3 hours")
    print("="*80)
    
    input("\nPress Enter to start (or Ctrl+C to cancel)...")
    
    results = run_walk_forward_validation()
    
    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)
    print("\nBased on these results, you can decide:")
    print("  - Option A: Move on (if system failed)")
    print("  - Option B: 1 week rigor (if system is marginal)")
    print("  - Option C: 5 weeks publication (if system is real)")
    print("="*80)
