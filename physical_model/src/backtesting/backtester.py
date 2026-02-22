"""
Backtesting Engine
Simulates trading with transaction costs
"""

import pandas as pd
import numpy as np
from typing import Dict


class Backtester:
    """
    Backtest trading strategies with transaction costs
    """
    
    def __init__(self, backtest_config):
        """
        Initialize backtester with config
        
        Args:
            backtest_config: Dictionary from backtesting.yaml
        """
        self.config = backtest_config['backtesting']
        self.initial_capital = self.config['initial_capital']
        self.transaction_cost = self.config['transaction_cost']
        self.holding_period = self.config['holding_period_days']
    
    def backtest_strategy(self, df, signals, position_sizes):
        """
        Backtest agent strategy
        
        Args:
            df: DataFrame with Date, Close prices
            signals: Array of 'BUY', 'SELL', 'HOLD' signals
            position_sizes: Array of position sizes (0-1)
        
        Returns:
            Dictionary with backtest results
        """
        capital = self.initial_capital
        position = 0  # Number of shares
        cash = capital
        trades = []
        portfolio_values = []
        
        for i in range(len(df)):
            current_price = df.iloc[i]['Close']
            signal = signals[i]
            size = position_sizes[i]
            
            # Portfolio value before trade
            portfolio_value = cash + (position * current_price)
            portfolio_values.append(portfolio_value)
            
            # Execute trade
            if signal == 'BUY' and position == 0:
                # Buy shares
                investment = cash * size
                shares_to_buy = investment / current_price
                cost = shares_to_buy * current_price * (1 + self.transaction_cost)
                
                if cost <= cash:
                    position = shares_to_buy
                    cash -= cost
                    
                    trades.append({
                        'date': df.iloc[i]['Date'],
                        'action': 'BUY',
                        'price': current_price,
                        'shares': shares_to_buy,
                        'cost': cost,
                        'position_size': size
                    })
            
            elif signal == 'SELL' and position > 0:
                # Sell all shares
                proceeds = position * current_price * (1 - self.transaction_cost)
                cash += proceeds
                
                trades.append({
                    'date': df.iloc[i]['Date'],
                    'action': 'SELL',
                    'price': current_price,
                    'shares': position,
                    'proceeds': proceeds,
                    'position_size': 0
                })
                
                position = 0
        
        # Final portfolio value
        final_price = df.iloc[-1]['Close']
        final_value = cash + (position * final_price)
        portfolio_values.append(final_value)
        
        # Calculate return
        total_return = ((final_value - self.initial_capital) / self.initial_capital) * 100
        
        # Calculate metrics
        metrics = self._calculate_metrics(portfolio_values, trades, df)
        
        return {
            'final_value': final_value,
            'total_return': total_return,
            'trades': trades,
            'portfolio_values': portfolio_values,
            'metrics': metrics
        }
    
    def backtest_buy_and_hold(self, df):
        """
        Backtest buy and hold strategy
        
        Args:
            df: DataFrame with Date, Close prices
        
        Returns:
            Dictionary with backtest results
        """
        first_price = df.iloc[0]['Close']
        last_price = df.iloc[-1]['Close']
        
        # Buy at start
        shares = self.initial_capital / (first_price * (1 + self.transaction_cost))
        
        # Sell at end
        final_value = shares * last_price * (1 - self.transaction_cost)
        
        total_return = ((final_value - self.initial_capital) / self.initial_capital) * 100
        
        return {
            'final_value': final_value,
            'total_return': total_return,
            'trades': [
                {'date': df.iloc[0]['Date'], 'action': 'BUY', 'price': first_price},
                {'date': df.iloc[-1]['Date'], 'action': 'SELL', 'price': last_price}
            ]
        }
    
    def _calculate_metrics(self, portfolio_values, trades, df):
        """Calculate performance metrics"""
        portfolio_values = np.array(portfolio_values)
        
        # Returns
        returns = np.diff(portfolio_values) / portfolio_values[:-1]
        
        # Sharpe ratio (annualized, assuming 252 trading days)
        if len(returns) > 0 and returns.std() > 0:
            sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252)
        else:
            sharpe_ratio = 0
        
        # Max drawdown
        cumulative_returns = portfolio_values / portfolio_values[0]
        running_max = np.maximum.accumulate(cumulative_returns)
        drawdown = (cumulative_returns - running_max) / running_max
        max_drawdown = drawdown.min() * 100
        
        # Win rate
        buy_trades = [t for t in trades if t['action'] == 'BUY']
        sell_trades = [t for t in trades if t['action'] == 'SELL']
        
        if len(buy_trades) > 0 and len(sell_trades) > 0:
            wins = sum(1 for i in range(min(len(buy_trades), len(sell_trades))) 
                      if sell_trades[i]['price'] > buy_trades[i]['price'])
            win_rate = wins / min(len(buy_trades), len(sell_trades)) * 100
        else:
            win_rate = 0
        
        return {
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'num_trades': len(trades)
        }


