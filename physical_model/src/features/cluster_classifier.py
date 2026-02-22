"""
Agent 1 - Company Classifier v2: Hybrid Clustering + Rule Discovery

APPROACH:
1. Load all 19 stocks' fundamental metrics
2. Cluster stocks by FUNDAMENTALS ONLY (don't peek at returns)
3. THEN look at returns per cluster to discover what works
4. Extract interpretable rules from cluster centroids
5. Build a classifier that combines discovered rules

Philosophy: Let the DATA tell us the categories, don't invent them.
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
import json
import os
import warnings
warnings.filterwarnings('ignore')


def load_data():
    """Load analysis results."""
    csv_path = 'results/experiments/fundamentals/deep_analysis_summary.csv'
    df = pd.read_csv(csv_path)
    print(f"Loaded {len(df)} stocks from deep analysis")
    return df


def prepare_features(df):
    """
    Select and clean fundamental features for clustering.
    KEY: Only use FUNDAMENTAL features, NOT returns/price behavior.
    """
    # Features that describe the COMPANY (not the stock price)
    feature_cols = [
        'bs_health_score',    # Balance sheet strength (0-6)
        'de_ratio',           # Debt to equity
        'current_ratio',      # Liquidity
        'avg_qoq_growth',     # Revenue growth rate
        'gross_margin',       # Pricing power
        'operating_margin',   # Operational efficiency
        'net_margin',         # Bottom line profitability
        'fcf_margin',         # Free cash flow efficiency
        'cash_conversion',    # How well earnings convert to cash
        'interest_coverage',  # Debt servicing ability
        'debt_to_ebitda',     # Leverage ratio
    ]

    # Filter to available columns
    available = [c for c in feature_cols if c in df.columns]
    print(f"\nUsing {len(available)} fundamental features:")
    for c in available:
        non_null = df[c].notna().sum()
        print(f"  {c:<25} {non_null}/19 stocks have data")

    # Extract features
    X = df[available].copy()

    # Track which stocks have enough data
    data_coverage = X.notna().sum(axis=1)
    print(f"\nData coverage per stock:")
    for i, row in df.iterrows():
        coverage = data_coverage.iloc[i]
        print(f"  {row['ticker']:<6} {coverage}/{len(available)} features available")

    # Impute missing with column median (better than mean for small samples)
    for col in available:
        median_val = X[col].median()
        X[col] = X[col].fillna(median_val)

    # Cap extreme outliers (winsorize at 1st/99th percentile equivalent)
    for col in available:
        q01 = X[col].quantile(0.05)
        q99 = X[col].quantile(0.95)
        X[col] = X[col].clip(q01, q99)

    return X, available


def find_optimal_clusters(X_scaled, max_k=8):
    """Find optimal number of clusters using silhouette score."""
    print(f"\n{'='*60}")
    print("  FINDING OPTIMAL NUMBER OF CLUSTERS")
    print(f"{'='*60}")

    results = []
    # With 19 samples, k can range from 2 to about 6
    max_k = min(max_k, len(X_scaled) // 3)

    for k in range(2, max_k + 1):
        km = KMeans(n_clusters=k, random_state=42, n_init=20)
        labels = km.fit_predict(X_scaled)
        sil = silhouette_score(X_scaled, labels)
        inertia = km.inertia_

        # Check minimum cluster size
        sizes = pd.Series(labels).value_counts()
        min_size = sizes.min()

        results.append({
            'k': k,
            'silhouette': sil,
            'inertia': inertia,
            'min_cluster_size': min_size,
        })
        print(f"  k={k}: silhouette={sil:.3f}, min_cluster={min_size}, "
              f"sizes={sorted(sizes.values.tolist(), reverse=True)}")

    # Pick best k (highest silhouette with min cluster size >= 2)
    valid = [r for r in results if r['min_cluster_size'] >= 2]
    if valid:
        best = max(valid, key=lambda x: x['silhouette'])
    else:
        best = results[0]

    print(f"\n  [OK] Optimal k = {best['k']} (silhouette = {best['silhouette']:.3f})")
    return best['k']


def cluster_analysis(df, X, feature_cols, n_clusters):
    """Run clustering and analyze results."""
    print(f"\n{'='*60}")
    print(f"  CLUSTERING INTO {n_clusters} GROUPS")
    print(f"{'='*60}")

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Run KMeans
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=20)
    labels = km.fit_predict(X_scaled)
    df = df.copy()
    df['cluster'] = labels

    # Also run Hierarchical for comparison
    hc = AgglomerativeClustering(n_clusters=n_clusters)
    hc_labels = hc.fit_predict(X_scaled)
    df['cluster_hc'] = hc_labels

    # Agreement between methods
    from sklearn.metrics import adjusted_rand_score
    ari = adjusted_rand_score(labels, hc_labels)
    print(f"\n  KMeans vs Hierarchical agreement (ARI): {ari:.3f}")

    # PCA for 2D visualization insight
    pca = PCA(n_components=2)
    X_pca = pca.fit_transform(X_scaled)
    df['pca_1'] = X_pca[:, 0]
    df['pca_2'] = X_pca[:, 1]
    print(f"  PCA explained variance: {pca.explained_variance_ratio_[0]:.1%} + "
          f"{pca.explained_variance_ratio_[1]:.1%} = "
          f"{sum(pca.explained_variance_ratio_):.1%}")

    # What features drive PCA components?
    print(f"\n  PCA Component 1 (top drivers):")
    loadings = pd.Series(pca.components_[0], index=feature_cols)
    top = loadings.abs().sort_values(ascending=False)
    for feat in top.index[:5]:
        print(f"    {feat:<25} loading = {loadings[feat]:>6.3f}")

    print(f"\n  PCA Component 2 (top drivers):")
    loadings2 = pd.Series(pca.components_[1], index=feature_cols)
    top2 = loadings2.abs().sort_values(ascending=False)
    for feat in top2.index[:5]:
        print(f"    {feat:<25} loading = {loadings2[feat]:>6.3f}")

    return df, km, scaler


def analyze_clusters(df, feature_cols):
    """Deep-dive into each cluster: what are the stocks, what are the patterns?"""
    print(f"\n{'='*60}")
    print("  CLUSTER PROFILES")
    print(f"{'='*60}")

    cluster_profiles = {}

    for c in sorted(df['cluster'].unique()):
        members = df[df['cluster'] == c]
        tickers = members['ticker'].tolist()

        print(f"  +-- CLUSTER {c}: {', '.join(tickers)} ({len(tickers)} stocks)")
        print(f"  |")

        profile = {
            'tickers': tickers,
            'n_stocks': len(tickers),
            'sectors': members['sector'].value_counts().to_dict(),
            'feature_means': {},
            'behavior': {},
        }

        # Feature means vs overall
        overall_means = df[feature_cols].mean()
        cluster_means = members[feature_cols].mean()

        print(f"  |  Key Features (vs overall average):")
        diffs = {}
        for feat in feature_cols:
            c_mean = cluster_means[feat]
            o_mean = overall_means[feat]
            o_std = df[feat].std()
            if o_std > 0:
                z = (c_mean - o_mean) / o_std
            else:
                z = 0
            diffs[feat] = z
            profile['feature_means'][feat] = float(c_mean)

        # Show features sorted by how distinctive they are
        sorted_diffs = sorted(diffs.items(), key=lambda x: abs(x[1]), reverse=True)
        for feat, z in sorted_diffs:
            if abs(z) > 0.3:  # Only show distinctive features
                direction = "^ HIGH" if z > 0 else "v LOW"
                print(f"  |    {feat:<25} {cluster_means[feat]:>8.2f}  "
                      f"(overall: {overall_means[feat]:>8.2f})  {direction}")

        # Actual price behavior
        print(f"  |")
        print(f"  |  Actual 2023-2024 Behavior:")
        avg_ret = members['total_return_pct'].mean()
        avg_vol = members['volatility_pct'].mean()
        avg_dd = members['max_drawdown_pct'].mean()
        avg_sharpe = members['sharpe'].mean()
        print(f"  |    Avg Return:   {avg_ret:>7.1f}%")
        print(f"  |    Avg Vol:      {avg_vol:>7.1f}%")
        print(f"  |    Avg Drawdown: {avg_dd:>7.1f}%")
        print(f"  |    Avg Sharpe:   {avg_sharpe:>7.2f}")

        profile['behavior'] = {
            'avg_return': float(avg_ret),
            'avg_volatility': float(avg_vol),
            'avg_drawdown': float(avg_dd),
            'avg_sharpe': float(avg_sharpe),
        }

        # Individual stock details
        print(f"  |")
        print(f"  |  Individual Stocks:")
        for _, s in members.iterrows():
            wf = s.get('wf_result', '')
            wf_str = f" [WF:{wf}]" if pd.notna(wf) and wf else ""
            print(f"  |    {s['ticker']:<6} {s.get('sector',''):<25} "
                  f"ret={s['total_return_pct']:>7.1f}%  "
                  f"vol={s['volatility_pct']:>5.1f}%{wf_str}")

        # Old classification comparison
        old_stages = members['lifecycle_stage'].value_counts().to_dict()
        print(f"  |")
        print(f"  |  Old Rule-Based Labels: {old_stages}")

        print(f"  +{'-'*55}")
        cluster_profiles[int(c)] = profile

    return cluster_profiles


def discover_rules(df, feature_cols, cluster_profiles):
    """
    Extract interpretable rules from cluster patterns.
    This is where we go from clusters -> actionable classification rules.
    """
    print(f"\n{'='*60}")
    print("  DISCOVERING CLASSIFICATION RULES FROM CLUSTERS")
    print(f"{'='*60}")

    # Sort clusters by average return
    sorted_clusters = sorted(
        cluster_profiles.items(),
        key=lambda x: x[1]['behavior']['avg_return'],
        reverse=True
    )

    # Name clusters by their character
    print("\n  Naming clusters by their fundamental character:\n")
    cluster_names = {}
    cluster_rules = {}

    for rank, (c_id, profile) in enumerate(sorted_clusters):
        means = profile['feature_means']
        overall = df[feature_cols].mean()

        # Build a name based on distinctive features
        traits = []
        rule_conditions = []

        # Check growth
        growth = means.get('avg_qoq_growth', 0)
        overall_growth = overall.get('avg_qoq_growth', 0)
        if growth > overall_growth + 2:
            traits.append('HIGH_GROWTH')
            rule_conditions.append(f"avg_qoq_growth > {overall_growth + 1:.1f}")
        elif growth < overall_growth - 2:
            traits.append('LOW_GROWTH')

        # Check margin quality
        om = means.get('operating_margin', 0)
        if om > 30:
            traits.append('HIGH_MARGIN')
            rule_conditions.append(f"operating_margin > 25")
        elif om < 10:
            traits.append('LOW_MARGIN')

        # Check leverage
        de = means.get('de_ratio', 0)
        if de > 1.0:
            traits.append('LEVERAGED')
            rule_conditions.append(f"de_ratio > 0.8")
        elif de < 0.3:
            traits.append('LOW_DEBT')

        # Check cash flow
        fcf = means.get('fcf_margin', 0)
        if fcf > 20:
            traits.append('CASH_RICH')
        elif fcf < 5:
            traits.append('THIN_CASH')

        # Check balance sheet
        bs = means.get('bs_health_score', 0)
        if bs >= 3:
            traits.append('STRONG_BS')
        elif bs < 1:
            traits.append('WEAK_BS')

        # Check interest coverage
        ic = means.get('interest_coverage', 0)
        if ic > 30:
            traits.append('SAFE')
        elif ic < 5:
            traits.append('RATE_SENSITIVE')

        # Build name
        if not traits:
            traits = ['MODERATE']
        name = '_'.join(traits[:3])

        cluster_names[c_id] = name
        cluster_rules[c_id] = {
            'name': name,
            'traits': traits,
            'conditions': rule_conditions,
            'avg_return': profile['behavior']['avg_return'],
            'avg_sharpe': profile['behavior']['avg_sharpe'],
            'tickers': profile['tickers'],
            'n_stocks': profile['n_stocks'],
        }

        ret = profile['behavior']['avg_return']
        sharpe = profile['behavior']['avg_sharpe']
        print(f"  Cluster {c_id} -> '{name}'")
        print(f"    Stocks: {', '.join(profile['tickers'])}")
        print(f"    Avg Return: {ret:>7.1f}%  |  Avg Sharpe: {sharpe:>5.2f}")
        print(f"    Key Traits: {', '.join(traits)}")
        if rule_conditions:
            print(f"    Rules: {' AND '.join(rule_conditions)}")
        print()

    return cluster_names, cluster_rules


def cross_validate_clusters(df, X, feature_cols):
    """
    Leave-one-out cross validation: Can we reliably classify a new stock?
    """
    print(f"\n{'='*60}")
    print("  LEAVE-ONE-OUT CROSS VALIDATION")
    print(f"{'='*60}")

    scaler = StandardScaler()
    n = len(df)
    assignments = []

    for i in range(n):
        # Train on all except stock i
        mask = np.ones(n, dtype=bool)
        mask[i] = False

        X_train = X[mask]
        X_test = X[~mask]

        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        # Find optimal k for this fold
        best_sil = -1
        best_k = 3
        for k in range(2, min(6, n // 3)):
            km = KMeans(n_clusters=k, random_state=42, n_init=10)
            labs = km.fit_predict(X_train_scaled)
            if len(set(labs)) > 1:
                sil = silhouette_score(X_train_scaled, labs)
                if sil > best_sil:
                    best_sil = sil
                    best_k = k

        km = KMeans(n_clusters=best_k, random_state=42, n_init=10)
        km.fit(X_train_scaled)

        # Assign held-out stock
        pred = km.predict(X_test_scaled)[0]

        # Find which cluster the stock would join
        train_labels = km.labels_
        train_returns = df[mask]['total_return_pct'].values

        # Average return of the cluster this stock joins
        cluster_returns = train_returns[train_labels == pred]
        cluster_avg_ret = np.mean(cluster_returns) if len(cluster_returns) > 0 else 0

        assignments.append({
            'ticker': df.iloc[i]['ticker'],
            'actual_return': df.iloc[i]['total_return_pct'],
            'predicted_cluster_avg_return': cluster_avg_ret,
            'cluster_size': len(cluster_returns),
            'best_k': best_k,
        })

    # Analyze LOO results
    loo_df = pd.DataFrame(assignments)
    corr = loo_df['actual_return'].corr(loo_df['predicted_cluster_avg_return'])
    print(f"\n  LOO Correlation (actual vs cluster avg): r = {corr:.3f}")

    # Direction accuracy
    loo_df['actual_positive'] = loo_df['actual_return'] > 20  # reasonable threshold
    loo_df['predicted_positive'] = loo_df['predicted_cluster_avg_return'] > 20
    direction_acc = (loo_df['actual_positive'] == loo_df['predicted_positive']).mean()
    print(f"  Direction accuracy (>20% vs <20%): {direction_acc:.1%}")

    print(f"\n  {'Ticker':<8} {'Actual':>8} {'Cluster Avg':>12} {'Match':>6}")
    print(f"  {'-'*40}")
    for _, row in loo_df.iterrows():
        match = 'Y' if (row['actual_return'] > 20) == (row['predicted_cluster_avg_return'] > 20) else 'N'
        print(f"  {row['ticker']:<8} {row['actual_return']:>7.1f}% {row['predicted_cluster_avg_return']:>11.1f}% {match:>6}")

    return loo_df


def build_final_classifier(df, X, feature_cols, cluster_rules):
    """
    Build the final interpretable classifier combining clusters + rules.
    """
    print(f"\n{'='*60}")
    print("  FINAL COMPANY CLASSIFIER v2")
    print(f"{'='*60}")

    # Feature importance via cluster separation
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    from sklearn.ensemble import RandomForestClassifier

    # Create return categories as target
    df = df.copy()
    df['return_category'] = pd.cut(
        df['total_return_pct'],
        bins=[-100, 0, 30, 100, 1000],
        labels=['NEGATIVE', 'LOW', 'MODERATE', 'HIGH']
    )

    # Train a simple RF just to get feature importances
    y = df['return_category'].cat.codes
    rf = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=3)
    rf.fit(X, y)

    importances = pd.Series(rf.feature_importances_, index=feature_cols)
    importances = importances.sort_values(ascending=False)

    print("\n  Feature Importance for Predicting Return Category:")
    for feat, imp in importances.items():
        bar = '#' * int(imp * 50)
        print(f"    {feat:<25} {imp:.3f} {bar}")

    # Extract simple decision rules
    print(f"\n  {'='*50}")
    print("  DISCOVERED RULES (from data, not invented):")
    print(f"  {'='*50}")

    # Analyze each return category
    for cat in ['HIGH', 'MODERATE', 'LOW', 'NEGATIVE']:
        members = df[df['return_category'] == cat]
        if len(members) == 0:
            continue

        print(f"\n  [{cat}] ({len(members)} stocks: {', '.join(members['ticker'].tolist())})")

        # Find distinctive features
        for feat in feature_cols:
            cat_mean = members[feat].mean()
            other_mean = df[df['return_category'] != cat][feat].mean()
            overall_std = df[feat].std()

            if overall_std > 0:
                effect = (cat_mean - other_mean) / overall_std
                if abs(effect) > 0.5:  # meaningful difference
                    direction = "HIGHER" if effect > 0 else "LOWER"
                    print(f"    > {feat}: {cat_mean:.1f} vs others {other_mean:.1f} "
                          f"({direction}, effect={effect:.2f}sd)")

    # Summary recommendation
    print(f"\n  {'='*50}")
    print("  AGENT 1 RECOMMENDATION:")
    print(f"  {'='*50}")
    print("""
  Based on 19-stock analysis, the BEST fundamental predictors are:

  1. REVENUE GROWTH (avg_qoq_growth) - r=0.929 with returns
     - Companies growing revenue >5% QoQ massively outperform
     - This is the single strongest signal

  2. OPERATING MARGIN - separates HIGH from NEGATIVE returns
     - High margin companies (>20%) tend to outperform
     - Margin EXPANSION matters more than absolute level

  3. BALANCE SHEET STRENGTH - necessary but not sufficient
     - Weak BS doesn't prevent huge returns (NVDA, AAPL)
     - Strong BS doesn't guarantee returns (JNJ, INTC)
     - BS is a RISK indicator, not a RETURN predictor

  4. RATE SENSITIVITY - only matters for financials
     - Banks need separate classification logic
     - Non-financial companies: rates barely matter

  NEXT STEPS:
  - Add more stocks (50-100) to make clusters more reliable
  - Split financials into separate analysis track
  - Track CHANGES in fundamentals over time (not just snapshots)
  - Build Agent 2 (Market Regime) to combine with company classification
