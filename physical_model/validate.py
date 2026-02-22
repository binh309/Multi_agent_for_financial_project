"""
Validation Script
Validate trained model on multiple stocks and years
"""

import sys
import argparse
from pathlib import Path
import yaml
import pandas as pd
import numpy as np
import json

# Add src to path
sys.path.append(str(Path(__file__).parent))

from src.data.data_loader import DataLoader
from src.features.feature_engineering import FeatureEngineer
from src.agents import AgentSystem
from src.backtesting.backtester import Backtester, ValidationFramework


def validate_system(
    model_path,
    stocks=None,
    years=None,
    save_results=True
):
    """
    Validate trained model on multiple stocks and years
    
    Args:
        model_path: Path to saved model directory
        stocks: List of stock tickers to validate on (default from config)
        years: List of years to validate on (default from config)
        save_results: Whether to save validation results
    """
    
    print("\n" + "="*70)
    print("VALIDATION FRAMEWORK")
    print("="*70 + "\n")
    
    # Load configurations
    print("Loading configurations...")
    with open('config/stocks.yaml', 'r') as f:
        stock_config = yaml.safe_load(f)
    
    with open('config/features.yaml', 'r') as f:
        feature_config = yaml.safe_load(f)
    
    with open('config/agents.yaml', 'r') as f:
        agent_config = yaml.safe_load(f)
    
    with open('config/backtesting.yaml', 'r') as f:
        backtest_config = yaml.safe_load(f)
    
    # Use config defaults if not provided
    if years is None:
        years = stock_config['validation_years']
    
    if stocks is None:
        # Use all validation stocks from config
        stocks = []
        for category, stock_list in stock_config['validation_stocks'].items():
            stocks.extend([s['ticker'] for s in stock_list])
    
    print(f"Validation stocks: {stocks}")
    print(f"Validation years: {years}\n")
    
    # Load trained model
    print(f"Loading model from {model_path}...")
    agent_system = AgentSystem(agent_config)
    agent_system.load(model_path)
    print("Model loaded successfully!\n")
    
    # Load model metadata
    metadata_path = Path(model_path) / 'metadata.json'
    if metadata_path.exists():
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)
        print(f"Model trained on: {metadata['ticker']}")
        print(f"Test accuracy: {metadata['test_accuracy']:.2%}\n")
    
    # Initialize components
    loader = DataLoader()
    engineer = FeatureEngineer(feature_config)
    validator = ValidationFramework(backtest_config)
    
    # Get date range from config
    start_date = stock_config['training_stock']['start_date']
    end_date = stock_config['training_stock']['end_date']
    
    # Load data for all stocks
    print("Loading stock data...")
    stock_data = {}
    df_vix = loader.download_stock_data(
        stock_config['market_data']['vix_ticker'],
        start_date,
        end_date
    )
    
    for ticker in stocks:
        print(f"Loading {ticker}...")
        df_stock = loader.download_stock_data(ticker, start_date, end_date)
        
        # Engineer features
        df_featured = engineer.engineer_features(df_stock, df_vix)
        
        # Create target
        df_featured['Target'] = agent_system.agent1.create_target(df_featured)
        df_featured = df_featured.dropna()
        
        # Split by year
        stock_data[ticker] = {}
        for year in years:
            df_year = df_featured[df_featured['Date'].dt.year == year]
            if len(df_year) > 0:
                stock_data[ticker][year] = df_year
                print(f"  {year}: {len(df_year)} rows")
    
    print()
    
    # Run validation
    print("Running validation...")
    report = validator.validate_multiple_stocks(stock_data, agent_system, years)
    
    # Print report
    validator.print_report(report)
    
    # Save results
    if save_results:
        results_dir = Path('results')
        results_dir.mkdir(exist_ok=True)
        
        # Save detailed results
        df_results = pd.DataFrame(report['results'])
        
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = results_dir / f"validation_{timestamp}.csv"
        df_results.to_csv(results_file, index=False)
        
        # Save summary
        summary = {
            'model_path': str(model_path),
            'validation_date': datetime.now().isoformat(),
            'stocks': stocks,
            'years': years,
            'total_tests': report['total_tests'],
            'passed_tests': report['passed_tests'],
            'pass_rate': report['pass_rate'],
            'validation_passed': report['validation_passed']
        }
        
        summary_file = results_dir / f"validation_summary_{timestamp}.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"Results saved to {results_file}")
        print(f"Summary saved to {summary_file}\n")
    
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Validate trained model')
    parser.add_argument('model_path', type=str, help='Path to saved model directory')
    parser.add_argument('--stocks', type=str, nargs='+', help='Stock tickers to validate on')
    parser.add_argument('--years', type=int, nargs='+', help='Years to validate on')
    parser.add_argument('--no-save', action='store_true', help='Do not save results')
    
    args = parser.parse_args()
    
    validate_system(
        model_path=args.model_path,
        stocks=args.stocks,
        years=args.years,
        save_results=not args.no_save
    )
