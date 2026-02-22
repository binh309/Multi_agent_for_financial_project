# System Architecture and Flow

## 📊 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AI TRADING SYSTEM                        │
│                   3-Agent Architecture                       │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│   AGENT 1    │   │   AGENT 2    │   │   AGENT 3    │
│  Momentum    │──▶│ Confidence   │──▶│   Trading    │
│  Predictor   │   │   & Risk     │   │  Decisions   │
│              │   │   Scorer     │   │              │
│  ML Model    │   │  Rule-based  │   │  Rule-based  │
│  85% acc.    │   │              │   │              │
└──────────────┘   └──────────────┘   └──────────────┘
        │                   │                   │
        │                   │                   │
        └───────────────────┴───────────────────┘
                            │
                            ▼
                    ┌──────────────┐
                    │  BACKTESTER  │
                    │  Validation  │
                    └──────────────┘
```

## 🔄 Data Flow

```
1. DATA LOADING
   ├─ Yahoo Finance API
   ├─ Cache to data/raw/
   └─ Output: OHLCV + VIX

2. FEATURE ENGINEERING
   ├─ Lagged features (5-day history)
   ├─ Moving averages (MA_5, MA_10, MA_20)
   ├─ Volatility metrics
   ├─ Volume ratios
   └─ Output: 39 features

3. AGENT SYSTEM
   ├─ Agent 1: Predict momentum (0/1/2)
   │   └─ Output: Class prediction + Probabilities
   │
   ├─ Agent 2: Score confidence and risk
   │   └─ Output: Confidence score + Risk level
   │
   └─ Agent 3: Make trading decision
       └─ Output: BUY/SELL/HOLD + Position size

4. BACKTESTING
   ├─ Simulate trades with transaction costs
   ├─ Calculate returns and metrics
   └─ Output: Performance report

5. VALIDATION
   ├─ Test on multiple stocks
   ├─ Test on multiple years
   ├─ Apply pass/fail criteria
   └─ Output: Validation report
```

## 🎯 Agent 1: Momentum Predictor

```
INPUT (39 features)
  │
  ├─ Price features (Close_lag1-5, High_lag1-5, Low_lag1-5)
  ├─ Volume features (Volume_lag1-5, Volume_Ratio)
  ├─ Return features (Return_lag1-5)
  ├─ Moving averages (MA_5, MA_10, MA_20)
  ├─ Volatility (Volatility_5, Volatility_20)
  └─ Market fear (VIX)
  │
  ▼
┌─────────────────────────────────────┐
│   LOGISTIC REGRESSION MODEL         │
│   (or Random Forest / Neural Net)   │
│                                     │
│   Training: GOOGL 2021-2025         │
│   Accuracy: 85.16%                  │
└─────────────────────────────────────┘
  │
  ▼
OUTPUT
  ├─ Class 0: Negative momentum (< -2%)
  ├─ Class 1: Neutral momentum (-2% to +2%)
  ├─ Class 2: Positive momentum (> +2%)
  └─ Probabilities: [P(0), P(1), P(2)]
```

## 🎯 Agent 2: Confidence & Risk Scorer

```
INPUT
  ├─ Agent 1 probabilities
  ├─ VIX (market fear index)
  └─ Volatility_20
  │
  ▼
┌─────────────────────────────────────┐
│   CONFIDENCE SCORE                  │
│   = max(P(0), P(1), P(2))          │
│                                     │
│   RISK SCORE                        │
│   = (VIX/50) * 0.5 +               │
│     (Volatility/5) * 0.5           │
└─────────────────────────────────────┘
  │
  ▼
OUTPUT
  ├─ Confidence: 0.0 to 1.0
  └─ Risk Level: "High" or "Normal"
```

## 🎯 Agent 3: Trading Decision Engine

```
INPUT
  ├─ Agent 1 prediction (0/1/2)
  ├─ Agent 2 confidence score
  └─ Agent 2 risk level
  │
  ▼
┌─────────────────────────────────────────────────┐
│   DECISION RULES (Aggressive Strategy)          │
│                                                 │
│   IF risk == "High":                            │
│       → HOLD                                    │
│                                                 │
│   IF prediction == 2 AND confidence ≥ 0.60:     │
│       → BUY                                     │
│       → Position Size = confidence              │
│                                                 │
│   IF prediction == 0 AND confidence ≥ 0.70:     │
│       → SELL                                    │
│                                                 │
│   ELSE:                                         │
│       → HOLD                                    │
└─────────────────────────────────────────────────┘
  │
  ▼
OUTPUT
  ├─ Signal: BUY/SELL/HOLD
  └─ Position Size: 0.0 to 1.0
```

## 🔄 Training Workflow

```
START
  │
  ▼
Load Config Files
  │
  ▼
Download Stock Data (GOOGL) + VIX
  │
  ▼
Engineer 39 Features
  │
  ▼
