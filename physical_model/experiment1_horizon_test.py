"""
EXPERIMENT 1: Horizon Testing
Test if longer horizons fix the R² = -1.52 problem

This is THE critical experiment that determines:
- Whether your signal is real (just wrong timeframe)
- OR whether momentum is truly dead in these stocks
"""

import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import matplotlib.pyplot as plt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

from src.data.data_loader import DataLoader
from src.features.feature_engineering import FeatureEngineer


def test_horizon(ticker, horizons=[5, 10, 20, 30, 60], start_date='2021-01-01', end_date='2025-12-31'):
    """
    Test multiple forward return horizons
    
    Returns:
        DataFrame with horizon vs R² metrics
    """
    print(f"\n{'='*80}")
    print(f"EXPERIMENT 1: HORIZON TESTING - {ticker}")
    print(f"{'='*80}\n")
    
    # Load data
    print(f"[1/5] Loading {ticker} data...")
    data_loader = DataLoader()
    df = data_loader.download_stock_data(ticker, start_date, end_date)
    print(f"Loaded {len(df)} rows\n")
    
    # Engineer features (use improved config without volatility)
    print("[2/5] Engineering features...")
    import yaml
    with open('config/features_improved.yaml', 'r') as f:
        features_config = yaml.safe_load(f)
    
    feature_engineer = FeatureEngineer(features_config)
    df = feature_engineer.engineer_features(df)
    
    # Get feature columns (no volatility)
    feature_cols = []
    feature_sets = features_config.get('feature_sets', {})
    
    # Lagged features
    if feature_sets.get('lagged_features', {}).get('enabled', False):
        lags = feature_sets['lagged_features']['lags']
        columns = feature_sets['lagged_features']['columns']
        for col in columns:
            for lag in lags:
                feature_cols.append(f"{col}_lag{lag}")
    
    # Moving averages
    if feature_sets.get('moving_averages', {}).get('enabled', False):
        for ma_config in feature_sets['moving_averages']['windows']:
            feature_cols.append(ma_config['name'])
    
    # Volume features
    if feature_sets.get('volume_features', {}).get('enabled', False):
        for vol_feat in feature_sets['volume_features']['features']:
            feature_cols.append(vol_feat['name'])
    
    # Price features
    if feature_sets.get('price_features', {}).get('enabled', False):
        for price_feat in feature_sets['price_features']['features']:
            feature_cols.append(price_feat['name'])
    
    feature_cols = [f for f in feature_cols if f in df.columns]
    print(f"Using {len(feature_cols)} features (no volatility)\n")
    
    # Test each horizon
    print("[3/5] Testing horizons...")
    results = []
    
    for horizon in horizons:
        print(f"\n  Testing {horizon}-day forward returns...")
        
        # Create target: forward return over horizon days
        target = (df['Close'].shift(-horizon) - df['Close']) / df['Close'] * 100
        df[f'target_{horizon}d'] = target
        
        # Remove NaN rows
        valid_rows = df[feature_cols + [f'target_{horizon}d']].notna().all(axis=1)
        df_clean = df[valid_rows].copy()
        
        if len(df_clean) < 100:
            print(f"    [SKIP] Not enough data ({len(df_clean)} rows)")
            continue
        
        # Split data (60/20/20)
        X = df_clean[feature_cols].values
        y = df_clean[f'target_{horizon}d'].values
        
        # Train/val/test split
        X_train_val, X_test, y_train_val, y_test = train_test_split(
            X, y, test_size=0.2, shuffle=False
        )
        X_train, X_val, y_train, y_val = train_test_split(
            X_train_val, y_train_val, test_size=0.25, shuffle=False
        )
        
        # Standardize
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_val_scaled = scaler.transform(X_val)
        X_test_scaled = scaler.transform(X_test)
        
        # Train Ridge Regression
        model = Ridge(alpha=1.0)
        model.fit(X_train_scaled, y_train)
        
        # Evaluate
        train_r2 = model.score(X_train_scaled, y_train)
        val_r2 = model.score(X_val_scaled, y_val)
        test_r2 = model.score(X_test_scaled, y_test)
        
        # Predictions
        y_pred = model.predict(X_test_scaled)
        
        # Additional metrics
        mae = np.mean(np.abs(y_test - y_pred))
        rmse = np.sqrt(np.mean((y_test - y_pred)**2))
        
        # Direction accuracy
        direction_correct = np.sum((y_pred > 0) == (y_test > 0))
        direction_acc = direction_correct / len(y_test)
        
        # Correlation
        correlation = np.corrcoef(y_test, y_pred)[0, 1]
        
        results.append({
            'horizon': horizon,
            'train_r2': train_r2,
            'val_r2': val_r2,
            'test_r2': test_r2,
            'mae': mae,
            'rmse': rmse,
            'direction_acc': direction_acc,
            'correlation': correlation,
            'n_samples': len(df_clean),
            'n_train': len(X_train),
            'n_test': len(X_test)
        })
        
        print(f"    Train R²: {train_r2:7.4f}")
        print(f"    Val R²:   {val_r2:7.4f}")
        print(f"    Test R²:  {test_r2:7.4f}")
        print(f"    MAE:      {mae:7.4f}%")
        print(f"    Dir Acc:  {direction_acc:7.2%}")
        print(f"    Corr:     {correlation:7.4f}")
    
    results_df = pd.DataFrame(results)
    
    # Print summary table
    print(f"\n[4/5] RESULTS SUMMARY")
    print("="*80)
    print(f"{'Horizon':<10} {'Test R²':<12} {'MAE':<10} {'Dir Acc':<10} {'Correlation':<12}")
    print("-"*80)
    for _, row in results_df.iterrows():
        print(f"{int(row['horizon']):>3d}-day   {row['test_r2']:>7.4f}      {row['mae']:>6.2f}%    {row['direction_acc']:>6.1%}     {row['correlation']:>7.4f}")
    print("="*80)
    
    # Analysis
    print(f"\n[5/5] ANALYSIS")
    print("-"*80)
    
    best_horizon = results_df.loc[results_df['test_r2'].idxmax()]
    worst_horizon = results_df.loc[results_df['test_r2'].idxmin()]
    
    print(f"Best horizon:  {best_horizon['horizon']}-day (R² = {best_horizon['test_r2']:.4f})")
    print(f"Worst horizon: {worst_horizon['horizon']}-day (R² = {worst_horizon['test_r2']:.4f})")
    
    # Check if any horizon is positive
    positive_r2 = results_df[results_df['test_r2'] > 0]
    
    if len(positive_r2) > 0:
        print(f"\n[OK] SIGNAL FOUND at {len(positive_r2)} horizons!")
        print("Recommendation: Use longer horizons for better predictions")
        print(f"Best candidates: {positive_r2.nlargest(2, 'test_r2')['horizon'].tolist()}")
    else:
        print("\n[WARNING] ALL HORIZONS HAVE NEGATIVE R²")
        print("This means:")
        print("  1. Momentum signal is very weak or non-existent for this stock")
        print("  2. These features don't capture predictive information")
        print("  3. May need different approach (classification, different features, etc.)")
    
    # Check if longer is better
    r2_trend = results_df['test_r2'].diff().mean()
    if r2_trend > 0:
        print(f"\n[TREND] R² improves as horizon increases (+{r2_trend:.4f} per step)")
        print("Recommendation: Test even longer horizons (90, 120 days)")
    else:
        print(f"\n[TREND] R² decreases as horizon increases ({r2_trend:.4f} per step)")
        print("Recommendation: Problem may not be horizon-related")
    
    print("="*80)
    
    return results_df


