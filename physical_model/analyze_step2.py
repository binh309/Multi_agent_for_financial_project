"""Quick analysis of step2 fundamentals data."""
import pandas as pd
import numpy as np
from scipy import stats

df = pd.read_csv('results/experiments/step2_fundamentals.csv')
pass_df = df[df['result']=='PASS']
fail_df = df[df['result']=='FAIL']

print('='*80)
print('PASS vs FAIL: METRIC AVERAGES')
print('='*80)

cols = [
    ('beta_2022',       'Beta (2022)'),
    ('vol_2022',        'Volatility 2022 (%)'),
    ('vol_test',        'Volatility Test (%)'),
    ('bh_ret',          'Buy&Hold Return (%)'),
    ('trail_pe',        'Trailing P/E'),
    ('ps_ratio',        'Price/Sales'),
    ('div_yield_pct',   'Dividend Yield (%)'),
    ('de_ratio',        'Debt/Equity'),
    ('fcf_margin_pct',  'FCF Margin (%)'),
    ('rev_growth_pct',  'Rev Growth (%)'),
    ('market_cap_b',    'Market Cap ($B)'),
]

header = f"{'Metric':<25} {'PASS':>10} {'FAIL':>10} {'Delta':>10} {'d':>6} {'p-val':>8}"
print(f"\n{header}")
print('-'*72)

for col, label in cols:
    pv = pass_df[col].dropna()
    fv = fail_df[col].dropna()
    pm = pv.mean() if len(pv)>0 else np.nan
    fm = fv.mean() if len(fv)>0 else np.nan
    if np.isnan(pm) or np.isnan(fm):
        print(f"{label:<25} {'N/A':>10} {'N/A':>10}")
        continue
    delta = fm - pm
    ps = np.sqrt((pv.std()**2 + fv.std()**2)/2)
    d = abs(delta/ps) if ps > 0 else 0
    if len(pv)>=2 and len(fv)>=2:
        _,p = stats.ttest_ind(pv,fv,equal_var=False)
    else:
        p = np.nan
    if d>0.8: sig = 'STRONG'
    elif d>0.5: sig = 'MODERATE'
    elif d>0.2: sig = 'WEAK'
    else: sig = 'NONE'
    print(f"{label:<25} {pm:>9.2f} {fm:>9.2f} {delta:>+9.2f} {d:>5.2f} {p:>7.3f} {sig}")

# ── Volatility Hypothesis ──
print('\n' + '='*80)
print('VOLATILITY HYPOTHESIS')
print('='*80)

pvol = pass_df['vol_test'].dropna()
fvol = fail_df['vol_test'].dropna()
print(f'\n  TEST PERIOD (2023-24):')
print(f'    PASS avg test vol: {pvol.mean():.2f}%  (n={len(pvol)})')
print(f'    FAIL avg test vol: {fvol.mean():.2f}%  (n={len(fvol)})')
t,p = stats.ttest_ind(pvol, fvol, equal_var=False)
print(f'    t={t:.3f}, p={p:.4f}  {"SIGNIFICANT" if p<0.1 else "not significant"}')

pvol2 = pass_df['vol_2022'].dropna()
fvol2 = fail_df['vol_2022'].dropna()
print(f'\n  PRE-TEST (2022, predictive?):')
print(f'    PASS avg 2022 vol: {pvol2.mean():.2f}%  (n={len(pvol2)})')
print(f'    FAIL avg 2022 vol: {fvol2.mean():.2f}%  (n={len(fvol2)})')
t2,p2 = stats.ttest_ind(pvol2, fvol2, equal_var=False)
print(f'    t={t2:.3f}, p={p2:.4f}  {"SIGNIFICANT" if p2<0.1 else "not significant"}')

# ── B&H Returns ──
print('\n' + '='*80)
print('B&H RETURNS: PASS vs FAIL')
print('='*80)
print(f'\n  PASS: min={pass_df["bh_ret"].min():.1f}%, max={pass_df["bh_ret"].max():.1f}%, mean={pass_df["bh_ret"].mean():.1f}%')
print(f'  FAIL: min={fail_df["bh_ret"].min():.1f}%, max={fail_df["bh_ret"].max():.1f}%, mean={fail_df["bh_ret"].mean():.1f}%')

print('\n  PASS stocks:')
for _, r in pass_df.sort_values('bh_ret').iterrows():
    print(f'    {r["test"]:<7} B&H: {r["bh_ret"]:>+8.2f}%  Beta: {r["beta_2022"]:.3f}  Vol: {r["vol_2022"]:.1f}%')

