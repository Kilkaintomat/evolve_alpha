# Factor `3ce8b796` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`628f8741`; explore=`ca907563`; inspirations=`6ec6ba8e`, `62f7ecfb`

## Why this mutation
The model incorporates a new volume-price interplay mechanism (Amihud-style liquidity friction) while simultaneously stabilizing the regime conditioning and volatility dampeners. By replacing linear volatility scaling with a power-based dampener and aligning the decay windows with the information decay horizon, we expect to improve signal persistence while reducing execution costs and drawdown risk.

## Insights used
- strategy_mutation: High signal turnover (30.1) relative to autocorrelation (0.889) indicates excessive daily rebalancing. Increase DECAYLINEAR windows beyond 240/480 to penalize short-term noise and reduce execution cost.
- strategy_mutation: The volume-weighted momentum component relies on simple 60-day returns. Replace with a volume-conditioned relative strength or abnormal volume growth mechanism to capture liquidity-driven return dispersion.
- strategy_mutation: The final volatility normalization (std_adj_long/short) is currently linear. Introduce a non-linear power transform (e.g., SIGNEDPOWER) to stronger suppress high-volatility, low-quality names.

## Concrete changes from the parent
1. **Implemented a volume-conditioned relative strength signal by multiplying momentum with a turnover ratio.** — Simple returns capture direction, but volume-weighted momentum captures the conviction behind that move; this helps distinguish between noise-driven price changes and institutional flow.
2. **Replaced linear volatility scaling with a non-linear power transform (SIGNEDPOWER) for risk management.** — High-volatility regimes often exhibit non-linear decay in performance; applying a power-based dampener suppresses unstable regimes more aggressively than linear scaling, improving the Martin ratio.
3. **Extended decay windows to 360/720 and standardized the regime mask.** — Longer decay windows reduce high-frequency turnover, lowering the regularizer penalty; by increasing the windows beyond 480, we force the factor to ignore transient noise and focus on intermediate-term trends.