def test_multiple_stocks(tickers=['GOOGL', 'AAPL', 'MSFT', 'NVDA', 'TSLA'], 
                        horizons=[5, 10, 20, 30, 60]):
    """
    Test horizons across multiple stocks to see if signal is stock-specific
    """
    print("\n" + "="*80)
    print("EXPERIMENT 1B: MULTI-STOCK HORIZON TESTING")
    print("="*80 + "\n")
    
    all_results = {}
    
    for ticker in tickers:
        try:
            results_df = test_horizon(ticker, horizons)
            all_results[ticker] = results_df
        except Exception as e:
            print(f"\n[ERROR] {ticker}: {e}\n")
            continue
    
    # Summary comparison
    print("\n" + "="*80)
    print("CROSS-STOCK COMPARISON")
    print("="*80)
    
    # For each horizon, show R² across stocks
    for horizon in horizons:
        print(f"\n{horizon}-day Forward Returns:")
        print("-"*60)
        for ticker, results_df in all_results.items():
            row = results_df[results_df['horizon'] == horizon]
            if len(row) > 0:
                r2 = row.iloc[0]['test_r2']
                dir_acc = row.iloc[0]['direction_acc']
                print(f"  {ticker:<6} R² = {r2:7.4f}  |  Direction Acc = {dir_acc:6.1%}")
    
    # Find best stock-horizon combinations
    print("\n" + "="*80)
    print("TOP 5 STOCK-HORIZON COMBINATIONS")
    print("="*80)
    
    best_combos = []
    for ticker, results_df in all_results.items():
        for _, row in results_df.iterrows():
            best_combos.append({
                'stock': ticker,
                'horizon': row['horizon'],
                'r2': row['test_r2'],
                'dir_acc': row['direction_acc']
            })
    
    best_combos_df = pd.DataFrame(best_combos).nlargest(5, 'r2')
    
    for i, row in best_combos_df.iterrows():
        print(f"{row['stock']:>6} @ {int(row['horizon']):>2d}-day: R² = {row['r2']:7.4f}, Dir Acc = {row['dir_acc']:6.1%}")
    
    print("\n" + "="*80)
    print("FINAL VERDICT")
    print("="*80)
    
    max_r2 = best_combos_df['r2'].max()
    
    if max_r2 > 0.1:
        print(f"[OK] REAL SIGNAL FOUND (R² = {max_r2:.4f})")
        print("Your system CAN work with the right stock-horizon combination")
    elif max_r2 > 0:
        print(f"[WEAK] Marginal signal (R² = {max_r2:.4f})")
        print("Signal exists but is very weak - may not be tradable")
    else:
        print(f"[FAIL] No signal found (Best R² = {max_r2:.4f})")
        print("Momentum prediction with these features doesn't work")
        print("Need to try: different features, classification, or give up on momentum")
    
    print("="*80 + "\n")
    
    return all_results


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Experiment 1: Horizon Testing')
    parser.add_argument('--ticker', type=str, default='GOOGL', help='Single stock to test')
    parser.add_argument('--multi', action='store_true', help='Test multiple stocks')
    parser.add_argument('--horizons', type=int, nargs='+', default=[5, 10, 20, 30, 60],
                       help='Horizons to test (days)')
    
    args = parser.parse_args()
    
    if args.multi:
        results = test_multiple_stocks(horizons=args.horizons)
    else:
        results = test_horizon(args.ticker, horizons=args.horizons)
        
        # Save results
        output_dir = Path('results/experiments')
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results.to_csv(output_dir / f'horizon_test_{args.ticker}.csv', index=False)
        print(f"\n[SAVED] Results to {output_dir / f'horizon_test_{args.ticker}.csv'}")
