"""
Base Agent Class
Abstract base for all trading agents
"""

from abc import ABC, abstractmethod
import pandas as pd


class BaseAgent(ABC):
    """
    Base class for all agents
    Makes it easy to add new agents
    """
    
    def __init__(self, name, config):
        self.name = name
        self.config = config
        self.is_trained = False
    
    @abstractmethod
    def train(self, X_train, y_train, X_val=None, y_val=None):
        """Train the agent"""
        pass
    
    @abstractmethod
    def predict(self, X):
        """Make predictions"""
        pass
    
    @abstractmethod
    def save(self, filepath):
        """Save agent to disk"""
        pass
    
    @abstractmethod
    def load(self, filepath):
        """Load agent from disk"""
        pass
    
    def get_config(self):
        """Return agent configuration"""
        return self.config
    
    def __repr__(self):
        return f"{self.__class__.__name__}(name='{self.name}')"
