"""
Agent 3: Trading Decision Engine
Makes final buy/sell/hold decisions based on Agent 1 and Agent 2 outputs
"""

import pandas as pd
import numpy as np
from .base_agent import BaseAgent


class Agent3TradingDecision(BaseAgent):
    """
    Agent 3: Makes trading decisions
    No training required - rule-based
    """
    
    def __init__(self, config):
        super().__init__("Agent3_TradingDecision", config)
        self.strategies = config['strategies']
        self.active_strategy = self._get_active_strategy()
    
    def _get_active_strategy(self):
        """Find which strategy is enabled"""
        for strategy_name, strategy_config in self.strategies.items():
            if strategy_config['enabled']:
                return strategy_name, strategy_config
        
        # Default to aggressive
        return 'aggressive', self.strategies['aggressive']
    
    def train(self, X_train, y_train, X_val=None, y_val=None):
        """No training needed for Agent 3"""
        self.is_trained = True
        strategy_name, _ = self.active_strategy
        print(f"[Agent 3] No training required (rule-based)")
        print(f"[Agent 3] Using strategy: {strategy_name}")
    
    def predict(self, agent1_output, agent2_output):
        """
        Make trading decisions
        
        Args:
            agent1_output: Output from Agent 1
            agent2_output: Output from Agent 2
        
        Returns:
            Dictionary with signals and position sizes
        """
        strategy_name, strategy = self.active_strategy
        
        predictions = agent1_output['predictions']
        confidence = agent2_output['confidence_scores']
        risk_levels = agent2_output['risk_levels']
        
        # Initialize outputs
        signals = []
        position_sizes = []
        
        # Buy conditions
        buy_class = strategy['buy_conditions']['prediction_class']
        buy_conf_min = strategy['buy_conditions']['confidence_min']
        
        # Sell conditions
        sell_class = strategy['sell_conditions']['prediction_class']
        sell_conf_min = strategy['sell_conditions']['confidence_min']
        
        # Position sizing
        sizing_method = strategy['position_sizing']['method']
        skip_high_risk = strategy.get('skip_high_risk', True)
        
        # Convert to arrays for consistent indexing
        if isinstance(predictions, (np.ndarray, pd.Series)):
            predictions = np.array(predictions)
        if isinstance(confidence, (np.ndarray, pd.Series)):
            confidence = np.array(confidence)
        if isinstance(risk_levels, (np.ndarray, pd.Series)):
            risk_levels = np.array(risk_levels)
        
        # Process each prediction
        n_samples = len(predictions)
        for i in range(n_samples):
            pred = predictions[i]
            conf = confidence[i] if isinstance(confidence, np.ndarray) else confidence
            risk = risk_levels[i] if isinstance(risk_levels, np.ndarray) else risk_levels
            
            # Skip high risk
            if skip_high_risk and risk == "High":
                signals.append('HOLD')
                position_sizes.append(0.0)
                continue
            
            # Buy signal
            if pred == buy_class and conf >= buy_conf_min:
                signals.append('BUY')
                
                # Position sizing
                if sizing_method == 'confidence_based':
                    position_sizes.append(conf)
                elif sizing_method == 'fixed':
                    position_sizes.append(strategy['position_sizing']['size'])
                else:
                    position_sizes.append(1.0)
            
            # Sell signal
            elif pred == sell_class and conf >= sell_conf_min:
                signals.append('SELL')
                position_sizes.append(0.0)
            
            # Hold
            else:
                signals.append('HOLD')
                position_sizes.append(0.0)
        
        return {
            'signals': np.array(signals),
            'position_sizes': np.array(position_sizes),
            'strategy': strategy_name
        }
    
    def save(self, filepath):
        """Save config"""
        import joblib
        from pathlib import Path
        
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        save_dict = {
            'config': self.config,
            'active_strategy': self.active_strategy,
            'is_trained': self.is_trained
        }
        
        joblib.dump(save_dict, filepath)
        print(f"[Agent 3] Saved to {filepath}")
    
    def load(self, filepath):
        """Load config"""
        import joblib
        
        save_dict = joblib.load(filepath)
        self.config = save_dict['config']
        self.active_strategy = save_dict['active_strategy']
        self.is_trained = save_dict['is_trained']
        
        print(f"[Agent 3] Loaded from {filepath}")


if __name__ == "__main__":
    import yaml
    
    with open("../../config/agents.yaml", 'r') as f:
        config = yaml.safe_load(f)
    
    agent3 = Agent3TradingDecision(config['agent3_trading_decision'])
    print(agent3)
    print(f"Active strategy: {agent3.active_strategy[0]}")
