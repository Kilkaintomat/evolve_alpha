# Factor `a9bb2c51` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`09e4f087`; explore=`fb0db57f`; inspirations=`92c58a5c`, `56272745`

## Why this mutation
The current signal suffers from stagnant, over-smoothed components that fail to capture rapid MOEX microstructure shifts. By introducing dynamic regime weights and abnormal liquidity shocks, we rejuvenate the factor's sensitivity to market friction while better managing turnover through volatility-aware normalization.

## Insights used
- strategy_mutation]beneficial]medium
- feature_engineering]beneficial]medium
- parameter_tuning]fragile]low

## Concrete changes from the parent
1. **Implemented a 'Volume Concentration' (value / TS_MEAN(value, 20)) signal to capture institutional intensity.** — Institutional flow intensity is a strong indicator of impending price movement that wasn't being captured by simple trend or basic liquidity measures. This addition adds an independent structural signal to the composite.
2. **Replaced static gap weighting with a volatility-adjusted gap: (o / c.shift(1) - 1) / TS_STD(ret, 20).** — Standardized gap signals are prone to noise in high-volatility environments. Dividing by local volatility (TS_STD) ensures the signal represents a signal-to-noise ratio rather than just return magnitude, improving consistency across regimes.
3. **Reduced vol_dampener window from 252 to 63 days.** — A 252-day window was too slow to adapt to recent market volatility shocks. Shortening to a quarterly horizon (63 days) makes the risk-adjustment dynamic and responsive to current market conditions.

