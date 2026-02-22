"""
Agent 1 IMPROVED: Return Predictor (not classifier)
Predicts expected forward returns instead of direction buckets

Key improvements:
1. Regression instead of classification
2. No volatility features (Agent 2 handles risk)
3. Predicts E[return] not P(direction)
"""

import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge, LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
import joblib
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from src.agents.base_agent import BaseAgent


class Agent1ReturnPredictor(BaseAgent):
    """
    Agent 1 IMPROVED: Predicts forward returns
    """
    
    def __init__(self, config):
        super().__init__("Agent1_ReturnPredictor", config)
        self.model = None
        self.scaler = StandardScaler()
        self.model_type = self._select_model_type()
    
    def _select_model_type(self):
        """Select which model to use based on config"""
        models_config = self.config['models']
        
        if models_config.get('ridge_regression', {}).get('enabled', False):
            return 'ridge_regression'
        elif models_config.get('linear_regression', {}).get('enabled', False):
            return 'linear_regression'
        elif models_config.get('random_forest', {}).get('enabled', False):
            return 'random_forest'
        elif models_config.get('gradient_boosting', {}).get('enabled', False):
            return 'gradient_boosting'
        else:
            return 'ridge_regression'  # Default
    
    def _create_model(self):
        """Create model instance based on config"""
        models_config = self.config['models']
        
        if self.model_type == 'ridge_regression':
            params = models_config['ridge_regression']['params']
            return Ridge(**params)
        
        elif self.model_type == 'linear_regression':
            params = models_config['linear_regression']['params']
            return LinearRegression(**params)
        
        elif self.model_type == 'random_forest':
            params = models_config['random_forest']['params']
            return RandomForestRegressor(**params)
        
        elif self.model_type == 'gradient_boosting':
            params = models_config['gradient_boosting']['params']
            return GradientBoostingRegressor(**params)
    
    def create_target(self, df):
        """
        Create forward return target
        
        Returns:
            pandas Series with forward returns (%)
        """
        target_config = self.config['target']
        
        if target_config['method'] == 'forward_return':
            forward_periods = target_config['forward_periods']
            scale_by_vol = target_config.get('scale_by_volatility', False)
            
            # Calculate forward return
            forward_return = (df['Close'].shift(-forward_periods) - df['Close']) / df['Close'] * 100
            
            if scale_by_vol:
                # Risk-adjusted return target
                volatility = df['Daily_Return'].rolling(20).std()
                forward_return = forward_return / (volatility + 0.01)  # Avoid division by zero
            
            return forward_return
        
        else:
            raise ValueError(f"Unknown target method: {target_config['method']}")
    
    def train(self, X_train, y_train, X_val=None, y_val=None):
        """
        Train the return predictor
        """
        print(f"\n[Agent 1 IMPROVED] Training {self.model_type}...")
        print(f"[Agent 1] Predicting forward returns (regression, not classification)")
        
        # Remove any NaN from target
        valid_idx = ~np.isnan(y_train)
        X_train_clean = X_train[valid_idx]
        y_train_clean = y_train[valid_idx]
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train_clean)
        
        # Create and train model
        self.model = self._create_model()
        self.model.fit(X_train_scaled, y_train_clean)
        
        # Training metrics
        train_pred = self.model.predict(X_train_scaled)
        train_r2 = 1 - np.sum((y_train_clean - train_pred)**2) / np.sum((y_train_clean - y_train_clean.mean())**2)
        train_mae = np.mean(np.abs(y_train_clean - train_pred))
        
        print(f"Training R²: {train_r2:.4f}")
        print(f"Training MAE: {train_mae:.4f}%")
        
        # Validation metrics (if provided)
        if X_val is not None and y_val is not None:
            valid_idx_val = ~np.isnan(y_val)
            X_val_clean = X_val[valid_idx_val]
            y_val_clean = y_val[valid_idx_val]
            
            X_val_scaled = self.scaler.transform(X_val_clean)
            val_pred = self.model.predict(X_val_scaled)
            val_r2 = 1 - np.sum((y_val_clean - val_pred)**2) / np.sum((y_val_clean - y_val_clean.mean())**2)
            val_mae = np.mean(np.abs(y_val_clean - val_pred))
            
            print(f"Validation R²: {val_r2:.4f}")
            print(f"Validation MAE: {val_mae:.4f}%")
        
        self.is_trained = True
        print("[Agent 1 IMPROVED] Training complete!")
        print("[OK] Agent 1 now predicts EXPECTED RETURNS, not direction buckets")
    
    def predict(self, X):
        """
        Predict forward returns
        
        Returns:
            Dictionary with predictions and confidence
        """
        if not self.is_trained:
            raise RuntimeError("Agent must be trained before prediction")
        
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled)
        
        # For regression, "confidence" is the absolute predicted return
        confidence = np.abs(predictions)
        
        return {
            'predictions': predictions,  # Expected returns (%)
            'probabilities': None,  # N/A for regression
            'confidence': confidence  # Absolute magnitude of prediction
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
        print(f"[Agent 1 IMPROVED] Saved to {filepath}")
    
    def load(self, filepath):
        """Load model and scaler"""
        save_dict = joblib.load(filepath)
        
        self.model = save_dict['model']
        self.scaler = save_dict['scaler']
        self.model_type = save_dict['model_type']
        self.config = save_dict['config']
        self.is_trained = save_dict['is_trained']
        
        print(f"[Agent 1 IMPROVED] Loaded from {filepath}")
    
    def evaluate(self, X_test, y_test):
        """
        Evaluate model performance
        
        Returns:
            Dictionary with metrics
        """
        # Remove NaN
        valid_idx = ~np.isnan(y_test)
        X_test_clean = X_test[valid_idx]
        y_test_clean = y_test[valid_idx]
        
        X_test_scaled = self.scaler.transform(X_test_clean)
        predictions = self.model.predict(X_test_scaled)
        
        # Regression metrics
        r2 = 1 - np.sum((y_test_clean - predictions)**2) / np.sum((y_test_clean - y_test_clean.mean())**2)
        mae = np.mean(np.abs(y_test_clean - predictions))
        rmse = np.sqrt(np.mean((y_test_clean - predictions)**2))
        
        # Direction accuracy (for comparison)
        direction_correct = np.sum((predictions > 0) == (y_test_clean > 0))
        direction_accuracy = direction_correct / len(predictions)
        
        return {
            'r2': r2,
            'mae': mae,
            'rmse': rmse,
            'direction_accuracy': direction_accuracy,
            'predictions': predictions
        }
