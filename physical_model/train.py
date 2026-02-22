"""
Training Script
Train the agent system on a stock
"""

import sys
import argparse
from pathlib import Path
import yaml
import pandas as pd
import numpy as np
from datetime import datetime

# Add src to path
sys.path.append(str(Path(__file__).parent))

from src.data.data_loader import DataLoader
from src.features.feature_engineering import FeatureEngineer
from src.agents import AgentSystem


def train_system(
    ticker=None,
    start_date=None,
    end_date=None,
    save_model=True,
    model_name=None
):
    """
    Train the complete agent system
    
    Args:
        ticker: Stock ticker (default from config)
        start_date: Start date (default from config)
        end_date: End date (default from config)
        save_model: Whether to save trained model
        model_name: Name for saved model (default: ticker_timestamp)
    """
    
    print("\n" + "="*70)
    print("TRAINING AGENT SYSTEM")
    print("="*70 + "\n")
    
    # Load configurations
    print("Loading configurations...")
    with open('config/stocks.yaml', 'r') as f:
        stock_config = yaml.safe_load(f)
    
    with open('config/features.yaml', 'r') as f:
        feature_config = yaml.safe_load(f)
    
    with open('config/agents.yaml', 'r') as f:
        agent_config = yaml.safe_load(f)
    
    # Use config defaults if not provided
    if ticker is None:
        ticker = stock_config['training_stock']['ticker']
    if start_date is None:
        start_date = stock_config['training_stock']['start_date']
    if end_date is None:
        end_date = stock_config['training_stock']['end_date']
    
    print(f"Training on: {ticker}")
    print(f"Period: {start_date} to {end_date}\n")
    
    # Step 1: Load data
    print("Step 1: Loading data...")
    loader = DataLoader()
    df_stock = loader.download_stock_data(ticker, start_date, end_date)
    df_vix = loader.download_stock_data(
        stock_config['market_data']['vix_ticker'], 
        start_date, 
        end_date
    )
    print(f"Loaded {len(df_stock)} rows for {ticker}")
    
    # Step 2: Engineer features
    print("\nStep 2: Engineering features...")
    engineer = FeatureEngineer(feature_config)
    df_featured = engineer.engineer_features(df_stock, df_vix)
    print(f"Generated {len(df_featured.columns)} columns")
    print(f"Clean data: {len(df_featured)} rows")
    
    # Step 3: Create target
    print("\nStep 3: Creating target variable...")
    agent_system = AgentSystem(agent_config)
    df_featured['Target'] = agent_system.agent1.create_target(df_featured)
    df_featured = df_featured.dropna(subset=['Target'])
    print(f"Target distribution:")
    print(df_featured['Target'].value_counts().sort_index())
    
    # Step 4: Split data
    print("\nStep 4: Splitting data...")
    train_config = agent_config['training']
    test_size = train_config['test_size']
    val_size = train_config['val_size']
    
    # Time-based split
    n = len(df_featured)
    train_end = int(n * (1 - test_size - val_size))
    val_end = int(n * (1 - test_size))
    
    df_train = df_featured.iloc[:train_end]
    df_val = df_featured.iloc[train_end:val_end]
    df_test = df_featured.iloc[val_end:]
    
    print(f"Train: {len(df_train)} rows")
    print(f"Validation: {len(df_val)} rows")
    print(f"Test: {len(df_test)} rows")
    
    # Get feature columns
    feature_cols = engineer.get_feature_names(df_featured)
    print(f"\nUsing {len(feature_cols)} features")
    
    # Prepare data
    X_train = df_train[feature_cols]
    y_train = df_train['Target']
    X_val = df_val[feature_cols]
    y_val = df_val['Target']
    X_test = df_test[feature_cols]
    y_test = df_test['Target']
    
    # Step 5: Train agents
    print("\nStep 5: Training agents...")
    agent_system.train(X_train, y_train, X_val, y_val)
    
    # Step 6: Evaluate on test set
    print("\nStep 6: Evaluating on test set...")
    test_metrics = agent_system.agent1.evaluate(X_test, y_test)
    print(f"Test accuracy: {test_metrics['accuracy']:.2%}")
    print(f"Class accuracies: {test_metrics['class_accuracy']}")
    
    # Step 7: Save model
    if save_model:
        if model_name is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            model_name = f"{ticker}_{timestamp}"
        
        save_dir = Path('models') / model_name
        save_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\nStep 7: Saving model to {save_dir}...")
        agent_system.save(save_dir)
        
        # Save metadata
        metadata = {
            'ticker': ticker,
            'start_date': start_date,
            'end_date': end_date,
            'train_size': len(df_train),
            'test_accuracy': float(test_metrics['accuracy']),
            'timestamp': datetime.now().isoformat(),
            'feature_count': len(feature_cols),
            'model_type': agent_system.agent1.model_type
        }
        
        import json
        with open(save_dir / 'metadata.json', 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"Model saved successfully!")
    
    print("\n" + "="*70)
    print("TRAINING COMPLETE")
    print("="*70 + "\n")
    
    return {
        'agent_system': agent_system,
        'test_metrics': test_metrics,
        'model_name': model_name if save_model else None
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Train the agent system')
    parser.add_argument('--ticker', type=str, help='Stock ticker to train on')
    parser.add_argument('--start-date', type=str, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, help='End date (YYYY-MM-DD)')
    parser.add_argument('--no-save', action='store_true', help='Do not save model')
    parser.add_argument('--model-name', type=str, help='Name for saved model')
    
    args = parser.parse_args()
    
    train_system(
        ticker=args.ticker,
        start_date=args.start_date,
        end_date=args.end_date,
        save_model=not args.no_save,
        model_name=args.model_name
    )
