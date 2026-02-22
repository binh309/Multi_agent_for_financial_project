"""
Feature Engineering Module
Flexible feature generation based on configuration
"""

import pandas as pd
import numpy as np
from typing import Dict, List


class FeatureEngineer:
    def __init__(self, feature_config):
        """
        Initialize with feature configuration from YAML
        
        Args:
            feature_config: Dictionary from features.yaml
        """
        self.config = feature_config
        self.feature_sets = feature_config['feature_sets']
        self.advanced_features = feature_config.get('advanced_features', {})
        self.filters = feature_config.get('data_filters', {})
    
    def engineer_features(self, df_stock, df_vix=None):
        """
        Generate all enabled features
        
        Args:
            df_stock: Stock OHLCV dataframe
            df_vix: VIX dataframe (optional)
        
        Returns:
            DataFrame with all features
        """
        df = df_stock.copy()
        
        # Calculate basic returns
        df['Daily_Return'] = (df['Close'] - df['Close'].shift(1)) / df['Close'].shift(1) * 100
        
        # Lagged features
        if self.feature_sets['lagged_features']['enabled']:
            df = self._add_lagged_features(df)
        
        # Moving averages
        if self.feature_sets['moving_averages']['enabled']:
            df = self._add_moving_averages(df)
        
        # Volatility features
        if self.feature_sets['volatility_features']['enabled']:
            df = self._add_volatility_features(df)
        
        # Volume features
        if self.feature_sets['volume_features']['enabled']:
            df = self._add_volume_features(df)
        
        # Price features
        if self.feature_sets['price_features']['enabled']:
            df = self._add_price_features(df)
        
        # Market fear (VIX)
        if self.feature_sets['market_fear']['enabled'] and df_vix is not None:
            df = self._add_market_fear(df, df_vix)
        
        # Advanced features (if enabled)
        if self.advanced_features.get('technical_indicators', {}).get('enabled', False):
            df = self._add_technical_indicators(df)
        
        # Apply filters
        df = self._apply_filters(df)
        
        return df
    
    def _add_lagged_features(self, df):
        """Add lagged features"""
        lags = self.feature_sets['lagged_features']['lags']
        columns = self.feature_sets['lagged_features']['columns']
        
        for col in columns:
            if col in df.columns or col == 'Return':
                source_col = 'Daily_Return' if col == 'Return' else col
                for lag in lags:
                    df[f'{col}_lag{lag}'] = df[source_col].shift(lag)
        
        return df
    
    def _add_moving_averages(self, df):
        """Add moving average features"""
        for ma_config in self.feature_sets['moving_averages']['windows']:
            name = ma_config['name']
            period = ma_config['period']
            column = ma_config['column']
            
            df[name] = df[column].rolling(window=period).mean()
        
        return df
    
    def _add_volatility_features(self, df):
        """Add volatility features"""
        for vol_config in self.feature_sets['volatility_features']['windows']:
            name = vol_config['name']
            period = vol_config['period']
            column = vol_config['column']
            
            df[name] = df[column].rolling(window=period).std()
        
        return df
    
    def _add_volume_features(self, df):
        """Add volume-based features"""
        for feat_config in self.feature_sets['volume_features']['features']:
            name = feat_config['name']
            formula = feat_config['formula']
            
            # Simple formula evaluation (can be extended)
            if name == 'Volume_Ratio' and 'Volume_MA20' in df.columns:
                # Ensure we're working with Series, not DataFrame
                volume = df['Volume'].squeeze() if hasattr(df['Volume'], 'squeeze') else df['Volume']
                volume_ma20 = df['Volume_MA20'].squeeze() if hasattr(df['Volume_MA20'], 'squeeze') else df['Volume_MA20']
                df[name] = volume / volume_ma20
        
        return df
    
    def _add_price_features(self, df):
        """Add price-based features"""
        for feat_config in self.feature_sets['price_features']['features']:
            name = feat_config['name']
            
            if name == 'Daily_Return':
                # Already calculated
                pass
            elif name == 'High_Low_Ratio':
                # Ensure we're working with Series
                high = df['High'].squeeze() if hasattr(df['High'], 'squeeze') else df['High']
                low = df['Low'].squeeze() if hasattr(df['Low'], 'squeeze') else df['Low']
                close = df['Close'].squeeze() if hasattr(df['Close'], 'squeeze') else df['Close']
                df[name] = (high - low) / close
        
        return df
    
    def _add_market_fear(self, df_stock, df_vix):
        """Add VIX (market fear) feature"""
        # Merge VIX data
        df_vix_clean = df_vix[['Date', 'Close']].copy()
        df_vix_clean.columns = ['Date', 'VIX']
        
        df = df_stock.merge(df_vix_clean, on='Date', how='left')
        df['VIX'] = df['VIX'].ffill()  # Forward fill missing values
        
        # Normalize VIX
        normalization = self.feature_sets['market_fear']['features'][0].get('normalization', 'divide_by_50')
        if normalization == 'divide_by_50':
            df['VIX'] = df['VIX'] / 50.0
        
        return df
    
    def _add_technical_indicators(self, df):
        """Add advanced technical indicators (RSI, MACD, Bollinger Bands)"""
        # RSI
        if 'RSI' in [f['name'] for f in self.advanced_features['technical_indicators']['features']]:
            period = 14
            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            df['RSI'] = 100 - (100 / (1 + rs))
        
        # MACD
        if 'MACD' in [f['name'] for f in self.advanced_features['technical_indicators']['features']]:
            exp1 = df['Close'].ewm(span=12, adjust=False).mean()
            exp2 = df['Close'].ewm(span=26, adjust=False).mean()
            df['MACD'] = exp1 - exp2
            df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        
        # Bollinger Bands
        if 'BB_upper' in [f['name'] for f in self.advanced_features['technical_indicators']['features']]:
            period = 20
            std = 2
            df['BB_middle'] = df['Close'].rolling(window=period).mean()
            bb_std = df['Close'].rolling(window=period).std()
            df['BB_upper'] = df['BB_middle'] + (bb_std * std)
            df['BB_lower'] = df['BB_middle'] - (bb_std * std)
        
        return df
    
    def _apply_filters(self, df):
        """Apply data filtering rules"""
        original_len = len(df)
        
        # Volume ratio filter
        if 'volume_ratio_min' in self.filters and 'Volume_Ratio' in df.columns:
            df = df[df['Volume_Ratio'] > self.filters['volume_ratio_min']]
        
        # Return filters
        if 'return_min' in self.filters and 'return_max' in self.filters:
            df = df[(df['Daily_Return'] >= self.filters['return_min']) & 
                   (df['Daily_Return'] <= self.filters['return_max'])]
        
        # Drop NaN
        if self.filters.get('dropna', True):
            df = df.dropna()
        
        print(f"Filtering: {original_len} rows -> {len(df)} rows (removed {original_len - len(df)})")
        
        return df
    
    def get_feature_names(self, df):
        """Get list of feature column names (excluding Date, OHLCV, etc.)"""
        exclude_cols = ['Date', 'Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume', 
                       'Ticker', 'Daily_Return', 'Target', 'Momentum_Target']
        return [col for col in df.columns if col not in exclude_cols]


if __name__ == "__main__":
    # Test feature engineering
    from data_loader import DataLoader
    
    loader = DataLoader()
    df_stock = loader.download_stock_data("GOOGL", "2021-01-01", "2025-01-01")
    df_vix = loader.download_stock_data("^VIX", "2021-01-01", "2025-01-01")
    
    # Load test config
    import yaml
    with open("../../config/features.yaml", 'r') as f:
        feature_config = yaml.safe_load(f)
    
    engineer = FeatureEngineer(feature_config)
    df_featured = engineer.engineer_features(df_stock, df_vix)
    
    print(f"Generated {len(df_featured.columns)} columns")
    print(engineer.get_feature_names(df_featured))
