"""
Agent 2: Confidence and Risk Scorer
Calculates confidence scores and risk levels
"""

import pandas as pd
import numpy as np
from .base_agent import BaseAgent


class Agent2ConfidenceRisk(BaseAgent):
    """
    Agent 2: Scores confidence and risk
    No training required - rule-based
    """
    
    def __init__(self, config):
        super().__init__("Agent2_ConfidenceRisk", config)
        self.confidence_config = config['confidence']
        self.risk_config = config['risk_scoring']
    
    def train(self, X_train, y_train, X_val=None, y_val=None):
        """No training needed for Agent 2"""
        self.is_trained = True
        print("[Agent 2] No training required (rule-based)")
    
    def predict(self, X, agent1_output):
        """
        Calculate confidence and risk scores
        
        Args:
            X: Feature dataframe (needs VIX, Volatility)
            agent1_output: Output from Agent 1 (predictions, probabilities)
        
        Returns:
            Dictionary with confidence and risk scores
        """
        # Confidence score from Agent 1 probabilities
        confidence_scores = agent1_output['confidence']
        
        # Risk scoring
        vix = X['VIX'] if 'VIX' in X.columns else 0
        volatility = X['Volatility_20'] if 'Volatility_20' in X.columns else 0
        
        # Normalize and combine
        vix_weight = self.risk_config['vix_weight']
        vol_weight = self.risk_config['volatility_weight']
        vix_norm = self.risk_config['vix_normalization']
        vol_norm = self.risk_config['volatility_normalization']
        
        if isinstance(vix, pd.Series):
            risk_scores = (vix / vix_norm) * vix_weight + (volatility / vol_norm) * vol_weight
        else:
            # When no volatility features, create array of zeros
            risk_scores = pd.Series([0.0] * len(X))
        
        # Classify risk level
        high_risk_threshold = self.risk_config['high_risk_threshold']
        
        if isinstance(risk_scores, pd.Series):
            risk_levels = risk_scores.apply(lambda x: "high" if x > high_risk_threshold else ("medium" if x > 0.5 else "low"))
        else:
            risk_levels = ["low"] * len(X)  # Default to low risk
        
        return {
            'confidence_scores': confidence_scores,
            'risk_scores': risk_scores,
            'risk_levels': np.array(risk_levels)  # Ensure it's an array
        }
    
    def save(self, filepath):
        """Save config (no model to save)"""
        import joblib
        from pathlib import Path
        
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        save_dict = {
            'config': self.config,
            'is_trained': self.is_trained
        }
        
        joblib.dump(save_dict, filepath)
        print(f"[Agent 2] Saved to {filepath}")
    
    def load(self, filepath):
        """Load config"""
        import joblib
        
        save_dict = joblib.load(filepath)
        self.config = save_dict['config']
        self.is_trained = save_dict['is_trained']
        
        print(f"[Agent 2] Loaded from {filepath}")


if __name__ == "__main__":
    import yaml
    
    with open("../../config/agents.yaml", 'r') as f:
        config = yaml.safe_load(f)
    
    agent2 = Agent2ConfidenceRisk(config['agent2_confidence_risk'])
    print(agent2)
