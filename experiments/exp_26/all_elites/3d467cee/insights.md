# Factor `3d467cee` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`07a3beba`; explore=`fdca5b97`; inspirations=`5b023ca6`, `908c3363`

## Why this mutation
The current alpha mechanism suffers from high turnover and style overlap. I am introducing a volatility-adjusted liquidity anomaly (Amihud-like) combined with a regime-aware trend component to diversify the alpha source and lower churn while maintaining microstructure sensitivity.

## Insights used
- The current signal_turnover_ann (165.8) is too high, leading to a large turnover_reg (0.414). Increase EMA smoothing window beyond 60 or add stronger autocorrelation constraints to reduce churn and improve net fitness.
- Introduce Amihud-based illiquidity or Corwin-Schultz spread signals to differentiate from price-momentum factors and lower style correlation.
- Replace simple trend_quality R-squared with a volatility-adjusted momentum metric that specifically penalizes high-drawdown regimes within the training window.

## Concrete changes from the parent
1. **Implemented a liquidity-shock adjustment using turnover-volatility interaction to filter out noise-driven price signals.** — By scaling price-related alpha by abnormal volume, we focus the model on high-conviction trades, reducing reliance on noise-prone price gaps and improving the consistency of the signal across regimes.
2. **Replaced the R-squared trend filter with a volatility-scaled momentum signal and increased EMA smoothing span to 120 bars.** — Smoothing over a longer horizon directly addresses the high turnover penalty, while volatility-scaling ensures we are not over-exposing the strategy to high-drawdown regimes, addressing the negative Martin recency.

