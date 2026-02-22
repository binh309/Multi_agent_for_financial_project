"""
STEP 2 (FIXED): Fundamental Analysis for All 15 Test Stocks

Two data categories:
  A. HISTORICAL (from price data) — exactly at Q4 2022
     - Beta, Historical Volatility, Realized Test Volatility
  B. CURRENT PROXY (from yfinance info) — latest available
     - P/E, P/S, D/E, Div Yield, FCF Margin, Revenue Growth
     NOTE: These are CURRENT values used as structural proxies.
     Assumption: A stock's fundamental CHARACTER doesn't change dramatically
     (a defensive stock stays defensive, a growth stock stays growth).

This is valid because we're classifying stock TYPE, not timing entry.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from pathlib import Path
from scipy import stats
import warnings
warnings.filterwarnings('ignore')


# =========================================================================
# ALL 15 EXPERIMENTS
# =========================================================================
EXPERIMENTS = [
    (1,  'TSLA', 'GOOGL', 'FAIL', 36.24,  92.25,  -56.01,  'Tech'),
    (2,  'GOOGL','AAPL',  'FAIL', -8.48,  74.89,  -83.37,  'Tech'),
    (3,  'AAPL', 'MSFT',  'PASS', 40.77,  70.50,  -29.73,  'Tech'),
    (4,  'MSFT', 'NVDA',  'FAIL', 3.51,   555.66, -552.15, 'Tech'),
    (5,  'NVDA', 'TSLA',  'PASS', 101.29, 129.63, -28.34,  'Tech'),
    (6,  'MCD',  'JNJ',   'PASS', -4.90,  -7.80,  2.90,    'Consumer Defensive'),
    (7,  'JNJ',  'PG',    'PASS', 17.91,  21.62,  -3.71,   'Consumer Defensive'),
    (8,  'PG',   'KO',    'PASS', 19.06,  7.91,   11.15,   'Consumer Defensive'),
    (9,  'KO',   'WMT',   'FAIL', 56.30,  92.58,  -36.28,  'Consumer Defensive'),
    (10, 'WMT',  'MCD',   'PASS', 0.00,   13.69,  -13.69,  'Consumer Defensive'),
    (11, 'HD',   'LOW',   'PASS', 19.45,  19.34,  0.11,    'Retail'),
    (12, 'UNH',  'CVS',   'PASS', -44.27, -46.46, 2.19,    'Healthcare'),
    (13, 'BAC',  'JPM',   'FAIL', -0.56,  79.09,  -79.65,  'Financials'),
    (14, 'AMD',  'INTC',  'PASS', 15.44,  -29.44, 44.88,   'Semiconductors'),
    (15, 'META', 'GOOGL', 'FAIL', 21.01,  92.25,  -71.24,  'Tech'),
]

TEST_STOCKS = list(dict.fromkeys([e[2] for e in EXPERIMENTS]))


def calc_beta(ticker):
    """1-year beta vs SPY ending Dec 2022."""
    try:
        stock = yf.download(ticker, start='2022-01-01', end='2022-12-31', progress=False)
        spy = yf.download('SPY', start='2022-01-01', end='2022-12-31', progress=False)
        for df in [stock, spy]:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = [c[0] for c in df.columns]
        s_ret = stock['Close'].pct_change().dropna()
        m_ret = spy['Close'].pct_change().dropna()
        common = s_ret.index.intersection(m_ret.index)
        s, m = s_ret.loc[common].values, m_ret.loc[common].values
        cov = np.cov(s, m)
        return round(cov[0,1] / cov[1,1], 3)
    except:
        return np.nan


def calc_volatility(ticker, start, end):
    """Annualized volatility from daily returns."""
    try:
        df = yf.download(ticker, start=start, end=end, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [c[0] for c in df.columns]
        ret = df['Close'].pct_change().dropna()
        return round(ret.std() * np.sqrt(252) * 100, 2)
    except:
        return np.nan


def get_info_metrics(ticker):
    """Get current fundamental metrics from yfinance info (structural proxy)."""
    try:
        info = yf.Ticker(ticker).info
        
        # FCF margin = freeCashflow / totalRevenue
        fcf = info.get('freeCashflow', None)
        rev = info.get('totalRevenue', None)
        fcf_margin = round((fcf / rev) * 100, 2) if fcf and rev and rev != 0 else np.nan
        
        # Revenue growth (yfinance returns as decimal, e.g. 0.157 = 15.7%)
        rev_growth_raw = info.get('revenueGrowth', None)
        rev_growth = round(rev_growth_raw * 100, 2) if rev_growth_raw is not None else np.nan
        
        # Earnings growth  
        earn_growth_raw = info.get('earningsGrowth', None)
        earn_growth = round(earn_growth_raw * 100, 2) if earn_growth_raw is not None else np.nan
        
        # Dividend yield — use trailingAnnualDividendYield (decimal form)
        div_raw = info.get('trailingAnnualDividendYield', None)
        if div_raw is not None and div_raw > 0:
            div_yield = round(div_raw * 100, 2)  # e.g. 0.0037 → 0.37%
        else:
            # Fallback to dividendYield
            div_raw = info.get('dividendYield', None)
            if div_raw is not None and div_raw > 0:
                if div_raw < 1:  # It's a decimal like 0.0038
                    div_yield = round(div_raw * 100, 2)
                else:
                    div_yield = round(div_raw, 2)  # Already percentage
            else:
                div_yield = 0.0
        
        return {
            'trail_pe': round(float(info.get('trailingPE', np.nan)), 2) if info.get('trailingPE') else np.nan,
            'fwd_pe': round(float(info.get('forwardPE', np.nan)), 2) if info.get('forwardPE') else np.nan,
            'ps_ratio': round(float(info.get('priceToSalesTrailing12Months', np.nan)), 2) if info.get('priceToSalesTrailing12Months') else np.nan,
            'de_ratio': round(float(info.get('debtToEquity', np.nan)), 2) if info.get('debtToEquity') else np.nan,
            'div_yield_pct': div_yield,
            'fcf_margin_pct': fcf_margin,
            'rev_growth_pct': rev_growth,
            'earn_growth_pct': earn_growth,
            'profit_margin_pct': round(float(info.get('profitMargins', np.nan)) * 100, 2) if info.get('profitMargins') else np.nan,
            'roe_pct': round(float(info.get('returnOnEquity', np.nan)) * 100, 2) if info.get('returnOnEquity') else np.nan,
            'market_cap_b': round(info.get('marketCap', 0) / 1e9, 1),
            'yf_beta': round(float(info.get('beta', np.nan)), 3) if info.get('beta') else np.nan,
        }
    except Exception as e:
        print(f"  [ERROR] {ticker}: {e}")
        return {k: np.nan for k in ['trail_pe','fwd_pe','ps_ratio','de_ratio',
                'div_yield_pct','fcf_margin_pct','rev_growth_pct','earn_growth_pct',
                'profit_margin_pct','roe_pct','market_cap_b','yf_beta']}


def main():
    print("="*80)
    print("STEP 2: Fundamental Analysis — PASS vs FAIL Stock Characteristics")
    print("="*80)
    print(f"\nCollecting data for {len(TEST_STOCKS)} unique test stocks...")
    
    # ── Collect per-stock data (deduplicated) ──
    stock_data = {}
    for ticker in TEST_STOCKS:
        print(f"\n  [{ticker}] Collecting...")
        beta = calc_beta(ticker)
        vol_2022 = calc_volatility(ticker, '2022-01-01', '2022-12-31')
        vol_test = calc_volatility(ticker, '2023-01-01', '2024-12-31')
        info = get_info_metrics(ticker)
        
        stock_data[ticker] = {
            'beta_2022': beta,
            'vol_2022': vol_2022,
            'vol_test': vol_test,
            **info
        }
        print(f"    Beta: {beta} | Vol2022: {vol_2022}% | VolTest: {vol_test}% | "
              f"P/E: {info['trail_pe']} | DivYld: {info['div_yield_pct']}%")
    
    # ── Build full results per experiment ──
    rows = []
    for exp_id, train, test, result, sys_ret, bh_ret, gap, sector in EXPERIMENTS:
        sd = stock_data[test]
        rows.append({
            'exp_id': exp_id,
            'train': train,
            'test': test,
            'result': result,
            'sector': sector,
            'sys_ret': sys_ret,
            'bh_ret': bh_ret,
            'gap': gap,
            **sd
        })
    
    df = pd.DataFrame(rows)
    pass_df = df[df['result'] == 'PASS']
    fail_df = df[df['result'] == 'FAIL']
    
    # ================================================================
    # TABLE 1: ALL DATA
    # ================================================================
    print("\n" + "="*80)
    print("COMPLETE DATA TABLE")
    print("="*80)
    
    print(f"\n{'#':<4} {'Test':<7} {'Res':<5} {'B&H':>8} {'Beta':>6} {'V2022':>6} {'VTest':>6} "
          f"{'P/E':>6} {'P/S':>6} {'DivY%':>6} {'D/E':>7} {'FCF%':>6} {'RevGr%':>7} {'MktCap':>7}")
    print("─"*95)
    
    for _, r in df.iterrows():
        mk = '✅' if r['result'] == 'PASS' else '❌'
        
        def fmt(v, w=6, d=1):
            return f"{v:>{w}.{d}f}" if not np.isnan(v) else f"{'N/A':>{w}}"
        
        print(f"{int(r['exp_id']):<4} {r['test']:<7} {mk:<5} {r['bh_ret']:>+7.1f}% "
              f"{fmt(r['beta_2022'])} {fmt(r['vol_2022'])} {fmt(r['vol_test'])} "
              f"{fmt(r['trail_pe'])} {fmt(r['ps_ratio'])} {fmt(r['div_yield_pct'])} "
              f"{fmt(r['de_ratio'],7)} {fmt(r['fcf_margin_pct'])} {fmt(r['rev_growth_pct'],7)} "
              f"{fmt(r['market_cap_b'],7)}")
    
    # ================================================================
    # TABLE 2: PASS vs FAIL AVERAGES
    # ================================================================
    print("\n" + "="*80)
    print("PASS vs FAIL: METRIC AVERAGES (Cohen's d effect size)")
    print("="*80)
    
    compare_cols = [
        ('beta_2022',       'Beta (2022)',           ''),
        ('vol_2022',        'Volatility 2022',       '%'),
        ('vol_test',        'Volatility 2023-24',    '%'),
        ('bh_ret',          'Buy & Hold Return',     '%'),
        ('trail_pe',        'Trailing P/E',          ''),
        ('ps_ratio',        'Price/Sales',           ''),
        ('div_yield_pct',   'Dividend Yield',        '%'),
        ('de_ratio',        'Debt/Equity',           ''),
        ('fcf_margin_pct',  'FCF Margin',            '%'),
        ('rev_growth_pct',  'Revenue Growth',        '%'),
        ('profit_margin_pct','Profit Margin',        '%'),
        ('market_cap_b',    'Market Cap ($B)',        ''),
    ]
    
    print(f"\n{'Metric':<22} {'PASS(n=9)':>11} {'FAIL(n=6)':>11} {'Δ':>10} {'Effect':>12}")
    print("─"*70)
    
    separations = []
    
    for col, label, unit in compare_cols:
        p_vals = pass_df[col].dropna()
        f_vals = fail_df[col].dropna()
        
        p_mean = p_vals.mean() if len(p_vals) > 0 else np.nan
        f_mean = f_vals.mean() if len(f_vals) > 0 else np.nan
        
        if np.isnan(p_mean) or np.isnan(f_mean):
            print(f"{label:<22} {'N/A':>11} {'N/A':>11} {'N/A':>10} {'N/A':>12}")
            continue
        
        delta = f_mean - p_mean
        
        # Cohen's d
        p_std = p_vals.std() if len(p_vals) > 1 else 0.001
        f_std = f_vals.std() if len(f_vals) > 1 else 0.001
        pooled_std = np.sqrt((p_std**2 + f_std**2) / 2)
        cohens_d = abs(delta / pooled_std) if pooled_std > 0 else 0
        
        # t-test
        if len(p_vals) >= 2 and len(f_vals) >= 2:
            _, p_val = stats.ttest_ind(p_vals, f_vals, equal_var=False)
        else:
            p_val = np.nan
        
        if cohens_d > 0.8:
            signal = '🔴 STRONG'
        elif cohens_d > 0.5:
            signal = '🟡 MODERATE'
        elif cohens_d > 0.2:
            signal = '🟢 WEAK'
        else:
            signal = '⚪ NONE'
        
        separations.append((col, label, cohens_d, p_val, p_mean, f_mean, delta))
        
        print(f"{label:<22} {p_mean:>9.2f}{unit:>2} {f_mean:>9.2f}{unit:>2} "
              f"{delta:>+8.2f}{unit:>1} {signal} d={cohens_d:.2f}")
    
    # ================================================================
    # RANKED SEPARATORS
    # ================================================================
    print("\n" + "="*80)
    print("TOP SEPARATING METRICS (ranked by Cohen's d)")
    print("="*80)
    
    separations.sort(key=lambda x: x[2], reverse=True)
    
    for rank, (col, label, d, pval, pm, fm, delta) in enumerate(separations, 1):
        bar = '█' * min(int(d * 10), 30)
        p_str = f"p={pval:.3f}" if not np.isnan(pval) else "p=N/A"
        direction = "PASS < FAIL" if delta > 0 else "PASS > FAIL"
        print(f"  {rank:>2}. {label:<22} d={d:.2f} {p_str:>10}  {direction:<14} {bar}")
    
    # ================================================================
    # VOLATILITY HYPOTHESIS
    # ================================================================
    print("\n" + "="*80)
    print("HYPOTHESIS: Do PASS stocks have lower volatility?")
    print("="*80)
    
    for period, col in [('2022 (pre-test)', 'vol_2022'), ('2023-24 (test period)', 'vol_test')]:
        pv = pass_df[col].dropna()
        fv = fail_df[col].dropna()
        print(f"\n  {period}:")
        print(f"    PASS avg: {pv.mean():.2f}%  (range: {pv.min():.1f}% - {pv.max():.1f}%)")
        print(f"    FAIL avg: {fv.mean():.2f}%  (range: {fv.min():.1f}% - {fv.max():.1f}%)")
        
        if len(pv) >= 2 and len(fv) >= 2:
            t, p = stats.ttest_ind(pv, fv, equal_var=False)
            verdict = "✅ YES — FAIL stocks more volatile" if fv.mean() > pv.mean() else "❌ NO"
            sig_str = "SIGNIFICANT" if p < 0.1 else "not significant"
            print(f"    Result: {verdict} (p={p:.3f}, {sig_str})")
    
    # ================================================================
    # B&H RETURN ANALYSIS
    # ================================================================
    print("\n" + "="*80)
    print("B&H RETURN DISTRIBUTION by Result")
    print("="*80)
    
    print(f"\n  PASS stocks B&H returns:")
    for _, r in pass_df.sort_values('bh_ret').iterrows():
        print(f"    {r['test']:<7} {r['bh_ret']:>+8.2f}%")
    
    print(f"\n  FAIL stocks B&H returns:")
    for _, r in fail_df.sort_values('bh_ret').iterrows():
        print(f"    {r['test']:<7} {r['bh_ret']:>+8.2f}%")
    
    # Find B&H overlap zone
    pass_max_bh = pass_df['bh_ret'].max()
    fail_min_bh = fail_df['bh_ret'].min()
    print(f"\n  PASS max B&H: {pass_max_bh:+.1f}%")
    print(f"  FAIL min B&H: {fail_min_bh:+.1f}%")
    if fail_min_bh > pass_max_bh:
        print(f"  ✅ CLEAN SEPARATION at ~{(pass_max_bh + fail_min_bh)/2:.0f}%")
    else:
        print(f"  ⚠️  OVERLAP between {fail_min_bh:.0f}% and {pass_max_bh:.0f}%")
    
    # ================================================================
    # JPM DEEP DIVE
    # ================================================================
    print("\n" + "="*80)
    print("JPM DEEP DIVE")
    print("="*80)
    
    jpm = stock_data.get('JPM', {})
    print(f"\n  JPM Current Metrics (structural proxy):")
    for key, label in [('beta_2022','Beta 2022'), ('vol_2022','Vol 2022'),
                        ('trail_pe','Trailing P/E'), ('fwd_pe','Forward P/E'),
                        ('div_yield_pct','Div Yield'), ('de_ratio','D/E'),
                        ('rev_growth_pct','Rev Growth'), ('fcf_margin_pct','FCF Margin')]:
        val = jpm.get(key, np.nan)
        unit = '%' if 'pct' in key or 'vol' in key.lower() else ''
        print(f"    {label:<18} {val}{unit}" if not (isinstance(val, float) and np.isnan(val)) else f"    {label:<18} N/A")
    
    avg_pe_pass = pass_df['trail_pe'].dropna().mean()
    avg_pe_fail = fail_df['trail_pe'].dropna().mean()
    jpm_pe = jpm.get('trail_pe', np.nan)
    
    if not np.isnan(jpm_pe) and not np.isnan(avg_pe_pass):
        print(f"\n  P/E Context:")
        print(f"    PASS avg: {avg_pe_pass:.1f} | FAIL avg: {avg_pe_fail:.1f} | JPM: {jpm_pe:.1f}")
        if jpm_pe < avg_pe_pass:
            print(f"    → JPM was CHEAPER → undervalued stock re-rated")
            print(f"    → Defensive systems miss value re-ratings (by design)")
    
    # ================================================================
    # FILTER RULES EVALUATION
    # ================================================================
    print("\n" + "="*80)
    print("CANDIDATE FILTER RULES")
    print("="*80)
    
    rules = [
        ('Beta < 0.6',             lambda r: r['beta_2022'] < 0.6),
        ('Beta < 1.0',             lambda r: r['beta_2022'] < 1.0),
        ('Beta < 1.2',             lambda r: r['beta_2022'] < 1.2),
        ('Vol2022 < 25%',          lambda r: r['vol_2022'] < 25),
        ('Vol2022 < 30%',          lambda r: r['vol_2022'] < 30),
        ('Vol2022 < 35%',          lambda r: r['vol_2022'] < 35),
        ('DivYield > 0.5%',        lambda r: r['div_yield_pct'] > 0.5),
        ('DivYield > 1.0%',        lambda r: r['div_yield_pct'] > 1.0),
        ('DivYield > 2.0%',        lambda r: r['div_yield_pct'] > 2.0),
        ('P/S < 5',                lambda r: r['ps_ratio'] < 5),
        ('P/S < 10',               lambda r: r['ps_ratio'] < 10),
        ('Beta<1.0 & Vol<30%',     lambda r: r['beta_2022'] < 1.0 and r['vol_2022'] < 30),
        ('Beta<1.0 & DivY>0.5%',   lambda r: r['beta_2022'] < 1.0 and r['div_yield_pct'] > 0.5),
        ('Beta<1.2 & Vol<35%',     lambda r: r['beta_2022'] < 1.2 and r['vol_2022'] < 35),
        ('Vol<30% & DivY>1%',      lambda r: r['vol_2022'] < 30 and r['div_yield_pct'] > 1.0),
        ('Beta<1.0 & Vol<30% & DivY>1%', 
            lambda r: r['beta_2022'] < 1.0 and r['vol_2022'] < 30 and r['div_yield_pct'] > 1.0),
    ]
    
    print(f"\n{'Rule':<35} {'Acc':>6} {'Prec':>6} {'Recall':>7} {'F1':>6} {'Sel':>5}")
    print("─"*70)
    
    best_f1 = 0
    best_rule = ''
    
    for rule_name, rule_fn in rules:
        tp = fp = tn = fn_ = 0
        for _, r in df.iterrows():
            try:
                prediction = rule_fn(r)
            except:
                continue
            
            if pd.isna(prediction):
                continue
                
            actual_pass = r['result'] == 'PASS'
            
            if prediction and actual_pass:    tp += 1
            elif prediction and not actual_pass: fp += 1
            elif not prediction and actual_pass:  fn_ += 1
            else:                               tn += 1
        
        total = tp + fp + tn + fn_
        if total == 0:
            continue
            
        acc = (tp + tn) / total
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0
        rec = tp / (tp + fn_) if (tp + fn_) > 0 else 0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0
        sel = tp + fp
        
        marker = ' ⭐' if f1 > best_f1 else ''
        if f1 > best_f1:
            best_f1 = f1
            best_rule = rule_name
        
        print(f"{rule_name:<35} {acc:>5.0%} {prec:>5.0%} {rec:>6.0%} {f1:>5.2f} {sel:>3}/{total}{marker}")
    
    print(f"\n  🏆 Best rule: {best_rule} (F1={best_f1:.2f})")
    
    # ================================================================
    # PER-STOCK RULE APPLICATION (show which stocks would be selected)
    # ================================================================
    print("\n" + "="*80)
    print(f"APPLYING BEST RULE: '{best_rule}' to each stock")
    print("="*80)
    
    # Re-find the best rule function
    best_fn = None
    for name, fn in rules:
        if name == best_rule:
            best_fn = fn
            break
    
    if best_fn:
        print(f"\n{'#':<4} {'Stock':<7} {'Selected?':<10} {'Actual':<7} {'Correct?':<9} {'B&H':>8}")
        print("─"*50)
        
        for _, r in df.iterrows():
            try:
                selected = best_fn(r)
            except:
                selected = None
            
            actual = r['result']
            if selected is None:
                correct = '?'
            elif selected and actual == 'PASS':
                correct = '✅'
            elif not selected and actual == 'FAIL':
                correct = '✅'
            else:
                correct = '❌'
            
            sel_str = 'YES ✓' if selected else 'NO ✗' if selected is not None else 'N/A'
            print(f"{int(r['exp_id']):<4} {r['test']:<7} {sel_str:<10} {actual:<7} {correct:<9} {r['bh_ret']:>+7.1f}%")
    
    # ================================================================
    # SAVE
    # ================================================================
    output = Path('results/experiments/step2_fundamentals.csv')
    output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output, index=False)
    print(f"\n[SAVED] {output}")
    
    return df


if __name__ == '__main__':
    df = main()
    
    print("\n" + "="*80)
    print("STEP 2 COMPLETE")
    print("="*80)
    print("\nDeliverables:")
    print("  1. Full metrics table for all 15 experiments")
    print("  2. PASS vs FAIL comparison with Cohen's d effect sizes")
    print("  3. Volatility hypothesis test")
    print("  4. B&H return distribution analysis")
    print("  5. JPM undervaluation analysis")
    print("  6. 16 candidate filter rules evaluated")
    print("  7. Best rule applied to each stock")
    print("="*80)