Create Momentum Target (3 classes)
  │
  ▼
Split Data (70% train, 10% val, 20% test)
  │
  ▼
Train Agent 1 (Logistic Regression)
  │
  ├─ Fit on training data
  ├─ Validate on validation set
  └─ Evaluate on test set (85.16% accuracy)
  │
  ▼
Initialize Agent 2 (rule-based, no training)
  │
  ▼
Initialize Agent 3 (rule-based, no training)
  │
  ▼
Save All Agents + Metadata
  │
  ▼
END (Model ready for validation)
```

## 🔄 Validation Workflow

```
START
  │
  ▼
Load Trained Model
  │
  ▼
Load Validation Config (stocks + years)
  │
  ▼
For Each Stock:
  │
  ├─ Download stock data
  ├─ Engineer same 39 features
  └─ Split by year
  │
  ▼
For Each Stock-Year Combination:
  │
  ├─ Run Agent System predictions
  ├─ Backtest with transaction costs
  ├─ Compare to Buy & Hold benchmark
  ├─ Calculate gap (Agent - B&H)
  └─ Apply pass/fail criteria
  │
  ▼
Calculate Overall Pass Rate
  │
  ├─ Total tests run
  ├─ Tests passed
  └─ Pass rate (must be ≥ 77%)
  │
  ▼
Generate Validation Report
  │
  ▼
END (Validation complete)
```

## 📋 Configuration Hierarchy

```
CONFIG FILES
  │
  ├─ stocks.yaml
  │   ├─ Training stock (GOOGL)
  │   ├─ Validation stocks
  │   │   ├─ Tech similar (AAPL, MSFT, NVDA...)
  │   │   └─ Defensive (JNJ, PG, KO...)
  │   └─ Validation years (2022, 2023, 2024)
  │
  ├─ features.yaml
  │   ├─ Lagged features (enabled)
  │   ├─ Moving averages (enabled)
  │   ├─ Volatility features (enabled)
  │   ├─ Volume features (enabled)
  │   └─ Technical indicators (optional)
  │
  ├─ agents.yaml
  │   ├─ Agent 1 config
  │   │   ├─ Model type (Logistic/RF/NN)
  │   │   └─ Target definition
  │   ├─ Agent 2 config
  │   │   └─ Risk scoring weights
  │   └─ Agent 3 config
  │       └─ Strategy (Aggressive/Conservative)
  │
  └─ backtesting.yaml
      ├─ Initial capital ($10,000)
      ├─ Transaction cost (0.1%)
      └─ Validation criteria
          ├─ Bull market threshold (-35%)
          ├─ Bear market threshold (+5%)
          └─ Required pass rate (77%)
```

## 🎯 Extensibility Points

```
EASY TO EXTEND
  │
  ├─ 1. NEW STOCKS
  │   └─ Edit config/stocks.yaml
  │
  ├─ 2. NEW FEATURES
  │   └─ Edit config/features.yaml
  │
  ├─ 3. NEW MODELS
  │   └─ Edit config/agents.yaml
  │
  ├─ 4. NEW STRATEGIES
  │   └─ Edit config/agents.yaml
  │
  └─ 5. NEW AGENTS
      ├─ Create src/agents/agent4_*.py
      ├─ Inherit from BaseAgent
      ├─ Implement 4 methods
      └─ Add to AgentSystem
```

## 📊 File Dependencies

```
train.py
  ├─ uses → config/stocks.yaml
  ├─ uses → config/features.yaml
  ├─ uses → config/agents.yaml
  ├─ imports → src/data/data_loader.py
  ├─ imports → src/features/feature_engineering.py
  └─ imports → src/agents/__init__.py

validate.py
  ├─ uses → config/stocks.yaml
  ├─ uses → config/features.yaml
  ├─ uses → config/agents.yaml
  ├─ uses → config/backtesting.yaml
  ├─ imports → src/data/data_loader.py
  ├─ imports → src/features/feature_engineering.py
  ├─ imports → src/agents/__init__.py
  └─ imports → src/backtesting/backtester.py

experiment.py
  ├─ calls → train.py
  └─ calls → validate.py
```

## 🔄 Typical Development Cycle

```
1. HYPOTHESIS
   "Adding RSI will improve accuracy"
   │
   ▼
2. MODIFY CONFIG
   config/features.yaml:
   advanced_features.technical_indicators.enabled: true
   │
   ▼
3. TRAIN
   python train.py --model-name with_rsi
   │
   ▼
4. VALIDATE
   python validate.py models/with_rsi
   │
   ▼
5. ANALYZE
   Check results/ folder
   Compare with baseline
   │
   ▼
6. DECIDE
   Keep if better, otherwise revert config
```

This architecture makes it easy to:
- ✅ Test hypotheses quickly
- ✅ Add new components without breaking existing ones
- ✅ Scale to more stocks/features/agents
- ✅ Maintain clean separation of concerns
