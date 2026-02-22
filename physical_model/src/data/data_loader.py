"""
Data Loading Module
Downloads and caches stock data from Yahoo Finance
"""

import yfinance as yf
import pandas as pd
import os
from pathlib import Path
from datetime import datetime
import pickle


class DataLoader:
    def __init__(self, raw_data_dir="data/raw", processed_data_dir="data/processed"):
        self.raw_data_dir = Path(raw_data_dir)
        self.processed_data_dir = Path(processed_data_dir)
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)
    
    def download_stock_data(self, ticker, start_date, end_date, force_refresh=False):
        """
        Download stock data with caching
        
        Args:
            ticker: Stock ticker symbol
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            force_refresh: Force re-download even if cached
        
        Returns:
            pandas DataFrame with OHLCV data
        """
        cache_file = self.raw_data_dir / f"{ticker}_{start_date}_{end_date}.pkl"
        
        # Check cache
        if not force_refresh and cache_file.exists():
            print(f"Loading {ticker} from cache...")
            with open(cache_file, 'rb') as f:
                return pickle.load(f)
        
        # Download from Yahoo Finance
        print(f"Downloading {ticker} data from {start_date} to {end_date}...")
        df = yf.download(ticker, start=start_date, end=end_date, progress=False)
        
        if df.empty:
            raise ValueError(f"No data found for {ticker}")
        
        # Reset index to make Date a column
        df = df.reset_index()
        
        # Flatten MultiIndex columns if present (yfinance sometimes returns MultiIndex)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0] if col[1] == '' or col[1] == ticker else col[0] 
                         for col in df.columns]
        
        # Ensure standard column names
        expected_cols = ['Date', 'Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']
        for col in expected_cols:
            if col not in df.columns and col.replace(' ', '') in df.columns:
                df.rename(columns={col.replace(' ', ''): col}, inplace=True)
        
        # Add ticker column
        df['Ticker'] = ticker
        
        # Cache the data
        with open(cache_file, 'wb') as f:
            pickle.dump(df, f)
        
        print(f"Downloaded {len(df)} rows for {ticker}")
        return df
    
    def load_multiple_stocks(self, tickers, start_date, end_date, force_refresh=False):
        """
        Load data for multiple stocks
        
        Returns:
            Dictionary {ticker: dataframe}
        """
        stock_data = {}
        for ticker in tickers:
            try:
                stock_data[ticker] = self.download_stock_data(
                    ticker, start_date, end_date, force_refresh
                )
            except Exception as e:
                print(f"Error loading {ticker}: {e}")
                stock_data[ticker] = None
        
        return stock_data
    
    def load_from_config(self, stock_config, force_refresh=False):
        """
        Load stock data based on YAML config
        
        Args:
            stock_config: Dictionary from stocks.yaml
        
        Returns:
            Dictionary with training and validation data
        """
        result = {
            'training': {},
            'validation': {},
            'market': {}
        }
        
        # Load training stock
        training = stock_config['training_stock']
        result['training']['data'] = self.download_stock_data(
            training['ticker'],
            training['start_date'],
            training['end_date'],
            force_refresh
        )
        result['training']['config'] = training
        
        # Load validation stocks
        for category, stocks in stock_config['validation_stocks'].items():
            result['validation'][category] = []
            for stock_info in stocks:
                data = self.download_stock_data(
                    stock_info['ticker'],
                    training['start_date'],  # Use same date range
                    training['end_date'],
                    force_refresh
                )
                result['validation'][category].append({
                    'data': data,
                    'config': stock_info
                })
        
        # Load market data (VIX)
        result['market']['vix'] = self.download_stock_data(
            stock_config['market_data']['vix_ticker'],
            training['start_date'],
            training['end_date'],
            force_refresh
        )
        
        return result
    
    def get_tradeable_days(self, df, volume_ratio_col='Volume_Ratio'):
        """
        Get days that passed volume filters
        """
        if volume_ratio_col in df.columns:
            return df[df[volume_ratio_col] > 0.5]
        return df


if __name__ == "__main__":
    # Test the data loader
    loader = DataLoader()
    df = loader.download_stock_data("GOOGL", "2021-01-01", "2025-01-01")
    print(df.head())
    print(f"Loaded {len(df)} rows")
