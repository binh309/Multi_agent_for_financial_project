"""
Extended Walk-Forward Validation: 5 New Stock Pairs

Expanding from 10 → 15 experiments to strengthen fundamental analysis.

New pairs:
1. HD → LOW     (Home improvement retailers)
2. UNH → CVS    (Healthcare/pharmacy)
3. BAC → JPM    (Banking)
4. AMD → INTC   (Semiconductors)
5. META → GOOGL  (Big tech platforms)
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
import yaml


def load_configs():
    with open('config/features.yaml', 'r') as f:
        features_config = yaml.safe_load(f)
    with open('config/agents.yaml', 'r') as f:
        agents_config = yaml.safe_load(f)
    with open('config/backtesting.yaml', 'r') as f:
        backtest_config = yaml.safe_load(f)
    return features_config, agents_config, backtest_config


def train_on_stock(train_stock, train_start, train_end, features_config, agents_config):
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
    
    print(f"[TRAIN] Using {len(feature_cols)} features")
    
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
        'train_stock': '',
        'test_stock': test_stock,
        'test_period': f"{test_start} to {test_end}",
        'result': result,
        'system_return': system_return,
        'bh_return': bh_return,
        'gap': gap,
        'trades': len(agent_results['trades'])
    }


def run_extended_tests():
    print("="*80)
    print("EXTENDED WALK-FORWARD VALIDATION: 5 New Pairs")
    print("="*80)
    
    # New pairs to test
    pairs = [
        ('HD',   'LOW',   'Home Improvement Retailers'),
        ('UNH',  'CVS',   'Healthcare / Pharmacy'),
        ('BAC',  'JPM',   'Banking'),
        ('AMD',  'INTC',  'Semiconductors'),
        ('META', 'GOOGL', 'Big Tech Platforms'),
    ]
    
    train_start = '2021-01-01'
    train_end   = '2022-12-31'
    test_start  = '2023-01-01'
    test_end    = '2024-12-31'
    
    features_config, agents_config, backtest_config = load_configs()
    
    all_results = []
    
    for i, (train_stock, test_stock, description) in enumerate(pairs, 1):
        print(f"\n{'='*80}")
        print(f"ROUND {i}/5: Train on {train_stock} → Test on {test_stock}  ({description})")
        print("="*80)
        
        try:
            agent1, agent2, agent3, feature_cols = train_on_stock(
                train_stock, train_start, train_end, features_config, agents_config
            )
            
            result = test_on_stock(
                test_stock, test_start, test_end,
                agent1, agent2, agent3, feature_cols,
                features_config, agents_config, backtest_config
            )
            
            result['train_stock'] = train_stock
            result['description'] = description
            all_results.append(result)
            
        except Exception as e:
            print(f"\n[ERROR] Round {i} failed: {e}")
            import traceback
            traceback.print_exc()
            all_results.append({
                'train_stock': train_stock,
                'test_stock': test_stock,
                'description': description,
                'result': 'ERROR',
                'error': str(e)
            })
    
    # ================================================================
    # SUMMARY
    # ================================================================
    print("\n" + "="*80)
    print("EXTENDED VALIDATION RESULTS (5 New Pairs)")
    print("="*80)
    
    print(f"\n{'#':<4} {'Train':<8} {'Test':<8} {'Sector':<28} {'Result':<8} {'System':>8} {'B&H':>8} {'Gap':>10}")
    print("-"*80)
    
    new_passes = 0
    new_errors = 0
    
    for i, r in enumerate(all_results, 11):  # Start numbering at 11
        if r['result'] == 'ERROR':
            print(f"{i:<4} {r['train_stock']:<8} {r['test_stock']:<8} {r['description']:<28} ERROR")
            new_errors += 1
        else:
            print(f"{i:<4} {r['train_stock']:<8} {r['test_stock']:<8} {r['description']:<28} "
                  f"{r['result']:<8} {r['system_return']:>+7.2f}% {r['bh_return']:>+7.2f}% {r['gap']:>+9.2f}%")
            if r['result'] == 'PASS':
                new_passes += 1
    
    new_valid = len(all_results) - new_errors
    
    # ================================================================
    # COMBINED RESULTS (All 15 tests)
    # ================================================================
    print("\n" + "="*80)
    print("COMBINED RESULTS: ALL 15 EXPERIMENTS")
    print("="*80)
    
    # Previous results (hardcoded from your runs)
    prev_results = [
        {'id': 1,  'train': 'TSLA', 'test': 'GOOGL', 'sector': 'Tech (volatile)',     'result': 'FAIL', 'system': 36.24,  'bh': 92.25,  'gap': -56.01},
        {'id': 2,  'train': 'GOOGL','test': 'AAPL',  'sector': 'Tech (mixed)',         'result': 'FAIL', 'system': -8.48,  'bh': 74.89,  'gap': -83.37},
        {'id': 3,  'train': 'AAPL', 'test': 'MSFT',  'sector': 'Tech (stable)',        'result': 'PASS', 'system': 40.77,  'bh': 70.50,  'gap': -29.73},
        {'id': 4,  'train': 'MSFT', 'test': 'NVDA',  'sector': 'Tech (hyper growth)',  'result': 'FAIL', 'system': 3.51,   'bh': 555.66, 'gap': -552.15},
        {'id': 5,  'train': 'NVDA', 'test': 'TSLA',  'sector': 'Tech (volatile)',      'result': 'PASS', 'system': 101.29, 'bh': 129.63, 'gap': -28.34},
        {'id': 6,  'train': 'MCD',  'test': 'JNJ',   'sector': 'Consumer Defensive',   'result': 'PASS', 'system': -4.90,  'bh': -7.80,  'gap': 2.90},
        {'id': 7,  'train': 'JNJ',  'test': 'PG',    'sector': 'Consumer Defensive',   'result': 'PASS', 'system': 17.91,  'bh': 21.62,  'gap': -3.71},
        {'id': 8,  'train': 'PG',   'test': 'KO',    'sector': 'Consumer Defensive',   'result': 'PASS', 'system': 19.06,  'bh': 7.91,   'gap': 11.15},
        {'id': 9,  'train': 'KO',   'test': 'WMT',   'sector': 'Consumer Defensive',   'result': 'FAIL', 'system': 56.30,  'bh': 92.58,  'gap': -36.28},
        {'id': 10, 'train': 'WMT',  'test': 'MCD',   'sector': 'Consumer Defensive',   'result': 'PASS', 'system': 0.00,   'bh': 13.69,  'gap': -13.69},
    ]
    
    # Print all previous
    print(f"\n{'#':<4} {'Train':<8} {'Test':<8} {'Sector':<28} {'Result':<8} {'System':>8} {'B&H':>8} {'Gap':>10}")
    print("-"*80)
    
    total_passes = 0
    total_tests = 0
    
    for p in prev_results:
        print(f"{p['id']:<4} {p['train']:<8} {p['test']:<8} {p['sector']:<28} "
              f"{p['result']:<8} {p['system']:>+7.2f}% {p['bh']:>+7.2f}% {p['gap']:>+9.2f}%")
        total_tests += 1
        if p['result'] == 'PASS':
            total_passes += 1
    
    # Print new results
    for i, r in enumerate(all_results, 11):
        if r['result'] != 'ERROR':
            sector = r.get('description', '')
            print(f"{i:<4} {r['train_stock']:<8} {r['test_stock']:<8} {sector:<28} "
                  f"{r['result']:<8} {r['system_return']:>+7.2f}% {r['bh_return']:>+7.2f}% {r['gap']:>+9.2f}%")
            total_tests += 1
            if r['result'] == 'PASS':
                total_passes += 1
    
    print("="*80)
    
    # ================================================================
    # STATISTICS
    # ================================================================
    print(f"\n{'='*80}")
    print(f"OVERALL STATISTICS")
    print(f"{'='*80}")
    
    print(f"\n  Previous tests (tech):       2/5  = 40.0%")
    print(f"  Previous tests (defensive):  4/5  = 80.0%")
    print(f"  New tests:                   {new_passes}/{new_valid} = {new_passes/max(new_valid,1):.1%}")
    print(f"  ────────────────────────────────────")
    print(f"  TOTAL:                       {total_passes}/{total_tests} = {total_passes/max(total_tests,1):.1%}")
    
    # Statistical test
    from scipy import stats
    
    p_value = stats.binomtest(total_passes, total_tests, 0.50, alternative='greater').pvalue
    
    print(f"\n  Binomial Test (H0: pass rate = 50%):")
    print(f"  p-value: {p_value:.4f}")
    if p_value < 0.05:
        print(f"  ✅ STATISTICALLY SIGNIFICANT at α=0.05")
    else:
        print(f"  ❌ Not significant at α=0.05")
    
    # By sector type
    print(f"\n{'='*80}")
    print(f"PASS RATE BY SECTOR TYPE")
    print(f"{'='*80}")
    
    # Categorize new results
    sector_results = {
        'Tech/Growth': {'pass': 2, 'total': 5},       # Previous tech
        'Consumer Defensive': {'pass': 4, 'total': 5}, # Previous defensive
    }
    
    # Map new pairs to sectors
    sector_map = {
        'Home Improvement Retailers': 'Retail',
        'Healthcare / Pharmacy': 'Healthcare',
        'Banking': 'Financials',
        'Semiconductors': 'Tech/Growth',
        'Big Tech Platforms': 'Tech/Growth',
    }
    
    for r in all_results:
        if r['result'] == 'ERROR':
            continue
        sector = sector_map.get(r.get('description', ''), 'Other')
        if sector not in sector_results:
            sector_results[sector] = {'pass': 0, 'total': 0}
        sector_results[sector]['total'] += 1
        if r['result'] == 'PASS':
            sector_results[sector]['pass'] += 1
    
    for sector, data in sector_results.items():
        rate = data['pass'] / max(data['total'], 1)
        bar = '█' * int(rate * 20) + '░' * (20 - int(rate * 20))
        print(f"  {sector:<25s} {data['pass']}/{data['total']} = {rate:.0%}  {bar}")
    
    print(f"\n{'='*80}")
    
    # Save results
    results_df = pd.DataFrame(all_results)
    output_file = Path('results/experiments/extended_walk_forward.csv')
    output_file.parent.mkdir(parents=True, exist_ok=True)
    results_df.to_csv(output_file, index=False)
    print(f"\n[SAVED] Results to {output_file}")
    
    return all_results


if __name__ == '__main__':
    print("\n" + "="*80)
    print("STEP 1: Extended Walk-Forward Validation")
    print("="*80)
    print("\n5 new stock pairs to expand from 10 → 15 experiments")
    print("\nPairs:")
    print("  11. HD  → LOW   (Home Improvement)")
    print("  12. UNH → CVS   (Healthcare)")
    print("  13. BAC → JPM   (Banking)")
    print("  14. AMD → INTC  (Semiconductors)")
    print("  15. META → GOOGL (Big Tech)")
    print("\nEstimated time: 10-15 minutes")
    print("="*80)
    
    print("\nStarting...")
    
    results = run_extended_tests()
    
    print("\n" + "="*80)
    print("STEP 1 COMPLETE!")
    print("="*80)
    print("\nNext: Run fundamental analysis on all 15 test stocks")
    print("  python src/features/fundamental_analyzer.py")
    print("="*80)
