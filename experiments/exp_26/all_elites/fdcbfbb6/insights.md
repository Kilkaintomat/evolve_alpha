# Factor `fdcbfbb6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41c23d0e`; explore=`37b09d25`; inspirations=`630512e3`, `db959d79`

## Why this mutation
I am combining the microstructure-sensitive Close-to-VWAP pressure from the successful parent with a refined liquidity-beta component to better capture 'informed' trading behavior. By using a robust cross-sectional normalization (RANK) and moderate EMA smoothing, I aim to stabilize the factor and improve the consistency issues observed in the Martin_recency metric.

## Insights used
- turnover_optimization
- mechanism_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Replaced ZSCORE with RANK to enforce a uniform cross-sectional distribution, preventing volatility spikes from dominating the ranking.** — The current factor suffers from instability in high-volatility regimes. RANK is more robust to outliers and prevents extreme values from skewing the beta-neutral book weights, which has been shown to improve rank_icir.
2. **Introduced a volume-weighted liquidity sensitivity measure as a secondary factor component to complement the VWAP pressure.** — Integrating a measure of liquidity sensitivity (Amihud-style) provides a behavioral mechanism that is less correlated with price momentum, helping to lower style_max_corr and improve signal diversity.