class ValidationFramework:
    """
    Multi-stock, multi-year validation
    """
    
    def __init__(self, backtest_config):
        self.config = backtest_config
        self.backtester = Backtester(backtest_config)
        self.criteria = backtest_config['backtesting']['validation_criteria']
    
    def validate_stock_year(self, df_test, agent_system, year):
        """
        Validate on a single stock-year combination
        
        Args:
            df_test: Test dataframe with features
            agent_system: Trained agent system
            year: Year being tested
        
        Returns:
            Validation results dictionary
        """
        # Get feature columns
        feature_cols = [col for col in df_test.columns 
                       if col not in ['Date', 'Open', 'High', 'Low', 'Close', 
                                     'Adj Close', 'Volume', 'Ticker', 'Daily_Return', 
                                     'Target', 'Momentum_Target']]
        
        X_test = df_test[feature_cols]
        
        # Get agent predictions
        predictions = agent_system.predict(X_test)
        signals = predictions['final_signals']
        position_sizes = predictions['final_position_sizes']
        
        # Backtest agent strategy
        agent_results = self.backtester.backtest_strategy(df_test, signals, position_sizes)
        
        # Backtest buy & hold
        bh_results = self.backtester.backtest_buy_and_hold(df_test)
        
        # Calculate gap
        gap = agent_results['total_return'] - bh_results['total_return']
        
        # Determine pass/fail
        passed = self._check_pass_fail(gap, year)
        
        return {
            'year': year,
            'agent_return': agent_results['total_return'],
            'bh_return': bh_results['total_return'],
            'gap': gap,
            'passed': passed,
            'metrics': agent_results['metrics'],
            'trades': len(agent_results['trades'])
        }
    
    def _check_pass_fail(self, gap, year):
        """
        Check if gap passes validation criteria
        
        Args:
            gap: Return gap (agent - buy&hold)
            year: Year being tested
        
        Returns:
            Boolean pass/fail
        """
        method = self.criteria['method']
        
        if method == 'risk_adjusted':
            bull_years = self.criteria['market_regimes']['bull_years']
            bear_years = self.criteria['market_regimes']['bear_years']
            
            if year in bull_years:
                # Bull market: gap can be negative but not too much
                threshold = self.criteria['bull_market_threshold']
                return gap >= threshold
            elif year in bear_years:
                # Bear market: need downside protection
                threshold = self.criteria['bear_market_threshold']
                return gap >= threshold
            else:
                # Unknown market: use bull threshold
                threshold = self.criteria['bull_market_threshold']
                return gap >= threshold
        
        elif method == 'simple_gap':
            # Simple: gap must be positive
            return gap >= 0
        
        elif method == 'absolute_return':
            # Agent return must be positive
            return gap + 100 > 100  # Placeholder, need agent return
        
        else:
            return False
    
    def validate_multiple_stocks(self, stock_data_dict, agent_system, years):
        """
        Validate across multiple stocks and years
        
        Args:
            stock_data_dict: {ticker: {year: df_test}}
            agent_system: Trained agent system
            years: List of years to test
        
        Returns:
            Validation report
        """
        results = []
        
        for ticker, year_data in stock_data_dict.items():
            for year in years:
                if year in year_data:
                    print(f"\nValidating {ticker} {year}...")
                    result = self.validate_stock_year(year_data[year], agent_system, year)
                    result['ticker'] = ticker
                    results.append(result)
        
        # Calculate pass rate
        total_tests = len(results)
        passed_tests = sum(1 for r in results if r['passed'])
        pass_rate = passed_tests / total_tests if total_tests > 0 else 0
        
        # Check if meets threshold
        required_rate = self.criteria['pass_rate_required']
        validation_passed = pass_rate >= required_rate
        
        report = {
            'results': results,
            'total_tests': total_tests,
            'passed_tests': passed_tests,
            'pass_rate': pass_rate,
            'required_pass_rate': required_rate,
            'validation_passed': validation_passed
        }
        
        return report
    
    def print_report(self, report):
        """Print formatted validation report"""
        print("\n" + "="*70)
        print("VALIDATION REPORT")
        print("="*70)
        
        df_results = pd.DataFrame(report['results'])
        print(df_results[['ticker', 'year', 'agent_return', 'bh_return', 'gap', 'passed']])
        
        print("\n" + "-"*70)
        print(f"Total Tests: {report['total_tests']}")
        print(f"Passed: {report['passed_tests']}")
        print(f"Pass Rate: {report['pass_rate']:.1%}")
        print(f"Required Pass Rate: {report['required_pass_rate']:.1%}")
        print(f"Validation Result: {'✅ PASSED' if report['validation_passed'] else '❌ FAILED'}")
        print("="*70 + "\n")


if __name__ == "__main__":
    import yaml
    
    with open("../../config/backtesting.yaml", 'r') as f:
        config = yaml.safe_load(f)
    
    backtester = Backtester(config)
    print("Backtester initialized")
    print(f"Initial capital: ${backtester.initial_capital}")
    print(f"Transaction cost: {backtester.transaction_cost*100}%")