print('\n  FAIL stocks:')
for _, r in fail_df.sort_values('bh_ret').iterrows():
    print(f'    {r["test"]:<7} B&H: {r["bh_ret"]:>+8.2f}%  Beta: {r["beta_2022"]:.3f}  Vol: {r["vol_2022"]:.1f}%')

# ── Filter Rules ──
print('\n' + '='*80)
print('FILTER RULE EVALUATION')
print('='*80)

rules = [
    ('Beta < 0.6',             lambda r: r['beta_2022'] < 0.6),
    ('Beta < 1.0',             lambda r: r['beta_2022'] < 1.0),
    ('Beta < 1.2',             lambda r: r['beta_2022'] < 1.2),
    ('Vol2022 < 25%',          lambda r: r['vol_2022'] < 25),
    ('Vol2022 < 30%',          lambda r: r['vol_2022'] < 30),
    ('Vol2022 < 35%',          lambda r: r['vol_2022'] < 35),
    ('DivYield > 1%',          lambda r: r['div_yield_pct'] > 1.0),
    ('DivYield > 2%',          lambda r: r['div_yield_pct'] > 2.0),
    ('P/S < 5',                lambda r: r['ps_ratio'] < 5),
    ('Beta<1.0 & Vol<30%',     lambda r: r['beta_2022']<1.0 and r['vol_2022']<30),
    ('Beta<1.0 & DivY>1%',     lambda r: r['beta_2022']<1.0 and r['div_yield_pct']>1),
    ('Beta<1.2 & Vol<35%',     lambda r: r['beta_2022']<1.2 and r['vol_2022']<35),
    ('Vol<30% & DivY>1%',      lambda r: r['vol_2022']<30 and r['div_yield_pct']>1),
    ('Beta<1.0 & Vol<30% & DivY>1%', 
        lambda r: r['beta_2022']<1.0 and r['vol_2022']<30 and r['div_yield_pct']>1),
]

header2 = f"{'Rule':<35} {'Acc':>5} {'Prec':>5} {'Rec':>5} {'F1':>5} {'Sel':>5}"
print(f"\n{header2}")
print('-'*65)

best_f1 = 0
best_rule = ''

for name, fn in rules:
    tp=fp=tn=fn_=0
    for _,r in df.iterrows():
        try:
            pred = fn(r)
        except:
            continue
        if pd.isna(pred): continue
        actual = r['result']=='PASS'
        if pred and actual: tp+=1
        elif pred and not actual: fp+=1
        elif not pred and actual: fn_+=1
        else: tn+=1
    tot=tp+fp+tn+fn_
    if tot==0: continue
    acc=(tp+tn)/tot
    prec=tp/(tp+fp) if tp+fp>0 else 0
    rec=tp/(tp+fn_) if tp+fn_>0 else 0
    f1=2*prec*rec/(prec+rec) if prec+rec>0 else 0
    star = ' BEST' if f1 > best_f1 else ''
    if f1 > best_f1:
        best_f1 = f1
        best_rule = name
    print(f"{name:<35} {acc:>4.0%} {prec:>4.0%} {rec:>4.0%} {f1:>5.2f} {tp+fp:>3}/{tot}{star}")

print(f"\n  BEST RULE: {best_rule} (F1={best_f1:.2f})")

# Show per-stock application of best rule
print(f'\n  Applying "{best_rule}" to each stock:')
best_fn = dict(rules)[best_rule]
for _, r in df.iterrows():
    try:
        sel = best_fn(r)
    except:
        sel = None
    actual = r['result']
    if sel and actual=='PASS': verdict = 'CORRECT'
    elif not sel and actual=='FAIL': verdict = 'CORRECT'
    elif sel is None: verdict = '???'
    else: verdict = 'WRONG'
    sel_str = 'USE SYSTEM' if sel else 'SKIP/B&H'
    print(f'    #{int(r["exp_id"]):>2} {r["test"]:<7} -> {sel_str:<12} actual={actual:<5} {verdict}')

# ── JPM ──
print('\n' + '='*80)
print('JPM ANALYSIS')
print('='*80)
jpm = df[df['test']=='JPM'].iloc[0]
print(f'  JPM P/E: {jpm["trail_pe"]:.1f} | PASS avg P/E: {pass_df["trail_pe"].dropna().mean():.1f} | FAIL avg P/E: {fail_df["trail_pe"].dropna().mean():.1f}')
print(f'  JPM Beta: {jpm["beta_2022"]} | JPM Vol2022: {jpm["vol_2022"]}% | JPM DivYld: {jpm["div_yield_pct"]}%')
if jpm['trail_pe'] < pass_df['trail_pe'].dropna().mean():
    print('  -> JPM was CHEAPER than PASS stocks -> undervalued, re-rated upward')
    print('  -> Your defensive system CANNOT catch value re-ratings (by design)')