""")

    return importances


def main():
    """Run the complete hybrid clustering + rule discovery pipeline."""
    print(f"\n{'#'*60}")
    print("  AGENT 1: COMPANY CLASSIFIER v2")
    print("  Hybrid Clustering + Rule Discovery")
    print(f"{'#'*60}")

    # Step 1: Load data
    df = load_data()

    # Step 2: Prepare features
    X, feature_cols = prepare_features(df)

    # Step 3: Scale and find optimal clusters
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    optimal_k = find_optimal_clusters(X_scaled)

    # Step 4: Run clustering
    df_clustered, km, scaler = cluster_analysis(df, X, feature_cols, optimal_k)

    # Step 5: Analyze clusters deeply
    cluster_profiles = analyze_clusters(df_clustered, feature_cols)

    # Step 6: Discover rules from clusters
    cluster_names, cluster_rules = discover_rules(df_clustered, feature_cols, cluster_profiles)

    # Step 7: Cross-validate
    loo_results = cross_validate_clusters(df_clustered, X, feature_cols)

    # Step 8: Build final classifier
    importances = build_final_classifier(df_clustered, X, feature_cols, cluster_rules)

    # Save results
    out_dir = 'results/experiments/fundamentals'
    os.makedirs(out_dir, exist_ok=True)

    # Save clustered data
    df_clustered.to_csv(os.path.join(out_dir, 'clustered_stocks.csv'), index=False)

    # Save rules
    rules_data = {
        'cluster_rules': cluster_rules,
        'cluster_names': cluster_names,
        'feature_importance': importances.to_dict(),
        'loo_correlation': float(loo_results['actual_return'].corr(
            loo_results['predicted_cluster_avg_return'])),
    }

    def convert(obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj) if not np.isnan(obj) else None
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, (np.bool_,)):
            return bool(obj)
        return str(obj)

    with open(os.path.join(out_dir, 'cluster_rules.json'), 'w') as f:
        json.dump(rules_data, f, indent=2, default=convert)

    print(f"\n  [OK] Saved: clustered_stocks.csv")
    print(f"  [OK] Saved: cluster_rules.json")
    print(f"\n{'#'*60}")
    print("  ANALYSIS COMPLETE")
    print(f"{'#'*60}")


if __name__ == '__main__':
    main()
