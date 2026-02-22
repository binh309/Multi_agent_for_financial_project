"""
Experiment Script
Easy way to test different configurations
"""

import sys
import argparse
from pathlib import Path
import yaml
import copy

sys.path.append(str(Path(__file__).parent))

from train import train_system
from validate import validate_system


def run_experiment(experiment_name, modifications):
    """
    Run experiment with modified config
    
    Args:
        experiment_name: Name for this experiment
        modifications: Dictionary of config modifications
            Example: {
                'features': {'advanced_features.technical_indicators.enabled': True},
                'agents': {'agent1_momentum_predictor.models.random_forest.enabled': True}
            }
    """
    
    print("\n" + "="*70)
    print(f"EXPERIMENT: {experiment_name}")
    print("="*70 + "\n")
    
    # Create experiment directory
    exp_dir = Path('results') / 'experiments' / experiment_name
    exp_dir.mkdir(parents=True, exist_ok=True)
    
    # Apply modifications (if needed, we can modify config files)
    # For now, just print what we would modify
    print("Experiment modifications:")
    for config_file, mods in modifications.items():
        print(f"\n{config_file}:")
        for key, value in mods.items():
            print(f"  {key}: {value}")
    
    print("\n" + "-"*70 + "\n")
    
    # Train model
    print("Training model...")
    train_results = train_system(
        save_model=True,
        model_name=experiment_name
    )
    
    # Validate model
    print("\nValidating model...")
    model_path = Path('models') / experiment_name
    validation_results = validate_system(
        model_path=str(model_path),
        save_results=True
    )
    
    # Save experiment summary
    summary = {
        'experiment_name': experiment_name,
        'modifications': modifications,
        'train_accuracy': float(train_results['test_metrics']['accuracy']),
        'validation_pass_rate': validation_results['pass_rate'],
        'validation_passed': validation_results['validation_passed']
    }
    
    import json
    with open(exp_dir / 'experiment_summary.json', 'w') as f:
        json.dump(summary, f, indent=2)
    
    print("\n" + "="*70)
    print(f"EXPERIMENT COMPLETE: {experiment_name}")
    print(f"Train Accuracy: {summary['train_accuracy']:.2%}")
    print(f"Validation Pass Rate: {summary['validation_pass_rate']:.1%}")
    print(f"Status: {'✅ PASSED' if summary['validation_passed'] else '❌ FAILED'}")
    print("="*70 + "\n")
    
    return summary


# Pre-defined experiments
EXPERIMENTS = {
    'baseline': {
        'description': 'Baseline with current config',
        'modifications': {}
    },
    
    'with_technical_indicators': {
        'description': 'Add RSI, MACD, Bollinger Bands',
        'modifications': {
            'features': {
                'advanced_features.technical_indicators.enabled': True
            }
        }
    },
    
    'random_forest': {
        'description': 'Use Random Forest instead of Logistic Regression',
        'modifications': {
            'agents': {
                'agent1_momentum_predictor.models.logistic_regression.enabled': False,
                'agent1_momentum_predictor.models.random_forest.enabled': True
            }
        }
    },
    
    'conservative_strategy': {
        'description': 'Use conservative trading strategy',
        'modifications': {
            'agents': {
                'agent3_trading_decision.strategies.aggressive.enabled': False,
                'agent3_trading_decision.strategies.conservative.enabled': True
            }
        }
    },
    
    'more_stocks': {
        'description': 'Validate on more tech stocks',
        'modifications': {
            'stocks': {
                'validation_stocks.tech_similar': ['AAPL', 'MSFT', 'NVDA', 'TSLA', 'META', 'AMZN']
            }
        }
    }
}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Run experiments')
    parser.add_argument('--list', action='store_true', help='List available experiments')
    parser.add_argument('--run', type=str, help='Run specific experiment by name')
    parser.add_argument('--run-all', action='store_true', help='Run all experiments')
    
    args = parser.parse_args()
    
    if args.list:
        print("\nAvailable Experiments:")
        print("-" * 70)
        for name, exp in EXPERIMENTS.items():
            print(f"\n{name}:")
            print(f"  {exp['description']}")
    
    elif args.run:
        if args.run in EXPERIMENTS:
            exp = EXPERIMENTS[args.run]
            run_experiment(args.run, exp['modifications'])
        else:
            print(f"Error: Unknown experiment '{args.run}'")
            print("Use --list to see available experiments")
    
    elif args.run_all:
        results = []
        for name, exp in EXPERIMENTS.items():
            result = run_experiment(name, exp['modifications'])
            results.append(result)
        
        # Print summary table
        print("\n" + "="*70)
        print("ALL EXPERIMENTS SUMMARY")
        print("="*70)
        for result in results:
            print(f"\n{result['experiment_name']}:")
            print(f"  Train Accuracy: {result['train_accuracy']:.2%}")
            print(f"  Validation Pass Rate: {result['validation_pass_rate']:.1%}")
            print(f"  Status: {'✅ PASSED' if result['validation_passed'] else '❌ FAILED'}")
        print("="*70 + "\n")
    
    else:
        parser.print_help()
