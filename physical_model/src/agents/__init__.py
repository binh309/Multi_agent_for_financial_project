"""
Agent System
Orchestrates all agents working together
"""

from .agent1_momentum import Agent1MomentumPredictor
from .agent2_confidence import Agent2ConfidenceRisk
from .agent3_trading import Agent3TradingDecision


class AgentSystem:
    """
    Complete 3-agent system
    Easy to extend with more agents
    """
    
    def __init__(self, agent_config):
        """
        Initialize all agents from config
        
        Args:
            agent_config: Dictionary from agents.yaml
        """
        self.config = agent_config
        
        # Initialize agents
        self.agent1 = Agent1MomentumPredictor(
            agent_config['agent1_momentum_predictor']
        )
        self.agent2 = Agent2ConfidenceRisk(
            agent_config['agent2_confidence_risk']
        )
        self.agent3 = Agent3TradingDecision(
            agent_config['agent3_trading_decision']
        )
        
        self.agents = [self.agent1, self.agent2, self.agent3]
    
    def train(self, X_train, y_train, X_val=None, y_val=None):
        """Train all agents"""
        print("\n" + "="*60)
        print("TRAINING AGENT SYSTEM")
        print("="*60)
        
        # Agent 1 needs training
        self.agent1.train(X_train, y_train, X_val, y_val)
        
        # Agent 2 and 3 are rule-based
        self.agent2.train(None, None)
        self.agent3.train(None, None)
        
        print("="*60)
        print("ALL AGENTS READY")
        print("="*60 + "\n")
    
    def predict(self, X):
        """
        Run full prediction pipeline through all agents
        
        Args:
            X: Feature dataframe
        
        Returns:
            Dictionary with all agent outputs
        """
        # Agent 1: Momentum prediction
        agent1_output = self.agent1.predict(X)
        
        # Agent 2: Confidence and risk scoring
        agent2_output = self.agent2.predict(X, agent1_output)
        
        # Agent 3: Trading decisions
        agent3_output = self.agent3.predict(agent1_output, agent2_output)
        
        # Combine all outputs
        return {
            'agent1': agent1_output,
            'agent2': agent2_output,
            'agent3': agent3_output,
            'final_signals': agent3_output['signals'],
            'final_position_sizes': agent3_output['position_sizes']
        }
    
    def save(self, directory):
        """Save all agents"""
        from pathlib import Path
        
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        
        self.agent1.save(directory / "agent1_momentum.pkl")
        self.agent2.save(directory / "agent2_confidence.pkl")
        self.agent3.save(directory / "agent3_trading.pkl")
        
        print(f"\n[Agent System] All agents saved to {directory}")
    
    def load(self, directory):
        """Load all agents"""
        from pathlib import Path
        
        directory = Path(directory)
        
        self.agent1.load(directory / "agent1_momentum.pkl")
        self.agent2.load(directory / "agent2_confidence.pkl")
        self.agent3.load(directory / "agent3_trading.pkl")
        
        print(f"\n[Agent System] All agents loaded from {directory}")
    
    def get_summary(self):
        """Get system summary"""
        summary = {
            'agent1': {
                'name': self.agent1.name,
                'model_type': self.agent1.model_type,
                'trained': self.agent1.is_trained
            },
            'agent2': {
                'name': self.agent2.name,
                'trained': self.agent2.is_trained
            },
            'agent3': {
                'name': self.agent3.name,
                'strategy': self.agent3.active_strategy[0],
                'trained': self.agent3.is_trained
            }
        }
        return summary


if __name__ == "__main__":
    import yaml
    
    with open("../../config/agents.yaml", 'r') as f:
        config = yaml.safe_load(f)
    
    system = AgentSystem(config)
    print(system.get_summary())
