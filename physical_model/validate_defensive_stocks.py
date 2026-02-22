"""
Defensive Stocks Validation

Test walk-forward validation on 5 defensive stocks to confirm:
- 40-50% pass rate holds across different stock types
- System works better on stable/defensive vs volatile stocks

Defensive stocks tested:
- JNJ (Johnson & Johnson) - Healthcare
- PG (Procter & Gamble) - Consumer Staples
- KO (Coca-Cola) - Beverages
- WMT (Walmart) - Retail
- MCD (McDonald's) - Fast Food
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
from src.agents import AgentSystem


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
    """Train system on ONE stock"""
    print(f"\n[TRAIN] {train_stock} ({train_start} to {train_end})")
    
    data_loader = DataLoader()
    df = data_loader.download_stock_data(train_stock, train_start, train_end)
    
    feature_engineer = FeatureEngineer(features_config)
    df = feature_engineer.engineer_features(df)
    
    agent1 = Agent1MomentumPredictor(agents_config['agent1_momentum_predictor'])
    agent2 = Agent2ConfidenceRisk(agents_config['agent2_confidence_risk'])
    agent3 = Agent3TradingDecision(agents_config['agent3_trading_decision'])
    
    target = agent1.create_target(df)
    df['Target'] = target
    
    exclude_cols = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'Target', 
                    'Adj Close', 'Daily_Return', 'Return', 'Ticker']
    feature_cols = [col for col in df.columns if col not in exclude_cols]
    
    print(f"[TRAIN] Using {len(feature_cols)} features: {feature_cols[:5]}...")
    
    valid_rows = df[feature_cols + ['Target']].notna().all(axis=1)
    df_clean = df[valid_rows].copy()
    
    n = len(df_clean)
    train_size = int(n * 0.8)
    
    train_df = df_clean.iloc[:train_size]
    val_df = df_clean.iloc[train_size:]
    
    X_train = train_df[feature_cols].values
    y_train = train_df['Target'].values
    
    X_val = val_df[feature_cols].values
    y_val = val_df['Target'].values
    
    agent1.train(X_train, y_train, X_val, y_val)
    agent2.train(None, None)
    agent3.train(None, None)
    
    print(f"[TRAIN] Complete: {len(train_df)} train, {len(val_df)} val samples")
    
    return agent1, agent2, agent3, feature_cols


def test_on_stock(test_stock, test_start, test_end, agent1, agent2, agent3, 
                 feature_cols, features_config, agents_config, backtest_config):
    """Test trained system on DIFFERENT stock"""
    
    print(f"\n[TEST] {test_stock} ({test_start} to {test_end})")
    
    data_loader = DataLoader()
    df = data_loader.download_stock_data(test_stock, test_start, test_end)
    
    feature_engineer = FeatureEngineer(features_config)
    df = feature_engineer.engineer_features(df)
    
    agent_system = AgentSystem(agents_config)
    agent_system.agent1 = agent1
    agent_system.agent2 = agent2
    agent_system.agent3 = agent3
    
    X_test = df[feature_cols]
    predictions = agent_system.predict(X_test)
    signals = predictions['final_signals']
    position_sizes = predictions['final_position_sizes']
    
    backtester = Backtester(backtest_config)
    agent_results = backtester.backtest_strategy(df, signals, position_sizes)
    bh_results = backtester.backtest_buy_and_hold(df)
    
    gap = agent_results['total_return'] - bh_results['total_return']
    
    validator = ValidationFramework(backtest_config)
    year = int(test_start.split('-')[0])
    passed = validator._check_pass_fail(gap, year)
    
    result = 'PASS' if passed else 'FAIL'
    system_return = agent_results['total_return']
    bh_return = bh_results['total_return']
    
    print(f"[TEST] System: {system_return:+.2f}% | B&H: {bh_return:+.2f}% | Gap: {gap:+.2f}% | Result: {result}")
    
    return {
        'train_stock': 'N/A',
        'test_stock': test_stock,
        'test_period': f"{test_start} to {test_end}",
        'result': result,
        'system_return': system_return,
        'bh_return': bh_return,
        'gap': gap,
        'trades': len(agent_results['trades'])
    }


def run_defensive_validation():
    """Run walk-forward validation on defensive stocks"""
    print("="*80)
    print("DEFENSIVE STOCKS VALIDATION")
    print("="*80)
    print("\nTesting if system works better on stable/defensive stocks")
    print("than on volatile tech stocks.")
    print("")
    print("Defensive stocks: JNJ, PG, KO, WMT, MCD")
    print("="*80)
    
    # Defensive stocks - stable, mature companies
    defensive_stocks = ['JNJ', 'PG', 'KO', 'WMT', 'MCD']
    
    # Same periods as original test
    train_start = '2021-01-01'
    train_end = '2022-12-31'
    test_start = '2023-01-01'
    test_end = '2024-12-31'
    
    features_config, agents_config, backtest_config = load_configs()
    
    all_results = []
    
    # Walk-forward loop
    for i, test_stock in enumerate(defensive_stocks):
        train_stock = defensive_stocks[(i - 1) % len(defensive_stocks)]
        
        print(f"\n{'='*80}")
        print(f"ROUND {i+1}/5: Train on {train_stock} → Test on {test_stock}")
        print("="*80)
        
        try:
            agent1, agent2, agent3, feature_cols = train_on_stock(
                train_stock, 
                train_start, 
                train_end,
                features_config,
                agents_config
            )
            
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
    print("DEFENSIVE STOCKS RESULTS")
    print("="*80)
    
    print(f"\n{'Round':<8} {'Train On':<10} {'Test On':<10} {'Result':<10} {'System':<10} {'B&H':<10} {'Gap':<10}")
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
        defensive_pass_rate = passes / valid_tests
        
        print(f"\n[TECH STOCKS] Pass Rate: 40.0% (2/5 tests)")
        print(f"[DEFENSIVE STOCKS] Pass Rate: {defensive_pass_rate:.1%} ({passes}/{valid_tests} tests)")
        print("")
        
        # Statistical significance
        print("="*80)
        print("STATISTICAL SIGNIFICANCE TEST")
        print("="*80)
        
        from scipy import stats
        
        p_value = stats.binomtest(passes, valid_tests, 0.50, alternative='greater').pvalue
        
        print(f"\nNull Hypothesis: System has 50% pass rate (random chance)")
        print(f"Alternative: System has >50% pass rate (real effect)")
        print(f"\nResult:")
        print(f"  Pass Rate: {defensive_pass_rate:.1%}")
        print(f"  p-value: {p_value:.4f}")
        
        if p_value < 0.05:
            print(f"  Significance: ✅ SIGNIFICANT at α=0.05")
            print(f"  Interpretation: System is REAL for defensive stocks")
        else:
            print(f"  Significance: ❌ NOT SIGNIFICANT at α=0.05")
            print(f"  Interpretation: Could be luck/noise")
        
        from statsmodels.stats.proportion import proportion_confint
        ci_low, ci_high = proportion_confint(passes, valid_tests, alpha=0.05, method='wilson')
        
        print(f"\n95% Confidence Interval: [{ci_low:.1%}, {ci_high:.1%}]")
        
        # Comparison
        print("\n" + "="*80)
        print("COMPARISON: TECH vs DEFENSIVE")
        print("="*80)
        
        if defensive_pass_rate >= 0.50:
            print(f"\n✅ HYPOTHESIS CONFIRMED")
            print(f"   Tech stocks: 40.0% pass rate")
            print(f"   Defensive stocks: {defensive_pass_rate:.1%} pass rate")
            print(f"   Interpretation: System works better on stable stocks")
        elif defensive_pass_rate >= 0.40:
            print(f"\n⚠️ MARGINAL IMPROVEMENT")
            print(f"   Tech stocks: 40.0% pass rate")
            print(f"   Defensive stocks: {defensive_pass_rate:.1%} pass rate")
            print(f"   Interpretation: Slight improvement, but still marginal")
        else:
            print(f"\n❌ NO IMPROVEMENT")
            print(f"   Tech stocks: 40.0% pass rate")
            print(f"   Defensive stocks: {defensive_pass_rate:.1%} pass rate")
            print(f"   Interpretation: System doesn't work on any stock type")
        
        print("="*80)
        
        # Save results
        results_df = pd.DataFrame(all_results)
        output_file = Path('results/experiments/defensive_stocks_validation.csv')
        output_file.parent.mkdir(parents=True, exist_ok=True)
        results_df.to_csv(output_file, index=False)
        
        print(f"\n[SAVED] Results to {output_file}")
    
    else:
        print("\n[ERROR] All tests failed. Cannot compute statistics.")
    
    return all_results


if __name__ == '__main__':
    print("\n" + "="*80)
    print("DEFENSIVE STOCKS VALIDATION")
    print("="*80)
    print("\nThis test determines if the system works better on")
    print("stable/defensive stocks vs volatile tech stocks.")
    print("\nEstimated time: 2-3 hours")
    print("="*80)
    
    input("\nPress Enter to start (or Ctrl+C to cancel)...")
    
    results = run_defensive_validation()
    
    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)
    print("\nYou now have:")
    print("  - Tech stocks: 40% pass rate (2/5)")
    print("  - Defensive stocks: X% pass rate (from this test)")
    print("  - Combined data for final honest report")
    print("="*80)
