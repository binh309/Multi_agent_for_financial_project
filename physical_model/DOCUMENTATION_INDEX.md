# 📚 Documentation Index

Welcome to the AI Trading System documentation! This index will help you find the right document for your needs.

---

## 🎯 New User? Start Here!

### 1️⃣ First Time Setup
**Read:** [GETTING_STARTED.md](GETTING_STARTED.md)
- Installation instructions
- Quick start command
- Your first validation run
- Common use cases

**Time:** 10 minutes

---

## 📖 Main Documentation

### Core Documentation

#### [README.md](README.md) - Complete User Guide
**When to read:** When you want comprehensive information
- Full project overview
- All features explained
- Configuration guide
- Example workflows
- Performance metrics
- Troubleshooting

**Time:** 30 minutes

#### [ARCHITECTURE.md](ARCHITECTURE.md) - System Design
**When to read:** When you want to understand how it works
- System architecture diagrams
- Data flow visualization
- Agent interaction patterns
- Extensibility points
- File dependencies

**Time:** 20 minutes

#### [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - What Was Built
**When to read:** When you want to see what's included
- Complete file inventory
- Key capabilities
- What you can do now
- Development workflow

**Time:** 15 minutes

#### [COMPLETION_REPORT.md](COMPLETION_REPORT.md) - Final Summary
**When to read:** When you want the complete picture
- All files created (29 total)
- Performance metrics
- Success criteria
- Achievement summary

**Time:** 10 minutes

---

## 🔧 Technical Reference

### Configuration Files

#### [config/stocks.yaml](config/stocks.yaml)
Add new stocks, configure validation sets
```yaml
validation_stocks:
  tech_similar:
    - ticker: "YOUR_STOCK"
```

#### [config/features.yaml](config/features.yaml)
Enable/disable features, adjust parameters
```yaml
feature_sets:
  moving_averages:
    enabled: true
```

#### [config/agents.yaml](config/agents.yaml)
Switch models, change strategies
```yaml
agent1_momentum_predictor:
  models:
    random_forest:
      enabled: true
```

#### [config/backtesting.yaml](config/backtesting.yaml)
Validation criteria, performance metrics
```yaml
backtesting:
  initial_capital: 10000
```

---

## 🐍 Source Code Documentation

### Data Module
- **[src/data/data_loader.py](src/data/data_loader.py)** - Download & cache stock data
  - `DataLoader` class
  - Automatic caching
  - Multiple stock support

### Features Module
- **[src/features/feature_engineering.py](src/features/feature_engineering.py)** - Generate features
  - `FeatureEngineer` class
  - 39 base features
  - Optional advanced features

### Agents Module
- **[src/agents/base_agent.py](src/agents/base_agent.py)** - Base class for agents
- **[src/agents/agent1_momentum.py](src/agents/agent1_momentum.py)** - Momentum predictor
- **[src/agents/agent2_confidence.py](src/agents/agent2_confidence.py)** - Confidence scorer
- **[src/agents/agent3_trading.py](src/agents/agent3_trading.py)** - Trading decisions
- **[src/agents/__init__.py](src/agents/__init__.py)** - Agent system orchestrator

### Backtesting Module
- **[src/backtesting/backtester.py](src/backtesting/backtester.py)** - Backtest & validate
  - `Backtester` class
  - `ValidationFramework` class
  - Performance metrics

---

## 🚀 Scripts & Commands

### Main Scripts

#### [train.py](train.py)
Train the agent system
```bash
python train.py --ticker GOOGL --model-name my_model
```

#### [validate.py](validate.py)
Validate on multiple stocks
```bash
python validate.py models/my_model --stocks AAPL MSFT
```

#### [experiment.py](experiment.py)
Run pre-built experiments
```bash
python experiment.py --list
python experiment.py --run baseline
```

#### [quickstart.py](quickstart.py)
One-command demo
```bash
python quickstart.py
```

---

## 🧪 Testing

### Unit Tests
- **[tests/test_data_loader.py](tests/test_data_loader.py)** - Data loader tests
  - Test initialization
  - Test data download
  - Test caching

Run tests:
```bash
cd tests
python test_data_loader.py
```

---

## 📓 Notebooks

### [notebooks/README.md](notebooks/README.md)
Guide for using Jupyter notebooks
- Data exploration examples
- Feature analysis code
- Model testing snippets
- Visualization examples

---

## 📋 Quick Reference Guides

### For Different Use Cases

#### "I want to test a new stock"
1. Read: [GETTING_STARTED.md](GETTING_STARTED.md) → Scenario 1
2. Edit: [config/stocks.yaml](config/stocks.yaml)
3. Run: `python validate.py models/your_model --stocks NEWSTOCK`

#### "I want to add a new feature"
1. Read: [GETTING_STARTED.md](GETTING_STARTED.md) → Scenario 2
2. Edit: [config/features.yaml](config/features.yaml)
3. Run: `python train.py --model-name with_new_features`

