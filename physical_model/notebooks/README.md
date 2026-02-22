# Getting Started Notebook

This notebooks folder is for your Jupyter notebooks to:
- Explore data
- Visualize results
- Prototype new features
- Analyze model performance

## Quick Start

1. Install Jupyter: `pip install jupyter`
2. Start notebook: `jupyter notebook`
3. Create a new notebook in this folder

## Example Notebooks to Create

### 1. Data Exploration
- Load stock data
- Visualize price movements
- Analyze volume patterns
- Check for outliers

### 2. Feature Analysis
- Plot feature correlations
- Check feature importance
- Visualize feature distributions
- Test new feature ideas

### 3. Model Analysis
- Load trained models
- Analyze predictions
- Plot confusion matrices
- Visualize decision boundaries

### 4. Backtesting Analysis
- Plot equity curves
- Analyze drawdowns
- Compare strategies
- Visualize trade signals

## Example Code Snippets

### Load and Plot Stock Data
```python
import sys
sys.path.append('..')

from src.data.data_loader import DataLoader
import matplotlib.pyplot as plt

loader = DataLoader()
df = loader.download_stock_data('GOOGL', '2021-01-01', '2025-01-01')

plt.figure(figsize=(12, 6))
plt.plot(df['Date'], df['Close'])
plt.title('GOOGL Stock Price')
plt.xlabel('Date')
plt.ylabel('Close Price')
plt.show()
```

### Analyze Features
```python
from src.features.feature_engineering import FeatureEngineer
import yaml

with open('../config/features.yaml') as f:
    config = yaml.safe_load(f)

engineer = FeatureEngineer(config)
df_featured = engineer.engineer_features(df_stock, df_vix)

# Check correlations
import seaborn as sns
feature_cols = engineer.get_feature_names(df_featured)
corr = df_featured[feature_cols].corr()

plt.figure(figsize=(15, 12))
sns.heatmap(corr, cmap='coolwarm', center=0)
plt.title('Feature Correlations')
plt.show()
```

### Load and Test Model
```python
from src.agents import AgentSystem
import yaml

with open('../config/agents.yaml') as f:
    config = yaml.safe_load(f)

system = AgentSystem(config)
system.load('../models/your_model_name')

# Make predictions
predictions = system.predict(X_test)
print(predictions['agent1']['predictions'])
```

Happy exploring! 📊
