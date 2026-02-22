"""
Agent 1: Deep Fundamental Analysis - 5 Layer Company Classifier

Layer 1: Balance Sheet Health Trend (getting stronger or weaker?)
Layer 2: Revenue & Profit Quality (organic growth vs buying revenue?)
Layer 3: Cash Flow Analysis (generating or burning cash?)
Layer 4: Rate Sensitivity (how debt structure affects behavior)
Layer 5: Lifecycle Stage Classification (discovered from outcomes)

Analyzes 19 stocks from walk-forward experiments to understand
WHY each stock moved the way it did.
"""

import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime


class DeepFundamentalAnalysis:
    """5-Layer Company Fundamental Analyzer"""

    def __init__(self):
        self.results = {}

    # ── Helpers ──────────────────────────────────────────────────────

    def _safe_get(self, df, row_names, col_idx=0):
        """Safely get a value from a DataFrame trying multiple field name variants."""
        if df is None or df.empty:
            return np.nan
        for name in row_names:
            if name in df.index:
                try:
                    val = df.iloc[df.index.get_loc(name), col_idx]
                    if pd.notna(val):
                        return float(val)
                except Exception:
                    pass
        return np.nan

    def _safe_series(self, df, row_names):
        """Get a full time series (all columns) for a given field."""
        if df is None or df.empty:
            return pd.Series(dtype=float)
        for name in row_names:
            if name in df.index:
                try:
                    s = df.loc[name]
                    if isinstance(s, pd.DataFrame):
                        s = s.iloc[0]
                    return s.astype(float)
                except Exception:
                    pass
        return pd.Series(dtype=float)

    def _trend_direction(self, series):
        """Return trend slope: positive = improving, negative = declining."""
        s = series.dropna()
        if len(s) < 2:
            return 0.0
        x = np.arange(len(s))
        try:
            slope = np.polyfit(x, s.values.astype(float), 1)[0]
            mean_val = np.mean(np.abs(s.values.astype(float)))
            if mean_val > 0:
                return slope / mean_val  # normalized slope
            return 0.0
        except Exception:
            return 0.0

    # ── Data Download ────────────────────────────────────────────────

    def get_quarterly_data(self, ticker):
        """Download all quarterly financial data for a ticker."""
        print(f"  Downloading data for {ticker}...")
        stock = yf.Ticker(ticker)

        data = {
            'ticker': ticker,
            'income_stmt': None,
            'balance_sheet': None,
            'cashflow': None,
            'info': {},
            'price_history': None,
        }

        try:
            data['income_stmt'] = stock.quarterly_income_stmt
        except Exception as e:
            print(f"    Warning: income_stmt failed: {e}")

        try:
            data['balance_sheet'] = stock.quarterly_balance_sheet
        except Exception as e:
            print(f"    Warning: balance_sheet failed: {e}")

        try:
            data['cashflow'] = stock.quarterly_cashflow
        except Exception as e:
            print(f"    Warning: cashflow failed: {e}")

        try:
            data['info'] = stock.info or {}
        except Exception as e:
            print(f"    Warning: info failed: {e}")
            data['info'] = {}

        # Price history for 2023-2024 (test period behavior)
        try:
            data['price_history'] = stock.history(start='2023-01-01', end='2025-01-01')
        except Exception as e:
            print(f"    Warning: price history failed: {e}")

        return data

    # ── Layer 1: Balance Sheet Health Trend ──────────────────────────

    def analyze_balance_sheet(self, data):
        """
        Layer 1: Is the balance sheet getting STRONGER or WEAKER?
        Tracks: total assets, equity, debt levels, cash, current ratio, D/E
        """
        bs = data.get('balance_sheet')
        result = {
            'layer': 'balance_sheet_health',
            'metrics': {},
            'trends': {},
            'health_score': 0,
            'assessment': '',
        }

        if bs is None or bs.empty:
            result['assessment'] = 'NO DATA'
            return result

        # Total Assets trend
        total_assets = self._safe_series(bs, ['Total Assets', 'TotalAssets'])
        result['metrics']['total_assets_latest'] = float(total_assets.iloc[0]) if len(total_assets) > 0 else np.nan
        result['trends']['total_assets_trend'] = self._trend_direction(total_assets)

        # Stockholders Equity trend
        equity = self._safe_series(bs, [
            'Stockholders Equity', 'StockholdersEquity',
            'Total Stockholders Equity', 'Stockholders\' Equity',
            'Total Equity Gross Minority Interest',
            'Common Stock Equity',
        ])
        result['metrics']['equity_latest'] = float(equity.iloc[0]) if len(equity) > 0 else np.nan
        result['trends']['equity_trend'] = self._trend_direction(equity)

        # Total Debt trend
        debt = self._safe_series(bs, [
            'Total Debt', 'TotalDebt', 'Long Term Debt',
            'Long Term Debt And Capital Lease Obligation',
            'Total Non Current Liabilities Net Minority Interest',
        ])
        result['metrics']['total_debt_latest'] = float(debt.iloc[0]) if len(debt) > 0 else np.nan
        result['trends']['debt_trend'] = self._trend_direction(debt)

        # Cash & Short Term Investments
        cash = self._safe_series(bs, [
            'Cash And Cash Equivalents', 'CashAndCashEquivalents',
            'Cash Cash Equivalents And Short Term Investments',
            'Cash Financial',
        ])
        result['metrics']['cash_latest'] = float(cash.iloc[0]) if len(cash) > 0 else np.nan
        result['trends']['cash_trend'] = self._trend_direction(cash)

        # Current Ratio (current assets / current liabilities)
        current_assets = self._safe_series(bs, [
            'Current Assets', 'CurrentAssets', 'Total Current Assets',
        ])
        current_liab = self._safe_series(bs, [
            'Current Liabilities', 'CurrentLiabilities',
            'Total Current Liabilities', 'Current Debt And Capital Lease Obligation',
        ])

        if len(current_assets) > 0 and len(current_liab) > 0:
            # Align and compute ratio
            min_len = min(len(current_assets), len(current_liab))
            cr = current_assets.iloc[:min_len].values / np.where(
                current_liab.iloc[:min_len].values != 0,
                current_liab.iloc[:min_len].values, np.nan
            )
            cr_series = pd.Series(cr)
            result['metrics']['current_ratio_latest'] = float(cr_series.iloc[0]) if len(cr_series) > 0 else np.nan
            result['trends']['current_ratio_trend'] = self._trend_direction(cr_series)
        else:
            result['metrics']['current_ratio_latest'] = np.nan
            result['trends']['current_ratio_trend'] = 0.0

        # D/E ratio
        equity_latest = result['metrics'].get('equity_latest', np.nan)
        debt_latest = result['metrics'].get('total_debt_latest', np.nan)
        if pd.notna(equity_latest) and pd.notna(debt_latest) and equity_latest > 0:
            result['metrics']['de_ratio'] = debt_latest / equity_latest
        else:
            result['metrics']['de_ratio'] = np.nan

        # Net Debt
        cash_latest = result['metrics'].get('cash_latest', np.nan)
        if pd.notna(debt_latest) and pd.notna(cash_latest):
            result['metrics']['net_debt'] = debt_latest - cash_latest
        else:
            result['metrics']['net_debt'] = np.nan

        # Health Score (0-6)
        score = 0
        if result['trends']['total_assets_trend'] > 0.01:
            score += 1  # Growing assets
        if result['trends']['equity_trend'] > 0.01:
            score += 1  # Growing equity
        if result['trends']['debt_trend'] < -0.01:
            score += 1  # Reducing debt
        if result['trends']['cash_trend'] > 0.01:
            score += 1  # Growing cash
        if result['trends']['current_ratio_trend'] > 0:
            score += 1  # Improving liquidity
        cr = result['metrics'].get('current_ratio_latest', np.nan)
        if pd.notna(cr) and cr > 1.5:
            score += 1  # Good current ratio

        result['health_score'] = score

        if score >= 5:
            result['assessment'] = 'STRONG_IMPROVING'
        elif score >= 3:
            result['assessment'] = 'STABLE'
        elif score >= 1:
            result['assessment'] = 'WEAKENING'
        else:
            result['assessment'] = 'DETERIORATING'

        return result

    # ── Layer 2: Revenue & Profit Quality ────────────────────────────

    def analyze_revenue_quality(self, data):
        """
        Layer 2: Is revenue growing organically? Are margins improving?
        """
        inc = data.get('income_stmt')
        result = {
            'layer': 'revenue_quality',
            'metrics': {},
            'trends': {},
            'growth_quality': '',
            'assessment': '',
        }

        if inc is None or inc.empty:
            result['assessment'] = 'NO DATA'
            return result

        # Revenue trend
        revenue = self._safe_series(inc, [
            'Total Revenue', 'TotalRevenue', 'Revenue',
        ])
        if len(revenue) >= 2:
            result['metrics']['revenue_latest'] = float(revenue.iloc[0])
            # QoQ growth rates
            rev_vals = revenue.values.astype(float)
            growths = []
            for i in range(len(rev_vals) - 1):
                if rev_vals[i + 1] != 0:
                    growths.append((rev_vals[i] - rev_vals[i + 1]) / abs(rev_vals[i + 1]) * 100)
            result['metrics']['avg_qoq_growth'] = float(np.mean(growths)) if growths else np.nan
            result['metrics']['growth_consistency'] = float(np.std(growths)) if len(growths) > 1 else np.nan

            # YoY growth (Q0 vs Q4 if available)
            if len(rev_vals) >= 5:
                if rev_vals[4] != 0:
                    result['metrics']['yoy_growth'] = (rev_vals[0] - rev_vals[4]) / abs(rev_vals[4]) * 100
            result['trends']['revenue_trend'] = self._trend_direction(revenue)

            # Growth acceleration
            if len(growths) >= 3:
                recent = np.mean(growths[:2])
                older = np.mean(growths[2:])
                result['metrics']['growth_acceleration'] = recent - older
            else:
                result['metrics']['growth_acceleration'] = 0.0
        else:
            result['trends']['revenue_trend'] = 0.0

        # Gross Margin trend
        gross_profit = self._safe_series(inc, [
            'Gross Profit', 'GrossProfit',
        ])
        if len(gross_profit) > 0 and len(revenue) > 0:
            min_len = min(len(gross_profit), len(revenue))
            gm = gross_profit.iloc[:min_len].values / np.where(
                revenue.iloc[:min_len].values != 0, revenue.iloc[:min_len].values, np.nan
            ) * 100
            gm_series = pd.Series(gm)
            result['metrics']['gross_margin_latest'] = float(gm_series.iloc[0]) if len(gm_series) > 0 else np.nan
            result['trends']['gross_margin_trend'] = self._trend_direction(gm_series)
        else:
            result['trends']['gross_margin_trend'] = 0.0

        # Operating Margin trend
        op_income = self._safe_series(inc, [
            'Operating Income', 'OperatingIncome', 'EBIT',
            'Operating Revenue',
        ])
        if len(op_income) > 0 and len(revenue) > 0:
            min_len = min(len(op_income), len(revenue))
            om = op_income.iloc[:min_len].values / np.where(
                revenue.iloc[:min_len].values != 0, revenue.iloc[:min_len].values, np.nan
            ) * 100
            om_series = pd.Series(om)
            result['metrics']['operating_margin_latest'] = float(om_series.iloc[0]) if len(om_series) > 0 else np.nan
            result['trends']['operating_margin_trend'] = self._trend_direction(om_series)
        else:
            result['trends']['operating_margin_trend'] = 0.0

        # Net Margin trend
        net_income = self._safe_series(inc, [
            'Net Income', 'NetIncome', 'Net Income Common Stockholders',
        ])
        if len(net_income) > 0 and len(revenue) > 0:
            min_len = min(len(net_income), len(revenue))
            nm = net_income.iloc[:min_len].values / np.where(
                revenue.iloc[:min_len].values != 0, revenue.iloc[:min_len].values, np.nan
            ) * 100
            nm_series = pd.Series(nm)
            result['metrics']['net_margin_latest'] = float(nm_series.iloc[0]) if len(nm_series) > 0 else np.nan
            result['trends']['net_margin_trend'] = self._trend_direction(nm_series)
        else:
            result['trends']['net_margin_trend'] = 0.0

        # Classify growth quality
        rev_trend = result['trends'].get('revenue_trend', 0)
        gm_trend = result['trends'].get('gross_margin_trend', 0)
        om_trend = result['trends'].get('operating_margin_trend', 0)
        accel = result['metrics'].get('growth_acceleration', 0)

        if rev_trend > 0.02 and gm_trend >= 0 and om_trend >= 0:
            result['growth_quality'] = 'ORGANIC_GROWTH'
        elif rev_trend > 0.02 and gm_trend < -0.02:
            result['growth_quality'] = 'BUYING_REVENUE'
        elif rev_trend < -0.02:
            result['growth_quality'] = 'DECLINING'
        elif rev_trend > 0.02 and om_trend > 0.02 and gm_trend < 0:
            result['growth_quality'] = 'RESTRUCTURING'
        elif rev_trend <= 0.02 and om_trend > 0.02:
            result['growth_quality'] = 'EFFICIENCY'
        else:
            result['growth_quality'] = 'STABLE'

        # Overall assessment
        quality_scores = {
            'ORGANIC_GROWTH': 'EXCELLENT',
            'EFFICIENCY': 'GOOD',
            'STABLE': 'NEUTRAL',
            'BUYING_REVENUE': 'CAUTION',
            'RESTRUCTURING': 'MIXED',
            'DECLINING': 'WEAK',
        }
        result['assessment'] = quality_scores.get(result['growth_quality'], 'NEUTRAL')

        return result

    # ── Layer 3: Cash Flow Analysis ──────────────────────────────────

    def analyze_cash_flow(self, data):
        """
        Layer 3: Is the company generating or burning cash?
        """
        cf = data.get('cashflow')
        inc = data.get('income_stmt')
        result = {
            'layer': 'cash_flow',
            'metrics': {},
            'trends': {},
            'cash_generation': '',
            'assessment': '',
        }

        if cf is None or cf.empty:
            result['assessment'] = 'NO DATA'
            return result

        # Operating Cash Flow trend
        ocf = self._safe_series(cf, [
            'Operating Cash Flow', 'OperatingCashFlow',
            'Cash Flow From Continuing Operating Activities',
            'Total Cash From Operating Activities',
        ])
        if len(ocf) > 0:
            result['metrics']['ocf_latest'] = float(ocf.iloc[0])
            result['trends']['ocf_trend'] = self._trend_direction(ocf)
        else:
            result['trends']['ocf_trend'] = 0.0

        # Capital Expenditure
        capex = self._safe_series(cf, [
            'Capital Expenditure', 'CapitalExpenditure',
            'Capital Expenditures',
        ])
        if len(capex) > 0:
            result['metrics']['capex_latest'] = float(capex.iloc[0])

        # Free Cash Flow = OCF + CapEx (capex is negative in yfinance)
        if len(ocf) > 0 and len(capex) > 0:
            min_len = min(len(ocf), len(capex))
            fcf_vals = ocf.iloc[:min_len].values.astype(float) + capex.iloc[:min_len].values.astype(float)
            fcf_series = pd.Series(fcf_vals)
            result['metrics']['fcf_latest'] = float(fcf_series.iloc[0])
            result['trends']['fcf_trend'] = self._trend_direction(fcf_series)

            # FCF Margin (FCF / Revenue)
            revenue = self._safe_series(data.get('income_stmt'), [
                'Total Revenue', 'TotalRevenue', 'Revenue',
            ])
            if len(revenue) >= min_len:
                fcf_margin = fcf_vals / np.where(
                    revenue.iloc[:min_len].values != 0, revenue.iloc[:min_len].values, np.nan
                ) * 100
                result['metrics']['fcf_margin_latest'] = float(fcf_margin[0]) if len(fcf_margin) > 0 else np.nan
                result['trends']['fcf_margin_trend'] = self._trend_direction(pd.Series(fcf_margin))
        else:
            result['trends']['fcf_trend'] = 0.0

        # Dividends Paid
        dividends = self._safe_series(cf, [
            'Cash Dividends Paid', 'Common Stock Dividend Paid',
            'Payment Of Dividends', 'Dividends Paid',
        ])
        if len(dividends) > 0:
            result['metrics']['dividends_latest'] = float(dividends.iloc[0])

        # Share Buybacks
        buybacks = self._safe_series(cf, [
            'Repurchase Of Capital Stock', 'RepurchaseOfCapitalStock',
            'Common Stock Payments', 'Buyback',
        ])
        if len(buybacks) > 0:
            result['metrics']['buybacks_latest'] = float(buybacks.iloc[0])

        # Cash conversion quality: OCF vs Net Income
        net_income = self._safe_series(inc, [
            'Net Income', 'NetIncome', 'Net Income Common Stockholders',
        ])
        if len(ocf) > 0 and len(net_income) > 0:
            min_len = min(len(ocf), len(net_income))
            ni_vals = net_income.iloc[:min_len].values.astype(float)
            ocf_vals = ocf.iloc[:min_len].values.astype(float)
            # OCF/NI > 1 means good cash conversion
            mask = ni_vals != 0
            if mask.any():
                ratios = ocf_vals[mask] / ni_vals[mask]
                result['metrics']['cash_conversion_ratio'] = float(np.median(ratios))

        # Classify cash generation
        ocf_trend = result['trends'].get('ocf_trend', 0)
        fcf_trend = result['trends'].get('fcf_trend', 0)
        fcf_latest = result['metrics'].get('fcf_latest', 0)

        if fcf_latest > 0 and fcf_trend > 0:
            result['cash_generation'] = 'STRONG_GENERATOR'
        elif fcf_latest > 0 and fcf_trend <= 0:
            result['cash_generation'] = 'STABLE_GENERATOR'
        elif fcf_latest <= 0 and ocf_trend > 0:
            result['cash_generation'] = 'INVESTING_HEAVILY'
        elif fcf_latest <= 0:
            result['cash_generation'] = 'CASH_BURNER'
        else:
            result['cash_generation'] = 'MIXED'

        # Assessment
        gen_scores = {
            'STRONG_GENERATOR': 'EXCELLENT',
            'STABLE_GENERATOR': 'GOOD',
            'INVESTING_HEAVILY': 'NEUTRAL',
            'MIXED': 'CAUTION',
            'CASH_BURNER': 'WEAK',
        }
        result['assessment'] = gen_scores.get(result['cash_generation'], 'NEUTRAL')

        return result

    # ── Layer 4: Rate Sensitivity ────────────────────────────────────

    def analyze_rate_sensitivity(self, data):
        """
        Layer 4: How sensitive is this company to interest rate changes?
        Based on debt structure and interest coverage.
        """
        bs = data.get('balance_sheet')
        inc = data.get('income_stmt')
        info = data.get('info', {})
        result = {
            'layer': 'rate_sensitivity',
            'metrics': {},
            'sensitivity_level': '',
            'assessment': '',
        }

        # Net Debt position
        debt = self._safe_get(bs, [
            'Total Debt', 'TotalDebt', 'Long Term Debt',
            'Long Term Debt And Capital Lease Obligation',
        ])
        cash = self._safe_get(bs, [
            'Cash And Cash Equivalents', 'CashAndCashEquivalents',
            'Cash Cash Equivalents And Short Term Investments',
        ])
        if pd.notna(debt) and pd.notna(cash):
            result['metrics']['net_debt'] = debt - cash
            result['metrics']['net_cash_positive'] = (cash > debt)
        else:
            result['metrics']['net_debt'] = np.nan
            result['metrics']['net_cash_positive'] = None

        # Interest Expense
        interest = self._safe_get(inc, [
            'Interest Expense', 'InterestExpense',
            'Interest Expense Non Operating',
            'Net Interest Income',
        ])
        result['metrics']['interest_expense'] = interest

        # Interest Coverage = EBIT / Interest Expense
        ebit = self._safe_get(inc, [
            'EBIT', 'Operating Income', 'OperatingIncome',
        ])
        if pd.notna(ebit) and pd.notna(interest) and abs(interest) > 0:
            result['metrics']['interest_coverage'] = abs(ebit / interest)
        else:
            result['metrics']['interest_coverage'] = np.nan

        # Debt to EBITDA
        ebitda = self._safe_get(inc, [
            'EBITDA', 'Normalized EBITDA',
        ])
        if pd.notna(debt) and pd.notna(ebitda) and ebitda > 0:
            result['metrics']['debt_to_ebitda'] = debt / (ebitda * 4)  # annualized
        else:
            result['metrics']['debt_to_ebitda'] = np.nan

        # Sector-based sensitivity
        sector = info.get('sector', 'Unknown')
        result['metrics']['sector'] = sector

        # High sensitivity sectors
        high_sens_sectors = ['Financial Services', 'Real Estate', 'Utilities']
        med_sens_sectors = ['Industrials', 'Consumer Cyclical', 'Communication Services']
        low_sens_sectors = ['Technology', 'Healthcare', 'Consumer Defensive']

        if sector in high_sens_sectors:
            sector_score = 3
        elif sector in med_sens_sectors:
            sector_score = 2
        else:
            sector_score = 1

        # Calculate sensitivity level
        coverage = result['metrics'].get('interest_coverage', np.nan)
        net_cash = result['metrics'].get('net_cash_positive', None)
        d2ebitda = result['metrics'].get('debt_to_ebitda', np.nan)

        sens_score = sector_score
        if net_cash is True:
            sens_score -= 1  # Net cash position reduces sensitivity
        if pd.notna(coverage) and coverage > 10:
            sens_score -= 1  # Strong coverage reduces sensitivity
        elif pd.notna(coverage) and coverage < 3:
            sens_score += 1  # Weak coverage increases sensitivity
        if pd.notna(d2ebitda) and d2ebitda > 4:
            sens_score += 1  # High leverage increases sensitivity

        if sens_score <= 0:
            result['sensitivity_level'] = 'VERY_LOW'
        elif sens_score == 1:
            result['sensitivity_level'] = 'LOW'
        elif sens_score == 2:
            result['sensitivity_level'] = 'MODERATE'
        elif sens_score == 3:
            result['sensitivity_level'] = 'HIGH'
        else:
            result['sensitivity_level'] = 'VERY_HIGH'

        result['assessment'] = result['sensitivity_level']
        return result

    # ── Layer 5: Lifecycle Classification ────────────────────────────

    def classify_lifecycle(self, l1_bs, l2_rev, l3_cf, l4_rate):
        """
        Layer 5: Combine all layers to classify company lifecycle stage.
        """
        result = {
            'layer': 'lifecycle_classification',
            'stage': 'UNKNOWN',
            'confidence': 0,
            'reasoning': [],
        }

        # Gather signals
        bs_health = l1_bs.get('health_score', 0)
        bs_assessment = l1_bs.get('assessment', '')
        rev_quality = l2_rev.get('growth_quality', '')
        rev_assessment = l2_rev.get('assessment', '')
        cash_gen = l3_cf.get('cash_generation', '')
        rate_sens = l4_rate.get('sensitivity_level', '')

        avg_growth = l2_rev.get('metrics', {}).get('avg_qoq_growth', 0) or 0
        growth_accel = l2_rev.get('metrics', {}).get('growth_acceleration', 0) or 0
        gm_latest = l2_rev.get('metrics', {}).get('gross_margin_latest', 0) or 0
        fcf_latest = l3_cf.get('metrics', {}).get('fcf_latest', 0) or 0

        signals = []

        # ── EARLY_GROWTH: High revenue growth, improving margins, may burn cash
        if avg_growth > 10 and rev_quality in ('ORGANIC_GROWTH', 'BUYING_REVENUE'):
            signals.append(('EARLY_GROWTH', 0.7))
            result['reasoning'].append(f'High revenue growth ({avg_growth:.1f}% QoQ)')

        # ── MATURE_GROWTH: Steady growth, strong margins, generating cash
        if 2 < avg_growth <= 15 and rev_quality in ('ORGANIC_GROWTH', 'STABLE') \
                and cash_gen in ('STRONG_GENERATOR', 'STABLE_GENERATOR'):
            signals.append(('MATURE_GROWTH', 0.8))
            result['reasoning'].append('Steady growth with strong cash generation')

        # ── CASH_COW: Low growth but excellent cash generation
        if avg_growth <= 5 and cash_gen in ('STRONG_GENERATOR', 'STABLE_GENERATOR') \
                and gm_latest > 30:
            signals.append(('CASH_COW', 0.7))
            result['reasoning'].append('Low growth but excellent cash generation')

        # ── DEFENSIVE: Stable, low volatility, dividends
        if bs_health >= 3 and rev_quality in ('STABLE', 'ORGANIC_GROWTH', 'EFFICIENCY') \
                and rate_sens in ('LOW', 'VERY_LOW'):
            signals.append(('DEFENSIVE', 0.6))
            result['reasoning'].append('Stable financials with low rate sensitivity')

        # ── TRANSITION: Mixed signals - some improving, some declining
        if rev_quality == 'RESTRUCTURING' or (growth_accel > 5 and avg_growth < 0):
            signals.append(('TRANSITION', 0.7))
            result['reasoning'].append('Company in transition/restructuring')

        # ── DECLINING: Revenue declining, margins compressing
        if rev_quality == 'DECLINING' and cash_gen in ('CASH_BURNER', 'MIXED'):
            signals.append(('DECLINING', 0.8))
            result['reasoning'].append('Declining revenue and cash flow')

        # ── GROWTH_AT_RISK: High growth but balance sheet weakening
        if avg_growth > 5 and bs_health <= 2:
            signals.append(('GROWTH_AT_RISK', 0.6))
            result['reasoning'].append('Growth but weakening balance sheet')

        # ── HIGHLY_LEVERAGED: High debt, rate sensitive
        if rate_sens in ('HIGH', 'VERY_HIGH') and bs_health <= 3:
            signals.append(('HIGHLY_LEVERAGED', 0.6))
            result['reasoning'].append('High leverage and rate sensitivity')

        # Pick best classification
        if signals:
            signals.sort(key=lambda x: x[1], reverse=True)
            result['stage'] = signals[0][0]
            result['confidence'] = signals[0][1]
            # Add runner-up
            if len(signals) > 1:
                result['secondary_stage'] = signals[1][0]
        else:
            result['stage'] = 'MIXED'
            result['confidence'] = 0.3
            result['reasoning'].append('No clear classification signals')

        return result

    # ── Price Behavior ───────────────────────────────────────────────

    def get_actual_behavior(self, data):
        """Get actual 2023-2024 price performance."""
        prices = data.get('price_history')
        result = {
            'total_return_pct': np.nan,
            'max_drawdown_pct': np.nan,
            'volatility_ann_pct': np.nan,
            'sharpe_approx': np.nan,
        }

        if prices is None or prices.empty or 'Close' not in prices.columns:
            return result

        close = prices['Close'].dropna()
        if len(close) < 20:
            return result

        # Total return
        result['total_return_pct'] = (close.iloc[-1] / close.iloc[0] - 1) * 100

        # Daily returns
        daily_ret = close.pct_change().dropna()

        # Annualized volatility
        result['volatility_ann_pct'] = float(daily_ret.std() * np.sqrt(252) * 100)

        # Max drawdown
        cummax = close.cummax()
        drawdown = (close - cummax) / cummax
        result['max_drawdown_pct'] = float(drawdown.min() * 100)

        # Approximate Sharpe (assuming 4% risk-free)
        if result['volatility_ann_pct'] > 0:
            ann_ret = result['total_return_pct'] / 2  # 2 years
            result['sharpe_approx'] = (ann_ret - 4) / result['volatility_ann_pct']

        return result

    # ── Main Analysis ────────────────────────────────────────────────

    def analyze_stock(self, ticker):
        """Run full 5-layer analysis for one stock."""
        print(f"\n{'='*60}")
        print(f"  ANALYZING: {ticker}")
        print(f"{'='*60}")

        data = self.get_quarterly_data(ticker)

        l1 = self.analyze_balance_sheet(data)
        print(f"  Layer 1 - Balance Sheet: {l1['assessment']} (score={l1['health_score']})")

        l2 = self.analyze_revenue_quality(data)
        print(f"  Layer 2 - Revenue Quality: {l2['growth_quality']} ({l2['assessment']})")

        l3 = self.analyze_cash_flow(data)
        print(f"  Layer 3 - Cash Flow: {l3['cash_generation']} ({l3['assessment']})")

        l4 = self.analyze_rate_sensitivity(data)
        print(f"  Layer 4 - Rate Sensitivity: {l4['sensitivity_level']}")

        l5 = self.classify_lifecycle(l1, l2, l3, l4)
        print(f"  Layer 5 - Lifecycle: {l5['stage']} (confidence={l5['confidence']:.0%})")
        if l5.get('reasoning'):
            for r in l5['reasoning']:
                print(f"            → {r}")

        behavior = self.get_actual_behavior(data)
        print(f"  Actual 2023-2024: return={behavior['total_return_pct']:.1f}%, "
              f"vol={behavior['volatility_ann_pct']:.1f}%, "
              f"drawdown={behavior['max_drawdown_pct']:.1f}%")

        return {
            'ticker': ticker,
            'sector': data.get('info', {}).get('sector', 'Unknown'),
            'industry': data.get('info', {}).get('industry', 'Unknown'),
            'layer1_balance_sheet': l1,
            'layer2_revenue_quality': l2,
            'layer3_cash_flow': l3,
            'layer4_rate_sensitivity': l4,
            'layer5_lifecycle': l5,
            'actual_behavior': behavior,
        }

    def analyze_universe(self, tickers, walk_forward_results=None):
        """Analyze all stocks and create summary."""
        print(f"\n{'#'*60}")
        print(f"  DEEP FUNDAMENTAL ANALYSIS")
        print(f"  {len(tickers)} stocks | 5 layers each")
        print(f"{'#'*60}")

        all_results = {}
        for ticker in tickers:
            try:
                r = self.analyze_stock(ticker)
                all_results[ticker] = r
            except Exception as e:
                print(f"\n  ERROR analyzing {ticker}: {e}")
                all_results[ticker] = {'ticker': ticker, 'error': str(e)}

        self.results = all_results

        # Build summary table
        summary_rows = []
        for ticker, r in all_results.items():
            if 'error' in r:
                summary_rows.append({
                    'ticker': ticker,
                    'error': r['error'],
                })
                continue

            l1 = r.get('layer1_balance_sheet', {})
            l2 = r.get('layer2_revenue_quality', {})
            l3 = r.get('layer3_cash_flow', {})
            l4 = r.get('layer4_rate_sensitivity', {})
            l5 = r.get('layer5_lifecycle', {})
            beh = r.get('actual_behavior', {})

            # Get walk-forward result if available
            wf_result = ''
            wf_gap = np.nan
            if walk_forward_results is not None:
                wf_row = walk_forward_results[walk_forward_results['test'] == ticker]
                if not wf_row.empty:
                    wf_result = wf_row.iloc[0].get('result', '')
                    wf_gap = wf_row.iloc[0].get('gap', np.nan)

            summary_rows.append({
                'ticker': ticker,
                'sector': r.get('sector', ''),
                'industry': r.get('industry', ''),
                # Layer 1
                'bs_health_score': l1.get('health_score', np.nan),
                'bs_assessment': l1.get('assessment', ''),
                'de_ratio': l1.get('metrics', {}).get('de_ratio', np.nan),
                'current_ratio': l1.get('metrics', {}).get('current_ratio_latest', np.nan),
                'net_debt': l1.get('metrics', {}).get('net_debt', np.nan),
                # Layer 2
                'avg_qoq_growth': l2.get('metrics', {}).get('avg_qoq_growth', np.nan),
                'growth_quality': l2.get('growth_quality', ''),
                'gross_margin': l2.get('metrics', {}).get('gross_margin_latest', np.nan),
                'operating_margin': l2.get('metrics', {}).get('operating_margin_latest', np.nan),
                'net_margin': l2.get('metrics', {}).get('net_margin_latest', np.nan),
                'rev_assessment': l2.get('assessment', ''),
                # Layer 3
                'fcf_latest': l3.get('metrics', {}).get('fcf_latest', np.nan),
                'fcf_margin': l3.get('metrics', {}).get('fcf_margin_latest', np.nan),
                'cash_conversion': l3.get('metrics', {}).get('cash_conversion_ratio', np.nan),
                'cash_generation': l3.get('cash_generation', ''),
                'cf_assessment': l3.get('assessment', ''),
                # Layer 4
                'interest_coverage': l4.get('metrics', {}).get('interest_coverage', np.nan),
                'debt_to_ebitda': l4.get('metrics', {}).get('debt_to_ebitda', np.nan),
                'rate_sensitivity': l4.get('sensitivity_level', ''),
                # Layer 5
                'lifecycle_stage': l5.get('stage', ''),
                'lifecycle_confidence': l5.get('confidence', np.nan),
                'secondary_stage': l5.get('secondary_stage', ''),
                # Actual behavior
                'total_return_pct': beh.get('total_return_pct', np.nan),
                'volatility_pct': beh.get('volatility_ann_pct', np.nan),
                'max_drawdown_pct': beh.get('max_drawdown_pct', np.nan),
                'sharpe': beh.get('sharpe_approx', np.nan),
                # Walk-forward
                'wf_result': wf_result,
                'wf_gap': wf_gap,
            })

        summary_df = pd.DataFrame(summary_rows)
        return summary_df


