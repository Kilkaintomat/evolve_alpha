# Factor `a7215e23` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3a1847f5`; explore=`ee19acfc`; inspirations=`372753ca`, `bf9070af`

## Why this mutation
I replaced the high-turnover open-volume correlation and redundant value-moving averages with a structural price-volatility interplay mechanism. By incorporating a residualized Parkinson range (high/low volatility) and normalizing against volume-weighted price pressure, I aim to capture liquidity-based regimes while enforcing persistence via EMA smoothing.

## Insights used
- mechanism_selection
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a liquidity-microstructure anomaly using the ratio of daily high/low price range to volume, normalized as a ZSCORE.** — This captures micro-volatility per unit of volume, a signal not present in the simple momentum/value clones, which helps characterize liquidity-based anomalies.
2. **Added EMA smoothing to the factor output to enforce rank persistence and reduce turnover.** — High turnover (excessive regularizer) was a primary failure mode; smoothing the signal reduces the penalty and aligns with the strategy of targeting persistent anomalies.
3. **Applied cross-sectional ZSCORE to standardize signals against recent cross-sectional distributions.** — Standardization ensures that the factor remains robust to scale variations across different market regimes, improving the information horizon and rank IC.

