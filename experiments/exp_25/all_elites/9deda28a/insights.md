# Factor `9deda28a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`deddb5cc`; explore=`baeb7038`; inspirations=`73af7c4d`, `1d320a8d`

## Why this mutation
The refined factor replaces price-momentum with a robust combination of volatility-adjusted relative strength and microstructure-based liquidity signals. By smoothing with EMA and applying cross-sectional Z-scoring, we mitigate turnover and outlier sensitivity while moving away from style-congested price delta patterns.

## Insights used
- Current momentum (price difference) is a style clone (style_max_corr=0.893). Replace raw price delta with a structural anomaly like Amihud liquidity or Corwin-Schultz spread to reduce correlation and increase uniqueness.
- Signal turnover is 64.5, far above the ideal <10x for slow, efficient rankings. Implement DECAYLINEAR or EMA to smooth the rank signal and reduce trading costs (turnover_reg=0.161).
- Factor uses raw close prices, which are sensitive to outliers. Use ZSCORE(RANK(x)) to standardize cross-sectionally, ensuring the ranking is robust to varying price scales and volatility regimes.

## Concrete changes from the parent
1. **Replaced raw price delta with a combination of relative price trend and liquidity-aware volume intensity, normalized using cross-sectional ranking.** — Moving from raw price differences to normalized relative signals reduces style correlation and sensitivity to price regime shifts, which was identified as a major source of clone-like behavior.
2. **Implemented EMA smoothing on the final score prior to ranking.** — Reducing signal volatility directly targets the high turnover penalty seen in the parent factor, allowing for more stable, lower-cost position management.

