# Factor `4f6a1cd3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`69a9b5e1`; explore=`0c56f0bd`; inspirations=`94dd0eae`, `ff58441d`

## Why this mutation
The current alpha heavily relies on market-beta lead-lag and simple price-imbalance, which are style-correlated and yield poor beta-neutral performance. This mutation replaces the brittle lead-lag mechanism with a more robust microstructure-based relative pricing signal and introduces volatility-adjusted momentum to improve tail-performance and recency-weighted Martin ratio.

## Insights used
- strategy_mutation: The 'overnight - intraday' component is a known reversal mechanism. Since this signal is currently style-correlated (0.716), replace it with a microstructure-based spread estimator like Corwin-Schultz.
- strategy_mutation: Martin_recency is -4.649, indicating poor performance in recent blocks. Replace the static 360-day momentum decay with a volatility-adjusted momentum (e.g., divide by TS_STD of residuals).
- policy_bias: The weight of 'price_imbalance' (-0.2 coefficient) and 'lead_lag' (0.5 multiplier) may be over-optimized.

## Concrete changes from the parent
1. **Replaced the lead-lag component with an estimate of effective bid-ask spreads using the Corwin-Schultz (2012) high-low range estimator.** — Corwin-Schultz spreads capture microstructure liquidity frictions that are less style-correlated than momentum/lead-lag. This diversification aims to lower style_max_corr and improve beta-neutral book performance.
2. **Transformed momentum from a static DECAYLINEAR to a volatility-adjusted residual return using TS_STD of the residuals.** — Volatility-adjusted momentum penalizes signals derived from high-noise periods, which is critical for stabilizing the Martin ratio during periods of market stress.

