"""
Agent 3 IMPROVED: Trading Decision Engine for Return Predictions

Key improvements:
1. Works with continuous expected returns (not classes)
2. Kelly criterion position sizing
3. Risk-adjusted decision making
"""

import pandas as pd
import numpy as np
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from src.agents.base_agent import BaseAgent


class Agent3TradingDecisionImproved(BaseAgent):
    """
    Agent 3 IMPROVED: Makes trading decisions based on expected returns and risk
    """
    
    def __init__(self, config):
        super().__init__("Agent3_TradingDecision", config)
        self.strategies = config.get('strategies', {})
    
    def train(self, X_train, y_train, X_val=None, y_val=None):
        """No training needed for rule-based agent"""
        self.is_trained = True
        print("[Agent 3 IMPROVED] Initialized (rule-based, no training required)")
        print("[OK] Agent 3 now uses expected returns + Kelly criterion")
    
    def predict(self, expected_returns, confidence, risk_levels):
        """
        Make trading decisions based on expected returns and risk
        
        Args:
            expected_returns: Array of predicted returns from Agent 1 (%)
            confidence: Array of confidence scores from Agent 1
            risk_levels: Array of risk levels from Agent 2
        
        Returns:
            Dictionary with decisions and position sizes
        """
        # Convert to numpy arrays
        expected_returns = np.array(expected_returns)
        confidence = np.array(confidence)
        risk_levels = np.array(risk_levels)
        
        n_samples = len(expected_returns)
        decisions = []
        position_sizes = []
        reasons = []
        
        for i in range(n_samples):
            exp_return = expected_returns[i]
            conf = confidence[i]
            risk = risk_levels[i]
            
            # Get strategy based on risk
            if risk == 'low':
                strategy = self.strategies['aggressive']
            elif risk == 'medium':
                strategy = self.strategies['moderate']
            else:  # high risk
                strategy = self.strategies['conservative']
            
            # Extract conditions
            buy_cond = strategy['buy_conditions']
            sell_cond = strategy['sell_conditions']
            sizing = strategy['position_sizing']
            
            # Decision logic based on expected returns
            if exp_return >= buy_cond['expected_return_min'] and conf >= buy_cond.get('confidence_min', 0):
                decision = 'buy'
                reason = f"Expected return {exp_return:.2f}% >= {buy_cond['expected_return_min']}%"
                
                # Position sizing
                if sizing['method'] == 'kelly_criterion':
                    # Kelly criterion: f = (p*b - q) / b
                    # Simplified: size = expected_return / variance
                    # Use risk as proxy for variance
                    risk_multiplier = {'low': 0.5, 'medium': 1.0, 'high': 2.0}[risk]
                    kelly_size = abs(exp_return) / (risk_multiplier * 10)  # Normalize
                    kelly_size = np.clip(kelly_size, 0.1, 1.0)  # Between 10% and 100%
                    
                    # Apply max position from config
                    max_pos = sizing.get('max_size', 1.0)
                    min_pos = sizing.get('min_size', 0.0)
                    position_size = np.clip(kelly_size, min_pos, max_pos)
                
                elif sizing['method'] == 'confidence_based':
                    base_size = sizing['base_position']
                    max_size = sizing['max_position']
                    position_size = base_size + (max_size - base_size) * (conf / conf.max() if conf.max() > 0 else 0)
                
                else:
                    position_size = sizing.get('base_position', 0.5)
            
            elif exp_return <= sell_cond['expected_return_max'] or conf < sell_cond.get('confidence_min', 0):
                decision = 'sell'
                reason = f"Expected return {exp_return:.2f}% <= {sell_cond['expected_return_max']}% or low confidence"
                position_size = 0.0
            
            else:
                decision = 'hold'
                reason = f"Expected return {exp_return:.2f}% in neutral zone"
                position_size = 0.0
            
            decisions.append(decision)
            position_sizes.append(position_size)
            reasons.append(reason)
        
        return {
            'decisions': np.array(decisions),
            'position_sizes': np.array(position_sizes),
            'reasons': reasons
        }
    
    def save(self, filepath):
        """Save configuration"""
        import joblib
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        save_dict = {
            'config': self.config,
            'is_trained': self.is_trained
        }
        
        joblib.dump(save_dict, filepath)
        print(f"[Agent 3 IMPROVED] Saved to {filepath}")
    
    def load(self, filepath):
        """Load configuration"""
        import joblib
        save_dict = joblib.load(filepath)
        
        self.config = save_dict['config']
        self.is_trained = save_dict['is_trained']
        self.strategies = self.config.get('strategies', {})
        
        print(f"[Agent 3 IMPROVED] Loaded from {filepath}")
    
    def evaluate(self, X_test, y_test):
        """Not applicable for rule-based agent"""
        return {'status': 'rule_based_agent'}