def main():
    """Run deep fundamental analysis on all 19 stocks."""

    # All stocks from walk-forward experiments
    tickers = [
        # Tech stocks
        'MSFT', 'TSLA', 'GOOGL', 'AAPL', 'NVDA',
        # Defensive stocks
        'JNJ', 'PG', 'KO', 'WMT', 'MCD',
        # Extended experiment stocks (test only)
        'LOW', 'CVS', 'JPM', 'INTC',
        # Training stocks (used as train, good to study too)
        'HD', 'UNH', 'BAC', 'META', 'AMD',
    ]

    # Load walk-forward results
    wf_path = 'results/experiments/step2_fundamentals.csv'
    wf_results = None
    if os.path.exists(wf_path):
        wf_results = pd.read_csv(wf_path)
        print(f"Loaded {len(wf_results)} walk-forward results")

    # Run analysis
    analyzer = DeepFundamentalAnalysis()
    summary = analyzer.analyze_universe(tickers, wf_results)

    # Save results
    out_dir = 'results/experiments/fundamentals'
    os.makedirs(out_dir, exist_ok=True)

    csv_path = os.path.join(out_dir, 'deep_analysis_summary.csv')
    summary.to_csv(csv_path, index=False)
    print(f"\n✅ Summary saved: {csv_path}")

    # Save detailed JSON
    json_path = os.path.join(out_dir, 'deep_analysis_detailed.json')

    def convert(obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj) if not np.isnan(obj) else None
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, pd.DataFrame):
            return 'DataFrame'
        if isinstance(obj, pd.Series):
            return obj.tolist()
        if isinstance(obj, (np.bool_,)):
            return bool(obj)
        return str(obj)

    with open(json_path, 'w') as f:
        json.dump(analyzer.results, f, indent=2, default=convert)
    print(f"✅ Detailed JSON saved: {json_path}")

    # ── Print Summary Table ──────────────────────────────────────
    print(f"\n{'='*120}")
    print("  SUMMARY: LIFECYCLE CLASSIFICATION vs ACTUAL BEHAVIOR")
    print(f"{'='*120}")

    # Sort by total return to see patterns
    if 'total_return_pct' in summary.columns:
        summary_sorted = summary.sort_values('total_return_pct', ascending=False)
    else:
        summary_sorted = summary

    print(f"\n{'Ticker':<8} {'Sector':<25} {'Lifecycle':<18} {'BS':<12} "
          f"{'Revenue':<14} {'CashFlow':<16} {'Rate':<10} "
          f"{'Return%':>8} {'Vol%':>6} {'DD%':>7} {'WF':>5}")
    print("-" * 150)

    for _, row in summary_sorted.iterrows():
        if 'error' in row and pd.notna(row.get('error', np.nan)):
            print(f"{row['ticker']:<8} ERROR: {row.get('error', '')}")
            continue

        print(f"{row.get('ticker',''):<8} "
              f"{str(row.get('sector',''))[:24]:<25} "
              f"{str(row.get('lifecycle_stage','')):<18} "
              f"{str(row.get('bs_assessment','')):<12} "
              f"{str(row.get('growth_quality','')):<14} "
              f"{str(row.get('cash_generation','')):<16} "
              f"{str(row.get('rate_sensitivity','')):<10} "
              f"{row.get('total_return_pct', 0):>7.1f}% "
              f"{row.get('volatility_pct', 0):>5.1f} "
              f"{row.get('max_drawdown_pct', 0):>6.1f} "
              f"{str(row.get('wf_result',''))[:5]:>5}")

    # ── Pattern Detection ────────────────────────────────────────
    print(f"\n{'='*80}")
    print("  PATTERN DETECTION: What fundamentals predict behavior?")
    print(f"{'='*80}")

    if 'lifecycle_stage' in summary.columns and 'total_return_pct' in summary.columns:
        valid = summary.dropna(subset=['total_return_pct'])

        # By lifecycle stage
        print("\n  Average Return by Lifecycle Stage:")
        if len(valid) > 0:
            stage_stats = valid.groupby('lifecycle_stage')['total_return_pct'].agg(['mean', 'count', 'std'])
            stage_stats = stage_stats.sort_values('mean', ascending=False)
            for stage, row in stage_stats.iterrows():
                print(f"    {stage:<20} avg={row['mean']:>7.1f}%  n={int(row['count'])}  std={row.get('std',0):>6.1f}")

        # By cash generation
        print("\n  Average Return by Cash Generation:")
        if 'cash_generation' in valid.columns:
            cg_stats = valid.groupby('cash_generation')['total_return_pct'].agg(['mean', 'count', 'std'])
            cg_stats = cg_stats.sort_values('mean', ascending=False)
            for cg, row in cg_stats.iterrows():
                print(f"    {cg:<20} avg={row['mean']:>7.1f}%  n={int(row['count'])}  std={row.get('std',0):>6.1f}")

        # By BS assessment
        print("\n  Average Return by Balance Sheet Health:")
        if 'bs_assessment' in valid.columns:
            bs_stats = valid.groupby('bs_assessment')['total_return_pct'].agg(['mean', 'count', 'std'])
            bs_stats = bs_stats.sort_values('mean', ascending=False)
            for bs, row in bs_stats.iterrows():
                print(f"    {bs:<20} avg={row['mean']:>7.1f}%  n={int(row['count'])}  std={row.get('std',0):>6.1f}")

        # Correlation analysis
        print("\n  Key Correlations with Total Return:")
        numeric_cols = ['bs_health_score', 'avg_qoq_growth', 'gross_margin',
                        'operating_margin', 'fcf_margin', 'interest_coverage',
                        'volatility_pct', 'max_drawdown_pct']
        for col in numeric_cols:
            if col in valid.columns:
                clean = valid[['total_return_pct', col]].dropna()
                if len(clean) >= 5:
                    corr = clean['total_return_pct'].corr(clean[col])
                    print(f"    {col:<25} r = {corr:>6.3f}  (n={len(clean)})")

    print(f"\n{'='*80}")
    print("  ANALYSIS COMPLETE")
    print(f"{'='*80}")


if __name__ == '__main__':
    main()
