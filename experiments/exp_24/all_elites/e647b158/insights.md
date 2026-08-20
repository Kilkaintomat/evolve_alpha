# Factor `e647b158` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b63cacf7`; explore=`01cc0ef5`; inspirations=`6c99b1f0`, `227f4766`

## Why this mutation
The existing residual momentum strategy is highly saturated and slow. I am introducing a microstructure-based divergence component based on VWAP-close relationships, inspired by the high-signal-quality components in successful parents, while applying a robust noise filter and normalizing by relative volatility to diversify the factor away from pure price momentum.

## Insights used
- strategy_mutation
- noise_filtering
- parameter_tuning

## Concrete changes from the parent
1. **Integrated an idiosyncratic VWAP-divergence factor and combined it with beta-residualized momentum using adaptive volatility-based noise filtering.** — By blending price-VWAP divergence (a short-term microstructure signal) with residual return momentum (a trend-following signal), we capture both mean-reverting and persistent alpha. The adaptive filtering helps reduce the factor's dependence on low-conviction, high-volatility price spikes.
2. **Reduced the smoothing EMA window from 60 to 30 days.** — The 60-day window was overly aggressive, contributing to a 40-bar IC decay horizon. A 30-day window improves responsiveness to changing market regimes while remaining stable enough to keep annual turnover within reasonable bounds.

