# Factor `f82bf971` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3f82ccbd`; explore=`f2cb7e3e`

## Why this mutation
To escape the style-clone trap of simple volatility and reversal factors, this mutation implements an interaction between price-volume divergence (closing price vs VWAP) and a volatility-regime filter. By weighting the price-volume discrepancy with a trailing Parkinson-range volatility signal, we target microstructure inefficiencies while maintaining a structure that reduces churn.

## Insights used
- feature_engineering
- mechanism_redundancy
- liquidity_interaction

## Concrete changes from the parent
1. **Implemented a volume-weighted price deviation metric (Price vs VWAP) as a proxy for microstructure pressure, normalized by a volatility regime filter.** — Moving away from simple return-based signals (which are archive-saturated) to price-volume interplay allows the model to capture short-term liquidity imbalances and microstructure-driven reversals that are distinct from standard momentum.
2. **Integrated a Parkinson-range volatility filter to scale the alpha signal based on intraday price action, rather than relying on standard deviation of daily returns.** — Parkinson volatility (high-low spread) provides a more robust indicator of intraday noise and volatility regimes than simple return variance, which was previously a source of style-clone issues.

