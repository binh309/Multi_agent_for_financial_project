"""
Train the IMPROVED 3-Agent System

Key improvements:
1. Agent 1 predicts expected returns (regression)
2. No volatility contamination in Agent 1
3. Kelly criterion position sizing
4. Profit-optimized, not accuracy-optimized
"""

import argparse
import yaml
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).parent))

from src.data.data_loader import DataLoader
from src.features.feature_engineering import FeatureEngineer

# Import IMPROVED agents
from src.agents.agent1_return_predictor import Agent1ReturnPredictor
from src.agents.agent2_confidence import Agent2ConfidenceRisk
from src.agents.agent3_trading_improved import Agent3TradingDecisionImproved


def load_configs(features_config_path, agents_config_path):
    """Load feature and agent configurations"""
    with open(features_config_path, 'r') as f:
        features_config = yaml.safe_load(f)
    
    with open(agents_config_path, 'r') as f:
        agents_config = yaml.safe_load(f)
    
    return features_config, agents_config


def train_improved_system(ticker, start_date, end_date, model_name, 
                         features_config_path, agents_config_path):
    """
    Train the improved 3-agent system
    """
    print("="*80)
    print("TRAINING IMPROVED 3-AGENT SYSTEM")
    print("="*80)
    print(f"Ticker: {ticker}")
    print(f"Period: {start_date} to {end_date}")
    print(f"Model Name: {model_name}")
    print("")
    print("KEY IMPROVEMENTS:")
    print("[OK] Agent 1: Predicts EXPECTED RETURNS (not direction buckets)")
    print("[OK] No volatility contamination in signal generation")
    print("[OK] Kelly criterion position sizing")
    print("[OK] Optimized for PROFIT, not classification accuracy")
    print("="*80)
    print("")
    
    # Load configurations
    features_config, agents_config = load_configs(features_config_path, agents_config_path)
    
    # Step 1: Load data
    print("[Step 1/6] Loading data...")
    data_loader = DataLoader()
    df = data_loader.download_stock_data(ticker, start_date, end_date)
    print(f"Loaded {len(df)} rows")
    
    # Step 2: Engineer features
    print("\n[Step 2/6] Engineering features...")
    feature_engineer = FeatureEngineer(features_config)
    df = feature_engineer.engineer_features(df)
    
    # Get feature columns (exclude volatility for Agent 1)
    signal_features = []
    
    # Extract signal features from improved config
    feature_sets = features_config.get('feature_sets', {})
    
    # Add lagged features
    if feature_sets.get('lagged_features', {}).get('enabled', False):
        lags = feature_sets['lagged_features']['lags']
        columns = feature_sets['lagged_features']['columns']
        for col in columns:
            for lag in lags:
                signal_features.append(f"{col}_lag{lag}")
    
    # Add moving averages
    if feature_sets.get('moving_averages', {}).get('enabled', False):
        for ma_config in feature_sets['moving_averages']['windows']:
            signal_features.append(ma_config['name'])
    
    # Add volume features
    if feature_sets.get('volume_features', {}).get('enabled', False):
        for vol_feat in feature_sets['volume_features']['features']:
            signal_features.append(vol_feat['name'])
    
    # Add price features
    if feature_sets.get('price_features', {}).get('enabled', False):
        for price_feat in feature_sets['price_features']['features']:
            signal_features.append(price_feat['name'])
    
    # Filter to only features that exist in dataframe
    signal_features = [f for f in signal_features if f in df.columns]
    
    print(f"Agent 1 signal features (NO volatility): {len(signal_features)}")
    print(f"  Features: {signal_features[:10]}...")  # Show first 10
    
    # Get risk features for Agent 2
    risk_features = []
    if 'agent2_risk_features' in features_config:
        risk_config = features_config['agent2_risk_features']
        if risk_config.get('enabled', False):
            # Extract feature names from the feature list
            for feat in risk_config.get('features', []):
                if isinstance(feat, dict):
                    risk_features.append(feat['name'])
                else:
                    risk_features.append(feat)
    
    risk_features = [f for f in risk_features if f in df.columns]
    print(f"Agent 2 risk features (volatility): {len(risk_features)}")
    if risk_features:
        print(f"  Features: {risk_features}")
    
    # Step 3: Initialize agents
    print("\n[Step 3/6] Initializing improved agents...")
    
    agent1_config = agents_config['agent1_return_predictor']
    agent2_config = agents_config['agent2_confidence_risk']
    agent3_config = agents_config['agent3_trading_decision']
    
    agent1 = Agent1ReturnPredictor(agent1_config)
    agent2 = Agent2ConfidenceRisk(agent2_config)
    agent3 = Agent3TradingDecisionImproved(agent3_config)
    
    # Step 4: Create targets and split data
    print("\n[Step 4/6] Creating targets and splitting data...")
    
    # Agent 1 target: Forward returns
    target = agent1.create_target(df)
    df['Target'] = target
    
    # Remove rows with NaN in features or target
    feature_cols = signal_features
    valid_rows = df[feature_cols + ['Target']].notna().all(axis=1)
    df_clean = df[valid_rows].copy()
    
    print(f"Clean data: {len(df_clean)} rows")
    
    # Train/val/test split (60/20/20)
    n = len(df_clean)
    train_size = int(n * 0.6)
    val_size = int(n * 0.2)
    
    train_df = df_clean.iloc[:train_size]
    val_df = df_clean.iloc[train_size:train_size+val_size]
    test_df = df_clean.iloc[train_size+val_size:]
    
    print(f"Train: {len(train_df)} | Val: {len(val_df)} | Test: {len(test_df)}")
    
    # Prepare data for Agent 1
    X_train = train_df[feature_cols].values
    y_train = train_df['Target'].values
    
    X_val = val_df[feature_cols].values
    y_val = val_df['Target'].values
    
    X_test = test_df[feature_cols].values
    y_test = test_df['Target'].values
    
    # Step 5: Train agents
    print("\n[Step 5/6] Training agents...")
    
    # Train Agent 1 (return predictor)
    agent1.train(X_train, y_train, X_val, y_val)
    
    # Train Agent 2 (confidence/risk - rule-based)
    agent2.train(None, None)
    
    # Train Agent 3 (trading decisions - rule-based)
    agent3.train(None, None)
    
    # Step 6: Evaluate on test set
    print("\n[Step 6/6] Evaluating on test set...")
    
    # Agent 1 predictions
    agent1_results = agent1.predict(X_test)
    expected_returns = agent1_results['predictions']
    confidence = agent1_results['confidence']
    
    print(f"\nExpected Returns - Mean: {expected_returns.mean():.4f}%, Std: {expected_returns.std():.4f}%")
    print(f"Actual Returns - Mean: {y_test.mean():.4f}%, Std: {y_test.std():.4f}%")
    
    # Evaluate Agent 1
    agent1_eval = agent1.evaluate(X_test, y_test)
    print(f"\nAgent 1 Performance:")
    print(f"  R²: {agent1_eval['r2']:.4f}")
    print(f"  MAE: {agent1_eval['mae']:.4f}%")
    print(f"  RMSE: {agent1_eval['rmse']:.4f}%")
    print(f"  Direction Accuracy: {agent1_eval['direction_accuracy']:.2%}")
    
    # Agent 2 risk assessment (needs agent1 output and DataFrame input)
    if risk_features:
        agent2_input = test_df[risk_features]
    else:
        agent2_input = test_df[['Close', 'Daily_Return']]  # Minimal features for risk
    
    agent2_results = agent2.predict(agent2_input, agent1_results)
    risk_levels = agent2_results['risk_levels']  # Note: plural 'risk_levels'
    
    # Agent 3 trading decisions
    agent3_results = agent3.predict(expected_returns, confidence, risk_levels)
    decisions = agent3_results['decisions']
    position_sizes = agent3_results['position_sizes']
    
    print(f"\nTrading Decisions:")
    print(f"  Buy: {(decisions == 'buy').sum()} ({(decisions == 'buy').mean():.1%})")
    print(f"  Hold: {(decisions == 'hold').sum()} ({(decisions == 'hold').mean():.1%})")
    print(f"  Sell: {(decisions == 'sell').sum()} ({(decisions == 'sell').mean():.1%})")
    
    # Step 7: Save models
    print("\n[Step 7/7] Saving models...")
    model_dir = Path('models') / model_name
    model_dir.mkdir(parents=True, exist_ok=True)
    
    agent1.save(model_dir / 'agent1.pkl')
    agent2.save(model_dir / 'agent2.pkl')
    agent3.save(model_dir / 'agent3.pkl')
    
    # Save metadata
    metadata = {
        'model_name': model_name,
        'ticker': ticker,
        'start_date': start_date,
        'end_date': end_date,
        'train_size': len(train_df),
        'val_size': len(val_df),
        'test_size': len(test_df),
        'features_config': features_config_path,
        'agents_config': agents_config_path,
        'training_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'agent1_type': 'return_predictor',
        'agent1_r2': float(agent1_eval['r2']),
        'agent1_mae': float(agent1_eval['mae']),
        'agent1_direction_accuracy': float(agent1_eval['direction_accuracy']),
        'improvements': [
            'Predicts expected returns (regression)',
            'No volatility in signal features',
            'Kelly criterion position sizing',
            'Profit-optimized'
        ]
    }
    
    import json
    with open(model_dir / 'metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print(f"\n[OK] Model saved to {model_dir}")
    print("\n" + "="*80)
    print("TRAINING COMPLETE!")
    print("="*80)
    print(f"\nNext steps:")
    print(f"1. Validate: python validate_improved.py {model_name}")
    print(f"2. Compare with baseline")
    print("="*80)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train improved 3-agent system')
    parser.add_argument('--ticker', type=str, default='GOOGL', help='Stock ticker')
    parser.add_argument('--start-date', type=str, default='2021-01-01', help='Start date')
    parser.add_argument('--end-date', type=str, default='2025-12-31', help='End date')
    parser.add_argument('--model-name', type=str, default='improved_model', help='Model name')
    parser.add_argument('--features-config', type=str, default='config/features_improved.yaml', 
                       help='Features config file')
    parser.add_argument('--agents-config', type=str, default='config/agents_improved.yaml',
                       help='Agents config file')
    
    args = parser.parse_args()
    
    train_improved_system(
        ticker=args.ticker,
        start_date=args.start_date,
        end_date=args.end_date,
        model_name=args.model_name,
        features_config_path=args.features_config,
        agents_config_path=args.agents_config
    )
