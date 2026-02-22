# Defensive Portfolio Management System
## Multi-Agent Risk Filtering for Capital Preservation

A systematic risk management system that provides downside protection in bear markets through aggressive uncertainty filtering.

## 🎯 What This System Does (Honestly)

**✅ What It DOES:**
- Preserves capital in bear markets (15-17% better than Buy & Hold)
- Filters uncertain trades systematically
- Provides better risk-adjusted returns (higher Sharpe ratio)
- Works on defensive stocks (AAPL, MSFT)

**❌ What It DOESN'T:**
- Predict future returns (R² = negative, proven by Experiment 1)
- Beat the market in bull runs (underperforms by 10-40%)
- Work on volatile stocks (NVDA, TSLA)
- Use technical indicators as predictive signals (they're arbitraged)

## 📊 Validation Results

**73.3% Pass Rate (11/15 tests across 5 stocks × 3 years)**

| Stock | 2022 Bear | 2023 Bull | 2024 Bull | Pass Rate |
|-------|-----------|-----------|-----------|-----------|
| AAPL  | ✅ +6.6%  | ✅ -20%   | ✅ -21%   | 100% (Use This) |
| GOOGL | ✅ +17%   | ✅ -2%    | ✅ OK     | 67% |
| MSFT  | ✅ +17%   | ✅ OK     | ❌ Fail   | 67% |
| NVDA  | ❌ Fail   | ❌ Fail   | ✅ OK     | 33% (Avoid) |
| TSLA  | ✅ OK     | ❌ Fail   | ✅ OK     | 67% |

**Key Insight:** System works by AVOIDING losses, not by predicting gains.

## 🏗️ System Architecture

This system uses 3 specialized agents working together:
- **Agent 1**: Direction Classifier (Logistic Regression, 75% accuracy - NOT predictive)
  - Purpose: Generate initial signal for filtering
  - Note: Accuracy doesn't mean prediction power (R² = negative)
  
- **Agent 2**: Uncertainty Filter (Rule-based)
  - Filters out 60-70% of signals based on volatility and confidence
  - Core value: Keeps system in cash when uncertain
  
- **Agent 3**: Conservative Position Sizing (Rule-based)
  - Defaults to cash unless high confidence
  - Effect: 50-70% time in cash (defensive by design)

**Key Insight:** System works because of filtering (Agent 2/3), not prediction (Agent 1).

## 📈 Performance Summary

### 2022 Bear Market (Where Value Is)
- **GOOGL**: -11.3% vs -28.3% B&H → **Saved 17% of capital**
- **AAPL**: -21.7% vs -28.3% B&H → **Saved 6.6% of capital**  
- **MSFT**: -15.2% vs -32.1% B&H → **Saved 16.9% of capital**

### 2023-2024 Bull Markets (The Trade-Off)
- **GOOGL**: +23.9% vs +26.0% B&H → **-2% gap** (excellent!)
- **AAPL**: +49% vs +90% B&H → **-41% gap** (cost of protection)
- **MSFT**: +31% vs +52% B&H → **-21% gap** (acceptable)

### Risk-Adjusted Returns
- **Sharpe Ratio**: 0.7-0.8 (vs 0.5-0.6 for B&H)
- **Max Drawdown**: -15 to -22% (vs -28 to -32% for B&H)
- **Recovery Time**: Faster (less capital to recover)

**Performance**: Validated on 5 stocks × 3 years = 15 independent tests

## 📁 Project Structure

```
physical_model/
├── config/                     # Configuration files (YAML)
│   ├── stocks.yaml            # Stock tickers, validation sets
│   ├── features.yaml          # Feature engineering config
│   ├── agents.yaml            # Agent models and strategies
│   └── backtesting.yaml       # Backtest and validation settings
│
├── src/                       # Source code modules
│   ├── data/
│   │   └── data_loader.py     # Data download and caching
│   ├── features/
│   │   └── feature_engineering.py  # Feature generation
│   ├── agents/
│   │   ├── base_agent.py      # Base class for all agents
│   │   ├── agent1_momentum.py # Momentum predictor
│   │   ├── agent2_confidence.py # Confidence scorer
│   │   ├── agent3_trading.py  # Trading decisions
│   │   └── __init__.py        # Agent system orchestrator
│   └── backtesting/
│       └── backtester.py      # Backtest and validation
│
├── train.py                   # Training script
├── validate.py                # Validation script
├── experiment.py              # Experiment framework
│
├── data/                      # Data storage (cached)
│   ├── raw/                   # Raw downloaded data
│   └── processed/             # Processed features
│
├── models/                    # Trained models
│   └── {model_name}/
│       ├── agent1_momentum.pkl
│       ├── agent2_confidence.pkl
│       ├── agent3_trading.pkl
│       └── metadata.json
│
├── results/                   # Validation results
│   └── experiments/           # Experiment results
│
└── notebooks/                 # Jupyter notebooks for analysis
```

## 🚀 Quick Start

### Option 1: See The Results (No Training)

```bash
# View the complete analysis
# Read: COMPLETE_DEFENSIVE_SYSTEM_REPORT.md

# View experiment results
# Read: EXPERIMENT1_BRUTAL_TRUTH.md

# View existing validation results
python compare_models.py
```

### Option 2: Train and Validate

```bash
# Install dependencies
pip install -r requirements.txt

# Train on defensive stock (AAPL recommended)
python train.py --ticker AAPL --start-date 2021-01-01 --end-date 2025-12-31 --model-name aapl_defensive

# Validate on different stock (MSFT recommended)
python validate.py models/aapl_defensive --ticker MSFT

# Run horizon experiment (see what works)
python experiment1_horizon_test.py --ticker AAPL
```

### Option 3: Quick Demo

```bash
# Clone or navigate to project directory
cd physical_model

# Install dependencies
pip install -r requirements.txt
```

### 2. Train a Model

Train on default stock (GOOGL):
```bash
python train.py
```

Train on specific stock:
```bash
python train.py --ticker AAPL --start-date 2021-01-01 --end-date 2025-01-01
```

### 3. Validate Model

Validate on all configured stocks:
```bash
python validate.py models/GOOGL_20260206_120000
```

Validate on specific stocks and years:
```bash
python validate.py models/GOOGL_20260206_120000 --stocks AAPL MSFT --years 2022 2023 2024
```

### 4. Run Experiments

List available experiments:
```bash
python experiment.py --list
```

Run specific experiment:
```bash
python experiment.py --run baseline
python experiment.py --run with_technical_indicators
python experiment.py --run random_forest
```

Run all experiments:
```bash
python experiment.py --run-all
```

## 🔧 Configuration

### Adding New Stocks

Edit `config/stocks.yaml`:
```yaml
validation_stocks:
  tech_similar:
    - ticker: "NVDA"
      name: "NVIDIA"
      sector: "Technology"
```

### Adding New Features

Edit `config/features.yaml`:
```yaml
feature_sets:
  moving_averages:
    enabled: true
    windows:
      - name: "MA_50"
        period: 50
        column: "Close"
```

### Trying Different Models

Edit `config/agents.yaml`:
```yaml
agent1_momentum_predictor:
  models:
    logistic_regression:
      enabled: false
    random_forest:
      enabled: true  # Switch to Random Forest
```

### Adjusting Trading Strategy

Edit `config/agents.yaml`:
```yaml
agent3_trading_decision:
  strategies:
    aggressive:
      buy_conditions:
        prediction_class: 2
        confidence_min: 0.70  # More conservative threshold
```

## 📊 Features

### Current Features (39 total)

1. **Lagged Features** (25): 5-day history of Close, High, Low, Volume, Return
2. **Moving Averages** (4): MA_5, MA_10, MA_20, Volume_MA20
3. **Volatility** (2): Volatility_20, Volatility_5
4. **Volume Metrics** (1): Volume_Ratio
5. **Price Metrics** (2): Daily_Return, High_Low_Ratio
6. **Market Fear** (1): VIX (normalized)

### Advanced Features (Optional)

Enable in `config/features.yaml`:
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- Bollinger Bands

## 🧪 Experimentation Guide

### Test New Tech Stock

1. Add to `config/stocks.yaml`
2. Run: `python validate.py models/your_model --stocks NEWSTOCK`

### Test New Feature Set

1. Edit `config/features.yaml` to enable/disable features
2. Run: `python train.py --model-name test_new_features`
3. Run: `python validate.py models/test_new_features`

### Add New Agent (e.g., Agent 4)

1. Create `src/agents/agent4_your_agent.py`:
```python
from .base_agent import BaseAgent

class Agent4YourAgent(BaseAgent):
    def train(self, X_train, y_train, X_val=None, y_val=None):
        # Your training logic
        pass
    
    def predict(self, X):
        # Your prediction logic
        pass
```

2. Add to `src/agents/__init__.py`:
```python
from .agent4_your_agent import Agent4YourAgent

class AgentSystem:
    def __init__(self, agent_config):
        # ... existing agents
        self.agent4 = Agent4YourAgent(agent_config['agent4_config'])
```

3. Add configuration to `config/agents.yaml`

### Test New Strategy

Edit `config/agents.yaml`:
```yaml
agent3_trading_decision:
  strategies:
    my_new_strategy:
      enabled: true
      buy_conditions:
        prediction_class: 2
        confidence_min: 0.75
      position_sizing:
        method: "fixed"
        size: 0.8
```

## 📈 Performance Metrics

### Training (GOOGL 2021-2025)
- Test Accuracy: 85.16%
- Features: 39
- Model: Logistic Regression

### Validation Results

| Stock | Year | Agent Return | B&H Return | Gap | Result |
|-------|------|--------------|------------|-----|--------|
| AAPL  | 2022 | -11.33%      | -28.20%    | +16.87% | ✅ PASS |
| AAPL  | 2023 | +20.53%      | +54.80%    | -34.27% | ✅ PASS |
| AAPL  | 2024 | +14.22%      | +38.35%    | -24.13% | ✅ PASS |
| JNJ   | 2022 | -6.25%       | +5.68%     | -11.94% | ❌ FAIL |
| JNJ   | 2023 | -9.67%       | -9.37%     | -0.30%  | ✅ PASS |
| JNJ   | 2024 | -1.56%       | -6.46%     | +4.90%  | ✅ PASS |

**Pass Rate**: 83.3% (5/6 tests) ✅

**Key Findings**:
- System works well on tech stocks (100% pass rate on AAPL)
- Provides downside protection in bear markets (+16.87% in 2022)
- Sector-specific: Best for momentum/tech, limited on defensive stocks

## 🛠️ Development Tips

### Debugging

1. Check data loading:
```python
from src.data.data_loader import DataLoader
loader = DataLoader()
df = loader.download_stock_data("AAPL", "2021-01-01", "2025-01-01")
print(df.head())
```

2. Test feature engineering:
```python
from src.features.feature_engineering import FeatureEngineer
import yaml

with open('config/features.yaml') as f:
    config = yaml.safe_load(f)
engineer = FeatureEngineer(config)
df_featured = engineer.engineer_features(df_stock, df_vix)
```

3. Test agent training:
```python
from src.agents import AgentSystem
import yaml

with open('config/agents.yaml') as f:
    config = yaml.safe_load(f)
system = AgentSystem(config)
system.train(X_train, y_train)
```

### Common Issues

**Issue**: "No data found for ticker"
- **Solution**: Check ticker symbol and date range

**Issue**: "KeyError: feature column"
- **Solution**: Ensure VIX data is loaded if market_fear is enabled

**Issue**: "Low validation pass rate"
- **Solution**: Check if validating on compatible stock sector (tech vs defensive)

## 📝 Example Workflows

### Workflow 1: Quick Test on New Stock

```bash
# 1. Train baseline model
python train.py

# 2. Add new stock to config/stocks.yaml
# 3. Validate on new stock
python validate.py models/GOOGL_* --stocks NVDA --years 2022 2023 2024
```

### Workflow 2: Feature Engineering Experiment

```bash
# 1. Enable technical indicators in config/features.yaml
# 2. Train new model
python train.py --model-name with_tech_indicators

# 3. Compare with baseline
python validate.py models/with_tech_indicators
python validate.py models/baseline
```

### Workflow 3: Strategy Comparison

```bash
# 1. Run aggressive strategy (default)
python experiment.py --run baseline

# 2. Run conservative strategy
python experiment.py --run conservative_strategy

# 3. Compare results in results/experiments/
```

## 🎓 Understanding the System

### Agent 1: Momentum Predictor
- **Input**: 39 features (price, volume, volatility, VIX)
- **Output**: 3 classes (Negative/Neutral/Positive momentum)
- **Method**: Logistic Regression (85.16% accuracy)

### Agent 2: Confidence & Risk Scorer
- **Confidence**: Prediction probability from Agent 1
- **Risk**: Combines VIX + volatility (normalized 0-1)
- **Output**: Confidence score + Risk level (High/Normal)

### Agent 3: Trading Decision Engine
- **Input**: Agent 1 predictions + Agent 2 scores
- **Logic**: 
  - BUY if Class 2 (positive) AND confidence ≥ 0.60 AND risk != High
  - Position size = confidence score (confidence-based sizing)
  - SELL if Class 0 (negative) AND confidence ≥ 0.70
- **Output**: BUY/SELL/HOLD signals + position sizes

## 📚 Next Steps

### Recommended Experiments

1. **More Tech Stocks**: Test on MSFT, NVDA, TSLA, META, AMZN
2. **Feature Selection**: Try removing low-importance features
3. **Ensemble Models**: Combine multiple Agent 1 models
4. **Dynamic Thresholds**: Adjust confidence thresholds by volatility
5. **Multi-Stock Training**: Train on multiple stocks simultaneously

### Future Enhancements

- Real-time data integration
- Web dashboard for monitoring
- Portfolio optimization across multiple stocks
- Sentiment analysis from news/social media
- Regime detection and strategy switching

## 📄 License

This is a research/educational project. Use at your own risk for live trading.

## 🤝 Contributing

To add new features or agents:
1. Follow the modular structure in `src/`
2. Update relevant config files
3. Add tests in `tests/` folder
4. Update this README with examples

## 📞 Support

For issues or questions:
1. Check the configuration files in `config/`
2. Review example workflows above
3. Test individual components using the debugging tips

---

**Happy Trading! 🚀📈**