#### "I want to understand the system"
1. Read: [ARCHITECTURE.md](ARCHITECTURE.md)
2. Review: [src/agents/__init__.py](src/agents/__init__.py)
3. Study: Configuration files in [config/](config/)

#### "I want to add a new agent"
1. Read: [GETTING_STARTED.md](GETTING_STARTED.md) → Scenario 4
2. Study: [src/agents/base_agent.py](src/agents/base_agent.py)
3. Create: Your agent class
4. Integrate: Add to [src/agents/__init__.py](src/agents/__init__.py)

#### "I want to compare strategies"
1. Read: [GETTING_STARTED.md](GETTING_STARTED.md) → Scenario 3
2. Run: `python experiment.py --list`
3. Execute: `python experiment.py --run baseline`

---

## 🗂️ File Organization

### By Purpose

**Configuration** (4 files)
- stocks.yaml, features.yaml, agents.yaml, backtesting.yaml

**Core Code** (12 files)
- data/, features/, agents/, backtesting/ modules

**Execution** (4 files)
- train.py, validate.py, experiment.py, quickstart.py

**Documentation** (6+ files)
- README.md, GETTING_STARTED.md, ARCHITECTURE.md, etc.

**Testing** (1+ files)
- tests/test_*.py

---

## 📊 Reading Paths

### Path 1: Quick Start User (30 min)
1. [GETTING_STARTED.md](GETTING_STARTED.md) - 10 min
2. Run `python quickstart.py` - 5 min
3. [README.md](README.md) - Quick Start section - 5 min
4. Try editing [config/stocks.yaml](config/stocks.yaml) - 10 min

### Path 2: Developer (2 hours)
1. [GETTING_STARTED.md](GETTING_STARTED.md) - 10 min
2. [ARCHITECTURE.md](ARCHITECTURE.md) - 20 min
3. [README.md](README.md) - Complete read - 30 min
4. Review source code in [src/](src/) - 60 min

### Path 3: Researcher (1 hour)
1. [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 15 min
2. [README.md](README.md) - Performance section - 10 min
3. [ARCHITECTURE.md](ARCHITECTURE.md) - Agent design - 15 min
4. [config/agents.yaml](config/agents.yaml) - 10 min
5. Experiment with [experiment.py](experiment.py) - 10 min

---

## 🎓 Learning Resources

### Beginner Level
- [GETTING_STARTED.md](GETTING_STARTED.md) ⭐ Start here!
- [quickstart.py](quickstart.py) - Run this first
- [README.md](README.md) - Quick Start section

### Intermediate Level
- [README.md](README.md) - Full guide
- Configuration files in [config/](config/)
- [experiment.py](experiment.py) - Pre-built experiments

### Advanced Level
- [ARCHITECTURE.md](ARCHITECTURE.md) - System design
- Source code in [src/](src/)
- [notebooks/README.md](notebooks/README.md) - Analysis

---

## 🔍 Find Information By Topic

### Topics Index

**Installation & Setup**
→ [GETTING_STARTED.md](GETTING_STARTED.md) - Quick Start section

**System Architecture**
→ [ARCHITECTURE.md](ARCHITECTURE.md) - All diagrams

**Adding Stocks**
→ [README.md](README.md) - Configuration section
→ [config/stocks.yaml](config/stocks.yaml)

**Adding Features**
→ [README.md](README.md) - Features section
→ [config/features.yaml](config/features.yaml)

**Training Models**
→ [README.md](README.md) - Quick Start section
→ [train.py](train.py)

**Validation**
→ [README.md](README.md) - Experimentation Guide
→ [validate.py](validate.py)

**Performance Metrics**
→ [README.md](README.md) - Performance Metrics section
→ [COMPLETION_REPORT.md](COMPLETION_REPORT.md)

**Troubleshooting**
→ [README.md](README.md) - Troubleshooting section
→ [GETTING_STARTED.md](GETTING_STARTED.md) - Common Issues

**Extending System**
→ [GETTING_STARTED.md](GETTING_STARTED.md) - Scenario 4
→ [src/agents/base_agent.py](src/agents/base_agent.py)

---

## 🆘 Need Help?

1. **Check this index** for the right document
2. **Read [GETTING_STARTED.md](GETTING_STARTED.md)** for quick answers
3. **Review [README.md](README.md)** for comprehensive info
4. **Study [ARCHITECTURE.md](ARCHITECTURE.md)** for design details

---

## ✅ Documentation Checklist

Before starting:
- [ ] Read [GETTING_STARTED.md](GETTING_STARTED.md)
- [ ] Run `python quickstart.py`
- [ ] Review [config/](config/) files

For development:
- [ ] Understand [ARCHITECTURE.md](ARCHITECTURE.md)
- [ ] Study [src/agents/](src/agents/) code
- [ ] Review [README.md](README.md) examples

For production:
- [ ] Read all configuration files
- [ ] Test with [validate.py](validate.py)
- [ ] Review performance in [COMPLETION_REPORT.md](COMPLETION_REPORT.md)

---

**Happy Learning & Building! 📚🚀**

*Last Updated: February 6, 2026*
