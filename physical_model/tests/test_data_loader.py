"""
Unit Tests for Data Loader
Example test file - add more tests as needed
"""

import sys
from pathlib import Path
import pytest

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.data.data_loader import DataLoader


def test_data_loader_initialization():
    """Test DataLoader can be initialized"""
    loader = DataLoader()
    assert loader.raw_data_dir.exists()
    assert loader.processed_data_dir.exists()


def test_download_stock_data():
    """Test downloading stock data"""
    loader = DataLoader()
    
    # Download small date range for testing
    df = loader.download_stock_data("GOOGL", "2024-01-01", "2024-01-31")
    
    assert df is not None
    assert len(df) > 0
    assert 'Close' in df.columns
    assert 'Volume' in df.columns
    assert 'Ticker' in df.columns


def test_cache_functionality():
    """Test that caching works"""
    loader = DataLoader()
    
    # First download
    df1 = loader.download_stock_data("AAPL", "2024-01-01", "2024-01-10", force_refresh=True)
    
    # Second download (should use cache)
    df2 = loader.download_stock_data("AAPL", "2024-01-01", "2024-01-10", force_refresh=False)
    
    assert len(df1) == len(df2)
    assert list(df1.columns) == list(df2.columns)


if __name__ == "__main__":
    # Run tests
    test_data_loader_initialization()
    print("✅ test_data_loader_initialization passed")
    
    test_download_stock_data()
    print("✅ test_download_stock_data passed")
    
    test_cache_functionality()
    print("✅ test_cache_functionality passed")
    
    print("\n🎉 All tests passed!")
