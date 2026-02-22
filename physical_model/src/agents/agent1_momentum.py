"""
Agent 1: Momentum Predictor
Predicts 3-class momentum (negative/neutral/positive)
"""

import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
import joblib
from pathlib import Path

from .base_agent import BaseAgent


class Agent1MomentumPredictor(BaseAgent):
    """
    Agent 1: Predicts momentum direction
    Supports multiple model types via config
    """
    
    def __init__(self, config):
        super().__init__("Agent1_MomentumPredictor", config)
        self.model = None
        self.scaler = StandardScaler()
        self.model_type = self._select_model_type()
    
    def _select_model_type(self):
        """Select which model to use based on config"""
        models_config = self.config['models']
        
        if models_config['logistic_regression']['enabled']:
            return 'logistic_regression'
        elif models_config['random_forest']['enabled']:
            return 'random_forest'
        elif models_config['neural_network']['enabled']:
            return 'neural_network'
        else:
            # Default to logistic regression
            return 'logistic_regression'
    
    def _create_model(self):
        """Create model instance based on config"""
        models_config = self.config['models']
        
        if self.model_type == 'logistic_regression':
            params = models_config['logistic_regression']['params']
            return LogisticRegression(**params)
        
        elif self.model_type == 'random_forest':
            params = models_config['random_forest']['params']
            return RandomForestClassifier(**params)
        
        elif self.model_type == 'neural_network':
            params = models_config['neural_network']['params']
            return MLPClassifier(**params)
    
    def create_target(self, df):
        """
        Create momentum target based on config
        
        Returns:
            pandas Series with class labels (0, 1, 2)
        """
        target_config = self.config['target']
        
        if target_config['method'] == 'price_momentum':
            lookback = target_config['lookback_periods']
            neg_threshold = target_config['thresholds']['negative']
            pos_threshold = target_config['thresholds']['positive']
            
            # Calculate momentum
            momentum = (df['Close'] - df['Close'].shift(lookback)) / df['Close'].shift(lookback) * 100
            
            # Classify
            def classify(m):
                if pd.isna(m):
                    return np.nan
                elif m < neg_threshold:
                    return 0  # Negative
                elif m > pos_threshold:
                    return 2  # Positive
                else:
                    return 1  # Neutral
            
            return momentum.apply(classify)
        
        else:
            raise ValueError(f"Unknown target method: {target_config['method']}")
    
    def train(self, X_train, y_train, X_val=None, y_val=None):
        """
        Train the momentum predictor
        
        Args:
            X_train: Training features (DataFrame or array)
            y_train: Training target (Series or array)
            X_val: Validation features (optional)
            y_val: Validation target (optional)
        """
        print(f"\n[Agent 1] Training {self.model_type}...")
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        
        # Create and train model
        self.model = self._create_model()
        self.model.fit(X_train_scaled, y_train)
        
        # Training accuracy
        train_pred = self.model.predict(X_train_scaled)
        train_acc = (train_pred == y_train).mean()
        print(f"Training accuracy: {train_acc:.2%}")
        
        # Validation accuracy (if provided)
        if X_val is not None and y_val is not None:
            X_val_scaled = self.scaler.transform(X_val)
            val_pred = self.model.predict(X_val_scaled)
            val_acc = (val_pred == y_val).mean()
            print(f"Validation accuracy: {val_acc:.2%}")
        
        self.is_trained = True
        print("[Agent 1] Training complete!")
    
    def predict(self, X):
        """
        Predict momentum class
        
        Returns:
            Dictionary with predictions and probabilities
        """
        if not self.is_trained:
            raise RuntimeError("Agent must be trained before prediction")
        
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled)
        probabilities = self.model.predict_proba(X_scaled)
        
        return {
            'predictions': predictions,
            'probabilities': probabilities,
            'confidence': probabilities.max(axis=1)
        }
    
    def save(self, filepath):
        """Save model and scaler"""
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        save_dict = {
            'model': self.model,
            'scaler': self.scaler,
            'model_type': self.model_type,
            'config': self.config,
            'is_trained': self.is_trained
        }
        
        joblib.dump(save_dict, filepath)
        print(f"[Agent 1] Saved to {filepath}")
    
    def load(self, filepath):
        """Load model and scaler"""
        save_dict = joblib.load(filepath)
        
        self.model = save_dict['model']
        self.scaler = save_dict['scaler']
        self.model_type = save_dict['model_type']
        self.config = save_dict['config']
        self.is_trained = save_dict['is_trained']
        
        print(f"[Agent 1] Loaded from {filepath}")
    
    def evaluate(self, X_test, y_test):
        """
        Evaluate model performance
        
        Returns:
            Dictionary with metrics
        """
        X_test_scaled = self.scaler.transform(X_test)
        predictions = self.model.predict(X_test_scaled)
        
        accuracy = (predictions == y_test).mean()
        
        # Per-class accuracy
        class_accuracy = {}
        for cls in [0, 1, 2]:
            mask = y_test == cls
            if mask.sum() > 0:
                class_accuracy[cls] = (predictions[mask] == y_test[mask]).mean()
        
        return {
            'accuracy': accuracy,
            'class_accuracy': class_accuracy,
            'predictions': predictions
        }


if __name__ == "__main__":
    # Test Agent 1
    import yaml
    
    with open("../../config/agents.yaml", 'r') as f:
        config = yaml.safe_load(f)
    
    agent1 = Agent1MomentumPredictor(config['agent1_momentum_predictor'])
    print(agent1)
    print(f"Selected model: {agent1.model_type}")
